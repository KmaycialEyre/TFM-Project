"""Input and generation contracts; these checks do not load a scoring model."""
import sys
import csv
import json
import threading
import time
from pathlib import Path
from types import SimpleNamespace
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from schema import read_input, design_input
from worker import prepare, result_metadata

EXAMPLES = Path(__file__).resolve().parent / "examples"


def test_export_fields_preserve_archived_predictions_and_ranks():
    archived = pd.read_csv(EXAMPLES.parent.parent / "results/demo_hek4_20260928/results.csv")
    original = archived.drop(columns=["candidate_id", "track", "run_version", "notes"], errors="ignore")
    result = result_metadata(original, run_version="primetab_webui_20260928")
    pd.testing.assert_frame_equal(result[original.columns], original)
    assert result.candidate_id.equals(original.design_id)
    assert result.candidate_id.is_unique
    assert result[["candidate_id", "track", "model", "run_version", "notes"]].notna().all().all()


def test_scoring_disabled_while_resources_are_preparing(tmp_path):
    from server import Jobs, RESOURCE_FILES
    jobs = object.__new__(Jobs)
    jobs.args = SimpleNamespace(resources=tmp_path)
    for name in RESOURCE_FILES:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
    manifest = tmp_path / "resource_manifest.json"
    manifest.write_text(json.dumps({"ready_for_scoring": False}))
    assert not jobs.ready()
    manifest.write_text(json.dumps({"ready_for_scoring": True}))
    assert jobs.ready()


def test_csv_boolean_features_preserve_values():
    kind, table = read_input(EXAMPLES / "primetab-example.csv")
    assert kind == "features" and len(table) == 24
    raw = pd.read_csv(EXAMPLES / "primetab-example.csv")
    assert table.pam_disrupted.tolist() == raw.pam_disrupted.astype(int).tolist()


@pytest.mark.parametrize("change", ["duplicate_id", "invalid_number", "bad_target", "missing_feature"])
def test_reject_ambiguous_or_invalid_features(tmp_path, change):
    frame = pd.read_csv(EXAMPLES / "primetab-example.csv")
    if change == "duplicate_id":
        frame.loc[1, "rna_id"] = frame.loc[0, "rna_id"]
    elif change == "invalid_number":
        frame.loc[0, "tm_pbs_rna_dna"] = float("inf")
    elif change == "bad_target":
        frame.loc[0, "canonical_target_74"] = "ACGT"
    else:
        frame = frame.drop(columns="mfe_rtt")
    path = tmp_path / "bad.csv"
    frame.to_csv(path, index=False)
    with pytest.raises(ValueError):
        read_input(path)


def test_generator_tasks_make_scoreable_candidates():
    table = prepare(EXAMPLES / "edit-task-example.csv")
    assert len(table) == 1377
    assert table.rna_id.is_unique
    assert table.canonical_target_74.str.len().eq(74).all()
    assert set(table.pbs.str.len()) == set(range(7, 16))


def test_reject_duplicate_headers_and_unbounded_task_expansion(tmp_path):
    path = tmp_path / "input.csv"
    path.write_text("rna_id,rna_id\na,b\n")
    with pytest.raises(ValueError, match="重复列名"):
        read_input(path)
    frame = pd.read_csv(EXAMPLES / "edit-task-example.csv")
    frame["pbs_lengths"] = "1-100000000"
    frame.to_csv(path, index=False)
    with pytest.raises(ValueError, match="1～100"):
        read_input(path)


def example_design():
    with (EXAMPLES / "edit-task-example.csv").open() as handle:
        row = next(csv.DictReader(handle))
    return {key: value for key, value in row.items() if not key.startswith("include_")}


def test_form_design_uses_existing_generator_and_produces_scoreable_input(tmp_path):
    payload = example_design()
    payload.update(name="  编辑示例  ", editseq="\n" + payload["editseq"].lower() + "\n",
                   pbs_lengths="13, 13", rt_overhang_lengths="10-10")
    design, data = design_input(payload)
    assert design["name"] == "编辑示例"
    assert design["pbs_lengths"] == "13"
    path = tmp_path / "input.csv"
    path.write_bytes(data)
    table = prepare(path)
    assert len(table) == 9
    assert table.pbs.str.len().eq(13).all()
    candidate_path = tmp_path / "candidates.csv"
    table.to_csv(candidate_path, index=False)
    kind, scoreable = read_input(candidate_path)
    assert kind == "features" and len(scoreable) == 9
    assert scoreable.spacer.tolist() == table.spacer.tolist()


@pytest.mark.parametrize("field,value,message", [
    ("editseq", "ACGT(A/C)ACGT", "至少 99"),
    ("editseq", "ACGT", "圆括号"),
    ("pbs_lengths", "1-100000000", "格式有误"),
    ("pbs_lengths", "-1", "格式有误"),
    ("rt_overhang_lengths", "20-3", "从小到大"),
    ("max_edit_distance", 2.5, "整数"),
    ("max_edit_length", True, "整数"),
    ("name", "A" * 81, "80"),
])
def test_reject_invalid_design_fields(field, value, message):
    payload = {**example_design(), field: value}
    with pytest.raises(ValueError, match=message):
        design_input(payload)


def test_reject_excessive_length_combinations():
    with pytest.raises(ValueError, match="256"):
        design_input({**example_design(), "pbs_lengths": "1-100", "rt_overhang_lengths": "1-100"})


@pytest.mark.parametrize("auto_score", [False, True])
def test_design_http_can_generate_and_download_without_scoring_resources(tmp_path, auto_score):
    from http.server import ThreadingHTTPServer
    from server import Handler, Jobs
    args = SimpleNamespace(work_dir=tmp_path / "jobs", resources=tmp_path / "absent", device="cuda:0", pair_batch_size=4)
    jobs = Jobs(args)
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.jobs = jobs
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_address[1]}"

    def get(path):
        with urlopen(base + path, timeout=10) as response:
            return response.read()

    def post(path, payload, origin=None):
        headers = {"Content-Type": "application/json"}
        if origin:
            headers["Origin"] = origin
        with urlopen(Request(base + path, data=json.dumps(payload).encode(), headers=headers), timeout=10) as response:
            return json.load(response)

    try:
        example = json.loads(get("/api/design-example"))
        assert example["editseq"] == example_design()["editseq"]
        assert not json.loads(get("/api/health"))["ready"]
        with pytest.raises(HTTPError) as invalid:
            post("/api/designs", {**example, "editseq": "ACGT"})
        assert invalid.value.code == 400
        with pytest.raises(HTTPError) as foreign:
            post("/api/designs", example, "https://example.invalid")
        assert foreign.value.code == 403
        job = post("/api/designs", {**example, "pbs_lengths": "13",
                                      "rt_overhang_lengths": "10", "auto_score": auto_score})
        identity = job["id"]
        deadline = time.monotonic() + 30
        while job["status"] in {"queued", "preparing", "running"} and time.monotonic() < deadline:
            time.sleep(.1)
            job = json.loads(get(f"/api/jobs/{identity}"))
        assert job["status"] == "generated", job
        assert job["prepared"] and job["total"] == 9
        assert all(row["score"] is None for row in job["rows"])
        assert identity not in jobs.processes
        assert (args.work_dir / identity / "candidates.csv").read_bytes() == get(f"/api/jobs/{identity}/candidates")
        with pytest.raises(HTTPError) as unavailable:
            post(f"/api/jobs/{identity}/start", {})
        assert unavailable.value.code == 400
        assert json.loads(get(f"/api/jobs/{identity}"))["status"] == "generated"
    finally:
        for process in list(jobs.processes.values()):
            jobs.terminate(process)
        server.shutdown()
        server.server_close()
