#!/usr/bin/env python3
"""Inventory the social proof and trust signals on a saved page and grade them.

Finds and evaluates:
  * testimonials (<blockquote> or elements whose class/id says testimonial,
    review or quote): attribution (name, role/company), photo, a specific
    result (a number), length
  * ratings and review counts in text, schema.org AggregateRating/Review,
    review widgets (Trustpilot, Google reviews, G2, Capterra embeds)
  * client/partner logos, customer counts, "as seen in" press mentions
  * guarantees and risk reversal, security and certification badges
  * contact details (phone, WhatsApp, email, <address>/PostalAddress) and
    policy links (privacy, terms, refund)

Read-only and offline. Exit codes: 0 = no findings at or above --fail-on,
1 = findings, 2 = error.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

SEVERITIES = ["info", "low", "medium", "high"]
BLOCK_RE = re.compile(r"testimonial|review|feedback", re.I)
AUTHOR_CLASS_RE = re.compile(r"author|name|cite|attribution|person|client", re.I)
LOGO_SECTION_RE = re.compile(r"logos?\b|clients|partners|brands|customers|featured|press", re.I)
WIDGET_RE = re.compile(
    r"trustpilot|elfsight|google.*review|reviews\.io|yotpo|judge\.me|g2crowd|capterra|"
    r"trustindex|birdeye|feefo|okendo|stamped",
    re.I,
)
COUNT_RE = re.compile(
    r"\b\d[\d,.]*\s*(\+|k\+?|m\+?)?\s*(happy\s+|satisfied\s+)?(customers|clients|users|businesses|"
    r"companies|teams|students|patients|members|downloads|orders|projects|installs)\b",
    re.I,
)
RATING_RE = re.compile(r"\b([1-5](\.\d)?)\s*(/\s*5|out of 5|stars?)\b|rated\s+([1-5](\.\d)?)|★{3,}", re.I)
REVIEW_COUNT_RE = re.compile(r"\b\d[\d,.]*\+?\s*(reviews|ratings|testimonials)\b", re.I)
PRESS_RE = re.compile(r"\b(as seen (in|on)|featured (in|on)|in the press|trusted by|used by|backed by)\b", re.I)
GUARANTEE_RE = re.compile(
    r"\b(money[- ]back|\d+[- ]day (guarantee|refund|trial)|guarantee[d]?|full refund|"
    r"risk[- ]free|no questions asked|cancel any ?time|no contract|free trial|"
    r"no credit card)\b",
    re.I,
)
SECURITY_RE = re.compile(r"\b(secure (checkout|payment)|ssl|256-bit|encrypted|pci|verified by|norton|mcafee)\b", re.I)
CERT_RE = re.compile(r"\b(certified|accredited|licensed|iso ?\d{4,5}|gdpr|hipaa|soc ?2|award|partner)\b", re.I)
BADGE_ALT_RE = re.compile(r"badge|certif|secure|trust|award|verified|guarantee|ssl|partner|accredit", re.I)
ROLE_RE = re.compile(
    r"\b(ceo|cto|coo|founder|co-founder|owner|director|manager|head of|lead|vp|marketing|"
    r"engineer|consultant|doctor|dr\.|parent|student|at\s+[A-Z])",
    re.I,
)
DASH_NAME_RE = re.compile(r"[-–—]\s*[A-Z][a-z]+(\s+[A-Z][a-z.]+)?")


class ProofParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.text: list[str] = []
        self.blocks: list[dict] = []
        self._block: dict | None = None
        self._depth = 0
        self._skip = 0
        self._logo_section: list[str] = []
        self.logos: list[str] = []
        self.badges: list[str] = []
        self.links: dict[str, int] = {"tel": 0, "whatsapp": 0, "mailto": 0}
        self.policies: set[str] = set()
        self.address_tag = False
        self.widgets: set[str] = set()
        self.schema: list[str] = []
        self._ld = False
        self._ld_buf: list[str] = []
        self._author = 0

    def handle_starttag(self, tag, attrs_list):
        a = {k.lower(): (v or "") for k, v in attrs_list}
        cls = f"{a.get('class', '')} {a.get('id', '')}"
        if tag in ("script", "style", "template", "noscript"):
            self._skip += 1
            if tag == "script":
                if a.get("type", "").lower() == "application/ld+json":
                    self._ld, self._ld_buf = True, []
                m = WIDGET_RE.search(a.get("src", ""))
                if m:
                    self.widgets.add(m.group(0).lower())
        m = WIDGET_RE.search(cls + " " + a.get("src", "") if tag in ("div", "iframe", "section") else "")
        if m:
            self.widgets.add(m.group(0).lower())
        if self._block is not None:
            if tag == self._block["tag"]:
                self._depth += 1
            if tag == "img":
                self._block["photo"] = True
            if tag == "cite" or AUTHOR_CLASS_RE.search(cls):
                self._block["attribution_tag"] = True
                self._author += 1 if tag not in ("img", "br") else 0
        elif tag == "blockquote" or (
            tag in ("div", "li", "article", "figure", "section")
            and BLOCK_RE.search(cls)
            and not re.search(r"testimonials|reviews\b", cls, re.I)
        ):
            self._block = {"tag": tag, "text": [], "photo": False, "attribution_tag": False}
            self._depth = 1
        opens_logo_section = tag in ("section", "div", "ul") and bool(LOGO_SECTION_RE.search(cls))
        nested_same_tag = bool(self._logo_section) and tag == self._logo_section[-1]
        if opens_logo_section or nested_same_tag:
            self._logo_section.append(tag)
        if tag == "img":
            alt = a.get("alt", "")
            src = a.get("src", "")
            if self._block is None and (self._logo_section or re.search(r"\blogo\b", f"{alt} {src}", re.I)):
                self.logos.append(alt or src)
            if BADGE_ALT_RE.search(f"{alt} {src}"):
                self.badges.append(alt or src)
        if tag == "a":
            href = a.get("href", "")
            low = href.lower()
            if low.startswith("tel:"):
                self.links["tel"] += 1
            elif "wa.me/" in low or "whatsapp.com/" in low:
                self.links["whatsapp"] += 1
            elif low.startswith("mailto:"):
                self.links["mailto"] += 1
            for pol in ("privacy", "terms", "refund", "returns", "cookie"):
                if pol in low:
                    self.policies.add(pol)
        if tag == "address":
            self.address_tag = True

    def handle_startendtag(self, tag, attrs_list):
        self.handle_starttag(tag, attrs_list)

    def handle_endtag(self, tag):
        if tag in ("script", "style", "template", "noscript") and self._skip:
            self._skip -= 1
            if tag == "script" and self._ld:
                self.schema.append("".join(self._ld_buf))
                self._ld = False
        if self._block is not None and tag == self._block["tag"]:
            self._depth -= 1
            if self._depth == 0:
                self.blocks.append(self._block)
                self._block = None
        if self._logo_section and tag == self._logo_section[-1]:
            self._logo_section.pop()

    def handle_data(self, data):
        if self._ld:
            self._ld_buf.append(data)
        if self._skip:
            return
        clean = " ".join(data.split())
        if not clean:
            return
        self.text.append(clean)
        if self._block is not None:
            self._block["text"].append(clean)

    def close(self):
        super().close()
        if self._block is not None:
            self.blocks.append(self._block)
            self._block = None


def add(f, check, severity, message, fix=""):
    f.append({"check": check, "severity": severity, "message": message, "fix": fix})


def grade_testimonial(block: dict) -> dict:
    text = " ".join(block["text"])
    words = len(text.split())
    named = block["attribution_tag"] or bool(DASH_NAME_RE.search(text))
    return {
        "excerpt": text[:90] + ("..." if len(text) > 90 else ""),
        "words": words,
        "named": named,
        "role_or_company": bool(ROLE_RE.search(text)) or ("," in text and named),
        "photo": block["photo"],
        "specific": bool(re.search(r"\d", text)),
    }


def inventory(html: str) -> dict:  # noqa: PLR0912
    p = ProofParser()
    p.feed(html)
    p.close()
    text = " ".join(p.text)
    f: list[dict] = []
    testimonials = [grade_testimonial(b) for b in p.blocks if len(" ".join(b["text"]).split()) >= 4]
    schema_types: list[str] = []
    rating_value = None
    for raw in p.schema:
        try:
            data = json.loads(raw)
        except ValueError:
            continue
        stack = [data]
        while stack:
            cur = stack.pop()
            if isinstance(cur, dict):
                t = cur.get("@type")
                if isinstance(t, str):
                    schema_types.append(t)
                    if t == "AggregateRating":
                        rating_value = cur.get("ratingValue")
                stack.extend(cur.values())
            elif isinstance(cur, list):
                stack.extend(cur)
    ratings = [m.group(0) for m in RATING_RE.finditer(text)]
    review_counts = [m.group(0) for m in REVIEW_COUNT_RE.finditer(text)]
    counts = [m.group(0) for m in COUNT_RE.finditer(text)]
    press = sorted({m.group(0).lower() for m in PRESS_RE.finditer(text)})
    guarantees = sorted({m.group(0).lower() for m in GUARANTEE_RE.finditer(text)})
    security = sorted({m.group(0).lower() for m in SECURITY_RE.finditer(text)})
    certs = sorted({m.group(0).lower() for m in CERT_RE.finditer(text)})
    has_address = (
        p.address_tag
        or "PostalAddress" in schema_types
        or bool(
            re.search(
                r"\b\d+[\w/-]*\s+(\w+\s+){0,3}(road|street|st\.|avenue|ave\.|lane|rd\.?)\b|"
                r"\b(house|floor|suite|level|plot)\s*(no\.?\s*)?\d",
                text,
                re.I,
            )
        )
    )
    contact = {**p.links, "address": has_address}

    if not testimonials and not p.widgets and "Review" not in schema_types:
        add(
            f,
            "testimonials.missing",
            "high",
            "no testimonials or reviews found",
            "add 2-3 testimonials with full name, role/company, photo and a specific result",
        )
    else:
        anon = [t for t in testimonials if not t["named"]]
        if anon:
            add(
                f,
                "testimonials.anonymous",
                "medium",
                f"{len(anon)} testimonial(s) without a name",
                "add the full name and role/company (with permission); anonymous quotes read as fake",
            )
        nophoto = [t for t in testimonials if not t["photo"]]
        if testimonials and len(nophoto) == len(testimonials):
            add(f, "testimonials.no_photos", "low", "no testimonial has a photo", "add a real headshot or logo")
        vague = [t for t in testimonials if not t["specific"]]
        if testimonials and len(vague) == len(testimonials):
            add(
                f,
                "testimonials.not_specific",
                "low",
                "no testimonial mentions a specific result",
                "ask customers for the before/after: time saved, revenue, days to deliver",
            )
        short = [t for t in testimonials if t["words"] < 8]
        if short:
            add(
                f,
                "testimonials.short",
                "low",
                f"{len(short)} testimonial(s) under 8 words",
                "one concrete sentence beats 'Great service!'",
            )
    if ratings and not review_counts and rating_value is None:
        add(
            f,
            "rating.no_count",
            "low",
            f"rating shown without a review count ({ratings[0]})",
            "show the source and count: '4.8/5 from 212 Google reviews'",
        )
    if not (ratings or review_counts or counts or p.logos or press or p.widgets):
        add(
            f,
            "proof.no_numbers",
            "medium",
            "no ratings, customer counts, logos or press mentions",
            "add one number (customers served, years, projects) and a logo strip",
        )
    elif 0 < len(p.logos) < 3:
        add(f, "logos.few", "info", f"only {len(p.logos)} logo(s)", "a strip of 4-6 recognisable logos works best")
    if not guarantees:
        add(
            f,
            "risk.no_guarantee",
            "low",
            "no guarantee or risk reversal",
            "state what happens if it does not work: refund, redo, free cancellation",
        )
    if not (p.links["tel"] or p.links["whatsapp"] or p.links["mailto"]):
        add(
            f,
            "contact.missing",
            "medium",
            "no phone, WhatsApp or email link",
            "add a click-to-call or WhatsApp link; real contact details raise trust for services",
        )
    if not has_address:
        add(f, "contact.no_address", "info", "no physical address found", "local services: show the address")
    if "privacy" not in p.policies:
        add(f, "policy.privacy", "medium", "no privacy policy link", "link it in the footer and next to forms")
    weights = {"high": 25, "medium": 10, "low": 4, "info": 0}
    return {
        "score": max(0, 100 - sum(weights[x["severity"]] for x in f)),
        "testimonials": testimonials,
        "ratings": ratings[:5],
        "review_counts": review_counts[:5],
        "aggregate_rating": rating_value,
        "customer_counts": counts[:5],
        "logos": p.logos,
        "press": press,
        "widgets": sorted(p.widgets),
        "schema_types": sorted(set(schema_types)),
        "guarantees": guarantees,
        "security": security,
        "certifications": certs,
        "badges": p.badges,
        "contact": contact,
        "policies": sorted(p.policies),
        "findings": sorted(f, key=lambda x: -SEVERITIES.index(x["severity"])),
    }


def format_text(path: str, r: dict) -> str:
    def show(xs):
        return ", ".join(str(x) for x in xs) if xs else "-"

    c = r["contact"]
    lines = [
        f"Social proof and trust: {path}  (score {r['score']}/100)",
        f"Testimonials: {len(r['testimonials'])}",
    ]
    for t in r["testimonials"]:
        marks = [k for k in ("named", "role_or_company", "photo", "specific") if t[k]]
        lines.append(f"  - {t['excerpt']!r} [{', '.join(marks) or 'no attribution'}]")
    lines += [
        f"Ratings: {show(r['ratings'])}; review counts: {show(r['review_counts'])}; "
        f"schema rating: {r['aggregate_rating'] or '-'}; widgets: {show(r['widgets'])}",
        f"Customer counts: {show(r['customer_counts'])}; press: {show(r['press'])}; logos: {len(r['logos'])}",
        f"Guarantees: {show(r['guarantees'])}; security: {show(r['security'])}; certifications: "
        f"{show(r['certifications'])}; badges: {len(r['badges'])}",
        f"Contact: tel {c['tel']}, WhatsApp {c['whatsapp']}, email {c['mailto']}, address "
        f"{'yes' if c['address'] else 'no'}; policies: {show(r['policies'])}",
        "",
    ]
    for x in r["findings"]:
        lines.append(f"{x['severity'].upper():6} {x['check']}: {x['message']}")
        if x["fix"]:
            lines.append(f"       -> {x['fix']}")
    if not r["findings"]:
        lines.append("No findings.")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Inventory social proof and trust signals on a saved HTML page.")
    ap.add_argument("path", help="saved HTML file, or - for stdin")
    ap.add_argument(
        "--fail-on",
        choices=[*SEVERITIES, "never"],
        default="high",
        help="exit 1 when a finding has at least this severity (default high)",
    )
    ap.add_argument("--json", action="store_true", help="print JSON")
    args = ap.parse_args(argv)
    try:
        html = sys.stdin.read() if args.path == "-" else Path(args.path).read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    r = inventory(html)
    print(json.dumps({"file": args.path, **r}, indent=2) if args.json else format_text(args.path, r))
    if args.fail_on == "never":
        return 0
    t = SEVERITIES.index(args.fail_on)
    return 1 if any(SEVERITIES.index(x["severity"]) >= t for x in r["findings"]) else 0


if __name__ == "__main__":
    sys.exit(main())
