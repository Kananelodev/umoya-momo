from datetime import datetime
from enum import Enum
from typing import Optional

from sqlmodel import SQLModel, Field


def _now() -> datetime:
    return datetime.utcnow()


# --- Enums ---------------------------------------------------------------

class MemberRole(str, Enum):
    ADMIN = "admin"      # can verify deaths and approve payouts
    MEMBER = "member"


class MemberStatus(str, Enum):
    CURRENT = "current"  # contributions up to date
    LAPSED = "lapsed"    # missed contributions


class TxnStatus(str, Enum):
    PENDING = "pending"
    SUCCESSFUL = "successful"
    FAILED = "failed"


class ClaimStatus(str, Enum):
    REPORTED = "reported"    # a death has been reported
    VERIFIED = "verified"    # admins confirmed it
    PAID = "paid"            # payout disbursed
    REJECTED = "rejected"


class LedgerDirection(str, Enum):
    IN = "in"    # contribution
    OUT = "out"  # payout


# --- Tables --------------------------------------------------------------

class Society(SQLModel, table=True):
    """A burial society — the group fund."""
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    monthly_contribution: float          # what each member pays per cycle
    payout_amount: float                 # what a bereaved family receives
    created_at: datetime = Field(default_factory=_now)


class Member(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    society_id: int = Field(foreign_key="society.id", index=True)
    full_name: str
    momo_number: str                     # MSISDN used for Collections & payouts
    role: MemberRole = MemberRole.MEMBER
    status: MemberStatus = MemberStatus.CURRENT
    joined_at: datetime = Field(default_factory=_now)


class Contribution(SQLModel, table=True):
    """Money IN — a member's contribution via MoMo Collections."""
    id: Optional[int] = Field(default=None, primary_key=True)
    society_id: int = Field(foreign_key="society.id", index=True)
    member_id: int = Field(foreign_key="member.id", index=True)
    amount: float
    status: TxnStatus = TxnStatus.PENDING
    momo_reference_id: Optional[str] = None   # MoMo transaction UUID
    created_at: datetime = Field(default_factory=_now)


class Claim(SQLModel, table=True):
    """A death reported against the society, its verification, and payout."""
    id: Optional[int] = Field(default=None, primary_key=True)
    society_id: int = Field(foreign_key="society.id", index=True)
    reported_by_member_id: int = Field(foreign_key="member.id")
    deceased_name: str
    beneficiary_name: str
    beneficiary_momo_number: str          # where the payout lands
    status: ClaimStatus = ClaimStatus.REPORTED
    payout_amount: Optional[float] = None
    momo_reference_id: Optional[str] = None
    created_at: datetime = Field(default_factory=_now)
    verified_at: Optional[datetime] = None
    paid_at: Optional[datetime] = None


class LedgerEntry(SQLModel, table=True):
    """Transparent, append-only record of every money movement in a society."""
    id: Optional[int] = Field(default=None, primary_key=True)
    society_id: int = Field(foreign_key="society.id", index=True)
    direction: LedgerDirection
    amount: float
    description: str
    member_id: Optional[int] = Field(default=None, foreign_key="member.id")
    contribution_id: Optional[int] = Field(default=None, foreign_key="contribution.id")
    claim_id: Optional[int] = Field(default=None, foreign_key="claim.id")
    created_at: datetime = Field(default_factory=_now)
