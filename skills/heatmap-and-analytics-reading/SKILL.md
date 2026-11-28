---
name: heatmap-and-analytics-reading
description: Read heatmaps, scroll maps, click maps, session recordings, form analytics and funnel reports (GA4, Microsoft Clarity, Hotjar, Looker Studio exports) and turn them into landing page fixes and test ideas - a script reads a funnel CSV (step, users, optional segment such as device or source) and reports step conversion, drop-off, the biggest leak, segment gaps versus the total, the extra conversions from matching the best segment and data problems (non-strict funnels, tiny samples); checklists cover scroll-depth fold lines, rage and dead clicks, attention on CTAs, mobile vs desktop, traffic source mix and common misreadings. Use when the user shares a heatmap or funnel screenshot or export, asks where visitors drop off, what the scroll map means, why mobile converts worse, or how to analyse Clarity/Hotjar/GA4 data for a landing page.
license: MIT
compatibility: Python 3.8+ standard library only. Works on exported CSV; never connects to analytics accounts.
metadata:
  author: Saizul Amin
  version: "0.1.0"
---

# Heatmap and analytics reading

Data shows where visitors struggle, not why. Combine numbers (funnel) with behaviour
(heatmaps, recordings) and voice (surveys) before deciding.

Paths below are relative to this skill's folder (in Claude Code: `${CLAUDE_SKILL_DIR}`).

## When to use

- "Where do visitors drop off?", "what does this scroll map tell us?"
- A funnel export or screenshot from GA4, Clarity, Hotjar or Looker Studio
- Mobile converts far worse than desktop; one traffic source converts badly
- Turning analytics into a prioritised fix list or test ideas

## When not to use

- Setting up tracking, GA4 events or tag manager: use an analytics setup skill
- Statistical analysis of A/B test results: a statistics skill (`ab-test-ideas` sizes tests)
- Asking for account credentials: never; work on exports and screenshots the user shares

## Workflow

1. **Frame the question.** Which page, which conversion, which date range (at least 2
   full weeks, no campaign changes in between), which segments (device, source, new vs
   returning). Ask for exports, not logins.
2. **Quantify the funnel.** Export steps with users per step (GA4 Explore > Funnel
   exploration > export, or build the CSV by hand) and run:
   ```bash
   python3 scripts/funnel_report.py funnel.csv
   python3 scripts/funnel_report.py funnel-by-device.csv --gap 10 --min-users 200
   python3 scripts/funnel_report.py funnel.csv --json
   ```
   CSV columns: `step`, `users` (or sessions/count), optional `segment`. Exit 1 = data
   problems or segment gaps flagged, 2 = unreadable CSV. Fix data problems (steps out of
   order, non-strict funnel, tiny samples) before drawing conclusions.
   With segments, the report also sizes **opportunities**: extra final conversions per
   segment if one step converted like the best segment (benchmarks need `--min-users`
   on the previous step). Start behaviour research on the largest one.
3. **Read behaviour on the leaking step** with
   [references/reading-guide.md](references/reading-guide.md): scroll map (where 50% and
   25% of visitors stop, is the CTA above those lines?), click map (clicks on
   non-clickable elements, ignored CTAs), rage/dead clicks, recordings of non-converters
   (watch 10-20 sessions per segment, note patterns, not anecdotes), form analytics
   (field with most drop or time).
4. **Segment before concluding.** Mobile and desktop on separate heatmaps; paid vs
   organic; new vs returning. A blended heatmap hides both stories.
5. **Write findings as evidence -> interpretation -> action**, each with a confidence
   level, and pass test-worthy items to `ab-test-ideas` (with the evidence column filled).
6. **Say what you cannot conclude** (small samples, short date ranges, sampling in the
   tool, consent-mode gaps in analytics).

## Output

```
Funnel (Nov 1-28, all devices): landing 12,000 -> form submit 520 (4.3%)
Biggest leak: "Scrolled past hero" -> "Form started": 16.7% (6,500 users lost)
Segments: mobile form-submit rate 28.3% vs 40.0% total (-11.7 pts)
Opportunity: mobile "Form started" at desktop's rate = +227 submissions

Evidence -> interpretation -> action
1. Mobile scroll map: 48% never reach the form (2.5 screens down); CTA only at the bottom
   -> visitors who want to act cannot see how -> sticky "Get my quote" bar on mobile (ship)
2. Clarity: 310 dead clicks on the price table rows -> visitors expect detail -> link rows
   to the FAQ (ship)
3. Form analytics: 38% drop at "Phone" on mobile; recordings show +880 rejected
   -> fix the pattern (bug, ship now; see lead-form-review)
4. Desktop click map: 4% click the hero CTA, 11% click "Pricing" in nav
   -> price is the real question -> test price in the hero (ab-test-ideas, confidence 6)

Not concluded: paid social segment has 140 users - too few to judge.
```
