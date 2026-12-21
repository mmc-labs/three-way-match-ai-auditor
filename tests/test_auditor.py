import json
from pathlib import Path

from auditor import audit_batch
from schemas import AuditStatus


def test_batch_and_guardrails():
    batch = json.loads(Path("data/mock_lote.json").read_text(encoding="utf-8"))
    ground_truth = json.loads(Path("data/ground_truth.json").read_text(encoding="utf-8"))

    records = audit_batch(batch, use_mock_llm=True)
    assert len(records) == 6

    by_id = {rec.case_id: rec for rec in records}
    for case_id, expected in ground_truth.items():
        assert by_id[case_id].status.value == expected

    assert by_id["CASE-02"].status == AuditStatus.REJECTED
    assert by_id["CASE-03"].status == AuditStatus.HUMAN_REVIEW
