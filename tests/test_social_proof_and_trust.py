import json

from conftest import PAGES, checks, load_script, page, run_script

SKILL = "social-proof-and-trust"
SCRIPT = "proof_inventory.py"
m = load_script(SKILL, SCRIPT)


def test_good_page():
    r = m.inventory(page("good-landing.html"))
    assert r["findings"] == [] and r["score"] == 100
    assert len(r["testimonials"]) == 2
    t0 = r["testimonials"][0]
    assert t0["named"] and t0["photo"] and t0["specific"] and t0["role_or_company"]
    assert r["aggregate_rating"] == "4.9"
    assert "212 reviews" in r["review_counts"]
    assert r["customer_counts"] and "money-back" in r["guarantees"]
    assert r["contact"]["tel"] == 1 and r["contact"]["address"] is True
    assert "privacy" in r["policies"]


def test_bad_page():
    r = m.inventory(page("bad-landing.html"))
    assert {
        "testimonials.missing",
        "proof.no_numbers",
        "contact.missing",
        "policy.privacy",
        "risk.no_guarantee",
    } <= checks(r["findings"])
    assert r["score"] < 50


def test_weak_testimonials():
    html = (
        '<div class="testimonial"><p>Great service, really happy with it all</p></div>'
        '<div class="testimonial"><p>Nice!</p><p>Okay then</p></div>'
        '<p>5 stars</p><a href="https://wa.me/8801712345678">WhatsApp</a><a href="/privacy">Privacy</a>'
    )
    r = m.inventory(html)
    found = checks(r["findings"])
    assert {
        "testimonials.anonymous",
        "testimonials.no_photos",
        "testimonials.not_specific",
        "testimonials.short",
        "rating.no_count",
    } <= found
    assert r["contact"]["whatsapp"] == 1


def test_container_class_not_a_testimonial():
    html = (
        '<section class="testimonials"><blockquote>Saved us 10 hours a week. - Rina Akter, CEO</blockquote></section>'
    )
    r = m.inventory(html)
    assert len(r["testimonials"]) == 1 and r["testimonials"][0]["named"]


def test_nested_blocks_and_attribution_tag():
    html = (
        '<div class="review-card"><div><p>Delivered in 3 days, exactly as promised.</p></div>'
        '<div class="author">Karim Uddin</div></div>'
    )
    t = m.inventory(html)["testimonials"]
    assert len(t) == 1 and t[0]["named"] and t[0]["specific"]


def test_logos_widgets_badges_schema():
    html = (
        '<div class="client-logos"><img src="a.svg" alt="Alpha"><img src="b.svg" alt="Beta"></div>'
        '<div class="trustpilot-widget"></div>'
        '<img src="ssl.png" alt="SSL secure badge">'
        '<script type="application/ld+json">[{"@type":"Organization","address":{"@type":"PostalAddress"}},'
        '{"@type":"Review"}]</script><script type="application/ld+json">{broken</script>'
        "<p>Featured in The Daily Example. ISO 9001 certified.</p>"
    )
    r = m.inventory(html)
    assert r["logos"] == ["Alpha", "Beta"]
    assert "trustpilot" in r["widgets"]
    assert r["badges"] == ["SSL secure badge"]
    assert {"Review", "PostalAddress"} <= set(r["schema_types"])
    assert r["contact"]["address"] is True
    assert "testimonials.missing" not in checks(r["findings"])
    assert "logos.few" in checks(r["findings"])
    assert r["press"] and r["certifications"]


def test_cli():
    good = run_script(SKILL, SCRIPT, str(PAGES / "good-landing.html"))
    assert good.returncode == 0 and "score 100/100" in good.stdout
    bad = run_script(SKILL, SCRIPT, str(PAGES / "bad-landing.html"), "--json")
    assert bad.returncode == 1 and json.loads(bad.stdout)["testimonials"] == []
    assert run_script(SKILL, SCRIPT, str(PAGES / "bad-landing.html"), "--fail-on", "never").returncode == 0
    med = run_script(
        SKILL, SCRIPT, "-", "--fail-on", "medium", stdin="<blockquote>Fine work overall here - Ana</blockquote>"
    )
    assert med.returncode == 1
    assert run_script(SKILL, SCRIPT, "/nonexistent.html").returncode == 2
