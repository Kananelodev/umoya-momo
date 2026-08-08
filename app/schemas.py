from typing import Optional
from pydantic import BaseModel

from app.models import MemberRole


# --- Society ---
class SocietyCreate(BaseModel):
    name: str
    monthly_contribution: float
    payout_amount: float


# --- Member ---
class MemberCreate(BaseModel):
    full_name: str
    momo_number: str
    role: MemberRole = MemberRole.MEMBER


# --- Contribution (money in) ---
class ContributionCreate(BaseModel):
    member_id: int
    amount: Optional[float] = None  # defaults to the society's monthly_contribution


# --- Claim (death report -> payout) ---
class ClaimCreate(BaseModel):
    reported_by_member_id: int
    deceased_name: str
    beneficiary_name: str
    beneficiary_momo_number: str


# --- Ledger view ---
class SocietyStanding(BaseModel):
    society_id: int
    total_in: float
    total_out: float
    balance: float
    members_current: int
    members_lapsed: int
