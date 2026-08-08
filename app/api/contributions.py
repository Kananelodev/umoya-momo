from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from app.core.db import get_session
from app.models import (
    Society, Member, Contribution, LedgerEntry,
    TxnStatus, MemberStatus, LedgerDirection,
)
from app.schemas import ContributionCreate
from app.services import momo

router = APIRouter(prefix="/societies/{society_id}/contributions", tags=["contributions"])


@router.post("", response_model=Contribution)
async def make_contribution(
    society_id: int,
    body: ContributionCreate,
    session: Session = Depends(get_session),
):
    """Money IN: request a contribution from a member's MoMo wallet (Collections)."""
    society = session.get(Society, society_id)
    if not society:
        raise HTTPException(404, "Society not found")

    member = session.get(Member, body.member_id)
    if not member or member.society_id != society_id:
        raise HTTPException(404, "Member not found in this society")

    amount = body.amount or society.monthly_contribution

    result = await momo.request_to_pay(
        amount=amount,
        payer_number=member.momo_number,
        note=f"Umoya contribution — {society.name}",
    )

    status = TxnStatus.SUCCESSFUL if result.status == "successful" else TxnStatus.PENDING
    contribution = Contribution(
        society_id=society_id,
        member_id=member.id,
        amount=amount,
        status=status,
        momo_reference_id=result.reference_id,
    )
    session.add(contribution)

    # On success, mark member current and record the ledger entry.
    if status == TxnStatus.SUCCESSFUL:
        member.status = MemberStatus.CURRENT
        session.add(member)
        session.commit()
        session.refresh(contribution)
        session.add(LedgerEntry(
            society_id=society_id,
            direction=LedgerDirection.IN,
            amount=amount,
            description=f"Contribution from {member.full_name}",
            member_id=member.id,
            contribution_id=contribution.id,
        ))
        session.commit()
        session.refresh(contribution)
    else:
        session.commit()
        session.refresh(contribution)

    return contribution
