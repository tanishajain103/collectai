# CollectAI

> **AI-powered B2B invoice collection and revenue recovery platform**

CollectAI is a hackathon-ready prototype that helps businesses manage overdue invoices, prioritize collection efforts, generate personalized collection messages, understand customer responses, track payment promises, and recommend follow-up or escalation actions from a single workspace.

The project is designed as a **human-in-the-loop collection system**: communication is simulated in the prototype, while high-risk actions remain recommendations that require human approval.

## ✨ Highlights

* 📊 **Collection Dashboard** — overdue invoices, outstanding amounts, recovery priorities, and agent activity.
* 🤖 **AI Collection Agent** — analyzes overdue invoices, prioritizes accounts, generates personalized messages, extracts response intent, and recommends next actions.
* 🎯 **Explainable Recovery Scoring** — deterministic scoring helps rank invoices by collection priority.
* 👥 **Customer & Invoice Management** — manage customers, invoices, payments, promises, and collection history.
* 📥 **CSV Import** — preview and import customer/invoice data with validation and duplicate detection.
* 💬 **Response Simulation** — simulate customer replies such as payment commitments and track promises.
* 🔔 **Promise Tracking** — identify broken promises and generate escalation recommendations.
* 📈 **Analytics** — monitor collection performance, invoice status, communications, and recovery activity.
* 🔐 **Multi-Tenant Access Control** — users are scoped to their business on the server side.
* 🧾 **Auditability** — communication history and agent activity are recorded.
* 🛡️ **Safe Demo Mode** — the prototype does not send real email, SMS, or WhatsApp messages; communications are marked `SIMULATED`.

## 🧠 Problem

Businesses can have hundreds or thousands of overdue invoices. Manual follow-ups are repetitive, inconsistent, and difficult to prioritize.

CollectAI demonstrates an automated workflow:

```text
Invoices / CSV
      ↓
Identify overdue invoices
      ↓
Recovery scoring & prioritization
      ↓
AI collection analysis
      ↓
Personalized communication
      ↓
Customer response
      ↓
Intent extraction
      ↓
Payment promise / follow-up
      ↓
Promise tracking
      ↓
Escalation recommendation
```

## 🏗️ Architecture

```text
┌──────────────────────────────────────────┐
│              Jinja Web UI                │
│ Dashboard • Customers • Invoices         │
│ Agent • Analytics • Communications        │
└────────────────────┬─────────────────────┘
                     │
                     ▼
┌──────────────────────────────────────────┐
│              FastAPI Backend             │
│ Auth • Business Scoping • Agent Logic    │
│ CSV Import • Analytics • Audit Activity   │
└────────────────────┬─────────────────────┘
                     │
                     ▼
┌──────────────────────────────────────────┐
│       SQLAlchemy / SQLite Database       │
│ Customers • Invoices • Payments          │
│ Promises • Communications • Audit Logs    │
└────────────────────┬─────────────────────┘
                     │
                     ▼
┌──────────────────────────────────────────┐
│          AI / Decision Layer             │
│ Scoring • Message Generation             │
│ Intent Extraction • Recommendations      │
└──────────────────────────────────────────┘
```

## 🛠️ Tech Stack

| Layer          | Technology                                                                   |
| -------------- | ---------------------------------------------------------------------------- |
| Backend        | Python, FastAPI                                                              |
| Database       | SQLite, SQLAlchemy                                                           |
| Frontend       | Jinja2, HTML, CSS, JavaScript                                                |
| Authentication | Session-based authentication, Passlib/Bcrypt                                 |
| Validation     | Email Validator, server-side validation                                      |
| Data Import    | CSV / multipart form uploads                                                 |
| Testing        | Pytest, HTTPX                                                                |
| Server         | Uvicorn                                                                      |
| AI Demo        | Deterministic AI-style service with provider integration reserved for OpenAI |

## 📁 Project Structure

```text
CollectAI/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── seed.py
│   └── templates/
│       ├── agent.html
│       ├── analytics.html
│       ├── auth.html
│       ├── base.html
│       ├── communications.html
│       ├── customers.html
│       ├── dashboard.html
│       ├── detail.html
│       ├── import.html
│       ├── invoices.html
│       ├── promises.html
│       └── settings.html
├── tests/
│   └── test_core.py
├── .env.example
├── .gitignore
├── README.md
└── requirements.txt
```

## 🚀 Getting Started

### 1. Clone the repository

```powershell
git clone https://github.com/tanishajain103/collectai.git
cd collectai
```

### 2. Create a virtual environment

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
pip install -r requirements.txt
```

### 4. Create your environment file

```powershell
Copy-Item .env.example .env
```

For local development, the included defaults are sufficient.

### 5. Seed demo data

```powershell
python -m app.seed
```

### 6. Start the application

```powershell
uvicorn app.main:app --reload
```

Open:

```text
http://127.0.0.1:8000
```

### Demo Account

```text
Email:    demo@collectai.local
Password: Demo1234!
```

> Use the demo credentials only for the local prototype. Do not reuse them in production.

## ⚙️ Environment Variables

Example configuration:

```env
DATABASE_URL=sqlite:///./collectai.db
SECRET_KEY=replace-with-a-long-random-secret
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4o-mini
APP_ENV=development
DEMO_MODE=true
```

### Notes

* `.env` is ignored by Git and should never be committed.
* `.env.example` contains placeholders only.
* The prototype can run its AI demonstration without an API key.
* `OPENAI_API_KEY` and `OPENAI_MODEL` are reserved for provider-backed AI integration.

## 📥 CSV Import

CollectAI supports importing customer and invoice data from CSV files.

### Invoice CSV

```text
invoice_number,customer_name,email,phone,amount,currency,issue_date,due_date,status
```

### Customer CSV

```text
customer_name,company_name,email,phone,address,payment_terms
```

The import workflow provides a preview and validates rows for:

* Missing required fields
* Invalid dates
* Invalid numeric values
* Duplicate records
* Invalid customer/invoice data

## 🤖 AI Collection Agent Demo

A typical demo flow:

1. Sign in using the seeded demo account.
2. Open **AI Collection Agent**.
3. Select **Run AI Collection Cycle**.
4. Review prioritized overdue invoices and recommended actions.
5. Open an overdue invoice.
6. Use **Simulate response** and select a response such as `I'll pay Friday.`
7. Review the extracted intent and payment promise.
8. Run **Follow-up Check** after the promise date.
9. Review the broken-promise detection and escalation recommendation.

## 🔒 Security & Tenant Isolation

The application demonstrates server-side business/tenant scoping.

Authenticated users are associated with a business, and customer, invoice, promise, and communication queries derive the business scope from the authenticated session rather than trusting a business ID supplied by the UI.

The included test verifies that a user from one business cannot access an invoice belonging to another business.

## 🧪 Testing

Run the test suite:

```powershell
pytest -q
```

The test suite includes coverage for core behavior and cross-business access isolation.

## ⚠️ Current Limitations

This repository is a **local hackathon prototype**, not a production collections platform.

Before production deployment, the following would be required:

* CSRF protection
* Rate limiting and abuse prevention
* Database migrations with Alembic
* Secure production cookies and HTTPS
* Transaction-safe CSV imports
* Production-grade AI structured-output integration
* Background job scheduling
* Real email/SMS/WhatsApp provider integrations
* Stronger authentication and account recovery
* Comprehensive automated tests
* Email invitations and richer team management
* Production monitoring and observability
* Expanded audit-log controls

Real customer communications should remain subject to appropriate business rules, compliance requirements, and human approval.

## 🗺️ Roadmap

* [ ] Real LLM provider adapter
* [ ] Automated daily collection scheduler
* [ ] Email integration
* [ ] SMS/WhatsApp integration
* [ ] AI-powered payment-risk prediction
* [ ] Adaptive collection strategies based on customer behavior
* [ ] Production database support
* [ ] Role-based permissions and approvals
* [ ] Advanced recovery analytics
* [ ] Docker deployment configuration

## 🎯 Hackathon Value Proposition

CollectAI turns invoice collection from a manual follow-up process into an:

**Intelligent → Prioritized → Auditable → Human-controlled workflow**

Instead of simply generating messages, the system demonstrates the complete collection loop:

**Detect → Prioritize → Analyze → Communicate → Understand → Track → Follow Up → Escalate**

The architecture is intentionally modular so simulated AI decisions can later be replaced by production LLM and communication-provider integrations without redesigning the core workflow.

## 📄 License

This project is currently intended as a hackathon/demo prototype. Add a project-specific open-source license if you plan to distribute or reuse it publicly.
