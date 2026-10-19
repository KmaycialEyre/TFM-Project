from __future__ import annotations

from pipeline.io import sha256_file
from pipeline.state import UnitState


def test_state_records_output_checksum_and_recovery(tmp_path) -> None:
    state = UnitState(tmp_path, "model/cell/seed")
    state.start("signature")
    recovered = state.start("signature")
    assert recovered["attempt"] == 2
    assert recovered["recovered_from"]["attempt"] == 1
    output = tmp_path / "artifact.txt"
    output.write_text("complete", encoding="utf-8")
    state.complete(outputs={"artifact": str(output)})
    value = state.read()
    assert value["output_sha256"]["artifact"] == sha256_file(output)
    assert state.is_complete("signature", [output])
