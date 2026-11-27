import json

import pytest

from conftest import PAGES, load_script, page, run_script

SKILL = "lead-form-review"
SCRIPT = "form_review.py"
m = load_script(SKILL, SCRIPT)


def review(html, countries=("BD",), **kw):
    return m.review(html, list(countries), **kw)


def found(r, form=None):
    return {(f["check"]) for f in r["findings"] if form is None or f["form"] == form}


def test_good_form_only_info():
    r = review(page("good-landing.html"))
    assert [f["severity"] for f in r["findings"]] == ["info"]  # formatted numbers rejected by strict pattern
    form = r["forms"][0]
    assert [f["label"] for f in form["fields"]] == ["Full name", "Work email", "Phone (optional)"]
    assert form["submit_text"] == "Get my free quote"


def test_bad_form():
    r = review(page("bad-landing.html"))
    f = found(r)
    assert {
        "fields.count",
        "fields.optional_unmarked",
        "label.placeholder_only",
        "label.missing",
        "autocomplete.missing",
        "type.email",
        "phone.rejects_valid",
        "submit.generic",
        "privacy.note",
    } <= f
    first = next(x for x in r["forms"][0]["fields"] if x["name"] == "first")
    assert m.field_kind(first) == "name"


def test_lead_forms_fixture():
    r = review(page("lead-forms.html"))
    cb = found(r, "callback")
    assert {
        "autocomplete.off",
        "phone.type_number",
        "fields.confirm_email",
        "method.get",
        "captcha.visible",
        "submit.generic",
        "privacy.note",
    } <= cb
    labels = {f["name"]: f["label"] for f in r["forms"][0]["fields"]}
    assert labels["fullname"] == "Your name"  # wrapping label
    assert labels["mobile"] == "Mobile number"  # aria-labelledby
    wa = found(r, "whatsapp")
    assert {"phone.rejects_valid", "select.long"} <= wa
    assert "privacy.note" not in wa  # note right after the form
    assert "submit.generic" not in wa  # aria-label on icon button
    msg = next(f["message"] for f in r["findings"] if f["form"] == "whatsapp" and f["check"] == "phone.rejects_valid")
    assert "+8801712345678" in msg and "maxlength=11" in msg and "pattern" in msg
    broken = found(r, "broken")
    assert {"phone.pattern_invalid", "submit.missing", "fields.none_required"} <= broken
    assert not found(r, "tracking")  # hidden-only form ignored


def test_field_count_thresholds():
    fields = "".join(f'<label for="f{i}">Field {i}</label><input id="f{i}" name="f{i}" required>' for i in range(10))
    html = f'<form method="post"><p>No spam.</p>{fields}<button>Get my plan</button></form>'
    high = [f for f in review(html)["findings"] if f["check"] == "fields.count"]
    assert high[0]["severity"] == "high"
    med = [f for f in review(html, max_fields=8)["findings"] if f["check"] == "fields.count"]
    assert med[0]["severity"] == "medium"


@pytest.mark.parametrize(
    "pattern,ok",
    [
        (r"^(\+?880|0)1[3-9]\d{8}$", True),
        (r"(\+?880|0)1[3-9]\d{8}", True),  # implicit anchors
        (r"\d{10}", False),
        (r"01[3-9]\d{8}", False),  # rejects +880
        (r"\+?[0-9\s-]{10,16}", True),
    ],
)
def test_bd_phone_patterns(pattern, ok):
    results = m.check_phone_pattern(pattern, "", ["BD"])
    must = [r for r in results if r["must_accept"]]
    assert all(r["accepted"] for r in must) is ok


def test_pattern_is_anchored():
    rx = m.html_pattern_to_regex(r"\d{3}")
    assert rx.match("123") and not rx.match("1234")


def test_maxlength_blocks_plus880():
    results = m.check_phone_pattern(None, "11", ["BD"])
    plus = next(r for r in results if r["sample"] == "+8801712345678")
    assert not plus["accepted"] and plus["reason"] == "maxlength=11"
    local = next(r for r in results if r["sample"] == "01712345678")
    assert local["accepted"]


def test_intl_and_us_samples():
    intl = m.check_phone_pattern(r"^(\+?880|0)1[3-9]\d{8}$", "", ["INTL"])
    assert not all(r["accepted"] for r in intl if r["must_accept"])
    us = m.check_phone_pattern(r"\d{10}", "", ["US"])
    assert all(r["accepted"] for r in us if r["must_accept"])


def test_kind_detection():
    base = {"type": "text", "name": "", "id": "", "autocomplete": "", "label": "", "placeholder": ""}
    assert m.field_kind({**base, "type": "email"}) == "email"
    assert m.field_kind({**base, "name": "whatsapp_no"}) == "phone"
    assert m.field_kind({**base, "label": "Company name"}) == "company"
    assert m.field_kind({**base, "name": "city"}) == "address"
    assert m.field_kind({**base, "name": "budget"}) == "other"


def test_optional_marked_and_bangla_privacy():
    html = (
        '<form method="post"><label for="n">Name</label><input id="n" name="name" autocomplete="name" required>'
        '<label for="e">Email (optional)</label><input id="e" name="email" type="email" autocomplete="email">'
        "<button>Get my quote</button><p>গোপনীয়তা</p></form>"
    )
    assert found(review(html)) == set()


def test_cli_phone_pattern_mode():
    ok = run_script(SKILL, SCRIPT, "--phone-pattern", r"^(\+?880|0)1[3-9]\d{8}$")
    assert ok.returncode == 0 and "REJECTED" in ok.stdout  # formatted samples
    bad = run_script(SKILL, SCRIPT, "--phone-pattern", r"\d{10}", "--json")
    assert bad.returncode == 1 and json.loads(bad.stdout)["ok"] is False
    invalid = run_script(SKILL, SCRIPT, "--phone-pattern", "(+880")
    assert invalid.returncode == 2


def test_cli_exit_codes():
    good = run_script(SKILL, SCRIPT, str(PAGES / "good-landing.html"))
    assert good.returncode == 0 and "quote-form" in good.stdout
    assert run_script(SKILL, SCRIPT, str(PAGES / "good-landing.html"), "--fail-on", "info").returncode == 1
    bad = run_script(SKILL, SCRIPT, str(PAGES / "bad-landing.html"), "--json")
    assert bad.returncode == 1 and json.loads(bad.stdout)["forms"][0]["submit_text"] == "Submit"
    assert run_script(SKILL, SCRIPT, str(PAGES / "bad-landing.html"), "--fail-on", "never").returncode == 0
    assert run_script(SKILL, SCRIPT, "--countries", "XX", str(PAGES / "good-landing.html")).returncode == 2
    assert run_script(SKILL, SCRIPT).returncode == 2
    assert run_script(SKILL, SCRIPT, "/nonexistent.html").returncode == 2
    none = run_script(SKILL, SCRIPT, "-", stdin="<p>no forms</p>")
    assert none.returncode == 0 and "No forms found." in none.stdout
