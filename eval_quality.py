from __future__ import annotations

import json
from pathlib import Path

from auditor import audit_batch
from schemas import AuditStatus


def evaluate() -> None:
    batch = json.loads(Path("data/mock_lote.json").read_text(encoding="utf-8"))
    ground_truth = json.loads(Path("data/ground_truth.json").read_text(encoding="utf-8"))

    records = audit_batch(batch, use_mock_llm=True)
    matches = 0
    false_positive_approvals = 0

    for record in records:
        expected = ground_truth[record.case_id]
        if record.status.value == expected:
            matches += 1
        if record.status == AuditStatus.APPROVED and expected != "APPROVED":
            false_positive_approvals += 1

    accuracy = matches / len(records) if records else 0.0
    report = (
        "# Quality Evaluation Report (Evals)\n\n"
        f"- Evaluated cases: {len(records)}\n"
        f"- Matches: {matches}/{len(records)} ({accuracy:.1%})\n"
        f"- False-positive approvals (financial risk): {false_positive_approvals}\n"
    )
    Path("eval_report.md").write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    evaluate()
