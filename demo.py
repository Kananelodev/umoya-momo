"""
Umoya demo — drives the full loop against a running server.

Run the server first:  uvicorn app.main:app --reload
Then in another shell:  python demo.py

This is your on-stage script: society -> members -> contributions ->
death reported -> admin verifies -> instant payout -> transparent ledger.
"""
import httpx

BASE = "http://127.0.0.1:8000"


def line(label):
    print(f"\n{'=' * 60}\n{label}\n{'=' * 60}")


def main():
    with httpx.Client(base_url=BASE, timeout=30) as c:
        line("1. Create a burial society")
        society = c.post("/societies", json={
            "name": "Masincwabisane Burial Society",
            "monthly_contribution": 150.0,
            "payout_amount": 15000.0,
        }).json()
        sid = society["id"]
        print(f"   Society #{sid}: {society['name']}  (payout R{society['payout_amount']:.0f})")

        line("2. Add members (one admin, several members)")
        members = []
        people = [
            ("Thandiwe Nkosi", "27831112222", "admin"),
            ("Sipho Dlamini", "27832223333", "member"),
            ("Nomsa Khumalo", "27833334444", "member"),
            ("Bongani Mahlangu", "27834445555", "member"),
        ]
        for name, number, role in people:
            m = c.post(f"/societies/{sid}/members", json={
                "full_name": name, "momo_number": number, "role": role,
            }).json()
            members.append(m)
            print(f"   #{m['id']} {m['full_name']:20} {role}")

        line("3. Members contribute (money IN via MoMo Collections)")
        for m in members:
            r = c.post(f"/societies/{sid}/contributions", json={"member_id": m["id"]}).json()
            print(f"   {m['full_name']:20} paid R{r['amount']:.0f}  [{r['status']}]  ref={r['momo_reference_id'][:8]}")

        line("4. A member reports a death")
        claim = c.post(f"/societies/{sid}/claims", json={
            "reported_by_member_id": members[1]["id"],
            "deceased_name": "Sipho Dlamini",
            "beneficiary_name": "Lindiwe Dlamini",
            "beneficiary_momo_number": "27835556666",
        }).json()
        cid = claim["id"]
        print(f"   Claim #{cid}: {claim['deceased_name']} -> beneficiary {claim['beneficiary_name']}  [{claim['status']}]")

        line("5. Admin verifies the death")
        admin_id = members[0]["id"]
        v = c.post(f"/societies/{sid}/claims/{cid}/verify", params={"admin_member_id": admin_id}).json()
        print(f"   Claim #{cid} status -> {v['status']}")

        line("6. Instant payout (money OUT via MoMo Disbursements)")
        p = c.post(f"/societies/{sid}/claims/{cid}/payout").json()
        print(f"   R{p['payout_amount']:.0f} sent to {p['beneficiary_name']}  [{p['status']}]  ref={p['momo_reference_id'][:8]}")

        line("7. Transparent standing — visible to every member")
        s = c.get(f"/societies/{sid}/ledger/standing").json()
        print(f"   Total in:  R{s['total_in']:.0f}")
        print(f"   Total out: R{s['total_out']:.0f}")
        print(f"   Balance:   R{s['balance']:.0f}")
        print(f"   Members current: {s['members_current']} | lapsed: {s['members_lapsed']}")

        print("\n   Full ledger:")
        for e in c.get(f"/societies/{sid}/ledger").json():
            sign = "+" if e["direction"] == "in" else "-"
            print(f"     {sign}R{e['amount']:>8.0f}  {e['description']}")

    print("\n✅ Full loop complete.\n")


if __name__ == "__main__":
    main()
