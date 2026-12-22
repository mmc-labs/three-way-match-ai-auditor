# three-way-match-ai-auditor
![CI](https://github.com/mmc-labs/three-way-match-ai-auditor/actions/workflows/ci.yml/badge.svg)

Hybrid **Purchase Order (PO) × Invoice (3-Way Match)** audit pipeline combining **deterministic business rules in Python**, **strict Pydantic schemas**, **offline mock execution (`--mock-llm`)**, and **automated quality evaluation (`evals`)**.

## Why a Hybrid Architecture?

LLMs excel at handling unstructured descriptions and semantic ambiguity, but **they must never calculate taxes, percentage tolerances, or approve financial disbursements autonomously**. This architecture enforces strict separation of concerns:

1. **Deterministic Guardrail Layer (Python):** Validates supplier Tax ID (`CNPJ`), detects duplicate invoice numbers within the last 90 days, verifies PO existence, checks physical goods receipt (`GR`), and enforces unit price and total amount tolerances (`±2%` or `R$ 50.00`).
2. **Semantic Matching Layer (LLM / Mock):** Evaluates line-item descriptions and delivery notes to flag potential scope or unit-of-measure discrepancies without overriding financial rules.
3. **Structured Output & Human-in-the-Loop (`Pydantic`):** Enforces a strict schema (`APPROVED`, `REJECTED`, or `HUMAN_REVIEW`) with auditable reason codes so any exception is automatically routed for human review before payment.

## Project Structure

```text
three-way-match-ai-auditor/
├── .github/workflows/
│   └── ci.yml               # Automated pytest CI pipeline
├── data/                    # Mock POs, invoices, goods receipts, and ground truth cases
├── tests/
│   └── test_auditor.py      # Deterministic guardrail and batch audit tests
├── auditor.py               # Main 3-way match audit engine (CLI + batch processing)
├── eval_quality.py          # Automated quality & zero-false-positive evaluation suite
├── schemas.py               # Pydantic data contracts and decision enums
└── requirements.txt         # Python dependencies
```
## Sample Output

### 1. Approved Case Within Tolerance (`CASE-01`)
![Approved Audit Output](docs/screenshots/print1.jpg)

### 2. Blocked Anomaly via Deterministic Guardrails (`CASE-02`)
![Rejected Audit Output](docs/screenshots/print2.jpg)

