#!/usr/bin/env python3
"""Summarise the scripts, styles, fonts, images and embeds of a saved page.

Static, offline view of what a landing page loads, aimed at the things that
slow the first view and the CTA:

  * scripts by host and category (analytics, tag manager, ads pixels, heatmaps,
    A/B testing, chat, consent, CDN libraries), loading mode (blocking in
    <head>, async, defer, module) and inline size; A/B anti-flicker snippets
  * render-blocking stylesheets, Google Fonts without display=swap, @font-face
    without font-display, font preloads and preconnects
  * images: count, formats, missing width/height, srcset, and the likely LCP
    image (preloaded image, else the first <img> in <body>): lazy-loaded,
    missing fetchpriority, legacy format
  * iframes (YouTube/Vimeo/maps) loaded eagerly
  * local file sizes when assets resolve under --base-dir

It cannot measure real LCP/INP/CLS: confirm with PageSpeed Insights or
Lighthouse. Exit codes: 0 = no findings at or above --fail-on, 1 = findings, 2 = error.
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
CATEGORIES = [
    ("tag-manager", re.compile(r"googletagmanager\.com/gtm\.js|tags\.tiqcdn|cdn\.segment\.com/analytics\.js", re.I)),
    (
        "analytics",
        re.compile(
            r"google-analytics\.com|googletagmanager\.com/gtag|plausible\.io|matomo|"
            r"cdn\.mxpnl|mixpanel|amplitude|posthog|umami",
            re.I,
        ),
    ),
    (
        "ads",
        re.compile(
            r"connect\.facebook\.net|googleadservices|doubleclick|googlesyndication|"
            r"analytics\.tiktok|snap\.licdn|bat\.bing|ads-twitter|static\.ads|taboola|outbrain",
            re.I,
        ),
    ),
    ("heatmap", re.compile(r"hotjar|clarity\.ms|fullstory|mouseflow|crazyegg|luckyorange|smartlook", re.I)),
    (
        "ab-testing",
        re.compile(
            r"optimizely|visualwebsiteoptimizer|vwo\.com|abtasty|convertexperiments|"
            r"googleoptimize|kameleoon",
            re.I,
        ),
    ),
    (
        "chat",
        re.compile(
            r"intercom|drift\.com|crisp\.chat|tawk\.to|livechatinc|zdassets|js\.hs-scripts|"
            r"tidio|customerchat|freshchat|wati\.io",
            re.I,
        ),
    ),
    ("consent", re.compile(r"cookiebot|onetrust|cookielaw|usercentrics|termly|iubenda", re.I)),
    ("cdn-library", re.compile(r"code\.jquery\.com|cdnjs\.cloudflare|cdn\.jsdelivr|unpkg\.com|ajax\.googleapis", re.I)),
    ("video", re.compile(r"youtube|ytimg|vimeo|wistia|vidyard", re.I)),
    ("fonts", re.compile(r"fonts\.googleapis|fonts\.gstatic|use\.typekit|fonts\.bunny", re.I)),
]
ANTI_FLICKER_RE = re.compile(
    r"async-hide|anti-flicker|opacity\s*[:=]\s*['\"]?0\b|visibility\s*[:=]\s*['\"]?hidden", re.I
)
LEGACY_IMG_RE = re.compile(r"\.(jpe?g|png|gif|bmp)(\?|$)", re.I)
MODERN_IMG_RE = re.compile(r"\.(webp|avif)(\?|$)|format=(webp|avif)|fm=(webp|avif)", re.I)


def host_of(url: str) -> str:
    if url.startswith("//"):
        url = "https:" + url
    return urlparse(url).netloc.lower()


def category(url: str, site_host: str) -> str:
    h = host_of(url)
    if not h or (site_host and (h == site_host or h.endswith("." + site_host))):
        return "first-party"
    for name, rx in CATEGORIES:
        if rx.search(url):
            return name
    return "third-party"


class AssetParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_body = False
        self.scripts: list[dict] = []
        self.styles: list[dict] = []
        self.preloads: list[dict] = []
        self.preconnects: list[str] = []
        self.images: list[dict] = []
        self.iframes: list[dict] = []
        self.inline_css: list[str] = []
        self._script: dict | None = None
        self._style = False
        self._picture_sources: list[str] = []
        self._in_picture = False

    def handle_starttag(self, tag, attrs_list):
        a = {k.lower(): (v or "") for k, v in attrs_list}
        if tag == "body":
            self.in_body = True
        elif tag == "script":
            stype = a.get("type", "").lower()
            self._script = {
                "src": a.get("src", ""),
                "mode": "module"
                if stype == "module"
                else "defer"
                if "defer" in a
                else "async"
                if "async" in a
                else "blocking",
                "in_head": not self.in_body,
                "type": stype,
                "body": [],
            }
        elif tag == "style":
            self._style = True
        elif tag == "link":
            rel = a.get("rel", "").lower().split()
            href = a.get("href", "")
            if "stylesheet" in rel:
                media = a.get("media", "all").lower()
                self.styles.append(
                    {
                        "href": href,
                        "in_head": not self.in_body,
                        "blocking": media in ("", "all", "screen") and not self.in_body,
                    }
                )
            if "preload" in rel or "modulepreload" in rel:
                self.preloads.append({"href": href, "as": a.get("as", ""), "fetchpriority": a.get("fetchpriority", "")})
            if "preconnect" in rel or "dns-prefetch" in rel:
                self.preconnects.append(href)
        elif tag == "picture":
            self._in_picture = True
            self._picture_sources = []
        elif tag == "source" and self._in_picture:
            self._picture_sources.append(f"{a.get('type', '')} {a.get('srcset', '')}")
        elif tag == "img":
            src = a.get("src") or a.get("data-src") or ""
            self.images.append(
                {
                    "src": src,
                    "in_body": self.in_body,
                    "width": a.get("width", ""),
                    "height": a.get("height", ""),
                    "loading": a.get("loading", "").lower(),
                    "fetchpriority": a.get("fetchpriority", "").lower(),
                    "srcset": bool(a.get("srcset") or a.get("data-srcset")),
                    "modern": bool(MODERN_IMG_RE.search(src))
                    or any(MODERN_IMG_RE.search(s) or "webp" in s or "avif" in s for s in self._picture_sources),
                    "lazy_js": "data-src" in a and not a.get("src"),
                }
            )
        elif tag == "iframe":
            self.iframes.append({"src": a.get("src") or a.get("data-src", ""), "loading": a.get("loading", "").lower()})

    def handle_startendtag(self, tag, attrs_list):
        self.handle_starttag(tag, attrs_list)
        if tag in ("script", "style"):
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag == "script" and self._script is not None:
            body = "".join(self._script.pop("body"))
            self._script["inline_bytes"] = 0 if self._script["src"] else len(body.encode())
            self._script["anti_flicker"] = bool(not self._script["src"] and ANTI_FLICKER_RE.search(body))
            if self._script["type"] in ("application/ld+json", "application/json", "text/template"):
                self._script["mode"] = "data"
            self.scripts.append(self._script)
            self._script = None
        elif tag == "style":
            self._style = False
        elif tag == "picture":
            self._in_picture = False

    def handle_data(self, data):
        if self._script is not None:
            self._script["body"].append(data)
        elif self._style:
            self.inline_css.append(data)


def local_size(src: str, base: Path | None) -> int | None:
    if not src or base is None or host_of(src) or src.startswith("data:"):
        return None
    path = urlparse(src).path
    candidate = base / path.lstrip("/")
    try:
        return candidate.stat().st_size if candidate.is_file() else None
    except OSError:
        return None


def add(f, check, severity, message, fix=""):
    f.append({"check": check, "severity": severity, "message": message, "fix": fix})


def summarise(html: str, site_host: str = "", base: Path | None = None) -> dict:  # noqa: PLR0912
    p = AssetParser()
    p.feed(html)
    p.close()
    f: list[dict] = []
    site_host = site_host.lower()
    if site_host.startswith("www."):
        site_host = site_host[4:]

    # Scripts
    ext = [s for s in p.scripts if s["src"] and s["mode"] != "data"]
    for s in ext:
        s["host"] = host_of(s["src"]) or "(same origin)"
        s["category"] = category(s["src"], site_host)
        s["bytes"] = local_size(s["src"], base)
    inline = [s for s in p.scripts if not s["src"] and s["mode"] != "data"]
    by_cat: dict[str, int] = {}
    for s in ext:
        by_cat[s["category"]] = by_cat.get(s["category"], 0) + 1
    blocking = [s for s in ext if s["mode"] == "blocking" and s["in_head"]]
    for s in blocking:
        sev = "high" if s["category"] in ("ab-testing", "cdn-library", "third-party", "ads", "chat") else "medium"
        add(
            f,
            "script.blocking",
            sev,
            f"render-blocking <script> in <head>: {s['src']} ({s['category']})",
            "add defer (or async for independent tags), or load it after the first interaction",
        )
    third = [s for s in ext if s["category"] != "first-party"]
    if len(third) > 8:
        add(
            f,
            "script.third_party_count",
            "medium",
            f"{len(third)} third-party scripts",
            "remove tags nobody reads; load pixels through one tag manager after consent",
        )
    for cat in ("heatmap", "ab-testing", "chat"):
        if by_cat.get(cat, 0) > 1:
            add(f, f"script.duplicate_{cat}", "low", f"{by_cat[cat]} {cat} tools loaded", "keep one")
    if any(s["anti_flicker"] for s in inline):
        add(
            f,
            "script.anti_flicker",
            "high",
            "A/B anti-flicker snippet hides the page until the test tool loads",
            "set a short timeout (<= 1s) or run the test server-side; it delays LCP for every visitor",
        )
    if by_cat.get("chat") and any(s["category"] == "chat" and s["mode"] != "blocking" for s in ext):
        add(
            f,
            "script.chat_eager",
            "low",
            "chat widget loads on page load",
            "load the chat widget on first scroll/click or after 5-10 s",
        )
    inline_bytes = sum(s["inline_bytes"] for s in inline)
    if inline_bytes > 50_000:
        add(f, "script.inline_size", "low", f"{inline_bytes // 1024} KB inline JavaScript in the HTML")

    # Styles and fonts
    blocking_css = [s for s in p.styles if s["blocking"]]
    if len(blocking_css) > 3:
        add(
            f,
            "css.blocking_count",
            "medium",
            f"{len(blocking_css)} render-blocking stylesheets",
            "combine them and inline the critical above-the-fold CSS",
        )
    for s in p.styles:
        if "fonts.googleapis.com" in s["href"] and "display=" not in s["href"]:
            add(
                f,
                "font.display",
                "medium",
                "Google Fonts URL without &display=swap (invisible text while loading)",
                "append &display=swap, or self-host the fonts",
            )
    css = "\n".join(p.inline_css)
    faces = re.findall(r"@font-face\s*{[^}]*}", css, re.I)
    no_display = [x for x in faces if "font-display" not in x.lower()]
    if no_display:
        add(
            f,
            "font.face_display",
            "medium",
            f"{len(no_display)} @font-face rule(s) without font-display",
            "add font-display: swap (or optional)",
        )
    uses_gfonts = any("fonts.googleapis.com" in s["href"] for s in p.styles)
    if uses_gfonts and not any("fonts.gstatic.com" in h for h in p.preconnects):
        add(
            f,
            "font.preconnect",
            "low",
            "Google Fonts without preconnect to fonts.gstatic.com",
            '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>',
        )
    font_preloads = [x for x in p.preloads if x["as"] == "font"]
    if len(font_preloads) > 2:
        add(
            f,
            "font.preload_count",
            "low",
            f"{len(font_preloads)} font preloads compete with the LCP image",
            "preload at most the 1-2 fonts used above the fold",
        )
    if len(p.preconnects) > 4:
        add(
            f,
            "hints.preconnect_count",
            "low",
            f"{len(p.preconnects)} preconnect/dns-prefetch hints",
            "keep preconnect for the 2-3 origins needed for the first view",
        )

    # Images and LCP
    body_imgs = [i for i in p.images if i["in_body"]]
    for i in p.images:
        i["bytes"] = local_size(i["src"], base)
    image_preload = next((x for x in p.preloads if x["as"] == "image"), None)
    lcp = None
    if image_preload:
        lcp = next((i for i in body_imgs if i["src"] == image_preload["href"]), None)
    if lcp is None and body_imgs:
        lcp = body_imgs[0]
    if lcp:
        if lcp["loading"] == "lazy" or lcp["lazy_js"]:
            add(
                f,
                "lcp.lazy",
                "high",
                f"likely LCP image is lazy-loaded: {lcp['src']}",
                'remove loading="lazy"/data-src lazy loading from the hero image',
            )
        if lcp["fetchpriority"] != "high" and not (image_preload and image_preload["fetchpriority"] == "high"):
            add(
                f,
                "lcp.priority",
                "low",
                f"likely LCP image has no fetchpriority=high: {lcp['src']}",
                'add fetchpriority="high" to the hero <img>',
            )
        if not lcp["modern"] and LEGACY_IMG_RE.search(lcp["src"]):
            add(
                f,
                "lcp.format",
                "low",
                f"LCP image is a legacy format: {lcp['src']}",
                "serve WebP or AVIF (via <picture> or the CDN) at the displayed size",
            )
        if not lcp["srcset"]:
            add(
                f,
                "lcp.srcset",
                "info",
                "LCP image has no srcset: phones download the desktop size",
                "add srcset/sizes with 2-3 widths",
            )
        if lcp["bytes"] and lcp["bytes"] > 250_000:
            add(f, "lcp.size", "medium", f"LCP image file is {lcp['bytes'] // 1024} KB", "aim for under 150 KB")
    no_dims = [i for i in body_imgs if not (i["width"] and i["height"])]
    if no_dims:
        add(
            f,
            "img.dimensions",
            "low",
            f"{len(no_dims)} image(s) without width/height (layout shift, CLS)",
            "set width and height or CSS aspect-ratio",
        )
    eager_below = [i for i in body_imgs[3:] if i["loading"] != "lazy" and not i["lazy_js"]]
    if len(eager_below) > 3:
        add(
            f,
            "img.lazy_below_fold",
            "low",
            f"{len(eager_below)} later images load eagerly",
            'add loading="lazy" to images below the first screen',
        )
    big = [i for i in p.images if i["bytes"] and i["bytes"] > 500_000]
    if big:
        add(
            f,
            "img.large_files",
            "medium",
            f"{len(big)} local image(s) over 500 KB: " + ", ".join(i["src"] for i in big[:5]),
            "compress and resize to the displayed size",
        )

    # Iframes
    for fr in p.iframes:
        if re.search(r"youtube|vimeo|google\.com/maps|wistia", fr["src"], re.I) and fr["loading"] != "lazy":
            add(
                f,
                "iframe.eager",
                "medium",
                f"embed loads eagerly: {fr['src']}",
                'add loading="lazy" or use a click-to-load facade (thumbnail + play button)',
            )

    hosts: dict[str, int] = {}
    for s in ext:
        hosts[s["host"]] = hosts.get(s["host"], 0) + 1
    known_bytes = sum(x for x in [s["bytes"] for s in ext] + [i["bytes"] for i in p.images] if x)
    return {
        "summary": {
            "scripts_external": len(ext),
            "scripts_inline": len(inline),
            "scripts_blocking_in_head": len(blocking),
            "scripts_by_category": dict(sorted(by_cat.items())),
            "script_hosts": dict(sorted(hosts.items(), key=lambda kv: -kv[1])),
            "stylesheets": len(p.styles),
            "stylesheets_blocking": len(blocking_css),
            "font_preloads": len(font_preloads),
            "preconnects": p.preconnects,
            "images": len(p.images),
            "images_modern_format": sum(1 for i in p.images if i["modern"]),
            "lcp_candidate": lcp["src"] if lcp else None,
            "iframes": len(p.iframes),
            "inline_js_bytes": inline_bytes,
            "inline_css_bytes": len(css.encode()),
            "local_asset_bytes": known_bytes,
        },
        "scripts": ext,
        "findings": sorted(f, key=lambda x: -SEVERITIES.index(x["severity"])),
    }


def format_text(path: str, r: dict) -> str:
    s = r["summary"]
    lines = [
        f"Asset summary: {path}",
        f"Scripts: {s['scripts_external']} external ({s['scripts_blocking_in_head']} blocking in <head>), "
        f"{s['scripts_inline']} inline ({s['inline_js_bytes'] // 1024} KB)",
        "  by category: " + (", ".join(f"{k} {v}" for k, v in s["scripts_by_category"].items()) or "-"),
        f"Stylesheets: {s['stylesheets']} ({s['stylesheets_blocking']} render-blocking); "
        f"font preloads {s['font_preloads']}; preconnects {len(s['preconnects'])}",
        f"Images: {s['images']} ({s['images_modern_format']} WebP/AVIF); likely LCP: {s['lcp_candidate'] or '-'}",
        f"Iframes: {s['iframes']}",
        "",
    ]
    for sc in r["scripts"]:
        lines.append(f"  {sc['mode']:8} {sc['category']:12} {sc['src']}")
    if r["scripts"]:
        lines.append("")
    for x in r["findings"]:
        lines.append(f"{x['severity'].upper():6} {x['check']}: {x['message']}")
        if x["fix"]:
            lines.append(f"       -> {x['fix']}")
    if not r["findings"]:
        lines.append("No findings.")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Summarise scripts, fonts, images and embeds of a saved HTML page.")
    ap.add_argument("path", help="saved HTML file, or - for stdin")
    ap.add_argument("--site-host", default="", help="your own domain, e.g. example.com (marks first-party scripts)")
    ap.add_argument("--base-dir", type=Path, help="folder for resolving local assets (default: the file's folder)")
    ap.add_argument(
        "--fail-on",
        choices=[*SEVERITIES, "never"],
        default="high",
        help="exit 1 when a finding has at least this severity (default high)",
    )
    ap.add_argument("--json", action="store_true", help="print JSON")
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
    r = summarise(html, args.site_host, base)
    if args.json:
        print(json.dumps({"file": args.path, **r}, indent=2))
    else:
        print(format_text(args.path, r))
    if args.fail_on == "never":
        return 0
    t = SEVERITIES.index(args.fail_on)
    return 1 if any(SEVERITIES.index(x["severity"]) >= t for x in r["findings"]) else 0


if __name__ == "__main__":
    sys.exit(main())
