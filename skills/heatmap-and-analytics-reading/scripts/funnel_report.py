#!/usr/bin/env python3
"""Read a funnel export (CSV) and point at the biggest leak.

Input CSV with columns ``step`` and ``users`` (also accepted: sessions, count,
visitors, events), in funnel order, and optionally ``segment`` (device,
source, country...). Rows for one segment must be in step order.

Per segment it reports step-to-step conversion, conversion from the first
step, users lost, and the biggest leak (most users lost, and lowest step
conversion). With several segments it compares each step's conversion with
the overall rate and flags gaps larger than --gap points, and sizes the
opportunity: how many more end-of-funnel conversions each segment would get if
one step converted as well as in the best segment (segments whose previous step
has fewer than --min-users users are not used as the benchmark). Opportunities
are informational and do not change the exit code.

Data checks (flagged, exit 1): a step with more users than the step before
(the funnel is not strict, or steps are out of order), steps with fewer than
--min-users users (too small to judge), segments with different step lists.

Exit codes: 0 = ok, 1 = data problems or flags, 2 = unreadable input.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from pathlib import Path

COUNT_COLUMNS = ("users", "sessions", "visitors", "count", "events", "value")


def read(text: str) -> dict[str, list[tuple[str, float]]]:
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise ValueError("CSV has no header row")
    cols = {(h or "").strip().lower(): h for h in reader.fieldnames}
    if "step" not in cols:
        raise ValueError("CSV needs a 'step' column")
    count_col = next((cols[c] for c in COUNT_COLUMNS if c in cols), None)
    if count_col is None:
        raise ValueError(f"CSV needs a count column: one of {', '.join(COUNT_COLUMNS)}")
    seg_col = cols.get("segment")
    data: dict[str, list[tuple[str, float]]] = {}
    for n, row in enumerate(reader, start=2):
        step = (row.get(cols["step"]) or "").strip()
        if not step:
            continue
        raw = (row.get(count_col) or "").replace(",", "").strip()
        try:
            value = float(raw)
        except ValueError as exc:
            raise ValueError(f"line {n}: {raw!r} is not a number") from exc
        if value < 0:
            raise ValueError(f"line {n}: negative count")
        seg = (row.get(seg_col) or "").strip() if seg_col else ""
        data.setdefault(seg or "all", []).append((step, value))
    if not data:
        raise ValueError("CSV has no data rows")
    return data


def analyse_segment(steps: list[tuple[str, float]], min_users: float) -> dict:
    first = steps[0][1] or 0
    out = []
    flags = []
    for i, (name, users) in enumerate(steps):
        prev = steps[i - 1][1] if i else None
        step_rate = (users / prev) if prev else (None if i else 1.0)
        out.append(
            {
                "step": name,
                "users": users,
                "from_previous": round(step_rate, 4) if step_rate is not None else None,
                "from_first": round(users / first, 4) if first else None,
                "lost": (prev - users) if prev is not None else 0,
            }
        )
        if prev is not None and users > prev:
            flags.append(f"'{name}' has more users than '{steps[i - 1][0]}': funnel is not strict or out of order")
        if users < min_users:
            flags.append(f"'{name}' has only {users:g} users: too few to judge")
    leaks = [s for s in out[1:] if s["from_previous"] is not None]
    biggest = max(leaks, key=lambda s: s["lost"], default=None)
    weakest = min(leaks, key=lambda s: s["from_previous"], default=None)
    return {
        "steps": out,
        "overall": out[-1]["from_first"] if len(out) > 1 else None,
        "biggest_leak": biggest["step"] if biggest else None,
        "weakest_step": weakest["step"] if weakest else None,
        "flags": flags,
    }


def report(data: dict[str, list[tuple[str, float]]], min_users: float = 100, gap: float = 10) -> dict:
    segments = {seg: analyse_segment(steps, min_users) for seg, steps in data.items()}
    result: dict = {"segments": segments, "comparisons": [], "flags": []}
    for seg, r in segments.items():
        result["flags"] += [f"{seg}: {f}" for f in r["flags"]]
    if len(data) > 1:
        names = [s for s, _ in next(iter(data.values()))]
        if any([s for s, _ in steps] != names for steps in data.values()):
            result["flags"].append("segments have different step lists; comparison uses matching step names only")
        totals: dict[str, float] = {}
        order: list[str] = []
        for steps in data.values():
            for name, users in steps:
                if name not in totals:
                    order.append(name)
                totals[name] = totals.get(name, 0) + users
        overall = analyse_segment([(n, totals[n]) for n in order], 0)
        result["total"] = overall
        base = {s["step"]: s["from_previous"] for s in overall["steps"]}
        for seg, r in segments.items():
            for s in r["steps"][1:]:
                ref = base.get(s["step"])
                if ref is None or s["from_previous"] is None:
                    continue
                diff = (s["from_previous"] - ref) * 100
                if abs(diff) >= gap:
                    result["comparisons"].append(
                        {
                            "segment": seg,
                            "step": s["step"],
                            "rate": s["from_previous"],
                            "overall": ref,
                            "gap_points": round(diff, 1),
                        }
                    )
        result["opportunities"] = opportunities(data, segments, min_users)
    return result


def opportunities(data: dict[str, list[tuple[str, float]]], segments: dict, min_users: float) -> list[dict]:
    """Extra final-step conversions per segment if one step matched the best segment's rate."""
    best: dict[str, tuple[float, str]] = {}
    for seg, steps in data.items():
        rows = segments[seg]["steps"]
        for i in range(1, len(rows)):
            rate = rows[i]["from_previous"]
            if rate is None or steps[i - 1][1] < min_users or rate > 1:
                continue
            name = rows[i]["step"]
            if name not in best or rate > best[name][0]:
                best[name] = (rate, seg)
    out = []
    for seg, r in segments.items():
        rows = r["steps"]
        final = rows[-1]["users"] if rows else 0
        for st in rows[1:]:
            rate = st["from_previous"]
            ref = best.get(st["step"])
            if not ref or ref[1] == seg or not rate or rate >= ref[0]:
                continue
            extra = final * (ref[0] / rate - 1)
            out.append(
                {
                    "segment": seg,
                    "step": st["step"],
                    "rate": rate,
                    "benchmark": ref[0],
                    "benchmark_segment": ref[1],
                    "extra_conversions": round(extra, 1),
                }
            )
    out.sort(key=lambda o: -o["extra_conversions"])
    return out


def pct(x: float | None) -> str:
    return "-" if x is None else f"{x * 100:.1f}%"


def format_text(r: dict) -> str:
    lines = []
    for seg, s in r["segments"].items():
        lines.append(f"Segment: {seg}  (overall {pct(s['overall'])})")
        lines.append(f"  {'step':28} {'users':>10} {'step conv':>10} {'from start':>11} {'lost':>9}")
        for st in s["steps"]:
            lines.append(
                f"  {st['step'][:28]:28} {st['users']:>10,.0f} {pct(st['from_previous']):>10} "
                f"{pct(st['from_first']):>11} {st['lost']:>9,.0f}"
            )
        if s["biggest_leak"]:
            lines.append(f"  Biggest leak (users lost): {s['biggest_leak']}; weakest step: {s['weakest_step']}")
        lines.append("")
    if r["comparisons"]:
        lines.append("Segment gaps vs total:")
        for c in sorted(r["comparisons"], key=lambda c: c["gap_points"]):
            lines.append(
                f"  {c['segment']:12} {c['step'][:28]:28} {pct(c['rate'])} vs {pct(c['overall'])} "
                f"({c['gap_points']:+.1f} pts)"
            )
        lines.append("")
    if r.get("opportunities"):
        lines.append("Opportunities (if the step converted like the best segment):")
        for o in r["opportunities"][:10]:
            lines.append(
                f"  {o['segment']:12} {o['step'][:28]:28} {pct(o['rate'])} -> {pct(o['benchmark'])} "
                f"({o['benchmark_segment']}): +{o['extra_conversions']:,.0f} conversions"
            )
        lines.append("")
    if r["flags"]:
        lines.append("Data checks:")
        lines += [f"  - {f}" for f in r["flags"]]
    return "\n".join(lines).rstrip()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Step conversion, drop-off and biggest leak from a funnel CSV.")
    ap.add_argument("csv", help="funnel CSV (step, users[, segment]), or - for stdin")
    ap.add_argument("--min-users", type=float, default=100, help="flag steps with fewer users (default 100)")
    ap.add_argument("--gap", type=float, default=10, help="flag segment gaps of at least N points (default 10)")
    ap.add_argument("--json", action="store_true", help="print JSON")
    args = ap.parse_args(argv)
    try:
        text = sys.stdin.read() if args.csv == "-" else Path(args.csv).read_text(encoding="utf-8-sig")
        data = read(text)
    except (OSError, ValueError, csv.Error) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    r = report(data, args.min_users, args.gap)
    print(json.dumps(r, indent=2) if args.json else format_text(r))
    return 1 if r["flags"] or r["comparisons"] else 0


if __name__ == "__main__":
    sys.exit(main())
