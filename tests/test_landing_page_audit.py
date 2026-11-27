import json

import pytest

from conftest import PAGES, checks, load_script, page, run_script

SKILL = "landing-page-audit"
SCRIPT = "audit_page.py"
m = load_script(SKILL, SCRIPT)


def audit(html, **kw):
    return m.audit(html, **kw)


def test_good_page_has_no_findings():
    r = audit(page("good-landing.html"), base_dir=PAGES)
    assert r["findings"] == []
    assert r["score"] == 100
    met = r["metrics"]
    assert met["h1"] == ["Your books closed by the 10th, every month"]
    assert "Get my free quote" in met["ctas_above_fold"]
    assert met["forms"][0]["fields"] == 3 and met["forms"][0]["required"] == 2
    assert any("AggregateRating" in p for p in met["social_proof"])
    assert "guarantee" in met["trust"] and "privacy policy link" in met["trust"]
    assert met["contact"] == {"tel": 1, "whatsapp": 0, "email": 1}


def test_bad_page_findings():
    r = audit(page("bad-landing.html"))
    found = checks(r["findings"])
    for expected in [
        "meta.viewport",
        "meta.description",
        "meta.title_length",
        "meta.lang",
        "headline.long",
        "headline.multiple",
        "cta.above_fold",
        "cta.too_many",
        "form.fields",
        "proof.missing",
        "trust.missing",
        "weight.render_blocking",
        "images.dimensions",
        "images.alt",
        "images.lazy_hero",
    ]:
        assert expected in found, expected
    assert r["score"] < 30
    assert r["findings"][0]["severity"] == "high"  # sorted by severity
    assert r["metrics"]["render_blocking_scripts"] == 4


def test_missing_title_h1_and_cta():
    r = audit("<html lang='en'><head></head><body><p>Hello world</p></body></html>")
    found = checks(r["findings"])
    assert {"meta.title", "headline.missing", "cta.missing"} <= found


def test_short_headline_and_zoom_blocked():
    html = (
        '<html lang="en"><head><title>Acme plumbing in Dhaka - fast repairs</title>'
        '<meta name="viewport" content="width=device-width, user-scalable=no"></head>'
        "<body><h1>Acme</h1><button>Call now</button></body></html>"
    )
    found = checks(audit(html)["findings"])
    assert "headline.short" in found and "meta.viewport_zoom" in found


def test_viewport_without_device_width():
    html = '<html lang="en"><head><meta name="viewport" content="initial-scale=1"></head><body><h1>x y z</h1></body></html>'
    assert any(f["check"] == "meta.viewport" and f["severity"] == "medium" for f in audit(html)["findings"])


def test_cta_detection_variants():
    html = (
        "<body><h1>Fix leaks today</h1>"
        '<a href="/x" class="btn-primary">Anything</a>'
        '<a href="/y">Get started</a>'
        '<a href="tel:+8801712345678">01712 345678</a>'
        '<a href="/about">About us</a>'
        '<input type="submit" value="Send">'
        "</body>"
    )
    r = audit(html)
    labels = r["metrics"]["cta_labels"]
    assert {"anything", "get started", "01712 345678", "send"} <= set(labels)
    assert "about us" not in labels


def test_cta_below_fold_with_small_fold():
    html = "<body><h1>Headline here now</h1><p>" + "word " * 200 + "</p><button>Get my quote</button></body>"
    assert "cta.above_fold" in checks(audit(html, fold_chars=100)["findings"])
    assert "cta.above_fold" not in checks(audit(html, fold_chars=5000)["findings"])


def test_form_privacy_link_required():
    html = (
        "<body><h1>Get a quote in 1 day</h1><p>Rated 4.9 out of 5</p><p>Money-back guarantee</p>"
        '<form><input name="email" type="email"><button>Get quote</button></form></body>'
    )
    assert "trust.privacy" in checks(audit(html)["findings"])


def test_long_page_single_cta():
    html = "<body><h1>Grow sales in 30 days</h1><button>Start</button><p>" + "text " * 1200 + "</p></body>"
    assert "cta.not_repeated" in checks(audit(html)["findings"])


def test_too_many_scripts_and_local_weight(tmp_path):
    (tmp_path / "big.jpg").write_bytes(b"0" * 3_100_000)
    scripts = "".join(f'<script src="https://cdn{i}.example.com/a.js" async></script>' for i in range(16))
    html = (
        f'<head>{scripts}</head><body><h1>Hello there friend</h1><img src="big.jpg" width="1" height="1" alt=""></body>'
    )
    r = audit(html, base_dir=tmp_path)
    found = checks(r["findings"])
    assert "weight.scripts" in found and "weight.total" in found
    assert r["metrics"]["local_asset_bytes"] == 3_100_000


def test_inline_js_and_html_size():
    html = "<body><h1>A b c</h1><script>" + "x" * 120_000 + "</script>" + "<p>y</p>" * 40_000 + "</body>"
    found = checks(audit(html)["findings"])
    assert "weight.inline_js" in found and "weight.html" in found


def test_noindex_is_info():
    html = '<head><meta name="robots" content="noindex, nofollow"></head><body></body>'
    f = [x for x in audit(html)["findings"] if x["check"] == "meta.noindex"]
    assert f and f[0]["severity"] == "info"


def test_unclosed_tags_do_not_crash():
    r = audit("<body><h1>Unclosed <a href='/x' class='btn'>Get it")
    assert r["metrics"]["h1"] and r["metrics"]["cta_count"] == 1


def test_local_size_ignores_remote(tmp_path):
    assert m.local_size("https://example.com/a.js", tmp_path) is None
    assert m.local_size("", tmp_path) is None
    (tmp_path / "a.js").write_text("12345")
    assert m.local_size("a.js", tmp_path) == 5
    assert m.local_size("/a.js", tmp_path) == 5


def test_cli_text_and_exit_codes():
    good = run_script(SKILL, SCRIPT, str(PAGES / "good-landing.html"))
    assert good.returncode == 0 and "Score 100/100" in good.stdout
    bad = run_script(SKILL, SCRIPT, str(PAGES / "bad-landing.html"))
    assert bad.returncode == 1 and "cta.above_fold" in bad.stdout
    never = run_script(SKILL, SCRIPT, str(PAGES / "bad-landing.html"), "--fail-on", "never")
    assert never.returncode == 0


@pytest.mark.parametrize("level,code", [("high", 0), ("low", 1)])
def test_cli_fail_on(level, code):
    html = (
        '<html><head><title>A long enough title for this page</title><meta name="description" content="'
        + "d" * 130
        + '"><meta name="viewport" content="width=device-width"></head><body><h1>Get paid in 2 days</h1><button>Get paid</button><p>Rated 4.9 out of 5</p><p>money-back guarantee</p></body></html>'
    )
    r = run_script(SKILL, SCRIPT, "-", "--fail-on", level, stdin=html)
    assert r.returncode == code, r.stdout


def test_cli_json_and_errors(tmp_path):
    r = run_script(SKILL, SCRIPT, str(PAGES / "bad-landing.html"), "--json")
    data = json.loads(r.stdout)
    assert data["file"].endswith("bad-landing.html") and data["metrics"]["cta_count"] == 8
    missing = run_script(SKILL, SCRIPT, str(tmp_path / "nope.html"))
    assert missing.returncode == 2 and "error" in missing.stderr
    assert run_script(SKILL, SCRIPT, "--help").returncode == 0
