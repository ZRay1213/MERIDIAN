"""Smoke tests for the RTL sequential equivalence miter."""
from __future__ import annotations

import json
from pathlib import Path

import linear
from seq_equiv import run


Q = dict(op="fir", a=[0] * 8, b=[2, -3, 2, -3])


def test_arithmetic_and_protocol_equivalence() -> None:
    reference = linear.generate(Q, "baseline")[0]
    candidate = linear.generate(Q, "fold")[0]
    cert = run(reference, candidate, steps=5, timeout=120)
    assert cert["passed"], cert["output"]
    assert cert["mode"] == "bounded-sequential-equivalence"
    assert cert["initial_state"] == "zero"


def test_arithmetic_mutation_is_rejected() -> None:
    reference = linear.generate(Q, "baseline")[0]
    candidate = linear.generate(Q, "fold")[0]
    assert "g2 <<< 1" in candidate
    mutant = candidate.replace("g2 <<< 1", "g2 <<< 2", 1)
    cert = run(reference, mutant, steps=5, timeout=120)
    assert not cert["passed"]
    assert "FAIL" in cert["output"] or "proof did fail" in cert["output"]


def test_protocol_mutation_is_rejected() -> None:
    reference = linear.generate(Q, "baseline")[0]
    candidate = linear.generate(Q, "fold")[0]
    assert "pos >= 3'd3" in candidate
    mutant = candidate.replace("pos >= 3'd3", "pos >= 3'd2", 1)
    cert = run(reference, mutant, steps=5, timeout=120)
    assert not cert["passed"]


def test_certificate_is_json_serializable(tmp_path: Path) -> None:
    reference = linear.generate(Q, "baseline")[0]
    candidate = linear.generate(Q, "fold")[0]
    cert = run(reference, candidate, steps=4, timeout=60)
    path = tmp_path / "seq.json"
    path.write_text(json.dumps(cert))
    assert json.loads(path.read_text())["passed"] is True


if __name__ == "__main__":
    test_arithmetic_and_protocol_equivalence()
    test_arithmetic_mutation_is_rejected()
    test_protocol_mutation_is_rejected()
    print("PASS sequential equivalence smoke")
