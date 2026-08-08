"""
MoMo API integration — Collections (money in) and Disbursements (money out).

Two modes, controlled by MOMO_MODE in .env:
  - "mock":    no keys needed. Simulates successful transactions so the full
               contribute -> verify -> payout loop works end to end for the demo.
  - "sandbox": hits the real MTN MoMo sandbox. Requires subscription keys,
               API user, and API key for each product.

The rest of the app only ever calls request_to_pay() and transfer(); it never
cares which mode is active. On day one, wire real keys and flip MOMO_MODE.
"""
import base64
import uuid
from dataclasses import dataclass

import httpx

from app.core.config import settings


@dataclass
class MomoResult:
    reference_id: str
    status: str  # "successful" | "pending" | "failed"


# --- Mock mode -----------------------------------------------------------

def _mock_txn() -> MomoResult:
    # Deterministic success so the demo loop always closes on stage.
    return MomoResult(reference_id=str(uuid.uuid4()), status="successful")


# --- Sandbox mode: auth ---------------------------------------------------

async def _get_token(product: str) -> str:
    """Fetch an OAuth token for a MoMo product ('collection' or 'disbursement')."""
    if product == "collection":
        sub_key = settings.momo_collections_subscription_key
        api_user = settings.momo_collections_api_user
        api_key = settings.momo_collections_api_key
        path = "/collection/token/"
    else:
        sub_key = settings.momo_disbursements_subscription_key
        api_user = settings.momo_disbursements_api_user
        api_key = settings.momo_disbursements_api_key
        path = "/disbursement/token/"

    basic = base64.b64encode(f"{api_user}:{api_key}".encode()).decode()
    async with httpx.AsyncClient(base_url=settings.momo_base_url, timeout=30) as client:
        resp = await client.post(
            path,
            headers={
                "Authorization": f"Basic {basic}",
                "Ocp-Apim-Subscription-Key": sub_key,
            },
        )
        resp.raise_for_status()
        return resp.json()["access_token"]


# --- Public API -----------------------------------------------------------

async def request_to_pay(amount: float, payer_number: str, note: str) -> MomoResult:
    """
    Collections: request money IN from a member's MoMo wallet (a contribution).
    """
    if settings.momo_mode == "mock":
        return _mock_txn()

    reference_id = str(uuid.uuid4())
    token = await _get_token("collection")
    async with httpx.AsyncClient(base_url=settings.momo_base_url, timeout=30) as client:
        await client.post(
            "/collection/v1_0/requesttopay",
            headers={
                "Authorization": f"Bearer {token}",
                "X-Reference-Id": reference_id,
                "X-Target-Environment": settings.momo_target_environment,
                "Ocp-Apim-Subscription-Key": settings.momo_collections_subscription_key,
                "Content-Type": "application/json",
            },
            json={
                "amount": str(amount),
                "currency": settings.momo_currency,
                "externalId": reference_id,
                "payer": {"partyIdType": "MSISDN", "partyId": payer_number},
                "payerMessage": note,
                "payeeNote": note,
            },
        )
    # In sandbox this is async; you'd poll the status endpoint. Kept simple here.
    return MomoResult(reference_id=reference_id, status="pending")


async def transfer(amount: float, payee_number: str, note: str) -> MomoResult:
    """
    Disbursements: send money OUT to a beneficiary's MoMo wallet (a payout).
    """
    if settings.momo_mode == "mock":
        return _mock_txn()

    reference_id = str(uuid.uuid4())
    token = await _get_token("disbursement")
    async with httpx.AsyncClient(base_url=settings.momo_base_url, timeout=30) as client:
        await client.post(
            "/disbursement/v1_0/transfer",
            headers={
                "Authorization": f"Bearer {token}",
                "X-Reference-Id": reference_id,
                "X-Target-Environment": settings.momo_target_environment,
                "Ocp-Apim-Subscription-Key": settings.momo_disbursements_subscription_key,
                "Content-Type": "application/json",
            },
            json={
                "amount": str(amount),
                "currency": settings.momo_currency,
                "externalId": reference_id,
                "payee": {"partyIdType": "MSISDN", "partyId": payee_number},
                "payerMessage": note,
                "payeeNote": note,
            },
        )
    return MomoResult(reference_id=reference_id, status="pending")
