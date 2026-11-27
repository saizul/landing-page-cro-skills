import json

import pytest

from conftest import CSVS, ROOT, load_script, run_script

SKILL = "ab-test-ideas"
SCRIPT = "ice_backlog.py"
m = load_script(SKILL, SCRIPT)


def build(text, **kw):
    args = {"method": "mean", "mde": 0.2, "alpha": 0.05, "power": 0.8, "max_weeks": 6, **kw}
    return m.build(m.read_rows(text), **args)


@pytest.mark.parametrize(
    "baseline,mde,expected",
    [(0.03, 0.2, 13914), (0.01, 0.1, 163095), (0.10, 0.4, 1035)],
)
def test_sample_size_known_values(baseline, mde, expected):
    assert m.sample_size(baseline, mde) == expected


def test_sample_size_more_power_needs_more():
    assert m.sample_size(0.05, 0.2, power=0.9) > m.sample_size(0.05, 0.2)
    with pytest.raises(ValueError):
        m.sample_size(0.9, 0.2)


@pytest.mark.parametrize("raw,val", [("3.4%", 0.034), ("0.034", 0.034), ("3.4", 0.034), ("", None)])
def test_parse_rate(raw, val):
    got = m.parse_rate(raw)
    assert got == pytest.approx(val) if val else got is None


def test_parse_rate_invalid():
    with pytest.raises(ValueError):
        m.parse_rate("150%")


def test_fixture_ranking_and_flags():
    r = build((CSVS / "ideas.csv").read_text())
    assert r["errors"] == []
    ideas = r["ideas"]
    assert [i["rank"] for i in ideas] == [1, 2, 3, 4, 5]
    assert ideas[0]["idea"] == "Cut form to 4 fields"  # tie on ICE broken by impact
    dup = next(i for i in ideas if any(f.startswith("duplicate") for f in i["flags"]))
    assert {"no-metric", "no-evidence", "confidence-without-evidence"} <= set(dup["flags"])
    form = ideas[0]
    assert form["test"]["per_variant"] == m.sample_size(0.024, 0.2)
    assert "underpowered" in form["flags"]
    assert form["hypothesis"].startswith("Because we saw Analytics")
    assert "remove company" in form["hypothesis"]
    whatsapp = next(i for i in ideas if i["idea"] == "Sticky WhatsApp button")
    assert whatsapp["test"] is None


def test_product_method():
    text = "idea,impact,confidence,ease\nA,9,9,1\nB,5,5,5\n"
    product = build(text, method="product")
    assert [(i["idea"], i["ice"]) for i in product["ideas"]] == [("B", 125), ("A", 81)]
    mean = build(text)
    assert [i["idea"] for i in mean["ideas"]] == ["A", "B"]
    assert mean["ideas"][0]["ice"] == pytest.approx(6.33, abs=0.01)


def test_invalid_rows_reported():
    r = build((CSVS / "ideas-bad.csv").read_text())
    assert any("outside 1-10" in e for e in r["errors"])
    assert any("not a number" in e for e in r["errors"])


def test_header_normalisation_and_missing_columns():
    rows = m.read_rows("Idea,Impact,Confidence,Ease,Weekly Visitors,Baseline\nX,5,5,5,1000,10%\n")
    assert rows[0]["weekly_visitors"] == "1000"
    with pytest.raises(ValueError, match="confidence"):
        m.read_rows("idea,impact,ease\nx,1,1\n")
    with pytest.raises(ValueError):
        m.read_rows("idea,impact,confidence,ease\n")


def test_weeks_calculation():
    r = build('idea,impact,confidence,ease,baseline,weekly_visitors,metric,evidence\nX,5,5,5,10%,"3,841",leads,data\n')
    t = r["ideas"][0]["test"]
    assert t["per_variant"] == 3841 and t["weeks"] == 2.0
    assert r["ideas"][0]["flags"] == []


def test_cli_template_formats_and_codes(tmp_path):
    tpl = run_script(SKILL, SCRIPT, "--template")
    assert tpl.returncode == 0 and tpl.stdout.startswith("idea,page,change")
    asset = (ROOT / "skills" / SKILL / "assets" / "ideas-template.csv").read_text()
    assert asset == tpl.stdout
    md = run_script(SKILL, SCRIPT, str(CSVS / "ideas.csv"), "--top", "2")
    assert md.returncode == 0 and md.stdout.count("\n| ") == 3  # header separator + 2 rows
    js = json.loads(run_script(SKILL, SCRIPT, str(CSVS / "ideas.csv"), "--json", "--top", "1").stdout)
    assert len(js["ideas"]) == 1
    csv_out = run_script(SKILL, SCRIPT, str(CSVS / "ideas.csv"), "--format", "csv").stdout
    assert csv_out.startswith("rank,idea,page")
    assert run_script(SKILL, SCRIPT, str(CSVS / "ideas.csv"), "--strict").returncode == 1
    bad = run_script(SKILL, SCRIPT, str(CSVS / "ideas-bad.csv"), "--json")
    assert bad.returncode == 2 and "outside 1-10" in bad.stderr
    assert run_script(SKILL, SCRIPT, str(CSVS / "ideas.csv"), "--mde", "0").returncode == 2
    assert run_script(SKILL, SCRIPT).returncode == 2
    assert run_script(SKILL, SCRIPT, str(tmp_path / "none.csv")).returncode == 2
    stdin = run_script(SKILL, SCRIPT, "-", stdin="idea,impact,confidence,ease,metric,evidence\nA,5,5,5,leads,x\n")
    assert stdin.returncode == 0
