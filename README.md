# Umoya — MoMo Burial Society Mini App

**Team South Africa-Umoya · MoMo Mini App Hackathon 2026 · Track 1: Everyday Essentials**

> Transparent digital rails for South African burial societies. Members contribute
> via MoMo, and when a death is reported and verified by the group, a payout lands
> instantly in the bereaved family's MoMo wallet. No shoebox cash. No disputes.

---

## The problem

Burial societies are the most widely-used informal financial institution in South
Africa — over 100,000 of them, serving tens of millions. But they run on cash in a
treasurer's shoebox and records in a notebook or a chaotic WhatsApp group. Members
can't tell if they're current. Payouts are slow and dispute-ridden — exactly when a
grieving family can least afford the delay.

## The solution

Umoya turns a burial society into transparent, automated rails:

1. **Contributions in** — members pay via **MoMo Collections** (request-to-pay).
2. **Verified payout out** — a death is reported, admins confirm it, and the payout is
   sent instantly via **MoMo Disbursements** to the family's nominated wallet.
3. **Shared ledger** — every movement is recorded and visible to all members.

The payment loop *is* the product. Without Collections and Disbursements, there is no Umoya.

> **Positioning:** Umoya is a mutual-aid contribution and payout tool — software that
> digitises what communities already do themselves. It does not underwrite risk or
> guarantee payouts, which keeps it clear of FSCA insurance regulation.

---

## Architecture

```
React Mini App (mobile-first)
        │  REST
        ▼
FastAPI  ──►  MoMo Collections  (money IN — contributions)
        └──►  MoMo Disbursements (money OUT — payouts)
        │
        ▼
PostgreSQL / Supabase  ──  transparent shared ledger
```

- **Backend:** FastAPI (Python)
- **Data:** SQLModel over SQLite for local dev; point `DATABASE_URL` at Supabase Postgres for the demo
- **MoMo:** `app/services/momo.py` wraps Collections + Disbursements
- **Deploy:** containerised with Docker

### Data model
`Society` → `Member`s → `Contribution`s (money in) and `Claim`s (death → verify → payout).
Every money movement writes an append-only `LedgerEntry`.

---

## Quickstart

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # defaults to MOMO_MODE=mock — no keys needed
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs for the interactive API.

### Run the full demo loop

With the server running, in another shell:

```bash
python demo.py
```

This drives the whole story: create society → add members → contributions in →
death reported → admin verifies → instant payout → transparent ledger.

### Run tests

```bash
pytest -q
```

---

## Mock vs sandbox

The app never cares which mode is active — it only calls `request_to_pay()` and
`transfer()`. Controlled by `MOMO_MODE` in `.env`:

- **`mock`** (default) — no keys. Simulates successful transactions so the entire
  loop runs and demos cleanly. **Start here.**
- **`sandbox`** — hits the real MTN MoMo sandbox. Needs subscription keys, API user,
  and API key for each product (Collections and Disbursements).

### Day-one wiring (going live on the sandbox)

1. Sign up at https://momodeveloper.mtn.com and subscribe to **Collections** and **Disbursements**.
2. Copy each subscription key into `.env`.
3. Create an API user + API key per product (the sandbox provisioning endpoints), fill them in.
4. Set `MOMO_MODE=sandbox`.
5. Re-run `python demo.py`. The request-to-pay now hits the real sandbox; poll status to confirm.

> Sandbox transacts in **EUR** — keep `MOMO_CURRENCY=EUR` for the demo. Production
> would switch to **ZAR**.

---

## API surface

| Method | Path | What it does |
|--------|------|--------------|
| POST | `/societies` | Create a burial society |
| POST | `/societies/{id}/members` | Add a member (admin or member) |
| POST | `/societies/{id}/contributions` | **Money in** via Collections |
| POST | `/societies/{id}/claims` | Report a death |
| POST | `/societies/{id}/claims/{cid}/verify` | Admin verifies (admin-only) |
| POST | `/societies/{id}/claims/{cid}/payout` | **Money out** via Disbursements |
| GET | `/societies/{id}/ledger` | Full transparent ledger |
| GET | `/societies/{id}/ledger/standing` | Balance + member health |

---

## Roadmap (prototype → production)

- Real-time contribution status polling + webhooks
- Multi-admin approval quorum before payout (governance)
- Lapsed-member reminders via MoMo notifications
- Society-to-society reinsurance pool for large payouts
- ZAR go-live once out of sandbox

---

*Built at the MoMo Mini App Hackathon 2026.*
