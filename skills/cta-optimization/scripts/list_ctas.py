#!/usr/bin/env python3
"""List every button and link on a saved page with its text, and flag weak CTAs.

For each <a>, <button> and <input type=submit|button|image> it reports the
accessible text (inner text, aria-label, title, image alt or value), the href,
the order on the page and whether it looks like a CTA. It flags:

  vague       "Submit", "Click here", "Learn more", "Read more", "Send", "Go", ...
  empty       no accessible text (icon-only links/buttons without aria-label)
  long        more than --max-words words
  dead-link   href="#", "javascript:..." or missing on a CTA-styled link
  same-label  one label pointing to different destinations
  generic-submit  a form submit button that does not name the outcome

Navigation links (inside <nav>, <header> menus or <footer>) are listed but only
checked for emptiness, so menus like "About" do not drown the report.

Exit codes: 0 = no flags, 1 = flags found, 2 = error.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

VAGUE = {
    "submit",
    "send",
    "click here",
    "click",
    "here",
    "learn more",
    "read more",
    "more",
    "go",
    "ok",
    "okay",
    "continue",
    "next",
    "enter",
    "details",
    "more info",
    "find out more",
    "see more",
    "info",
    "link",
    "this",
    "button",
    "yes",
    "start",
    "view",
    "explore",
    "discover",
}
GENERIC_SUBMIT = {"submit", "send", "go", "ok", "send message", "submit form", "enter", "continue", "next"}
CTA_CLASS_RE = re.compile(r"(^|[\s_-])(btn|button|cta)([\s_-]|$)", re.I)
NAV_TAGS = {"nav", "footer"}


class LinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.items: list[dict] = []
        self._open: list[dict] = []
        self._ctx: list[str] = []
        self._skip = 0
        self._form_depth = 0

    def handle_starttag(self, tag, attrs_list):
        attrs = {k.lower(): (v or "") for k, v in attrs_list}
        if tag in ("script", "style", "template"):
            self._skip += 1
        if tag in NAV_TAGS:
            self._ctx.append(tag)
        if tag == "form":
            self._form_depth += 1
        if tag in ("a", "button"):
            self._open.append({"tag": tag, "attrs": attrs, "text": [], "alts": []})
        elif tag == "img":
            for item in self._open:
                item["alts"].append(attrs.get("alt", ""))
        elif tag == "input":
            itype = (attrs.get("type") or "text").lower()
            if itype in ("submit", "button", "image"):
                label = attrs.get("value") or attrs.get("aria-label") or attrs.get("alt") or ""
                if not label and itype == "submit":
                    label = "Submit"  # browsers render the default label "Submit"
                self._add("input", attrs, label)

    def handle_startendtag(self, tag, attrs_list):
        self.handle_starttag(tag, attrs_list)
        if tag in ("a", "button"):
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag in ("script", "style", "template") and self._skip:
            self._skip -= 1
        if tag in NAV_TAGS and tag in self._ctx:
            self._ctx.reverse()
            self._ctx.remove(tag)
            self._ctx.reverse()
        if tag == "form" and self._form_depth:
            self._form_depth -= 1
        if tag in ("a", "button"):
            for i in range(len(self._open) - 1, -1, -1):
                if self._open[i]["tag"] == tag:
                    self._finish(self._open.pop(i))
                    break

    def handle_data(self, data):
        if self._skip:
            return
        for item in self._open:
            item["text"].append(data)

    def _finish(self, item):
        text = " ".join(" ".join(item["text"]).split())
        a = item["attrs"]
        label = a.get("aria-label") or text or a.get("title") or " ".join(x for x in item["alts"] if x)
        self._add(item["tag"], a, label)

    def _add(self, tag, attrs, label):
        btype = (attrs.get("type") or ("submit" if tag == "button" else "")).lower()
        self.items.append(
            {
                "index": len(self.items) + 1,
                "tag": tag,
                "text": " ".join(label.split()),
                "href": attrs.get("href") if tag == "a" else None,
                "type": btype or None,
                "in_form": self._form_depth > 0,
                "nav": bool(self._ctx),
                "styled": bool(CTA_CLASS_RE.search(attrs.get("class") or "")) or attrs.get("role") == "button",
            }
        )

    def close(self):
        super().close()
        while self._open:
            self._finish(self._open.pop())


def analyse(html: str, max_words: int = 6) -> dict:
    p = LinkParser()
    p.feed(html)
    p.close()
    items = p.items
    by_label: dict[str, set] = {}
    for it in items:
        flags = []
        low = it["text"].lower().strip(" .!>→»")
        is_cta = it["tag"] != "a" or it["styled"] or (it["href"] or "").startswith(("tel:", "https://wa.me/"))
        it["cta"] = is_cta
        if not it["text"]:
            flags.append("empty")
        elif not it["nav"]:
            if low in VAGUE:
                flags.append("vague")
            if len(it["text"].split()) > max_words:
                flags.append("long")
            if it["in_form"] and it["type"] == "submit" and low in GENERIC_SUBMIT:
                flags.append("generic-submit")
        href = it["href"]
        if it["tag"] == "a" and is_cta and (href is None or href == "#" or href.lower().startswith("javascript:")):
            flags.append("dead-link")
        if it["tag"] == "a" and href and low and not it["nav"]:
            by_label.setdefault(low, set()).add(href.split("#")[0] or href)
        it["flags"] = flags
    for it in items:
        low = it["text"].lower().strip(" .!>→»")
        if it["tag"] == "a" and not it["nav"] and len(by_label.get(low, ())) > 1:
            it["flags"].append("same-label")
    flagged = [it for it in items if it["flags"]]
    ctas = [it for it in items if it["cta"]]
    return {
        "total": len(items),
        "cta_count": len(ctas),
        "distinct_cta_labels": sorted({it["text"] for it in ctas if it["text"]}),
        "flagged": len(flagged),
        "items": items,
    }


SUGGEST = {
    "vague": "name the outcome: 'Get my free quote', 'See pricing', 'Book a 15-min call'",
    "empty": "add visible text or aria-label (screen readers and analytics need it)",
    "long": "cut to 2-5 words; move detail to a line under the button",
    "dead-link": "point it at a real URL or anchor, or make it a <button>",
    "same-label": "one label should always lead to the same place",
    "generic-submit": "say what happens next: 'Send my quote request', 'Get the guide'",
}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="List buttons/links with their text and flag vague or broken CTAs.")
    ap.add_argument("path", help="saved HTML file, or - for stdin")
    ap.add_argument("--max-words", type=int, default=6, help="flag labels longer than this (default 6)")
    ap.add_argument("--only-flagged", action="store_true", help="list only items with flags")
    ap.add_argument("--ctas-only", action="store_true", help="list only buttons and CTA-styled links")
    fmt = ap.add_mutually_exclusive_group()
    fmt.add_argument("--json", action="store_true", help="print JSON")
    fmt.add_argument("--csv", action="store_true", help="print CSV (for a copy review sheet)")
    args = ap.parse_args(argv)
    try:
        html = sys.stdin.read() if args.path == "-" else Path(args.path).read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    r = analyse(html, args.max_words)
    items = r["items"]
    if args.only_flagged:
        items = [i for i in items if i["flags"]]
    if args.ctas_only:
        items = [i for i in items if i["cta"]]
    if args.json:
        print(json.dumps({**r, "items": items}, indent=2))
    elif args.csv:
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["index", "tag", "text", "href", "cta", "nav", "flags"])
        for i in items:
            w.writerow([i["index"], i["tag"], i["text"], i["href"] or "", i["cta"], i["nav"], " ".join(i["flags"])])
        print(buf.getvalue(), end="")
    else:
        print(f"{r['total']} buttons/links, {r['cta_count']} CTAs, {r['flagged']} flagged")
        print(f"CTA labels: {', '.join(r['distinct_cta_labels']) or '(none)'}\n")
        for i in items:
            mark = "CTA" if i["cta"] else ("nav" if i["nav"] else "   ")
            dest = f" -> {i['href']}" if i["href"] else ""
            flags = f"  [{', '.join(i['flags'])}]" if i["flags"] else ""
            print(f"{i['index']:3} {mark} {i['tag']:6} {i['text'] or '(no text)'!r}{dest}{flags}")
        used = sorted({f for i in r["items"] for f in i["flags"]})
        if used:
            print("\nFixes:")
            for f in used:
                print(f"  {f}: {SUGGEST[f]}")
    return 1 if r["flagged"] else 0


if __name__ == "__main__":
    sys.exit(main())
