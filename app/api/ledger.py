from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from app.core.db import get_session
from app.models import Society, Member, LedgerEntry, MemberStatus, LedgerDirection
from app.schemas import SocietyStanding

router = APIRouter(prefix="/societies/{society_id}/ledger", tags=["ledger"])


@router.get("", response_model=list[LedgerEntry])
def full_ledger(society_id: int, session: Session = Depends(get_session)):
    """Every money movement in the society — visible to all members."""
    return session.exec(
        select(LedgerEntry).where(LedgerEntry.society_id == society_id)
        .order_by(LedgerEntry.created_at)
    ).all()


@router.get("/standing", response_model=SocietyStanding)
def standing(society_id: int, session: Session = Depends(get_session)):
    """The society's balance and member health at a glance."""
    if not session.get(Society, society_id):
        raise HTTPException(404, "Society not found")

    entries = session.exec(
        select(LedgerEntry).where(LedgerEntry.society_id == society_id)
    ).all()
    total_in = sum(e.amount for e in entries if e.direction == LedgerDirection.IN)
    total_out = sum(e.amount for e in entries if e.direction == LedgerDirection.OUT)

    members = session.exec(select(Member).where(Member.society_id == society_id)).all()
    current = sum(1 for m in members if m.status == MemberStatus.CURRENT)
    lapsed = sum(1 for m in members if m.status == MemberStatus.LAPSED)

    return SocietyStanding(
        society_id=society_id,
        total_in=total_in,
        total_out=total_out,
        balance=total_in - total_out,
        members_current=current,
        members_lapsed=lapsed,
    )
