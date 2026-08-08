from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from app.core.db import get_session
from app.models import (
    Society, Member, Claim, LedgerEntry,
    ClaimStatus, MemberRole, LedgerDirection,
)
from app.schemas import ClaimCreate
from app.services import momo

router = APIRouter(prefix="/societies/{society_id}/claims", tags=["claims"])


@router.post("", response_model=Claim)
def report_death(society_id: int, body: ClaimCreate, session: Session = Depends(get_session)):
    """Step 1: a member reports a death. Status starts as REPORTED (unverified)."""
    society = session.get(Society, society_id)
    if not society:
        raise HTTPException(404, "Society not found")

    reporter = session.get(Member, body.reported_by_member_id)
    if not reporter or reporter.society_id != society_id:
        raise HTTPException(404, "Reporting member not found in this society")

    claim = Claim(
        society_id=society_id,
        reported_by_member_id=reporter.id,
        deceased_name=body.deceased_name,
        beneficiary_name=body.beneficiary_name,
        beneficiary_momo_number=body.beneficiary_momo_number,
        status=ClaimStatus.REPORTED,
    )
    session.add(claim)
    session.commit()
    session.refresh(claim)
    return claim


@router.get("", response_model=list[Claim])
def list_claims(society_id: int, session: Session = Depends(get_session)):
    return session.exec(select(Claim).where(Claim.society_id == society_id)).all()


@router.post("/{claim_id}/verify", response_model=Claim)
def verify_claim(
    society_id: int,
    claim_id: int,
    admin_member_id: int,
    session: Session = Depends(get_session),
):
    """Step 2: an admin confirms the death. Only admins can verify."""
    claim = session.get(Claim, claim_id)
    if not claim or claim.society_id != society_id:
        raise HTTPException(404, "Claim not found")
    if claim.status != ClaimStatus.REPORTED:
        raise HTTPException(400, f"Claim is already {claim.status.value}")

    admin = session.get(Member, admin_member_id)
    if not admin or admin.society_id != society_id or admin.role != MemberRole.ADMIN:
        raise HTTPException(403, "Only a society admin can verify a claim")

    claim.status = ClaimStatus.VERIFIED
    claim.verified_at = datetime.utcnow()
    session.add(claim)
    session.commit()
    session.refresh(claim)
    return claim


@router.post("/{claim_id}/payout", response_model=Claim)
async def pay_claim(society_id: int, claim_id: int, session: Session = Depends(get_session)):
    """Step 3: money OUT. Disburse the payout to the beneficiary's MoMo wallet."""
    society = session.get(Society, society_id)
    claim = session.get(Claim, claim_id)
    if not society or not claim or claim.society_id != society_id:
        raise HTTPException(404, "Claim not found")
    if claim.status != ClaimStatus.VERIFIED:
        raise HTTPException(400, "Claim must be verified before payout")

    result = await momo.transfer(
        amount=society.payout_amount,
        payee_number=claim.beneficiary_momo_number,
        note=f"Umoya payout — {society.name}",
    )

    claim.status = ClaimStatus.PAID
    claim.payout_amount = society.payout_amount
    claim.momo_reference_id = result.reference_id
    claim.paid_at = datetime.utcnow()
    session.add(claim)
    session.add(LedgerEntry(
        society_id=society_id,
        direction=LedgerDirection.OUT,
        amount=society.payout_amount,
        description=f"Payout to {claim.beneficiary_name} (for {claim.deceased_name})",
        claim_id=claim.id,
    ))
    session.commit()
    session.refresh(claim)
    return claim
