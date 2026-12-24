import json
import shutil
import os
import sys
import subprocess

import pytest

from experiments.verify_paired import verify
from src.orchestration.loop import DOCS, inspect, read, select


def test_windows_json_pipe_preserves_open_checkpoint():
    result = subprocess.run(
        [sys.executable, "-B", "-m", "src.orchestration.loop", "--require-done", "R12"],
        env=dict(os.environ, PYTHONIOENCODING="cp1252"),
        cwd=DOCS.parents[1],
        capture_output=True,
        timeout=30,
    )
    assert result.returncode == 2 and b"OPEN R12" in result.stderr
    assert json.loads(result.stdout.decode("cp1252"))["task"]["title"] == select(read())["title"]


def test_core_boundary_and_negative_result():
    book = read()
    report = inspect(book)
    assert report["core_closed"] and not report["deploy"]
    assert report["task"]["id"] == select(book)["id"]
    assert report["comparisons"][0]["blockers"] == [
        "extra_backlog",
        "lower_bound",
        "service_otif_B",
    ]
    assert report["comparisons"][1]["savings"] == 0
    assert report["comparisons"][2]["ci95"][0] > 0 and not report["comparisons"][2]["blockers"]
    del book["tasks"][7]["confirmation"]
    with pytest.raises(ValueError, match="veto"):
        inspect(book)


def test_selector_requires_dependency_and_evidence():
    for change in (
        dict(evidence=[]),
        dict(review="OPEN"),
        dict(depends_on=[]),
        dict(status="todo"),
    ):
        book = read()
        book["tasks"][5].update(change)
        with pytest.raises(ValueError):
            select(book)
    book = read()
    for t in book["tasks"][8:]:
        t.update(status="todo")
    book["tasks"][7].update(status="todo")
    assert select(book)["id"] == "R07"
    book["tasks"][7].update(status="blocked")
    assert select(book) is None


def test_optional_branch_never_implicitly_selected():
    book = read()
    for t in book["tasks"][9:]:
        t.update(status="todo", data_ready=False)
    for t in book["tasks"][7:9]:
        t.update(status="done", review="PASS", evidence=["fixture"])
    assert select(book)["id"] == "R10"
    book["tasks"][9].update(status="doing")
    with pytest.raises(ValueError):
        select(book)
    book["tasks"][9]["data_ready"] = True
    assert select(book)["id"] == "R09"


def test_study_must_retain_results_and_veto():
    book = read()
    report = inspect(book)
    assert report["task"]["id"] == "R12"
    assert report["study"]["episodes"] == 51840
    assert report["study"]["decision"] == "retain_local"
    book["tasks"][8]["evidence"].remove("docs/orchestration/study/calibration.csv")
    with pytest.raises(ValueError, match="omitted"):
        inspect(book)


def test_modified_summary_or_timing_is_rejected(tmp_path):
    folder = tmp_path / "tamper"
    shutil.copytree(DOCS / "evidence/R07", folder)
    summary = folder / "summary.json"
    row = json.loads(summary.read_bytes())
    row.update(verdict="supported_in_simulation")
    summary.write_text(json.dumps(row))
    with pytest.raises(ValueError, match="Summary"):
        verify(folder)
    (folder / "latency.json").write_text('{"B1":[],"B3":[]}')
    with pytest.raises(ValueError, match="timing"):
        verify(folder)
