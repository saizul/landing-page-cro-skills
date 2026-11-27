import json

from conftest import PAGES, load_script, page, run_script

SKILL = "cta-optimization"
SCRIPT = "list_ctas.py"
m = load_script(SKILL, SCRIPT)


def by_text(result):
    return {i["text"]: i for i in result["items"]}


def test_good_page_has_no_flags():
    r = m.analyse(page("good-landing.html"))
    assert r["flagged"] == 0
    items = by_text(r)
    assert items["Get my free quote"]["cta"] is True
    assert items["Call +880 1712-345678"]["cta"] is True  # tel: link counts as CTA
    assert items["hello@example.com"]["nav"] is True  # footer


def test_bad_page_flags():
    r = m.analyse(page("bad-landing.html"))
    items = by_text(r)
    assert "vague" in items["Learn more"]["flags"]
    assert "vague" in items["Click here"]["flags"]
    assert "vague" in items["Read more"]["flags"]
    assert {"vague", "generic-submit"} <= set(items["Submit"]["flags"])
    empty = next(i for i in r["items"] if not i["text"])
    assert {"empty", "dead-link"} <= set(empty["flags"])
    assert items["Home"]["nav"] and items["Home"]["flags"] == []
    assert r["cta_count"] == 8


def test_label_sources():
    html = (
        '<a href="/a" aria-label="Open chat"><svg></svg></a>'
        '<a href="/b" title="Pricing page"></a>'
        '<a href="/c"><img src="x.png" alt="Download the guide"></a>'
        '<button type="button">Open menu</button>'
        '<input type="submit">'
        '<input type="image" alt="Send request" src="b.png">'
    )
    texts = [i["text"] for i in m.analyse(html)["items"]]
    assert texts == ["Open chat", "Pricing page", "Download the guide", "Open menu", "Submit", "Send request"]


def test_long_and_same_label():
    html = (
        '<a class="btn" href="/a">Get started</a>'
        '<a class="btn" href="/b">Get started</a>'
        '<a class="btn" href="/a#top">Book a call</a><a class="btn" href="/a">Book a call</a>'
        "<button>Click this button to download our complete free guide today</button>"
    )
    r = m.analyse(html, max_words=6)
    starts = [i for i in r["items"] if i["text"] == "Get started"]
    assert all("same-label" in i["flags"] for i in starts)
    books = [i for i in r["items"] if i["text"] == "Book a call"]
    assert all("same-label" not in i["flags"] for i in books)  # same page, different anchor
    long = [i for i in r["items"] if i["text"].startswith("Click this")]
    assert "long" in long[0]["flags"]


def test_dead_link_variants():
    html = '<a class="btn" href="#">Get it</a><a role="button">Go now please</a><a href="#">plain anchor</a>'
    r = m.analyse(html)
    assert "dead-link" in r["items"][0]["flags"]
    assert "dead-link" in r["items"][1]["flags"]
    assert "dead-link" not in r["items"][2]["flags"]  # not a CTA


def test_scripts_ignored_and_unclosed():
    html = '<script>var a = "<a href=x>Click here</a>";</script><a class="btn" href="/x">Get my quote'
    r = m.analyse(html)
    assert [i["text"] for i in r["items"]] == ["Get my quote"]


def test_nav_footer_context_closes():
    html = '<nav><a href="/">More</a></nav><a href="/x">More</a><footer><a href="/p">Privacy</a></footer>'
    items = m.analyse(html)["items"]
    assert items[0]["nav"] and items[0]["flags"] == []
    assert not items[1]["nav"] and "vague" in items[1]["flags"]
    assert items[2]["nav"]


def test_cli_formats_and_exit_codes():
    good = run_script(SKILL, SCRIPT, str(PAGES / "good-landing.html"))
    assert good.returncode == 0 and "0 flagged" in good.stdout
    bad = run_script(SKILL, SCRIPT, str(PAGES / "bad-landing.html"), "--only-flagged")
    assert bad.returncode == 1 and "Fixes:" in bad.stdout and "Home" not in bad.stdout
    js = json.loads(run_script(SKILL, SCRIPT, str(PAGES / "bad-landing.html"), "--json", "--ctas-only").stdout)
    assert all(i["cta"] for i in js["items"]) and js["flagged"] == 5
    csv_out = run_script(SKILL, SCRIPT, str(PAGES / "bad-landing.html"), "--csv").stdout
    assert csv_out.splitlines()[0] == "index,tag,text,href,cta,nav,flags"
    assert run_script(SKILL, SCRIPT, "/nonexistent/x.html").returncode == 2
    assert run_script(SKILL, SCRIPT, "--help").returncode == 0
