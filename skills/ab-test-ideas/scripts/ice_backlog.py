#!/usr/bin/env python3
"""Turn a CSV of test ideas into a ranked, ICE-scored hypothesis backlog.

Input CSV columns (header names are case-insensitive):
  idea        required  short name of the change
  impact      required  1-10: how much it could move the metric
  confidence  required  1-10: how strong the evidence is
  ease        required  1-10: how cheap it is to build and run
  page, change, audience, metric, evidence, status, id     optional
  baseline           optional  current conversion rate of the metric (0.034 or 3.4%)
  weekly_visitors    optional  visitors per week reaching the tested page

Output: ideas ranked by ICE score (mean of the three by default, or product
with --method product), a hypothesis statement per idea ("Because we saw
<evidence>, we believe <change> on <page> for <audience> will increase
<metric>"), quality flags (no metric, no evidence, scores out of range,
duplicates) and, when baseline and weekly_visitors are present, the sample
size per variant and weeks needed to detect --mde (relative lift) at
--alpha/--power. Ideas that need more than --max-weeks are flagged.

Run with --template to print a starter CSV.
Exit codes: 0 = ok, 1 = some ideas flagged (with --strict), 2 = unreadable or invalid input.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
import re
import sys
from pathlib import Path
from statistics import NormalDist

TEMPLATE = """idea,page,change,audience,metric,evidence,impact,confidence,ease,baseline,weekly_visitors
Outcome CTA label,/pricing,"Change 'Submit' to 'Get my free quote'",all visitors,quote requests,"Heatmap: 40% of clicks on CTA, form starts low",6,7,10,3.1%,4000
Cut form to 4 fields,/contact,"Remove company, website and job title fields",mobile visitors,form submissions,"Analytics: 62% abandon after field 3",8,8,7,2.4%,4000
Add testimonials near CTA,/,"Three named testimonials with photos above the form",new visitors,lead conversion,"Session recordings: visitors scroll to footer looking for proof",7,5,6,1.8%,9000
Sticky WhatsApp button,/services,"Floating WhatsApp click-to-chat on mobile",mobile visitors,chats started,"Support: 30% of leads ask for WhatsApp",6,6,9,,
"""
REQUIRED = ("idea", "impact", "confidence", "ease")


def parse_rate(value: str) -> float | None:
    value = (value or "").strip()
    if not value:
        return None
    pct = value.endswith("%")
    num = float(value.rstrip("%"))
    if pct or num > 1:
        num /= 100
    if not 0 < num < 1:
        raise ValueError(f"baseline {value!r} must be between 0 and 1 (or 0% and 100%)")
    return num


def sample_size(baseline: float, mde: float, alpha: float = 0.05, power: float = 0.8) -> int:
    """Visitors per variant for a two-sided two-proportion z-test; mde is a relative lift."""
    p1 = baseline
    p2 = baseline * (1 + mde)
    if p2 >= 1:
        raise ValueError("baseline * (1 + mde) must be below 1")
    nd = NormalDist()
    za = nd.inv_cdf(1 - alpha / 2)
    zb = nd.inv_cdf(power)
    pbar = (p1 + p2) / 2
    num = (za * math.sqrt(2 * pbar * (1 - pbar)) + zb * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2
    return math.ceil(num / (p2 - p1) ** 2)


def read_rows(text: str) -> list[dict]:
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise ValueError("CSV has no header row")
    headers = {h: re.sub(r"[\s-]+", "_", (h or "").strip().lower()) for h in reader.fieldnames}
    missing = [c for c in REQUIRED if c not in headers.values()]
    if missing:
        raise ValueError(f"missing required column(s): {', '.join(missing)}")
    rows = []
    for raw in reader:
        row = {headers[k]: (v or "").strip() for k, v in raw.items() if k is not None}
        if any(row.values()):
            rows.append(row)
    if not rows:
        raise ValueError("CSV has no data rows")
    return rows


def hypothesis(row: dict) -> str:
    change = row.get("change") or row["idea"]
    if len(change) > 1 and change[0].isupper() and change[1].islower():
        change = change[0].lower() + change[1:]
    page = f" on {row['page']}" if row.get("page") else ""
    audience = f" for {row['audience']}" if row.get("audience") else ""
    metric = row.get("metric") or "<metric>"
    because = f"Because we saw {row['evidence']}, we" if row.get("evidence") else "We"
    return f"{because} believe that {change}{page}{audience} will increase {metric}."


def build(rows: list[dict], method: str, mde: float, alpha: float, power: float, max_weeks: float) -> dict:
    ideas = []
    errors = []
    seen: dict[str, int] = {}
    for n, row in enumerate(rows, start=2):  # line 1 is the header
        flags = []
        scores = {}
        for key in ("impact", "confidence", "ease"):
            try:
                val = float(row.get(key, ""))
            except ValueError:
                errors.append(f"line {n}: {key} {row.get(key)!r} is not a number")
                continue
            if not 1 <= val <= 10:
                errors.append(f"line {n}: {key} {val:g} is outside 1-10")
            scores[key] = val
        if not row.get("idea"):
            errors.append(f"line {n}: idea is empty")
        if len(scores) < 3:
            continue
        if method == "product":
            ice = scores["impact"] * scores["confidence"] * scores["ease"]
        else:
            ice = round(sum(scores.values()) / 3, 2)
        if not row.get("metric"):
            flags.append("no-metric")
        if not row.get("evidence"):
            flags.append("no-evidence")
        if scores["confidence"] >= 8 and not row.get("evidence"):
            flags.append("confidence-without-evidence")
        key = re.sub(r"\W+", " ", row["idea"].lower()).strip()
        if key in seen:
            flags.append(f"duplicate-of-line-{seen[key]}")
        seen.setdefault(key, n)
        test = None
        try:
            base = parse_rate(row.get("baseline", ""))
        except ValueError as exc:
            errors.append(f"line {n}: {exc}")
            base = None
        weekly = row.get("weekly_visitors", "").replace(",", "")
        if base is not None:
            try:
                per_variant = sample_size(base, mde, alpha, power)
            except ValueError as exc:
                errors.append(f"line {n}: {exc}")
                per_variant = None
            if per_variant is not None:
                test = {"baseline": base, "mde_relative": mde, "per_variant": per_variant}
                if weekly:
                    try:
                        w = float(weekly)
                        weeks = (2 * per_variant) / w if w > 0 else math.inf
                        test["weeks"] = round(weeks, 1)
                        if weeks > max_weeks:
                            flags.append("underpowered")
                    except ValueError:
                        errors.append(f"line {n}: weekly_visitors {weekly!r} is not a number")
        ideas.append(
            {
                "line": n,
                "id": row.get("id") or "",
                "idea": row["idea"],
                "page": row.get("page", ""),
                "metric": row.get("metric", ""),
                "status": row.get("status", ""),
                **{k: int(v) if v == int(v) else v for k, v in scores.items()},
                "ice": ice,
                "hypothesis": hypothesis(row),
                "test": test,
                "flags": flags,
            }
        )
    ideas.sort(key=lambda x: (-x["ice"], -x["impact"], x["line"]))
    for rank, idea in enumerate(ideas, 1):
        idea["rank"] = rank
    return {"method": method, "ideas": ideas, "errors": errors}


FLAG_HELP = {
    "no-metric": "name one primary metric before building",
    "no-evidence": "add the data point behind the idea (analytics, heatmap, survey, recording)",
    "confidence-without-evidence": "confidence 8+ needs evidence; lower it or add the source",
    "underpowered": "not enough traffic to detect the lift in time: test a bolder change, a higher-traffic page, "
    "or ship it and monitor",
}


def to_markdown(result: dict, top: int | None) -> str:
    ideas = result["ideas"][:top] if top else result["ideas"]
    lines = [
        "| # | Idea | Page | I | C | E | ICE | Sample/variant | Weeks | Flags |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for i in ideas:
        t = i["test"] or {}
        lines.append(
            f"| {i['rank']} | {i['idea']} | {i['page'] or '-'} | {i['impact']} | {i['confidence']} | {i['ease']} | "
            f"{i['ice']:g} | {t.get('per_variant', '-')} | {t.get('weeks', '-')} | {', '.join(i['flags']) or '-'} |"
        )
    lines.append("")
    lines.append("Hypotheses:")
    for i in ideas:
        lines.append(f"{i['rank']}. {i['hypothesis']}")
    used = sorted({f for i in ideas for f in i["flags"] if f in FLAG_HELP})
    if used:
        lines.append("")
        lines.append("Flags:")
        lines += [f"- {f}: {FLAG_HELP[f]}" for f in used]
    if result["errors"]:
        lines.append("")
        lines.append("Input problems:")
        lines += [f"- {e}" for e in result["errors"]]
    return "\n".join(lines)


def to_csv(result: dict, top: int | None) -> str:
    ideas = result["ideas"][:top] if top else result["ideas"]
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(
        [
            "rank",
            "idea",
            "page",
            "metric",
            "impact",
            "confidence",
            "ease",
            "ice",
            "per_variant",
            "weeks",
            "flags",
            "hypothesis",
        ]
    )
    for i in ideas:
        t = i["test"] or {}
        w.writerow(
            [
                i["rank"],
                i["idea"],
                i["page"],
                i["metric"],
                i["impact"],
                i["confidence"],
                i["ease"],
                i["ice"],
                t.get("per_variant", ""),
                t.get("weeks", ""),
                " ".join(i["flags"]),
                i["hypothesis"],
            ]
        )
    return buf.getvalue()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Rank A/B test ideas from a CSV with ICE scoring and sample sizes.")
    ap.add_argument("csv", nargs="?", help="ideas CSV, or - for stdin")
    ap.add_argument("--template", action="store_true", help="print a starter CSV and exit")
    ap.add_argument("--method", choices=["mean", "product"], default="mean", help="ICE = mean (default) or product")
    ap.add_argument("--mde", type=float, default=0.2, help="relative lift to detect, e.g. 0.2 = +20%% (default 0.2)")
    ap.add_argument("--alpha", type=float, default=0.05, help="significance level (default 0.05)")
    ap.add_argument("--power", type=float, default=0.8, help="statistical power (default 0.8)")
    ap.add_argument("--max-weeks", type=float, default=6, help="flag tests that need longer (default 6)")
    ap.add_argument("--top", type=int, help="show only the top N ideas")
    ap.add_argument("--format", choices=["md", "csv", "json"], default="md", help="output format (default md)")
    ap.add_argument("--json", action="store_true", help="same as --format json")
    ap.add_argument("--strict", action="store_true", help="exit 1 if any idea has flags")
    args = ap.parse_args(argv)
    if args.template:
        print(TEMPLATE, end="")
        return 0
    if not args.csv:
        ap.error("a CSV path is required (or use --template)")
    if not (0 < args.mde < 10 and 0 < args.alpha < 1 and 0 < args.power < 1):
        print("error: --mde must be > 0, --alpha and --power between 0 and 1", file=sys.stderr)
        return 2
    try:
        text = sys.stdin.read() if args.csv == "-" else Path(args.csv).read_text(encoding="utf-8-sig")
        rows = read_rows(text)
    except (OSError, ValueError, csv.Error) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result = build(rows, args.method, args.mde, args.alpha, args.power, args.max_weeks)
    fmt = "json" if args.json else args.format
    if fmt == "json":
        out = dict(result)
        if args.top:
            out["ideas"] = out["ideas"][: args.top]
        print(json.dumps(out, indent=2))
    elif fmt == "csv":
        print(to_csv(result, args.top), end="")
    else:
        print(to_markdown(result, args.top))
    if result["errors"]:
        if fmt != "md":
            for e in result["errors"]:
                print(f"error: {e}", file=sys.stderr)
        return 2
    if args.strict and any(i["flags"] for i in result["ideas"]):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
