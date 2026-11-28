import json

import pytest

from conftest import CSVS, load_script, run_script

SKILL = "heatmap-and-analytics-reading"
SCRIPT = "funnel_report.py"
m = load_script(SKILL, SCRIPT)


def load(name):
    return m.read((CSVS / name).read_text())


def test_single_funnel():
    r = m.report(load("funnel.csv"))
    s = r["segments"]["all"]
    assert s["overall"] == pytest.approx(505 / 12000, abs=1e-4)
    assert s["biggest_leak"] == "Form started" and s["weakest_step"] == "Form started"
    assert s["steps"][2]["lost"] == 6500
    assert s["steps"][0]["from_previous"] == 1.0
    assert r["flags"] == [] and r["comparisons"] == []


def test_segments_and_gaps():
    r = m.report(load("funnel-segments.csv"), gap=10)
    assert set(r["segments"]) == {"desktop", "mobile"}
    assert r["total"]["steps"][0]["users"] == 12000
    gaps = {(c["segment"], c["step"]): c["gap_points"] for c in r["comparisons"]}
    assert gaps[("mobile", "Form submitted")] < -10
    small_gap = m.report(load("funnel-segments.csv"), gap=50)
    assert small_gap["comparisons"] == []


def test_broken_funnel_flags():
    r = m.report(load("funnel-broken.csv"))
    assert any("more users than 'Cart'" in f for f in r["flags"])
    assert any("only 40 users" in f for f in r["flags"])
    assert r["segments"]["all"]["steps"][2]["lost"] == -200


def test_different_step_lists():
    text = "segment,step,users\na,S1,1000\na,S2,500\nb,S1,1000\nb,S3,400\n"
    r = m.report(m.read(text), min_users=0)
    assert any("different step lists" in f for f in r["flags"])


@pytest.mark.parametrize(
    "text,msg",
    [
        ("name,users\nx,1\n", "step"),
        ("step,foo\nx,1\n", "count column"),
        ("step,users\nx,abc\n", "not a number"),
        ("step,users\nx,-1\n", "negative"),
        ("step,users\n", "no data"),
        ("", "header"),
    ],
)
def test_read_errors(text, msg):
    with pytest.raises(ValueError, match=msg):
        m.read(text)


def test_alternate_count_column_and_commas():
    data = m.read('step,Sessions\nA,"1,000"\nB,250\n')
    assert data["all"] == [("A", 1000.0), ("B", 250.0)]


def test_zero_first_step():
    s = m.analyse_segment([("A", 0), ("B", 0)], 0)
    assert s["steps"][1]["from_first"] is None


def test_cli():
    ok = run_script(SKILL, SCRIPT, str(CSVS / "funnel.csv"))
    assert ok.returncode == 0 and "Biggest leak (users lost): Form started" in ok.stdout
    seg = run_script(SKILL, SCRIPT, str(CSVS / "funnel-segments.csv"), "--json")
    assert seg.returncode == 1 and json.loads(seg.stdout)["comparisons"]
    broken = run_script(SKILL, SCRIPT, str(CSVS / "funnel-broken.csv"))
    assert broken.returncode == 1 and "Data checks:" in broken.stdout
    assert run_script(SKILL, SCRIPT, "/nonexistent.csv").returncode == 2
    stdin = run_script(SKILL, SCRIPT, "-", "--min-users", "1", stdin="step,users\nA,10\nB,5\n")
    assert stdin.returncode == 0


def test_opportunities_benchmark_best_segment():
    r = m.report(load("funnel-segments.csv"))
    ops = {(o["segment"], o["step"]): o for o in r["opportunities"]}
    # mobile: 600/8000 = 7.5% vs desktop 17.5%; 170 * (0.175 / 0.075 - 1) = 226.7
    started = ops[("mobile", "Form started")]
    assert started["benchmark_segment"] == "desktop"
    assert started["extra_conversions"] == pytest.approx(226.7, abs=0.1)
    # mobile: 170/600 = 28.3% vs desktop 50%; 170 * (0.5 / 0.2833 - 1) = 130
    assert ops[("mobile", "Form submitted")]["extra_conversions"] == pytest.approx(130.0, abs=0.1)
    assert not any(o["segment"] == "desktop" for o in r["opportunities"])
    assert r["opportunities"][0]["step"] == "Form started"
    assert m.report(load("funnel.csv")).get("opportunities") is None


def test_opportunities_ignore_small_benchmarks():
    data = {
        "paid": [("Visit", 50.0), ("Signup", 40.0)],
        "organic": [("Visit", 5000.0), ("Signup", 500.0)],
        "email": [("Visit", 2000.0), ("Signup", 400.0)],
    }
    ops = m.report(data, min_users=100)["opportunities"]
    assert [(o["segment"], o["benchmark_segment"]) for o in ops] == [("organic", "email")]
    assert ops[0]["extra_conversions"] == pytest.approx(500.0)


def test_opportunities_in_text_output():
    r = run_script(SKILL, SCRIPT, str(CSVS / "funnel-segments.csv"))
    assert "Opportunities (if the step converted like the best segment):" in r.stdout
    assert "+227 conversions" in r.stdout
