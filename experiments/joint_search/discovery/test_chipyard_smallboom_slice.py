import json
from pathlib import Path


SLICE = Path(__file__).parents[1] / "evidence" / "project_slices" / "chipyard_smallboom_alu_slice"


def test_chipyard_slice_is_explicitly_a_repaired_non_top_level_slice():
    metadata = json.loads((SLICE / "metadata.json").read_text())
    assert metadata["is_top_level_project"] is False
    assert metadata["compiler_repaired"] is True
    assert metadata["source_commit"] == "a7946ede9bd625204435715dc40c750e2f8a251f"


def test_chipyard_slice_uses_shared_physical_constraint():
    metadata = json.loads((SLICE / "metadata.json").read_text())
    constraint = metadata["constraint"]
    assert constraint["pdk"] == "sky130A"
    assert constraint["clock_period_ns"] == 2.0
    assert constraint["input_delay_ns"] == 0.2
    assert constraint["output_delay_ns"] == 1.8
    assert "create_clock -name clock -period 2.0" in (SLICE / "constraints.sdc").read_text()
