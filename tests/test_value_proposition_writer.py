import json

import pytest

from conftest import PAGES, load_script, run_script

SKILL = "value-proposition-writer"
SCRIPT = "score_headline.py"
m = load_script(SKILL, SCRIPT)


def rules(result):
    return {n["rule"] for n in result["notes"]}


def test_strong_pair_scores_full():
    r = m.score_pair(
        "Your books closed by the 10th, every month",
        "Monthly bookkeeping for small businesses from $149, with a named accountant.",
    )
    assert r["score"] == 100 and r["notes"] == []
    assert r["signals"]["number"] and r["signals"]["money"]


def test_jargon_heavy_headline_scores_low():
    r = m.score_pair(
        "Innovative, seamless, best-in-class solutions that leverage synergy",
        "We are a leading company. Our team delivers robust results.",
    )
    assert r["score"] < 40
    assert {"jargon", "superlatives", "specificity", "focus", "outcome"} <= rules(r)
    assert "synergy" in r["signals"]["jargon"] and "leading" in r["signals"]["superlatives"]


def test_jargon_penalty_is_capped():
    r = m.score_pair(" ".join(m.JARGON[:10]), "")
    jargon = next(n for n in r["notes"] if n["rule"] == "jargon")
    assert jargon["points"] == -30


def test_length_rules():
    long = m.score_pair(" ".join(["word"] * 16) + " 5 days get", "a subhead with enough words to pass the check ok")
    assert "headline.long" in rules(long)
    short = m.score_pair("Acme", "")
    assert {"headline.short", "subhead.missing"} <= rules(short)
    medium = m.score_pair(" ".join(["get"] * 13) + " 5", "x")
    assert any(n["rule"] == "headline.long" and n["points"] == -5 for n in medium["notes"])
    assert "subhead.short" in rules(medium)


def test_long_subhead_and_characters():
    r = m.score_pair("Get " + "a" * 90, " ".join(["word"] * 35))
    assert {"headline.chars", "subhead.long"} <= rules(r)


@pytest.mark.parametrize(
    "headline,signal",
    [
        ("Get paid within 2 days", "timeframe"),
        ("Cut costs by 30%", "percent"),
        ("Websites from ৳4,999", "money"),
        ("Start your free trial", "money"),
        ("Book 3 more patients a week", "number"),
    ],
)
def test_specificity_signals(headline, signal):
    r = m.score_pair(headline, "For clinics and small teams in Dhaka and beyond")
    assert r["signals"][signal] is True
    assert "specificity" not in rules(r)


def test_caps_exclamation_and_long_words():
    r = m.score_pair("GET INTERNATIONALIZATION DONE NOW!!", "We help you get it done in 2 weeks flat")
    assert {"caps", "exclamation", "readability"} <= rules(r)


def test_empty_headline():
    assert m.score_pair("   ")["score"] == 0


def test_custom_jargon(tmp_path):
    words = tmp_path / "words.txt"
    words.write_text("rockstar\n\n")
    r = run_script(SKILL, SCRIPT, "--headline", "Hire a rockstar developer in 5 days", "--jargon", str(words), "--json")
    data = json.loads(r.stdout)
    assert "rockstar" in data["results"][0]["signals"]["jargon"]


def test_html_mode_uses_h1_and_next_paragraph():
    r = run_script(SKILL, SCRIPT, "--html", str(PAGES / "good-landing.html"), "--json")
    res = json.loads(r.stdout)["results"][0]
    assert res["headline"].startswith("Your books closed")
    assert res["subhead"].startswith("Monthly bookkeeping")
    assert r.returncode == 0


def test_html_without_h1(tmp_path):
    f = tmp_path / "p.html"
    f.write_text("<p>no headline</p>")
    r = run_script(SKILL, SCRIPT, "--html", str(f))
    assert r.returncode == 2 and "no <h1>" in r.stderr


def test_variants_file_ranked_and_exit_code(tmp_path):
    f = tmp_path / "v.txt"
    f.write_text(
        "# variants\n"
        "Innovative solutions for your business | We leverage synergy\n"
        "Get a tax-ready P&L in 48 hours | Bookkeeping for small businesses from $149 a month\n"
    )
    r = run_script(SKILL, SCRIPT, "--file", str(f), "--json")
    results = json.loads(r.stdout)["results"]
    assert results[0]["headline"].startswith("Get a tax-ready")
    assert results[0]["score"] > results[1]["score"]
    assert r.returncode == 1  # one variant is below 70
    ok = run_script(SKILL, SCRIPT, "--file", str(f), "--min-score", "0")
    assert ok.returncode == 0 and "1. [" in ok.stdout


def test_stdin_and_empty_file(tmp_path):
    r = run_script(SKILL, SCRIPT, "--file", "-", stdin="Save 5 hours a week | For busy owners who hate admin\n")
    assert r.returncode == 0
    empty = tmp_path / "e.txt"
    empty.write_text("# nothing\n")
    assert run_script(SKILL, SCRIPT, "--file", str(empty)).returncode == 2


def test_requires_one_source():
    assert run_script(SKILL, SCRIPT).returncode == 2
    assert run_script(SKILL, SCRIPT, "--help").returncode == 0
