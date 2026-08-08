"""Full-loop smoke test. Run with: pytest -q"""
import os
os.environ["DATABASE_URL"] = "sqlite:///./test_loop.db"

import pathlib
import pytest
from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture(scope="module")
def client():
    db = pathlib.Path("test_loop.db")
    if db.exists():
        db.unlink()
    with TestClient(app) as c:  # context manager triggers lifespan (init_db)
        yield c
    if db.exists():
        db.unlink()


def test_full_loop(client):
    # Create society
    s = client.post("/societies", json={
        "name": "Test Society", "monthly_contribution": 100.0, "payout_amount": 5000.0,
    }).json()
    sid = s["id"]

    # Add an admin and a member
    admin = client.post(f"/societies/{sid}/members", json={
        "full_name": "Admin", "momo_number": "27830000001", "role": "admin",
    }).json()
    member = client.post(f"/societies/{sid}/members", json={
        "full_name": "Member", "momo_number": "27830000002", "role": "member",
    }).json()

    # Contribution succeeds (mock mode) and lands on the ledger
    contrib = client.post(f"/societies/{sid}/contributions", json={"member_id": member["id"]}).json()
    assert contrib["status"] == "successful"

    # Report a death
    claim = client.post(f"/societies/{sid}/claims", json={
        "reported_by_member_id": member["id"],
        "deceased_name": "Someone", "beneficiary_name": "Family",
        "beneficiary_momo_number": "27830000003",
    }).json()
    cid = claim["id"]
    assert claim["status"] == "reported"

    # A non-admin cannot verify
    blocked = client.post(f"/societies/{sid}/claims/{cid}/verify",
                          params={"admin_member_id": member["id"]})
    assert blocked.status_code == 403

    # Payout before verification is rejected
    early = client.post(f"/societies/{sid}/claims/{cid}/payout")
    assert early.status_code == 400

    # Admin verifies, then payout succeeds
    v = client.post(f"/societies/{sid}/claims/{cid}/verify",
                    params={"admin_member_id": admin["id"]}).json()
    assert v["status"] == "verified"

    paid = client.post(f"/societies/{sid}/claims/{cid}/payout").json()
    assert paid["status"] == "paid"
    assert paid["payout_amount"] == 5000.0

    # Ledger reflects both movements
    standing = client.get(f"/societies/{sid}/ledger/standing").json()
    assert standing["total_in"] == 100.0
    assert standing["total_out"] == 5000.0
    assert len(client.get(f"/societies/{sid}/ledger").json()) == 2
