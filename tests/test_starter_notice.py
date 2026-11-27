import json
from pathlib import Path

import pytest

from hsn_sac_india import codes, dataset_meta, is_starter_dataset, lookup, search, search_code, set_starter_notice
from hsn_sac_india import core
from hsn_sac_india.tools import mark_full_dataset

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def fresh_notice(monkeypatch):
    monkeypatch.delenv("HSN_SAC_QUIET", raising=False)
    core._NOTICE.update(shown=False, enabled=True)
    yield
    core._NOTICE.update(shown=False, enabled=True)


def test_meta_matches_dataset():
    assert is_starter_dataset()
    assert dataset_meta()["code_count"] == len(codes()) == 210


@pytest.mark.parametrize("call", [lambda: search("laptop"), lambda: lookup("8471"), lambda: search_code("84")])
def test_notice_printed_once_per_process(call, capsys):
    call()
    call()
    lookup("9965")
    err = capsys.readouterr().err
    assert err.count("STARTER dataset") == 1
    assert "210 codes" in err and "scripts/update_dataset.py" in err
    assert err.strip().count("\n") == 0  # one line


def test_notice_can_be_silenced(monkeypatch, capsys):
    monkeypatch.setenv("HSN_SAC_QUIET", "1")
    search("laptop")
    assert capsys.readouterr().err == ""
    monkeypatch.delenv("HSN_SAC_QUIET")
    set_starter_notice(False)
    lookup("8471")
    assert capsys.readouterr().err == ""


def test_no_notice_for_full_dataset(monkeypatch, capsys):
    monkeypatch.setattr(core, "dataset_meta", lambda: {"starter": False, "code_count": 12000})
    search("laptop")
    assert capsys.readouterr().err == ""


def test_notice_goes_to_stderr_not_stdout(capsys):
    lookup("8471")
    out = capsys.readouterr()
    assert out.out == "" and "STARTER" in out.err


def test_mark_full_dataset(tmp_path):
    meta = tmp_path / "dataset_meta.json"
    meta.write_text((ROOT / "src" / "hsn_sac_india" / "data" / "dataset_meta.json").read_text(encoding="utf-8"),
                    encoding="utf-8")
    mark_full_dataset(meta, 12345, "2026.12.01-official")
    data = json.loads(meta.read_text(encoding="utf-8"))
    assert data["starter"] is False and data["code_count"] == 12345 and data["version"] == "2026.12.01-official"


def test_readme_states_starter_set_at_top():
    head = "\n".join((ROOT / "README.md").read_text(encoding="utf-8").splitlines()[:25])
    assert "starter set" in head.lower() and "210" in head and "update_dataset.py" in head
