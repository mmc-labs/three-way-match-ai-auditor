from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from schemas import AuditRecord, AuditStatus

PRICE_VARIANCE_TOLERANCE_PCT = 0.02  # 2.0%
TAX_RATE_TOLERANCE = 0.005  # 0.5 percentage points


def _tokenize(text: str) -> set[str]:
    stop_words = {"the", "and", "for", "of", "in", "to", "a", "an", "de", "da", "do", "em", "para", "ref"}
    cleaned = "".join(ch.lower() if ch.isalnum() or ch.isspace() else " " for ch in text)
    return {token for token in cleaned.split() if len(token) > 2 and token not in stop_words}


def evaluate_semantic_similarity_mock(po_description: str, invoice_description: str) -> float:
    po_tokens = _tokenize(po_description)
    invoice_tokens = _tokenize(invoice_description)
    if not po_tokens or not invoice_tokens:
        return 0.0
    union = po_tokens | invoice_tokens
    return len(po_tokens & invoice_tokens) / len(union) if union else 0.0


def audit_batch(records: list[dict[str, Any]], use_mock_llm: bool = True) -> list[AuditRecord]:
    invoice_counts = Counter(row["invoice_number"] for row in records)
    results: list[AuditRecord] = []

    for row in records:
        flags: list[str] = []
        alerts: list[str] = []

        # 1. Deterministic layer (runs before any LLM evaluation)
        if row["po_tax_id"] != row["invoice_tax_id"]:
            flags.append("TAX_ID_MISMATCH")
            alerts.append(f"Invoice tax ID ({row['invoice_tax_id']}) differs from PO ({row['po_tax_id']}).")

        if invoice_counts[row["invoice_number"]] > 1:
            flags.append("DUPLICATE_INVOICE")
            alerts.append(f"Invoice {row['invoice_number']} appears multiple times in the batch.")

        po_unit_price = float(row["po_unit_price"])
        invoice_unit_price = float(row["invoice_unit_price"])
        price_variance_pct = abs(invoice_unit_price - po_unit_price) / po_unit_price if po_unit_price else 0.0
        if price_variance_pct > PRICE_VARIANCE_TOLERANCE_PCT:
            flags.append("PRICE_VARIANCE_EXCEEDED")
            alerts.append(f"Unit price variance of {price_variance_pct:.1%} exceeds 2.0% tolerance.")

        po_tax_rate = float(row["po_tax_rate"])
        invoice_tax_rate = float(row["invoice_tax_rate"])
        if abs(invoice_tax_rate - po_tax_rate) > TAX_RATE_TOLERANCE:
            flags.append("TAX_RATE_MISMATCH")
            alerts.append(f"Invoice tax rate ({invoice_tax_rate:.1%}) differs from PO ({po_tax_rate:.1%}).")

        # 2. Semantic layer (local deterministic mock or external LLM client)
        if not use_mock_llm:
            raise NotImplementedError(
                "Connect your LLM client here while preserving AuditRecord and deterministic flags."
            )

        similarity = evaluate_semantic_similarity_mock(row["po_description"], row["invoice_description"])
        if similarity < 0.25:
            flags.append("AMBIGUOUS_DESCRIPTION")
            alerts.append("Low semantic overlap between PO and invoice; human-in-the-loop review required.")

        # 3. Guardrail decision (hard blocks take precedence over approval)
        hard_blocks = {
            "TAX_ID_MISMATCH",
            "DUPLICATE_INVOICE",
            "PRICE_VARIANCE_EXCEEDED",
            "TAX_RATE_MISMATCH",
        }
        if any(flag in hard_blocks for flag in flags):
            status = AuditStatus.REJECTED
            confidence = 0.96
            rationale = "Blocked by deterministic financial/tax guardrail."
        elif "AMBIGUOUS_DESCRIPTION" in flags:
            status = AuditStatus.HUMAN_REVIEW
            confidence = 0.58
            rationale = "Material scope/text divergence; routed to human-in-the-loop review."
        else:
            status = AuditStatus.APPROVED
            confidence = 0.92
            rationale = "Within 2.0% price tolerance, tax ID and rate verified, and scope aligned."

        results.append(
            AuditRecord(
                case_id=row["case_id"],
                po_number=row["po_number"],
                invoice_number=row["invoice_number"],
                status=status,
                confidence_score=confidence,
                technical_rationale=rationale,
                financial_alerts=alerts,
                deterministic_flags=flags,
            )
        )

    return results


def export_csv(records: list[AuditRecord], output_path: Path) -> None:
    timestamp = datetime.now(timezone.utc).isoformat()
    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow([
            "timestamp_utc",
            "case_id",
            "po_number",
            "invoice_number",
            "status",
            "confidence_score",
            "deterministic_flags",
            "financial_alerts",
            "technical_rationale",
        ])
        for rec in records:
            writer.writerow([
                timestamp,
                rec.case_id,
                rec.po_number,
                rec.invoice_number,
                rec.status.value,
                rec.confidence_score,
                "; ".join(rec.deterministic_flags),
                " | ".join(rec.financial_alerts),
                rec.technical_rationale,
            ])


def main() -> None:
    parser = argparse.ArgumentParser(description="Hybrid PO vs. Invoice 3-Way Match auditor")
    parser.add_argument("--input", type=Path, default=Path("data/mock_lote.json"))
    parser.add_argument("--output-csv", type=Path, default=Path("audit_report.csv"))
    parser.add_argument("--mock-llm", action="store_true", default=True)
    args = parser.parse_args()

    payload = json.loads(args.input.read_text(encoding="utf-8"))
    records = audit_batch(payload, use_mock_llm=args.mock_llm)
    export_csv(records, args.output_csv)
    print(json.dumps([rec.model_dump() for rec in records], indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
