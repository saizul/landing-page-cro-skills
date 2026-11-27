#!/usr/bin/env python3
"""Audit a saved landing page (HTML file) for conversion basics.

Checks: <title>, meta description, viewport, lang, noindex, H1 presence/count/
length, a call to action above the fold (heuristic: within the first
--fold-chars characters of visible text), number of CTAs, forms and their
visible field count, social proof markers (testimonials, ratings, customer
counts, logo strips, review schema), trust markers (guarantees, security,
privacy policy, contact details), page weight (HTML size, inline code, number
of scripts, stylesheets and images, plus local file sizes when they resolve),
images without dimensions or alt text.

Read-only and offline: it never fetches the page or its assets. Save the page
first (browser "Save page as" or `curl -o page.html URL`).

Exit codes: 0 = no findings at or above --fail-on, 1 = findings, 2 = error.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

SEVERITIES = ["info", "low", "medium", "high"]
SKIP_TEXT = {"script", "style", "noscript", "template", "svg", "head", "title"}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
CAPTURE = {"a", "button", "h1", "h2", "blockquote", "label", "form"}
CTA_CLASS_RE = re.compile(r"(^|[\s_-])(btn|button|cta)([\s_-]|$)", re.I)
CTA_TEXT_RE = re.compile(
    r"^(get|start|book|try|buy|order|call|request|download|sign ?up|join|contact|schedule|claim|reserve|"
    r"subscribe|register|apply|talk|chat|shop|grab|send|submit|see pricing|view pricing|get started|whatsapp)\b",
    re.I,
)
HIDDEN_INPUTS = {"hidden", "submit", "button", "reset", "image"}
PROOF_CLASS_RE = re.compile(r"testimonial|review|rating|stars?\b|case-stud|client|customer|logo|trustpilot|g2", re.I)
PROOF_TEXT_RES = [
    (
        "customer count",
        re.compile(
            r"\b\d[\d,.]*\s*(\+|k\+?|m\+?)?\s*(happy\s+)?(customers|clients|users|businesses|"
            r"companies|teams|students|patients|members|downloads|orders)\b",
            re.I,
        ),
    ),
    ("rating", re.compile(r"\b[1-5](\.\d)?\s*(/\s*5|out of 5|stars?)\b|★|rated\s+[1-5](\.\d)?", re.I)),
    ("review count", re.compile(r"\b\d[\d,.]*\+?\s*(reviews|ratings|testimonials)\b", re.I)),
    ("as seen in", re.compile(r"\b(as seen (in|on)|featured in|trusted by|used by)\b", re.I)),
]
TRUST_TEXT_RES = [
    ("guarantee", re.compile(r"\b(money[- ]back|guarantee[d]?|refund|risk[- ]free|no questions asked)\b", re.I)),
    ("security", re.compile(r"\b(secure (checkout|payment)|ssl|encrypted|pci|256-bit)\b", re.I)),
    ("certification", re.compile(r"\b(certified|accredited|licensed|iso \d{4,5}|gdpr|hipaa|soc ?2)\b", re.I)),
    ("no commitment", re.compile(r"\b(no credit card|cancel any ?time|no contract|free trial|no obligation)\b", re.I)),
]
TRUST_ALT_RE = re.compile(r"badge|certif|secure|trust|award|verified|guarantee|ssl|norton|mcafee", re.I)


def classes(attrs: dict) -> str:
    return f"{attrs.get('class') or ''} {attrs.get('id') or ''}"


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title = ""
        self._in_title = False
        self.meta: dict[str, str] = {}
        self.lang = ""
        self.canonical = ""
        self.text_parts: list[str] = []
        self.visible_chars = 0
        self._skip = 0
        self._stack: list[dict] = []
        self.h1: list[str] = []
        self.h2: list[str] = []
        self.ctas: list[dict] = []
        self.forms: list[dict] = []
        self._form: dict | None = None
        self.images: list[dict] = []
        self.scripts: list[dict] = []
        self.stylesheets: list[str] = []
        self.inline_script_bytes = 0
        self.inline_style_bytes = 0
        self._script: dict | None = None
        self._in_style = False
        self.blockquotes = 0
        self.proof_classes: set[str] = set()
        self.schema_types: set[str] = set()
        self.tel_links = 0
        self.whatsapp_links = 0
        self.mailto_links = 0
        self.privacy_link = False
        self.trust_images: list[str] = []
        self._in_body = False
        self._in_head = False

    # -- helpers --
    def _capture(self, tag: str, attrs: dict) -> None:
        self._stack.append({"tag": tag, "attrs": attrs, "text": [], "start": self.visible_chars, "alts": []})

    def _close(self, tag: str) -> dict | None:
        for i in range(len(self._stack) - 1, -1, -1):
            if self._stack[i]["tag"] == tag:
                item = self._stack.pop(i)
                self._finish(item)
                return item
        return None

    def _finish(self, item: dict) -> None:
        text = " ".join(" ".join(item["text"]).split())
        attrs = item["attrs"]
        tag = item["tag"]
        if tag == "h1":
            self.h1.append(text)
        elif tag == "h2":
            self.h2.append(text)
        elif tag == "blockquote":
            self.blockquotes += 1
        elif tag in ("a", "button"):
            label = text or attrs.get("aria-label") or attrs.get("title") or " ".join(item["alts"])
            href = attrs.get("href") or ""
            is_cta = (
                tag == "button"
                or attrs.get("role") == "button"
                or bool(CTA_CLASS_RE.search(attrs.get("class") or ""))
                or bool(CTA_TEXT_RE.match(label.strip()))
                or href.startswith(("tel:", "https://wa.me", "https://api.whatsapp.com"))
            )
            if tag == "a" and re.search(r"privacy", f"{href} {label}", re.I):
                self.privacy_link = True
            if is_cta and (tag == "a" or (attrs.get("type") or "submit").lower() != "reset"):
                self._add_cta(tag, label, href, item["start"])
        elif tag == "form" and self._form is not None:
            self.forms.append(self._form)
            self._form = None

    def _add_cta(self, tag: str, text: str, href: str, start: int) -> None:
        self.ctas.append({"tag": tag, "text": text, "href": href, "position": start})

    # -- parser callbacks --
    def handle_starttag(self, tag: str, attrs_list) -> None:
        attrs = {k.lower(): (v or "") for k, v in attrs_list}
        if tag == "html":
            self.lang = attrs.get("lang", "")
        elif tag == "head":
            self._in_head = True
        elif tag == "body":
            self._in_body = True
            self._in_head = False
        elif tag == "title":
            self._in_title = True
        elif tag == "meta":
            key = (attrs.get("name") or attrs.get("property") or "").lower()
            if key:
                self.meta[key] = attrs.get("content", "")
        elif tag == "link":
            rel = attrs.get("rel", "").lower()
            if "stylesheet" in rel:
                self.stylesheets.append(attrs.get("href", ""))
            if "canonical" in rel:
                self.canonical = attrs.get("href", "")
        elif tag == "script":
            stype = attrs.get("type", "").lower()
            self._script = {
                "src": attrs.get("src", ""),
                "async": "async" in attrs,
                "defer": "defer" in attrs or stype == "module",
                "in_head": not self._in_body,
                "type": stype,
                "body": [],
            }
        elif tag == "style":
            self._in_style = True
        elif tag == "img":
            alt = attrs.get("alt")
            self.images.append(
                {
                    "src": attrs.get("src") or attrs.get("data-src", ""),
                    "alt": alt,
                    "has_dimensions": bool(attrs.get("width") and attrs.get("height")),
                    "loading": attrs.get("loading", ""),
                    "position": self.visible_chars,
                }
            )
            if alt and TRUST_ALT_RE.search(alt):
                self.trust_images.append(alt)
            if alt is not None:
                for item in self._stack:
                    if item["tag"] in ("a", "button"):
                        item["alts"].append(alt)
        elif tag == "input":
            itype = (attrs.get("type") or "text").lower()
            if itype in ("submit", "button", "image"):
                self._add_cta("input", attrs.get("value") or attrs.get("alt") or "", "", self.visible_chars)
            if self._form is not None and itype not in HIDDEN_INPUTS:
                self._form["fields"] += 1
                if "required" in attrs:
                    self._form["required"] += 1
        elif tag in ("select", "textarea") and self._form is not None:
            self._form["fields"] += 1
            if "required" in attrs:
                self._form["required"] += 1

        if tag == "form":
            self._form = {
                "id": attrs.get("id") or attrs.get("name") or f"form-{len(self.forms) + 1}",
                "fields": 0,
                "required": 0,
                "position": self.visible_chars,
            }
        if tag == "a":
            href = attrs.get("href", "")
            if href.startswith("tel:"):
                self.tel_links += 1
            elif "wa.me/" in href or "whatsapp.com/" in href:
                self.whatsapp_links += 1
            elif href.startswith("mailto:"):
                self.mailto_links += 1
        m = PROOF_CLASS_RE.search(classes(attrs))
        if m and tag not in ("script", "link", "meta"):
            self.proof_classes.add(m.group(0).lower())
        if tag in SKIP_TEXT and tag != "head":
            self._skip += 1
        if tag in CAPTURE:
            self._capture(tag, attrs)

    def handle_startendtag(self, tag: str, attrs_list) -> None:
        self.handle_starttag(tag, attrs_list)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self._in_title = False
        elif tag == "head":
            self._in_head = False
        elif tag == "script" and self._script is not None:
            body = "".join(self._script.pop("body"))
            if not self._script["src"]:
                self.inline_script_bytes += len(body.encode())
                if self._script["type"] == "application/ld+json":
                    self.schema_types.update(re.findall(r'"@type"\s*:\s*"([A-Za-z]+)"', body))
            self.scripts.append(self._script)
            self._script = None
        elif tag == "style":
            self._in_style = False
        if tag in SKIP_TEXT and tag != "head" and self._skip:
            self._skip -= 1
        if tag in CAPTURE:
            self._close(tag)

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title += data
        if self._script is not None:
            self._script["body"].append(data)
            return
        if self._in_style:
            self.inline_style_bytes += len(data.encode())
            return
        if self._skip:
            return
        clean = " ".join(data.split())
        if not clean:
            return
        self.text_parts.append(clean)
        self.visible_chars += len(clean) + 1
        for item in self._stack:
            item["text"].append(clean)

    def close(self) -> None:
        super().close()
        while self._stack:
            self._finish(self._stack.pop())
        if self._form is not None:
            self.forms.append(self._form)
            self._form = None

    @property
    def text(self) -> str:
        return " ".join(self.text_parts)


def add(findings: list, check: str, severity: str, message: str, fix: str = "") -> None:
    findings.append({"check": check, "severity": severity, "message": message, "fix": fix})


def local_size(src: str, base: Path | None) -> int | None:
    if not src or base is None:
        return None
    parsed = urlparse(src)
    if parsed.scheme or src.startswith("//"):
        return None
    path = (base / parsed.path.lstrip("/")).resolve() if parsed.path.startswith("/") else (base / parsed.path)
    try:
        return path.stat().st_size if path.is_file() else None
    except OSError:
        return None


def audit(html: str, fold_chars: int = 600, base_dir: Path | None = None) -> dict:
    p = PageParser()
    p.feed(html)
    p.close()
    f: list[dict] = []
    text = p.text

    # Meta basics
    title = " ".join(p.title.split())
    if not title:
        add(f, "meta.title", "high", "no <title>", "write a 30-60 character title with the offer and brand")
    elif not 15 <= len(title) <= 65:
        add(f, "meta.title_length", "low", f"title is {len(title)} characters", "aim for 30-60 characters")
    desc = p.meta.get("description", "").strip()
    if not desc:
        add(f, "meta.description", "medium", "no meta description", "write 120-160 characters: offer + proof + CTA")
    elif not 70 <= len(desc) <= 170:
        add(f, "meta.description_length", "low", f"meta description is {len(desc)} characters", "aim for 120-160")
    viewport = p.meta.get("viewport", "")
    if not viewport:
        add(
            f,
            "meta.viewport",
            "high",
            "no viewport meta tag: the page renders as desktop on phones",
            'add <meta name="viewport" content="width=device-width, initial-scale=1">',
        )
    elif "width=device-width" not in viewport.replace(" ", ""):
        add(f, "meta.viewport", "medium", f"viewport does not set width=device-width ({viewport})")
    elif re.search(r"user-scalable\s*=\s*(no|0)|maximum-scale\s*=\s*1(\.0)?\b", viewport):
        add(f, "meta.viewport_zoom", "low", "viewport blocks zooming", "remove user-scalable=no / maximum-scale=1")
    if not p.lang:
        add(f, "meta.lang", "low", "<html> has no lang attribute", 'add lang="en" (or the page language)')
    if "noindex" in p.meta.get("robots", "").lower():
        add(f, "meta.noindex", "info", "page is noindex (fine for paid-traffic pages, bad for SEO pages)")

    # Headline
    h1 = [h for h in p.h1 if h]
    if not h1:
        add(
            f,
            "headline.missing",
            "high",
            "no H1: visitors and search engines get no clear headline",
            "put the value proposition in one H1 at the top",
        )
    else:
        if len(p.h1) > 1:
            add(f, "headline.multiple", "low", f"{len(p.h1)} H1 elements", "keep one H1; use H2 for sections")
        words = len(h1[0].split())
        if words > 14:
            add(f, "headline.long", "medium", f"H1 has {words} words", "cut to 6-12 words; move detail to the subhead")
        elif words < 3:
            add(
                f,
                "headline.short",
                "low",
                f"H1 has only {words} word(s): '{h1[0]}'",
                "say what the visitor gets, not just the brand name",
            )

    # CTAs
    ctas = p.ctas
    atf = [c for c in ctas if c["position"] <= fold_chars]
    if not ctas:
        add(
            f,
            "cta.missing",
            "high",
            "no call to action found (buttons, CTA links, submit inputs)",
            "add one primary CTA that names the outcome, e.g. 'Get my free quote'",
        )
    elif not atf:
        add(
            f,
            "cta.above_fold",
            "high",
            f"no CTA within the first {fold_chars} characters of visible text",
            "place the primary CTA next to the headline (check a 375px-wide screenshot to confirm)",
        )
    distinct = {c["text"].strip().lower() for c in ctas if c["text"].strip()}
    if len(distinct) > 6:
        add(
            f,
            "cta.too_many",
            "medium",
            f"{len(distinct)} different CTA labels compete for attention",
            "one primary action, repeated; at most one secondary (e.g. call)",
        )
    if len(ctas) == 1 and len(text) > 4000:
        add(f, "cta.not_repeated", "low", "long page with a single CTA", "repeat the primary CTA after each section")

    # Forms
    for form in p.forms:
        if form["fields"] > 7:
            add(
                f,
                "form.fields",
                "medium",
                f"form '{form['id']}' has {form['fields']} visible fields",
                "ask only what you need to reply; 3-5 fields for a lead form",
            )
        elif form["fields"] == 0:
            add(f, "form.empty", "low", f"form '{form['id']}' has no visible fields")

    # Social proof and trust
    proof = sorted({name for name, rx in PROOF_TEXT_RES if rx.search(text)})
    if p.blockquotes:
        proof.append(f"{p.blockquotes} blockquote(s)")
    if p.proof_classes:
        proof.append("markup: " + ", ".join(sorted(p.proof_classes)))
    review_schema = sorted(p.schema_types & {"Review", "AggregateRating"})
    if review_schema:
        proof.append("schema: " + ", ".join(review_schema))
    if not proof:
        add(
            f,
            "proof.missing",
            "high",
            "no social proof found (testimonials, ratings, customer counts, logos)",
            "add 2-3 named testimonials with a result and a photo near the CTA",
        )
    trust = sorted({name for name, rx in TRUST_TEXT_RES if rx.search(text)})
    if p.trust_images:
        trust.append(f"{len(p.trust_images)} badge image(s)")
    if p.privacy_link:
        trust.append("privacy policy link")
    contact = p.tel_links + p.whatsapp_links + p.mailto_links
    if contact:
        trust.append("contact links")
    if not trust:
        add(
            f,
            "trust.missing",
            "medium",
            "no trust markers (guarantee, security, privacy link, contact details)",
            "add a guarantee or risk reversal, a privacy link by the form and a real phone/address",
        )
    elif not p.privacy_link and p.forms:
        add(
            f,
            "trust.privacy",
            "medium",
            "page has a form but no privacy policy link",
            "link the privacy policy next to the submit button",
        )

    # Page weight
    html_bytes = len(html.encode())
    ext_scripts = [s for s in p.scripts if s["src"]]
    blocking = [s["src"] for s in ext_scripts if s["in_head"] and not (s["async"] or s["defer"])]
    known = 0
    for src in [s["src"] for s in ext_scripts] + p.stylesheets + [i["src"] for i in p.images]:
        size = local_size(src, base_dir)
        known += size or 0
    if html_bytes > 300_000:
        add(f, "weight.html", "medium", f"HTML is {html_bytes // 1024} KB", "remove inlined data/base64 images")
    if p.inline_script_bytes > 100_000:
        add(f, "weight.inline_js", "low", f"{p.inline_script_bytes // 1024} KB of inline JavaScript")
    if len(ext_scripts) > 15:
        add(
            f,
            "weight.scripts",
            "medium",
            f"{len(ext_scripts)} external scripts",
            "remove unused tags; see page-speed-for-conversions",
        )
    if blocking:
        add(
            f,
            "weight.render_blocking",
            "medium",
            f"{len(blocking)} render-blocking script(s) in <head>",
            "add defer/async or move them to the end of <body>",
        )
    if known > 3_000_000:
        add(f, "weight.total", "medium", f"local assets total {known // 1024} KB", "compress images, ship WebP/AVIF")
    no_dims = [i for i in p.images if not i["has_dimensions"]]
    if no_dims:
        add(
            f,
            "images.dimensions",
            "low",
            f"{len(no_dims)} image(s) without width/height (layout shift)",
            "set width and height attributes",
        )
    no_alt = [i for i in p.images if i["alt"] is None]
    if no_alt:
        add(f, "images.alt", "low", f"{len(no_alt)} image(s) without alt attribute")
    first_img = next((i for i in p.images if i["position"] <= fold_chars), None)
    if first_img and first_img["loading"] == "lazy":
        add(
            f,
            "images.lazy_hero",
            "medium",
            f"hero image is lazy-loaded ({first_img['src']})",
            'remove loading="lazy" from the above-the-fold image and add fetchpriority="high"',
        )

    weights = {"high": 15, "medium": 7, "low": 2, "info": 0}
    score = max(0, 100 - sum(weights[x["severity"]] for x in f))
    return {
        "score": score,
        "findings": sorted(f, key=lambda x: -SEVERITIES.index(x["severity"])),
        "metrics": {
            "title": title,
            "meta_description_length": len(desc),
            "viewport": viewport,
            "h1": h1,
            "h2_count": len(p.h2),
            "cta_count": len(ctas),
            "ctas_above_fold": [c["text"] for c in atf],
            "cta_labels": sorted(distinct),
            "forms": p.forms,
            "social_proof": proof,
            "trust": trust,
            "contact": {"tel": p.tel_links, "whatsapp": p.whatsapp_links, "email": p.mailto_links},
            "html_bytes": html_bytes,
            "external_scripts": len(ext_scripts),
            "render_blocking_scripts": len(blocking),
            "stylesheets": len(p.stylesheets),
            "images": len(p.images),
            "inline_script_bytes": p.inline_script_bytes,
            "inline_style_bytes": p.inline_style_bytes,
            "local_asset_bytes": known,
            "visible_text_chars": len(text),
        },
    }


def format_text(path: str, r: dict) -> str:
    m = r["metrics"]
    counts = {s: sum(1 for x in r["findings"] if x["severity"] == s) for s in SEVERITIES}
    lines = [
        f"Landing page audit: {path}",
        f"Score {r['score']}/100 - {counts['high']} high, {counts['medium']} medium, {counts['low']} low",
        "",
        f"H1: {m['h1'][0] if m['h1'] else '(none)'}",
        f"CTAs: {m['cta_count']} total, above the fold: {', '.join(m['ctas_above_fold']) or '(none)'}",
        "Forms: " + (", ".join("{} ({} fields)".format(x["id"], x["fields"]) for x in m["forms"]) or "(none)"),
        f"Social proof: {', '.join(m['social_proof']) or '(none)'}",
        f"Trust: {', '.join(m['trust']) or '(none)'}",
        f"Weight: HTML {m['html_bytes'] // 1024} KB, {m['external_scripts']} scripts "
        f"({m['render_blocking_scripts']} blocking), {m['stylesheets']} stylesheets, {m['images']} images",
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
    ap = argparse.ArgumentParser(description="Audit a saved landing page HTML file for conversion basics.")
    ap.add_argument("path", help="saved HTML file, or - for stdin")
    ap.add_argument("--json", action="store_true", help="print JSON")
    ap.add_argument(
        "--fold-chars", type=int, default=600, help="visible characters treated as above the fold (default 600)"
    )
    ap.add_argument("--base-dir", type=Path, help="folder for resolving local assets (default: the file's folder)")
    ap.add_argument(
        "--fail-on",
        choices=[*SEVERITIES, "never"],
        default="high",
        help="exit 1 when a finding has at least this severity (default high)",
    )
    args = ap.parse_args(argv)
    try:
        if args.path == "-":
            html, base = sys.stdin.read(), args.base_dir
        else:
            html = Path(args.path).read_text(encoding="utf-8", errors="replace")
            base = args.base_dir or Path(args.path).resolve().parent
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result = audit(html, args.fold_chars, base)
    if args.json:
        print(json.dumps({"file": args.path, **result}, indent=2))
    else:
        print(format_text(args.path, result))
    if args.fail_on == "never":
        return 0
    threshold = SEVERITIES.index(args.fail_on)
    return 1 if any(SEVERITIES.index(x["severity"]) >= threshold for x in result["findings"]) else 0


if __name__ == "__main__":
    sys.exit(main())
