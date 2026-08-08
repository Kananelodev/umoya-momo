from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from app.core.db import get_session
from app.models import Society, Member, MemberStatus
from app.schemas import SocietyCreate, MemberCreate

router = APIRouter(prefix="/societies", tags=["societies"])


@router.post("", response_model=Society)
def create_society(body: SocietyCreate, session: Session = Depends(get_session)):
    society = Society(**body.model_dump())
    session.add(society)
    session.commit()
    session.refresh(society)
    return society


@router.get("", response_model=list[Society])
def list_societies(session: Session = Depends(get_session)):
    return session.exec(select(Society)).all()


@router.get("/{society_id}", response_model=Society)
def get_society(society_id: int, session: Session = Depends(get_session)):
    society = session.get(Society, society_id)
    if not society:
        raise HTTPException(404, "Society not found")
    return society


@router.post("/{society_id}/members", response_model=Member)
def add_member(society_id: int, body: MemberCreate, session: Session = Depends(get_session)):
    if not session.get(Society, society_id):
        raise HTTPException(404, "Society not found")
    member = Member(society_id=society_id, status=MemberStatus.CURRENT, **body.model_dump())
    session.add(member)
    session.commit()
    session.refresh(member)
    return member


@router.get("/{society_id}/members", response_model=list[Member])
def list_members(society_id: int, session: Session = Depends(get_session)):
    return session.exec(select(Member).where(Member.society_id == society_id)).all()
