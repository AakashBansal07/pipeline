
# PipeLine


**Financial clarity for every metre of pipeline.**

PipeLedger is a full-stack cost-control and ledger telemetry platform that ingests **Tally Prime XML (Data Interchange)** exports, validates double-entry accounting rules, decomposes vouchers into normalized SQL records, and presents live budget vs. actual expenditure analytics in a React dashboard.

---

## Features

- **Tally Prime XML Ingestion (`tally_ingest/`)**
  - Parses `<VOUCHER>` and `<ALLLEDGERENTRIES.LIST>` nodes into voucher headers and debit/credit line items.
  - Enforces strict validation: `BAD_AMOUNT`, `ZERO_AMOUNT`, `BAD_DATE` (`YYYYMMDD`), `UNBALANCED` (Debits must equal Credits), and `UNMAPPED_COST_CENTRE` (segment must exist in `pipeline_segments`).
  - Idempotent imports using unique `tally_guid` values (duplicate vouchers are skipped and tracked in `rows_skipped`).
  - Full audit trail with SHA-256 file hashes in `ingestion_runs` and failed entries saved in `rejected_records`.
- **FastAPI Backend (`apps/api/`)**
  - JWT authentication (`HS256`, 8-hour token expiry) with `bcrypt` password hashing.
  - Role-based access control (`ACCOUNTANT` vs. `SITE_ENGINEER`).
  - Live SQL aggregations for KPIs, segment cost overruns (`GREEN` / `YELLOW` / `RED`), filterable transaction drill-downs, and vendor payable aging (`0–30`, `31–60`, `61–90`, `90+` days).
  - Supports **SQLite** by default for quick local runs and **PostgreSQL** via `DATABASE_URL`.
- **React + Vite Dashboard (`apps/dashboard/`)**
  - **Overview:** Project exposure KPIs, utilisation ring, Budget vs. Actual bar chart (`BudgetGraph`), segment variance bars, import health summary, one-click demo seeding, and quick XML upload.
  - **Tally imports:** Drag/browse XML upload, Tally Prime export checklist, ingestion run history, and rejected records table.
  - **Transactions:** Filter by segment and vendor ledger; click any row to inspect its double-entry debit/credit decomposition and Tally GUID.
  - **Vendor payables:** Accounts payable aging table (Purchase credits minus Payment debits) with interactive aging-bucket filters.

---

## Project Structure

```text
pipeline/
├── apps/
│   ├── api/
│   │   ├── database.py          # SQLAlchemy engine & session setup (SQLite / PostgreSQL)
│   │   ├── main.py              # FastAPI app, auth, demo seeder & API routes
│   │   └── models.py            # ORM models (segments, users, runs, vouchers, lines, rejects)
│   └── dashboard/
│       ├── index.html
│       ├── package.json         # React + Vite frontend
│       └── src/
│           ├── main.jsx         # UI views (Overview, Imports, Transactions, Payables)
│           └── styles.css
├── core_db/
│   └── schema.sql               # PostgreSQL reference DDL schema
├── outputs/
│   └── tally_prime_demo_export.xml   # Sample Tally XML (4 valid + 1 unbalanced voucher)
├── tally_ingest/
│   ├── sample_vouchers.xml      # Minimal sample XML voucher
│   ├── validators.py            # Decimal money, YYYYMMDD date & balance checks
│   └── xml_parser.py            # XML parser & idempotent DB ingestion pipeline
├── tests/
│   └── test_core.py             # Pytest unit tests for decimal precision & balance check
├── .env.example
├── .github/workflows/ci.yml     # GitHub Actions CI (Python 3.12 + pytest)
├── docker-compose.yml           # PostgreSQL 16 + FastAPI service
├── Dockerfile
├── LICENSE
└── requirements.txt
```

---

## Prerequisites

- **Python 3.12+** (tested on Python 3.12 in CI)
- **Node.js 18+** and **npm** (for the Vite dashboard)
- **Docker & Docker Compose** *(optional, for running with PostgreSQL)*

---

## Quick Start (Local Development)

### 1. Start the Backend API

```bash
python -m venv .venv

# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1

# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
uvicorn apps.api.main:app --reload --port 8000
```

- API base URL: `http://localhost:8000`
- Interactive OpenAPI docs: `http://localhost:8000/docs`
- Default database: SQLite (`./pipeledger.db`), automatically initialized on startup.

### 2. Start the Frontend Dashboard

Open a second terminal:

```bash
cd apps/dashboard
npm install
npm run dev
```

- Dashboard URL: `http://localhost:5173`
- Set `VITE_API_URL` if your API runs on a different host/port (defaults to `http://localhost:8000`).

---

## Run with Docker Compose (PostgreSQL + API)

```bash
docker compose up --build
```

This starts:
- `db`: `postgres:16-alpine` on port `5432` (database/user/password: `pipeledger`)
- `api`: FastAPI server on port `8000` connected to PostgreSQL

Then run the frontend separately from `apps/dashboard` using `npm run dev`.

---

## Environment Variables

See `.env.example`:

| Variable | Default | Description |
| --- | --- | --- |
| `DATABASE_URL` | `sqlite:///./pipeledger.db` | SQLAlchemy connection string (e.g., `postgresql+psycopg://pipeledger:pipeledger@db:5432/pipeledger`) |
| `JWT_SECRET` | `development-secret-not-for-production-32b` | Secret key used to sign JWT bearer tokens |
| `VITE_API_URL` | `http://localhost:8000` | Backend API base URL consumed by the React dashboard |

---

## Demo Accounts & Seeded Segments

On first startup, `boot()` automatically creates two demo users and two segments:

| Username | Password | Role | Access |
| --- | --- | --- | --- |
| `accountant` | `demo-password` | `ACCOUNTANT` | Full access (KPIs, transactions, XML upload, demo seed, ingestion runs, rejected records, vendor aging) |
| `engineer` | `demo-password` | `SITE_ENGINEER` | Read-only access (KPIs, cost overruns, transactions, filter options) |

**Project segments (cost centres):**
- Created on boot: `SEG-A` (North Trunk, ₹10,00,000), `SEG-B` (River Crossing, ₹7,50,000)
- Added via **Load demo data** (`POST /api/demo-data`): `SEG-C` (Industrial Link, ₹9,00,000), `SEG-D` (West Feeder, ₹6,40,000), `SEG-E` (Reservoir Line, ₹8,20,000) — plus 12 Purchase vouchers and 4 Payment vouchers.

> **Tip:** Load demo data once before importing `outputs/tally_prime_demo_export.xml` so `SEG-A` through `SEG-E` exist in `pipeline_segments`.

---

## Tally Prime XML Format & Export Steps

### Export from Tally Prime
`Day Book` → `Alt+F2` (select period) → `Alt+E` → `Current` → `Configure` → **File Format:** `XML (Data Interchange)` → **Include dependent masters:** `Yes` → `Export`.

### Expected Voucher Structure

```xml
<?xml version="1.0" encoding="UTF-8"?>
<ENVELOPE>
  <HEADER><TALLYREQUEST>Export Data</TALLYREQUEST></HEADER>
  <BODY><DATA>
    <COLLECTION>
      <VOUCHER VCHTYPE="Purchase">
        <GUID>UNIQUE-VOUCHER-GUID-001</GUID>
        <DATE>20261015</DATE>
        <VOUCHERNUMBER>PV-001</VOUCHERNUMBER>
        <PARTYLEDGERNAME>Acme Pipes</PARTYLEDGERNAME>

        <!-- Debit entry: ISDEEMEDPOSITIVE = Yes -->
        <ALLLEDGERENTRIES.LIST>
          <LEDGERNAME>Pipeline Materials</LEDGERNAME>
          <ISDEEMEDPOSITIVE>Yes</ISDEEMEDPOSITIVE>
          <AMOUNT>-50000.00</AMOUNT>
          <COSTCENTREALLOCATIONS.LIST>
            <NAME>SEG-A</NAME>
            <AMOUNT>-50000.00</AMOUNT>
          </COSTCENTREALLOCATIONS.LIST>
        </ALLLEDGERENTRIES.LIST>

        <!-- Matching credit entry: ISDEEMEDPOSITIVE = No -->
        <ALLLEDGERENTRIES.LIST>
          <LEDGERNAME>Acme Pipes</LEDGERNAME>
          <ISDEEMEDPOSITIVE>No</ISDEEMEDPOSITIVE>
          <AMOUNT>50000.00</AMOUNT>
        </ALLLEDGERENTRIES.LIST>
      </VOUCHER>
    </COLLECTION>
  </DATA></BODY>
</ENVELOPE>
```

### Validation Rules

| Reason Code | Cause |
| --- | --- |
| `BAD_AMOUNT` | Non-numeric or malformed `<AMOUNT>` value |
| `ZERO_AMOUNT` | An entry has an `<AMOUNT>` of `0` |
| `BAD_DATE` | `<DATE>` is missing or not formatted as `YYYYMMDD` |
| `UNBALANCED` | Sum of debits (`ISDEEMEDPOSITIVE=Yes`) does not equal sum of credits (`No`) |
| `UNMAPPED_COST_CENTRE` | `<COSTCENTRE>` or `<COSTCENTREALLOCATIONS.LIST><NAME>` does not match a segment ID in `pipeline_segments` |

*(Note: `tally_ingest/xml_parser.py` reads `<GUID>` as a child XML element via `.//GUID`, not as a `GUID="..."` attribute on `<VOUCHER>`.)*

---

## API Reference

All endpoints except `/api/auth/login` require `Authorization: Bearer <access_token>`.

| Method | Endpoint | Role | Description |
| --- | --- | --- | --- |
| `POST` | `/api/auth/login` | Public | Authenticate with `{ "username", "password" }` and return JWT |
| `GET` | `/api/kpis` | Any | Total budget, actual spend (segment-allocated debits), and variance |
| `GET` | `/api/cost-overruns` | Any | Per-segment budget, actual spend, variance %, and status (`GREEN` / `YELLOW` / `RED`) |
| `GET` | `/api/recent-transactions` | Any | List vouchers with optional `segment_id`, `vendor`, `voucher_type`, `limit` filters |
| `GET` | `/api/filter-options` | Any | Distinct segment IDs and vendor ledger names |
| `GET` | `/api/transactions/{voucher_id}` | Any | Full voucher header and debit/credit line items |
| `POST` | `/api/ingest` | Accountant | Upload a Tally `.xml` file (`multipart/form-data`) |
| `GET` | `/api/ingestion-runs` | Accountant | Ingestion run history and row counts |
| `GET` | `/api/rejected-records` | Accountant | Rejected vouchers and failure reasons |
| `POST` | `/api/demo-data` | Accountant | Seed sample segments (`SEG-A`–`SEG-E`) and 16 demo vouchers |
| `GET` | `/api/vendor-aging` | Accountant | Vendor accounts payable aging buckets (`0–30`, `31–60`, `61–90`, `90+`) |

---

## Testing & CI

Run the test suite locally:

```bash
pytest -q
```

GitHub Actions (`.github/workflows/ci.yml`) runs `pytest -q` on Python 3.12 for every push and pull request.

---

## License

MIT License — Copyright (c) 2026 Aakash Bansal. See `LICENSE` for details.