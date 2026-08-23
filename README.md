# CollectAI

AI-powered B2B invoice collection and revenue recovery prototype. It is a modular FastAPI + SQLAlchemy + Jinja application designed for local, hackathon-ready demonstration.

## What it does

- Secure workspace registration/login with roles and backend-enforced tenant scoping.
- Customers, invoices, simulated payments, CSV preview/import, and downloadable template.
- Explainable deterministic recovery scoring and priority queue.
- Deterministic AI demo service: analysis, personalized message generation, response intent extraction, promises, broken-promise follow-up, and escalation recommendations.
- Dashboards, analytics charts, communications history, agent activity, audit logs, and team member management.
- Communication is always marked `SIMULATED`; it does not send email/SMS/WhatsApp.

## Setup

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python -m app.seed
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000. Demo account: `demo@collectai.local` / `Demo1234!`.

## Environment

`DATABASE_URL` defaults to local SQLite. Set a long `SECRET_KEY` before deployment. `OPENAI_API_KEY` and `OPENAI_MODEL` are reserved for a provider integration; the delivered prototype uses deterministic demo AI even without a key. Do not commit `.env`.

## Demo flow

1. Seed and sign in with the demo account.
2. Open **AI Collection Agent**, then select **Run AI Collection Cycle**.
3. Open an overdue invoice and use **Simulate response** → “I'll pay Friday.”
4. Use **Run Follow-up Check** after a promise date passes (or edit the database for a time-travel demo) to flag a broken promise and create an escalation recommendation.

## CSV

Invoices require: `invoice_number,customer_name,email,phone,amount,currency,issue_date,due_date,status`. Customers require: `customer_name,company_name,email,phone,address,payment_terms`. The import screen previews headers/rows and reports row-level duplicates or invalid dates/numbers.

## Test

```powershell
pytest -q
```

The included test proves a user in Business B receives a 404 when accessing Business A’s invoice. Every invoice/customer/promise/communication query derives `business_id` from the authenticated server-side user session; the UI never supplies it.

## Limitations and next steps

This is a local prototype. Before production, add CSRF tokens, rate limiting, migrations/Alembic, secure cookie configuration/HTTPS, transaction-safe imports, a real OpenAI structured-output adapter, background scheduler, provider integrations, comprehensive tests, email invitations and audit-log UI. High-risk actions remain recommendations and require human approval.
