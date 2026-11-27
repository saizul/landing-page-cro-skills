#!/usr/bin/env python3
"""Score headline and subheadline clarity with transparent, repeatable rules.

Each headline/subhead pair gets a 0-100 score from: length (words and
characters), jargon and empty superlatives, specificity (numbers, timeframes,
prices, percentages), customer focus ("you/your" vs "we/our"), a concrete
outcome verb, and readability (long words). It explains every deduction so a
writer can fix it.

Inputs:
  --headline TEXT [--subhead TEXT]   score one pair
  --html FILE                        score the page's first H1 and the next
                                     paragraph/H2 as the subhead
  --file FILE                        score variants, one per line:
                                     "headline | subhead" (subhead optional)

Use --jargon FILE to add your own banned words (one per line).
Exit codes: 0 = every variant scores at least --min-score, 1 = some below, 2 = error.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

JARGON = [
    "leverage",
    "leverages",
    "leveraging",
    "synergy",
    "synergies",
    "seamless",
    "seamlessly",
    "robust",
    "cutting-edge",
    "cutting edge",
    "best-in-class",
    "world-class",
    "industry-leading",
    "next-generation",
    "next-gen",
    "innovative",
    "innovation",
    "holistic",
    "end-to-end",
    "turnkey",
    "disruptive",
    "paradigm",
    "empower",
    "empowering",
    "solutions",
    "solution",
    "revolutionary",
    "game-changing",
    "game changer",
    "state-of-the-art",
    "scalable",
    "streamline",
    "streamlined",
    "optimize",
    "optimise",
    "utilize",
    "utilise",
    "unlock",
    "unleash",
    "supercharge",
    "elevate",
    "transform",
    "transformative",
    "ecosystem",
    "one-stop",
    "one stop shop",
    "mission-critical",
    "value-added",
    "best practices",
    "bleeding-edge",
    "frictionless",
    "robustly",
    "enterprise-grade",
    "ai-powered",
    "ai-driven",
    "data-driven",
]
SUPERLATIVES = [
    "best",
    "leading",
    "premier",
    "ultimate",
    "number one",
    "#1",
    "top-rated",
    "unrivaled",
    "unparalleled",
    "amazing",
    "awesome",
    "incredible",
    "perfect",
    "finest",
    "superior",
]
OUTCOME_VERBS = re.compile(
    r"\b(get|save|cut|grow|win|stop|start|launch|book|close|hire|sell|earn|keep|find|fix|ship|build|"
    r"learn|track|send|turn|double|triple|halve|reduce|increase|boost|avoid|never|finish|meet|sleep|"
    r"pay|collect|answer|reply|rank|lose|gain|protect|automate|file|plan|move|create|make)(s|es|d|ed|ing)?\b",
    re.I,
)
NUMBER_RE = re.compile(r"\d")
TIME_RE = re.compile(
    r"\b(in|within|under|by|per|every|each)\s+(\d+|a|an|one|two|three|five|ten)?\s*"
    r"(seconds?|minutes?|mins?|hours?|days?|weeks?|months?|years?|the \d+(st|nd|rd|th)|morning|night)\b",
    re.I,
)
MONEY_RE = re.compile(r"[$€£৳]\s?\d|\b\d+\s?(usd|bdt|tk|taka|eur|gbp)\b|\bfree\b", re.I)
PERCENT_RE = re.compile(r"\d+\s?%|\bpercent\b", re.I)
YOU_RE = re.compile(r"\b(you|your|you're|yours)\b", re.I)
WE_RE = re.compile(r"\b(we|our|us|we're)\b", re.I)


def words(text: str) -> list[str]:
    return re.findall(r"[A-Za-z0-9ঀ-৿$%#'+-]+", text)


def find_terms(text: str, terms: list[str]) -> list[str]:
    low = text.lower()
    hits = []
    for t in terms:
        if re.search(r"(?<![\w-])" + re.escape(t.lower()) + r"(?![\w-])", low):
            hits.append(t)
    return hits


def score_pair(headline: str, subhead: str = "", jargon: list[str] | None = None) -> dict:
    jargon = jargon or JARGON
    headline = " ".join(headline.split())
    subhead = " ".join(subhead.split())
    both = f"{headline} {subhead}".strip()
    notes: list[dict] = []
    score = 100

    def deduct(points: int, rule: str, message: str) -> None:
        nonlocal score
        score -= points
        notes.append({"rule": rule, "points": -points, "message": message})

    hw = words(headline)
    if not hw:
        return {
            "headline": headline,
            "subhead": subhead,
            "score": 0,
            "notes": [{"rule": "headline.empty", "points": -100, "message": "headline is empty"}],
            "signals": {},
        }
    if len(hw) > 14:
        deduct(15, "headline.long", f"headline has {len(hw)} words; aim for 6-12")
    elif len(hw) > 12:
        deduct(5, "headline.long", f"headline has {len(hw)} words; aim for 6-12")
    elif len(hw) < 4:
        deduct(10, "headline.short", f"headline has {len(hw)} words; a brand name or slogan alone rarely explains")
    if len(headline) > 80:
        deduct(5, "headline.chars", f"headline is {len(headline)} characters; it will wrap to 3+ lines on phones")

    if subhead:
        sw = words(subhead)
        if len(sw) > 30:
            deduct(10, "subhead.long", f"subhead has {len(sw)} words; aim for 12-25")
        elif len(sw) < 6:
            deduct(5, "subhead.short", f"subhead has {len(sw)} words; use it to say who it is for and how")
    else:
        deduct(5, "subhead.missing", "no subhead: add one line on who it is for, how it works or the proof")

    jargon_hits = find_terms(both, jargon)
    if jargon_hits:
        deduct(min(30, 8 * len(jargon_hits)), "jargon", "jargon: " + ", ".join(jargon_hits))
    sup_hits = find_terms(both, SUPERLATIVES)
    if sup_hits:
        deduct(min(15, 5 * len(sup_hits)), "superlatives", "unproven superlatives: " + ", ".join(sup_hits))

    specific = {
        "number": bool(NUMBER_RE.search(both)),
        "timeframe": bool(TIME_RE.search(both)),
        "money": bool(MONEY_RE.search(both)),
        "percent": bool(PERCENT_RE.search(both)),
    }
    if not any(specific.values()):
        deduct(15, "specificity", "nothing specific: add a number, timeframe, price or result")

    you = len(YOU_RE.findall(both))
    we = len(WE_RE.findall(both))
    if we > you:
        deduct(10, "focus", f"talks about the company ({we}x we/our) more than the customer ({you}x you/your)")

    if not OUTCOME_VERBS.search(both):
        deduct(10, "outcome", "no concrete outcome verb (get, save, cut, grow, stop, book...)")

    long_words = [w for w in hw if len(w) >= 13 and not NUMBER_RE.search(w)]
    if long_words:
        deduct(5, "readability", "long words in headline: " + ", ".join(long_words))
    if headline.isupper() and len(hw) > 2:
        deduct(5, "caps", "all-caps headline is harder to read")
    if headline.count("!") > 1:
        deduct(5, "exclamation", "more than one exclamation mark")

    return {
        "headline": headline,
        "subhead": subhead,
        "score": max(0, score),
        "notes": notes,
        "signals": {
            "headline_words": len(hw),
            "subhead_words": len(words(subhead)),
            "you": you,
            "we": we,
            **specific,
            "jargon": jargon_hits,
            "superlatives": sup_hits,
        },
    }


class HeroParser(HTMLParser):
    """Find the first H1 and the first paragraph or H2 after it."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.h1 = ""
        self.sub = ""
        self._cur: str | None = None
        self._buf: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript", "template"):
            self._skip += 1
        elif self._cur is None and ((tag == "h1" and not self.h1) or (tag in ("p", "h2") and self.h1 and not self.sub)):
            self._cur, self._buf = tag, []

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "template") and self._skip:
            self._skip -= 1
        elif tag == self._cur:
            text = " ".join(" ".join(self._buf).split())
            if tag == "h1":
                self.h1 = text
            elif text:
                self.sub = text
            self._cur = None

    def handle_data(self, data):
        if self._cur and not self._skip:
            self._buf.append(data)


def load_variants(args) -> list[tuple[str, str]]:
    if args.headline is not None:
        return [(args.headline, args.subhead or "")]
    if args.html:
        hp = HeroParser()
        hp.feed(Path(args.html).read_text(encoding="utf-8", errors="replace"))
        if not hp.h1:
            raise ValueError(f"no <h1> found in {args.html}")
        return [(hp.h1, hp.sub)]
    out = []
    text = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        head, _, sub = line.partition("|")
        out.append((head.strip(), sub.strip()))
    if not out:
        raise ValueError("no variants found")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Score headline/subhead clarity (length, jargon, specificity, focus).")
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--headline", help="headline text")
    src.add_argument("--html", help="saved HTML page: scores the first H1 and the following paragraph")
    src.add_argument("--file", help="variants file, one 'headline | subhead' per line, or - for stdin")
    ap.add_argument("--subhead", help="subheadline text (with --headline)")
    ap.add_argument("--jargon", help="extra jargon words, one per line")
    ap.add_argument("--min-score", type=int, default=70, help="exit 1 if any variant scores below (default 70)")
    ap.add_argument("--json", action="store_true", help="print JSON")
    args = ap.parse_args(argv)
    try:
        variants = load_variants(args)
        jargon = list(JARGON)
        if args.jargon:
            jargon += [w.strip() for w in Path(args.jargon).read_text(encoding="utf-8").splitlines() if w.strip()]
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    results = [score_pair(h, s, jargon) for h, s in variants]
    ranked = sorted(results, key=lambda r: -r["score"])
    if args.json:
        print(json.dumps({"results": ranked}, indent=2))
    else:
        for i, r in enumerate(ranked, 1):
            print(f"{i}. [{r['score']:3}/100] {r['headline']}")
            if r["subhead"]:
                print(f"            {r['subhead']}")
            for n in r["notes"]:
                print(f"     {n['points']:4}  {n['message']}")
            print()
    return 1 if any(r["score"] < args.min_score for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
