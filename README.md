# three-way-match-ai-auditor
![CI](https://github.com/mmc-labs/three-way-match-ai-auditor/actions/workflows/ci.yml/badge.svg)


Hybrid **Purchase Order (PO) × Invoice (3-Way Match)** audit pipeline combining **deterministic business rules in Python**, **strict Pydantic schemas**, **offline mock execution (`--mock-llm`)**, and **automated quality evaluation (`evals`)**.

## Why a Hybrid Architecture?
LLMs excel at handling unstructured descriptions and semantic ambiguity, but **they must never calculate taxes, percentage tolerances, or approve financial disbursements autonomously**. This architecture enforces strict separation of concerns:

1. **Deterministic Guardrail Layer (Python):** Validates supplier Tax ID (`CNPJ`), detects duplicate invoice numbers within the batch, checks unit price variance above the `2.0%` tolerance threshold, and flags tax rate (`alíquota`) mismatches before any AI reasoning occurs.
2. **Semantic & Human-in-the-Loop Layer:** Evaluates scope alignment between PO and invoice descriptions and routes ambiguous items to `REVISAO_HUMANA` rather than auto-approving.
3. **Auditable Output & Evals:** Exports a timestamped `relatorio_auditoria.csv` with triggered compliance flags and runs automated accuracy/false-positive checks against a ground-truth benchmark.

## Quickstart
```bash
pip install -r requirements.txt
python auditor.py --mock-llm
python eval_qualidade.py
pytest -v
