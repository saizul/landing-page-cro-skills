import json

from conftest import PAGES, checks, load_script, page, run_script

SKILL = "page-speed-for-conversions"
SCRIPT = "asset_summary.py"
m = load_script(SKILL, SCRIPT)


def test_good_page():
    r = m.summarise(page("good-landing.html"), "example.com", PAGES)
    assert checks(r["findings"]) == {"lcp.srcset"}
    s = r["summary"]
    assert s["scripts_by_category"] == {"analytics": 1, "first-party": 1}
    assert s["lcp_candidate"] == "img/hero.webp"
    assert s["scripts_blocking_in_head"] == 0


def test_heavy_page():
    r = m.summarise(page("heavy-page.html"), "example.com")
    found = checks(r["findings"])
    assert {
        "script.blocking",
        "script.anti_flicker",
        "script.third_party_count",
        "script.duplicate_heatmap",
        "script.chat_eager",
        "css.blocking_count",
        "font.display",
        "font.face_display",
        "font.preconnect",
        "font.preload_count",
        "hints.preconnect_count",
        "lcp.lazy",
        "lcp.priority",
        "lcp.format",
        "img.dimensions",
        "img.lazy_below_fold",
        "iframe.eager",
    } <= found
    s = r["summary"]
    assert s["scripts_by_category"]["heatmap"] == 2
    assert s["scripts_by_category"]["ads"] == 4
    assert s["stylesheets_blocking"] == 4  # print stylesheet does not block
    blocking = [f for f in r["findings"] if f["check"] == "script.blocking"]
    sev = {f["message"].split(": ")[1].split(" ")[0]: f["severity"] for f in blocking}
    assert sev["https://cdn.optimizely.com/js/123.js"] == "high"
    assert sev["/js/app.js"] == "medium"
    assert all(sc["mode"] != "data" for sc in r["scripts"])  # ld+json excluded


def test_categories():
    assert m.category("https://www.googletagmanager.com/gtm.js?id=X", "") == "tag-manager"
    assert m.category("https://www.googletagmanager.com/gtag/js?id=G", "") == "analytics"
    assert m.category("//static.hotjar.com/c/h.js", "") == "heatmap"
    assert m.category("https://embed.tawk.to/abc", "") == "chat"
    assert m.category("https://consent.cookiebot.com/uc.js", "") == "consent"
    assert m.category("https://cdn.example.com/x.js", "example.com") == "first-party"
    assert m.category("/js/a.js", "") == "first-party"
    assert m.category("https://cdn.random.net/x.js", "") == "third-party"


def test_preloaded_lcp_and_modern_picture():
    html = (
        '<head><link rel="preload" as="image" href="/b.jpg" fetchpriority="high"></head><body>'
        '<img src="/logo.png" width="10" height="10" alt="">'
        '<picture><source type="image/avif" srcset="/b.avif"><img src="/b.jpg" width="1" height="1" srcset="/b.jpg 1x"></picture>'
        "</body>"
    )
    r = m.summarise(html)
    assert r["summary"]["lcp_candidate"] == "/b.jpg"
    assert checks(r["findings"]) == set()


def test_data_src_lazy_hero_and_large_file(tmp_path):
    (tmp_path / "hero.jpg").write_bytes(b"0" * 600_000)
    html = '<body><img data-src="hero.jpg" class="lazyload"><img src="hero.jpg" width="1" height="1"></body>'
    r = m.summarise(html, base=tmp_path)
    found = checks(r["findings"])
    assert "lcp.lazy" in found and "img.large_files" in found
    html2 = '<body><img src="hero.jpg" width="1" height="1" fetchpriority="high" srcset="hero.jpg 1x"></body>'
    found2 = checks(m.summarise(html2, base=tmp_path)["findings"])
    assert "lcp.size" in found2


def test_lazy_iframe_ok_and_inline_size():
    html = (
        '<body><iframe src="https://www.youtube.com/embed/x" loading="lazy"></iframe><script>'
        + "x" * 60_000
        + "</script></body>"
    )
    found = checks(m.summarise(html)["findings"])
    assert "iframe.eager" not in found and "script.inline_size" in found


def test_google_fonts_with_swap_ok():
    html = (
        '<head><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
        '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter&display=swap"></head>'
    )
    assert checks(m.summarise(html)["findings"]) == set()


def test_www_site_host_and_local_size(tmp_path):
    r = m.summarise('<head><script src="https://example.com/a.js" defer></script></head>', "www.example.com")
    assert r["scripts"][0]["category"] == "first-party"
    assert m.local_size("data:image/png;base64,xx", tmp_path) is None


def test_cli():
    good = run_script(SKILL, SCRIPT, str(PAGES / "good-landing.html"), "--site-host", "example.com")
    assert good.returncode == 0 and "likely LCP: img/hero.webp" in good.stdout
    heavy = run_script(SKILL, SCRIPT, str(PAGES / "heavy-page.html"), "--json")
    data = json.loads(heavy.stdout)
    assert heavy.returncode == 1 and data["summary"]["iframes"] == 1
    assert run_script(SKILL, SCRIPT, str(PAGES / "heavy-page.html"), "--fail-on", "never").returncode == 0
    assert run_script(SKILL, SCRIPT, str(PAGES / "good-landing.html"), "--fail-on", "info").returncode == 1
    assert run_script(SKILL, SCRIPT, "/nonexistent.html").returncode == 2
