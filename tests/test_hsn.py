from datetime import date
from pathlib import Path

import pytest

from hsn_sac_india import (
    check_dataset,
    clean_code,
    codes,
    dataset_meta,
    get_rate,
    lookup,
    required_digits,
    search,
    search_code,
    update_dataset,
    validate_hsn,
)
from hsn_sac_india.cli import main


# ---------------------------------------------------------------- dataset
def test_dataset_loads_and_is_clean():
    data = codes()
    assert len(data) > 200
    assert all(f"{n:02d}" in data for n in range(1, 99)), "every HS chapter 01-98 present"
    assert check_dataset() == []
    assert "last_verified" in dataset_meta()


def test_lookup_exact_and_parent():
    assert lookup("8471").description.startswith("Automatic data processing")
    parent = lookup("84713010")
    assert parent.code == "8471"
    assert lookup("8999") .code == "89"
    assert lookup("8471.30.10").code == "8471"
    assert lookup(8471.0).code == "8471"
    assert lookup("00") is None


def test_code_properties():
    c = lookup("998314")
    assert c.is_service and c.type == "SAC" and c.chapter == "99"


def test_search_code_prefix():
    found = [c.code for c in search_code("84")]
    assert found[0] == "84" and "8471" in found
    assert search_code("9982", limit=2)[0].code == "9982"


# ----------------------------------------------------------------- search
@pytest.mark.parametrize(
    "query,code",
    [
        ("laptop", "8471"),
        ("lapto", "8471"),  # prefix typo
        ("mobile phone", "8517"),
        ("software development", "998314"),
        ("t-shirt", "6109"),
        ("cement", "2523"),
        ("tyres", "4011"),
        ("audit", "998221"),
        ("courier", "9968"),
        ("sanitary napkins", "9619"),
    ],
)
def test_fuzzy_search_top_hit(query, code):
    assert search(query)[0].code.code == code


def test_typo_search_finds_candidates():
    # "comptuer" is ambiguous (computers 8471 vs computer repair 998713): both should be near the top
    top = [r.code.code for r in search("comptuer", limit=3)]
    assert "8471" in top and "998713" in top


def test_search_filters_and_edge_cases():
    assert all(r.code.type == "SAC" for r in search("services", kind="SAC"))
    assert search("8517")[0].code.code == "8517"
    assert search("   ") == []
    assert search("zzzzqqqq") == []
    assert len(search("steel", limit=3)) <= 3


def test_clean_code():
    assert clean_code(" 8471.30 ") == "847130"
    assert clean_code(None) == ""


# ------------------------------------------------------------ digit rules
def test_required_digits():
    assert required_digits(2) == 4
    assert required_digits(2, b2c=True) == 0
    assert required_digits(5) == 4
    assert required_digits(5.01) == 6
    assert required_digits(100, b2c=True) == 6


def test_validate_hsn():
    assert validate_hsn("8471") == []
    assert validate_hsn("8471", aato_crore=10)  # needs 6 digits
    assert validate_hsn("847130", aato_crore=10) == []
    assert validate_hsn("847") != []
    assert validate_hsn("84AB") == ["'84AB' must contain digits only"]
    assert validate_hsn("", aato_crore=1, b2c=True) == []
    assert validate_hsn("", aato_crore=1) == ["HSN/SAC is required"]
    assert any("not in the bundled dataset" in p for p in validate_hsn("0012"))


# ----------------------------------------------------------------- rates
def test_rate_versions_by_date():
    before = get_rate("8415", date(2025, 9, 21))
    after = get_rate("8415", date(2025, 9, 22))
    assert before.rate == 28 and before.version == "2017-07-01"
    assert after.rate == 18 and after.version == "2025-09-22"
    assert "NOT legal advice" in after.disclaimer and after.source


def test_rate_longest_prefix_and_fields():
    r = get_rate("84713010", date(2025, 10, 1))
    assert r.matched_prefix == "8471" and r.rate == 18
    tee = get_rate("610910", date(2025, 10, 1))
    assert "2,500" in tee.condition
    assert get_rate("2710", date(2025, 10, 1)).rate is None
    assert get_rate("0101", date(2025, 10, 1)) is None


def test_rate_before_gst_raises():
    with pytest.raises(ValueError):
        get_rate("8471", date(2017, 6, 30))


def test_every_rate_file_has_metadata_and_known_codes():
    from hsn_sac_india.core import rate_file, rate_index

    for v in rate_index()["versions"]:
        data = rate_file(v["file"])
        assert data["_meta"]["effective_from"] == v["effective_from"]
        assert data["_meta"]["last_verified"] and data["_meta"]["source"]
        for code in data["rates"]:
            assert lookup(code) is not None and lookup(code).code == code, code


# ------------------------------------------------------- dataset updates
def _master(tmp_path):
    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    ws.title = "HSN"
    ws.append(["Official HSN master"])  # title row before header
    ws.append(["HSN_CD", "HSN_Description"])
    ws.append([401.0, "Milk and cream, not concentrated (official text)"])  # leading zero lost by Excel
    ws.append(["84713010", "Personal computers"])
    sac = wb.create_sheet("SAC")
    sac.append(["SAC_CD", "SAC_Description"])
    sac.append([998314, "IT design and development services"])
    p = tmp_path / "master.xlsx"
    wb.save(p)
    return p


def test_update_dataset(tmp_path):
    ds = tmp_path / "hsn_sac.csv"
    ds.write_text("code,type,description,keywords\n0401,HSN,Milk,milk dairy\n9999,SAC,Old,\n", encoding="utf-8")
    rep = update_dataset([_master(tmp_path)], ds)
    assert rep.added == ["84713010", "998314"] and rep.changed == ["0401"] and rep.removed == []
    text = ds.read_text(encoding="utf-8")
    assert "0401,HSN,\"Milk and cream, not concentrated (official text)\",milk dairy" in text
    assert "998314,SAC," in text and check_dataset(ds) == []
    rep2 = update_dataset([_master(tmp_path)], ds, keep_existing=False, dry_run=True)
    assert rep2.removed == ["9999"]


def test_check_dataset_finds_problems(tmp_path):
    bad = tmp_path / "bad.csv"
    bad.write_text("code,type,description,keywords\n123,HSN,x,\n9965,HSN,y,\n9965,SAC,,\n", encoding="utf-8")
    probs = check_dataset(bad)
    assert len(probs) == 4


def test_update_script_runs(tmp_path, monkeypatch):
    import runpy
    import shutil
    import sys

    root = Path(__file__).resolve().parents[1]
    fake = tmp_path / "repo"
    shutil.copytree(root / "scripts", fake / "scripts")
    shutil.copytree(root / "src", fake / "src")
    monkeypatch.setattr(sys, "argv", ["update_dataset.py", str(_master(tmp_path))])
    with pytest.raises(SystemExit) as exc:
        runpy.run_path(str(fake / "scripts" / "update_dataset.py"), run_name="__main__")
    assert exc.value.code == 0
    assert "84713010" in (fake / "src" / "hsn_sac_india" / "data" / "hsn_sac.csv").read_text(encoding="utf-8")
    import json

    meta = json.loads((fake / "src" / "hsn_sac_india" / "data" / "dataset_meta.json").read_text(encoding="utf-8"))
    assert meta["starter"] is False and meta["code_count"] == 211  # 210 + 84713010 (0401, 998314 already there)


# ------------------------------------------------------------------- cli
def test_cli(capsys):
    assert main(["search", "laptop"]) == 0
    assert "8471" in capsys.readouterr().out
    assert main(["search", "zzzzqqqq"]) == 1
    assert main(["code", "84713010"]) == 0
    assert "closest parent" in capsys.readouterr().out
    assert main(["code", "0000"]) == 1
    assert main(["rate", "8415", "--date", "2025-10-01"]) == 0
    out = capsys.readouterr().out
    assert "18%" in out and "DISCLAIMER" in out
    assert main(["validate", "8471", "--aato-crore", "10"]) == 1
    assert main(["validate", "847130", "--aato-crore", "10"]) == 0
    assert main(["check-dataset"]) == 0
