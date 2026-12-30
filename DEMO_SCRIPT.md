# Golden Record Pipeline — Video Demo Script

**Total runtime:** ~12–15 minutes  
**Demo URL:** https://golden-records-demo.lovable.app (needs the API, which is offline at the moment)  
**Format:** Screen recording with voiceover narration  

---

## PRE-RECORDING SETUP

Before hitting record:
- [ ] Bring the API online and rebuild from an empty database (see RUNBOOK.md). Without the API, most pages of the frontend in this repository show built-in sample data, and its Data Quality and Stewardship pages always do
- [ ] Check every number below against the screen. They come from running the pipeline functions on the seed-42 files without a database
- [ ] Open https://golden-records-demo.lovable.app in a clean browser (no extensions visible)
- [ ] Set browser zoom to 90% for more screen space
- [ ] Close all other tabs
- [ ] Open Railway console in a separate window (minimised — for backup)
- [ ] Clear browser history/autofill so no personal data shows
- [ ] Resolution: 1920×1080
- [ ] Microphone: test levels

---

## INTRO TITLE CARD
**[00:00 – 00:20]**

> **[SCREEN: Black screen with white text overlay]**  
> *"Golden Record Pipeline"*  
> *"Enterprise Customer Data Platform"*  
> *"Entity Resolution · Survivorship · Compliance RAG"*

**[NARRATOR]**
> "In banking and fintech, the same customer exists in multiple systems — core banking, CRM, KYC, and risk engines — with slightly different data in each. This creates duplicates, compliance gaps, and no single source of truth. The Golden Record Pipeline addresses that."

---

## SCENE 1 — ARCHITECTURE OVERVIEW
**[00:20 – 01:30]**

> **[SCREEN: Show the architecture diagram from README or a slide]**

**[NARRATOR]**
> "The system ingests customer records from four source systems — CBS, CRM, KYC, and a Risk engine — representing 13,500 synthetic records for about 5,000 generated customers. It applies data quality scoring, resolves duplicate identities using fuzzy matching rules and clustering, and produces 7,035 Golden Records. Each one has a confidence score, matched records have attribute-level lineage, and the first 5,000 are indexed into a vector database for compliance queries."

**[PAUSE 1 second]**

> "Let me show you the system."

---

## SCENE 2 — EXECUTIVE DASHBOARD
**[01:30 – 03:30]**

> **[ACTION: Navigate to https://golden-records-demo.lovable.app → Dashboard tab]**

> **[SCREEN: Dashboard with stat cards and charts visible]**

**[NARRATOR]**
> "This is the executive dashboard. We're looking at 7,035 golden records resolved from 13,500 source records across four systems. The data is synthetic, so we know the true number: 4,952 customers. 2,086 of them still have two records, because they have no core banking record to connect CRM with KYC and risk."

**[ACTION: Point cursor to stat cards one by one]**

**[NARRATOR]**
> "About 90% of customers, 4,451 of 4,952, appear in more than one source system — those are the ones that need identity resolution. Without this pipeline, they'd be counted as separate people."

**[ACTION: Move cursor to KYC status breakdown]**

**[NARRATOR]**
> "KYC posture at a glance — 5,083 golden records verified, 671 pending, 450 expired. And here — 200 with KYC expiring in the next 30 days. Those dates are set for this demo. The list shows the compliance team which re-verifications are due."

**[ACTION: Point to PEP count and sanctioned count]**

**[NARRATOR]**
> "50 PEP customers and 10 sanctioned customers identified across the portfolio. The confidence score in this demo is a fixed value by number of source records, not a measured probability."

---

## SCENE 3 — CUSTOMER 360 VIEW
**[03:30 – 05:30]**

> **[ACTION: Click Customers tab → search or scroll to find a customer]**

> **[SCREEN: Customer list showing names, KYC status badges, risk ratings]**

**[NARRATOR]**
> "Every golden record is a customer view consolidated from all source records that were matched to that person."

> **[ACTION: Click on a customer with VERIFIED status and a source count of 2 or more to open their profile]**

> **[SCREEN: Full customer profile card]**

**[NARRATOR]**
> "The confidence score rises with the number of source records behind this golden record. The source count shows how many records contributed."

**[ACTION: Click Transactions tab]**

**[NARRATOR]**
> "Transaction history is linked to the golden record — not to the fragmented source IDs. So when a compliance analyst pulls a customer, they see the transactions in one place."

**[ACTION: Click Lineage tab]**

**[NARRATOR]**
> "And here's the lineage. For every attribute — name, email, address, KYC status — you can see which source system won, by which rule and with what score. The losing values are not stored yet."

---

## SCENE 4 — DATA LINEAGE VISUALISER
**[05:30 – 06:45]**

> **[ACTION: Click Lineage Visualizer tab in main nav]**

> **[SCREEN: Pie or bar chart showing source wins by attribute]**

**[NARRATOR]**
> "The lineage visualiser shows which source system wins the most attributes globally. CRM wins email, because no other system holds it. Core banking wins most phone and address fields. KYC wins most names and compliance fields. RISK wins most risk ratings."

**[PAUSE 1 second]**

**[NARRATOR]**
> "Every one of these wins is stored at the attribute level — so a compliance officer can trace a value back to the source system it came from."

---

## SCENE 5 — RAG COMPLIANCE CHAT
**[06:45 – 09:30]**

> **[ACTION: Click Compliance Chat tab]**

> **[SCREEN: Chat interface with persona selector and query input]**

**[NARRATOR]**
> "This is the compliance chat interface. Analysts spend hours writing SQL or digging through systems. Here they can ask questions in plain English — grounded in 35,000 indexed chunks from the first 5,000 golden records."

**[ACTION: Make sure persona is set to "Internal" → type the first query]**

**[TYPE: "Who are the PEP customers with verified KYC status?"]**

> **[SCREEN: Answer appearing with customer names and sources]**

**[NARRATOR]**
> "The system retrieves the most relevant chunks using hybrid search — pgvector cosine similarity combined with BM25 keyword ranking, then re-ranked with Reciprocal Rank Fusion. The answer is grounded exclusively in the retrieved data."

**[ACTION: Click "8 sources →" to expand the source chunks]**

**[NARRATOR]**
> "Here are the source chunks — each one showing its similarity score and which part of the golden record it came from. The Fact-checked badge means at least 15% of the words in the answer also appear in the source content. It is a simple check, not proof."

**[ACTION: Clear chat → type second query]**

**[TYPE: "Summarise compliance posture for high risk customers"]**

> **[SCREEN: Answer listing risk ratings]**

**[NARRATOR]**
> "The answer lists risk ratings from the retrieved chunks. It is not a count of the whole customer base. For that, the dashboard shows 120 HIGH and 25 CRITICAL golden records."

**[ACTION: Change persona dropdown to "Customer"]**

**[TYPE: "What is my account status?"]**

**[NARRATOR]**
> "Now switch to the customer persona. The same underlying data — but internal fields like risk scores, PEP status, and sanctions flags are left out of the answer. The source list below it still shows the internal chunks; that is a known gap. Same engine, different lens."

**[PAUSE 1 second]**

**[NARRATOR]**
> "And every query that finds records is audit-logged — what was asked, what answer was returned, how many chunks were used, and the latency."

---

## SCENE 6 — STEWARDSHIP QUEUE
**[09:30 – 11:00]**

> **[ACTION: Click Stewardship tab]**

> **[SCREEN: Queue with 50 pending pairs, match probabilities, source systems]**

**[NARRATOR]**
> "Entity resolution merges pairs with fixed rules. Cases it is less sure about go into the stewardship queue for human review. The rules leave none in this dataset, so for the demo we placed 50 merged pairs in the queue."

**[ACTION: Point to the match probability badges]**

**[NARRATOR]**
> "50 pairs pending review. Each one shows both records and the source systems they came from."

**[ACTION: Click on one pair to expand match evidence]**

**[NARRATOR]**
> "Here — a CRM record and a core banking record with the same phone, the same city and matching names. CRM holds no birth date, so that cannot be checked. This rule always gives 0.88. A human reviewer makes the final call."

**[ACTION: Click Approve on one pair]**

**[NARRATOR]**
> "Approved — the decision is stored with the reviewer's notes. This is the human-in-the-loop layer. It does not rebuild the golden record yet."

---

## SCENE 7 — CUSTOMER PORTAL
**[11:00 – 12:30]**

> **[ACTION: Click Customer Portal tab]**

> **[SCREEN: Customer portal showing a customer profile]**

**[NARRATOR]**
> "The same golden record also powers the customer-facing portal. For the demo we load a customer by ID; a real portal would need a login. It shows the consolidated profile — name, contact details, KYC status, expiry date."

**[ACTION: Click Chat tab within the portal]**

**[TYPE: "What is my KYC status?"]**

> **[SCREEN: Friendly response with no internal data]**

**[NARRATOR]**
> "The assistant answers in plain language, with no risk scores. The persona filter keeps risk, PEP and sanctions fields out of the answer."

**[ACTION: Click Privacy Rights tab]**

**[NARRATOR]**
> "And customers can submit a GDPR right-to-erasure request directly. The request is logged and its status is tracked. It deletes the golden record, its lineage, chunks and transactions. The source records are not deleted yet."

**[ACTION: Fill in the erasure form and submit]**

**[SCREEN: Confirmation with request ID and PENDING status]**

**[NARRATOR]**
> "Request submitted. Customer gets a reference ID."

---

## SCENE 8 — CLOSING
**[12:30 – 13:30]**

> **[SCREEN: Return to Dashboard — all stats visible]**

**[NARRATOR]**
> "What you've just seen is a data platform demo — 13,500 synthetic source records, 7,035 golden records, a vector RAG index over 35,000 chunks, entity resolution with a review queue, attribute lineage, and GDPR tooling — built for Railway and Lovable."

**[PAUSE 1 second]**

**[NARRATOR]**
> "The code is public on GitHub. The embeddings use a free, locally-run model, and the answers are put together from the retrieved text without a language model — no OpenAI quota needed."

**[PAUSE 1 second]**

**[NARRATOR]**
> "Links to the demo site, GitHub repo, and full API documentation are in the description."

---

## OUTRO TITLE CARD
**[13:30 – 14:00]**

> **[SCREEN: Black background, white text]**  
> *"Golden Record Pipeline"*  
> *"github.com/ramachandranbalasubrahmanian-svg/golden-record-pipeline"*  
> *"Demo: golden-records-demo.lovable.app"*

---

## VIDEO EDITING NOTES

| Timestamp | Edit note |
|-----------|-----------|
| 00:00 | Add logo animation / intro music fade-in |
| 00:20 | Cut to screen recording |
| 01:30 | Zoom into stat cards for emphasis |
| 03:30 | Add lower-third label "Customer 360 View" |
| 05:30 | Add lower-third label "Data Lineage" |
| 06:45 | Add lower-third label "RAG Compliance Chat" |
| 06:45 | Add screen highlight on persona selector |
| 09:30 | Add lower-third label "Human Stewardship" |
| 11:00 | Add lower-third label "Customer Portal" |
| 12:30 | Fade dashboard back in |
| 13:30 | Fade to black + outro card |
| Throughout | Cursor highlight / zoom effect on key elements |

## B-ROLL SUGGESTIONS

- Architecture diagram animated (Mermaid or Figma export)
- Pipeline flowchart showing CSV → Golden Record progression
- pgvector chunk retrieval visualised as similarity scores
- Split-screen showing same customer in 4 different source systems vs. unified golden record
