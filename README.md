# Golden Record Pipeline

Merges customer records from four systems and logs which system won each merged value. It is a demo on synthetic data: 5,000 generated customers and 13,500 source records.

**Demo site:** https://golden-records-demo.lovable.app (the API is offline at the moment, so pages may show built-in sample data, not pipeline results)  
**API:** offline at the moment. [Run it locally](#running-locally), then open `http://localhost:8000/docs`  

---

## What It Does

Banks collect customer data from multiple systems. The same customer appears in CBS, CRM, KYC, and RISK platforms with slightly different names, addresses, or dates. This pipeline:

1. **Ingests** all source records with DQ scoring and quarantine
2. **Resolves** duplicate identities across systems using blocking, fuzzy matching rules and union-find clustering
3. **Applies survivorship** — picks the most trusted value for each attribute using source trust weights, recency, and regulatory lock
4. **Produces a Golden Record** — one authoritative, entity-resolved customer profile with attribute lineage
5. **Indexes golden records** (the first 5,000) into pgvector for natural-language compliance queries
6. **Exposes a dual-persona API** — compliance officer view (full data) and customer self-service view (filtered answers)

---

## Stats

One generated data set (seed 42). The figures come from running this repository's own functions on the generated files, without a database.

| Metric | Value |
|--------|-------|
| Source records | 13,500 |
| Customers with at least one source record | 4,952 |
| Golden records produced | 7,035 (10,342 before the matching fix) |
| Customers with exactly one complete, correct golden record | 2,862 (57.8%) |
| Customers in two or more source systems | 4,451 (89.9%) |
| RAG chunks to index | 35,000 (first 5,000 golden records × 7 chunk types) |
| Transactions | 150,000 generated, about 135,000 linked to a golden record |
| PEP customers | 50 |
| Sanctioned customers | 10 |

The confidence score in the demo is a fixed value by number of source records (0.50, 0.72, 0.85 or 0.93), set by `06_patch_data.py`. It is not a measured probability.

### Matching Quality

Measured with the true customer hidden from the matcher, over all pairs of source records:

| | Precision | Recall | F1 |
|--|-----------|--------|----|
| Before the matching fix | 0.998 | 0.253 | 0.404 |
| Now | 0.998 | 0.756 | 0.860 |

Limits of these figures:
- The data is synthetic, and phone, email and birth date contain no errors. Expect lower scores on real data.
- Recall is 100% for customers with a core banking record and 28% for those without one. CRM then shares only the name with RISK, and the name and country with KYC, so 2,086 customers still have two golden records.
- People who share a phone, surname and city stay separate when their first names are clearly different. With 20% of customers in such households, and random first names, precision is 0.997. If 5% of those pairs share a first name, it is 0.988.
- The rules still merge twins (same surname and birth date), people who share one email address, and relatives with the same or a similar first name who share a phone, surname and city, even when their birth dates differ.
- `evaluate_matching.py` prints precision, recall, F1 and the golden record count. The other figures came from separate one-off checks.

### Source Checks

[`backend/sql/source_contract.sql`](backend/sql/source_contract.sql) states in SQL what each source system must deliver before its records may be matched: 19 checks, 15 of which stop the pipeline. They run before loading.

On the generated data nothing is blocked. One warning is raised: 66 customers are marked as verified although their identity check has expired.

I set the design, the matching rules and what counts as correct. AI tools wrote most of the code, including the SQL checks and their tests.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Source Systems (CSV)                      │
│   CBS (core banking) · CRM · KYC platform · RISK engine     │
└────────────────────────┬────────────────────────────────────┘
                         │
                    01_seed.py
              (load, parse, normalise)
                         │
                    02_dq.py
         (completeness · format · consistency)
                         │
                    03_er.py
      (blocking · fuzzy rules · union-find clustering)
                         │
               04_survivorship.py
     (trust weights · recency · regulatory lock · lineage)
                         │
               05_rag_index.py
        (sentence-transformers · pgvector · 35k chunks)
                         │
           ┌─────────────┴──────────────┐
           │    FastAPI (Railway)        │
           │  /customers  /rag/query     │
           │  /stewardship  /gdpr        │
           └─────────────┬──────────────┘
                         │
               Lovable Frontend
         Dashboard · Chat · Portal · GDPR
```

---

## Tech Stack

| Layer | Technology | Notes |
|-------|-----------|-------|
| API | FastAPI + uvicorn | Auto-docs at `/docs` |
| Database | PostgreSQL 16 + pgvector | Vector similarity search |
| ORM | SQLAlchemy 2.0 | Sync + async sessions |
| Embeddings | sentence-transformers `all-MiniLM-L6-v2` | Free, 384-dim, runs locally |
| Vector search | pgvector cosine + BM25 + RRF | Hybrid retrieval |
| ER matching | Jaro-Winkler · Soundex · exact email, phone, birth date and city | 20 features computed, 7 used by the rules. Soundex and Metaphone are not reliable for Arabic, Chinese and Japanese names |
| Frontend | React + Vite (Lovable) | |
| Deployment | Railway (backend + Postgres) | $5/mo Hobby plan, offline at the moment |
| Data generation | Faker (seed 42) | 4 source systems, 500 injected near-duplicates, some address and risk-rating conflicts |

---

## Key Features

### Entity Resolution
- 20 features computed per pair: name similarity (Jaro-Winkler, Soundex, Metaphone), email, DOB, phone, address
- Three hand-written rules decide a match: birth date + surname, email, or phone + surname sound + city + first name
- Union-Find clustering for transitive duplicate groups
- 7,569 match pairs in one data set. Their scores (0.95, 0.92, 0.88) are fixed values of the three rules, not measured confidence
- An optional LightGBM trainer is included, but no trained model, and it is not used in these results

### Dynamic Survivorship
- Trust weights by source system (KYC > CBS > RISK > CRM)
- Regulatory lock: for KYC, PEP and sanctions fields the KYC record wins, then core banking, whatever the score
- Recency boost: more recent records score higher
- Attribute lineage stored for matched records: winning source, rule and score

The RAG query, the stewardship queue and GDPR erasure are listed under [Not finished](#not-finished).

---

## Running Locally

### Prerequisites
- Python 3.11+
- PostgreSQL 16 with pgvector extension
- Node.js 18+ (frontend only)

### Backend

```bash
git clone git@github.com:ramachandranbalasubrahmanian-svg/golden-record-pipeline.git
cd golden-record-pipeline/backend

# Install dependencies
pip install -r requirements.txt

# Set env vars
cp ../.env.example .env
# Edit .env: set DATABASE_URL, SYNC_DATABASE_URL, API_KEY

# Run full pipeline (allow an hour) on an empty database; 01_seed.py creates the tables
bash scripts/run_pipeline.sh

# Patch live data quality issues
python scripts/06_patch_data.py

# Start API
uvicorn app.main:app --reload --port 8000
# → http://localhost:8000/docs
```

### Pipeline Steps (manual)

```bash
python data/generate_all.py        # Generate synthetic CSVs
python scripts/check_sources.py data/raw  # Check the source files, stop on a blocking failure
python scripts/01_seed.py          # Load source records
python scripts/02_dq.py            # Score data quality
python scripts/03_er.py            # Entity resolution
python scripts/04_survivorship.py  # Build golden records
python scripts/01_seed.py          # Seed transactions (2nd pass, also adds the source records again)
python scripts/05_rag_index.py     # Build RAG vector index
python scripts/06_patch_data.py    # Fix data quality issues
```

### Tests and Matching Evaluation (no database needed)

From `backend/`:
```bash
pytest tests/                        # 37 tests
python scripts/check_sources.py      # SQL checks on the four source files
python scripts/evaluate_matching.py  # precision, recall and F1 for each pair of source systems
```

The figures in this file were measured on Python 3.14 with newer library versions than `requirements.txt` pins, so yours may differ slightly.

### Frontend (optional — Lovable)

The frontend is hosted on Lovable. To run locally:
```bash
cd frontend
npm install
npm run dev
```

Point `VITE_API_URL` to `http://localhost:8000`. Without the API, most pages show built-in sample data, not pipeline results. The Data Quality and Stewardship pages in this repository always do.

---

## API Quick Reference

Auth: `X-API-Key: demo-key-2026`  
The hosted API is offline at the moment, so these commands use a local one.

```bash
# Health
curl http://localhost:8000/health

# Customer stats
curl -H "X-API-Key: demo-key-2026" \
  http://localhost:8000/customers/stats/summary

# RAG compliance query
curl -X POST -H "X-API-Key: demo-key-2026" -H "Content-Type: application/json" \
  -d '{"question":"Who are PEP customers with verified KYC?","persona":"internal"}' \
  http://localhost:8000/rag/query

# Expiring KYC (next 30 days)
curl -H "X-API-Key: demo-key-2026" \
  "http://localhost:8000/customers/at-risk/expiring-kyc?days_ahead=30"

# Stewardship queue
curl -H "X-API-Key: demo-key-2026" \
  http://localhost:8000/stewardship/queue
```

Full API reference: [API_DOCS.md](./API_DOCS.md) (parts of it are out of date; the `/docs` page of a running API is correct)

---

## Project Structure

```
golden-record-pipeline/
├── backend/
│   ├── app/
│   │   ├── api/               # FastAPI routers
│   │   │   ├── golden_records.py
│   │   │   ├── rag_query.py
│   │   │   ├── stewardship.py
│   │   │   ├── lineage_api.py
│   │   │   └── gdpr.py
│   │   ├── models/
│   │   │   ├── db_models.py   # SQLAlchemy models
│   │   │   └── schemas.py     # Pydantic schemas
│   │   ├── pipeline/
│   │   │   ├── retrieval.py   # Hybrid BM25 + pgvector retrieval
│   │   │   ├── rag.py         # Answer generation + hallucination check
│   │   │   ├── query_pipeline.py
│   │   │   ├── survivorship.py
│   │   │   └── entity_resolution.py
│   │   ├── config.py
│   │   └── main.py
│   ├── data/
│   │   └── generate_all.py    # Synthetic data generator
│   ├── scripts/
│   │   ├── 01_seed.py         # Create tables, load CSVs → source_records
│   │   ├── 02_dq.py           # DQ scoring
│   │   ├── 03_er.py           # Entity resolution
│   │   ├── 04_survivorship.py # Golden records + lineage
│   │   ├── 05_rag_index.py    # Vector indexing
│   │   ├── 06_patch_data.py   # Data quality patches
│   │   ├── check_sources.py     # Runs sql/source_contract.sql, stops on a blocking failure
│   │   ├── evaluate_matching.py # Precision / recall, no database
│   │   └── run_pipeline.sh    # Run all steps
│   ├── tests/
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── pages/             # Dashboard, CustomerPortal, etc.
│       ├── components/        # Shared UI components
│       └── lib/api.ts         # API client
├── README.md
├── API_DOCS.md
├── RUNBOOK.md
└── DEMO_SCRIPT.md
```

---

## Deployment

The backend was deployed on Railway and is offline at the moment. See [RUNBOOK.md](./RUNBOOK.md) for step-by-step deployment guide.

---

## Disclaimer

This is a portfolio project using fully synthetic data generated with Faker. No real customer information is used. All names, addresses, and financial data are fictional.

---

## Not finished

Three parts are built only in part. Each list says what the code does and what is missing.

### Hybrid RAG
- Chunks golden records (the first 5,000) into typed segments: identity, kyc_compliance, risk_profile, sanctions_pep, etc.
- Reciprocal Rank Fusion for hybrid vector + BM25 re-ranking
- Dual-persona query: `internal` (full compliance data) vs `customer` (risk, PEP and sanctions lines left out of the answer; the API response still lists them under `sources`, and the KYC tier still shows). A `customer` query without an `entity_id` searches all customers
- Answers are lines copied from the retrieved chunks, without a language model. They can include customers who do not match the question
- Hallucination validation via word-overlap grounding check
- Queries that find records are audit-logged with the answer, number of sources, grounding result and latency

### Stewardship Queue
- Review queue for uncertain pairs. The rules leave none, so `06_patch_data.py` fills the demo queue with 50 merged pairs
- Side-by-side comparison of the two records
- Approve / Reject with reviewer notes. The decision is stored, but golden records are not rebuilt from it

### GDPR
- Right-to-erasure request submission and tracking
- Deletes the golden record with its lineage, RAG chunks, transactions and query log. Source records are not deleted yet
- Log of all erasure requests and their status
