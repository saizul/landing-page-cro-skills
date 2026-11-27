---
name: ab-test-ideas
description: Build and prioritise an A/B test backlog for landing pages and lead funnels - turns audit findings, analytics, heatmaps and customer research into evidence-based hypotheses ("Because we saw X, we believe Y for Z will increase metric"), then a script scores a CSV of ideas with ICE (impact, confidence, ease; mean or product), ranks them, writes the hypothesis statements, flags ideas with no metric, no evidence, unjustified confidence or duplicates, and computes the sample size per variant and weeks needed from baseline conversion rate, weekly visitors and minimum detectable effect so underpowered tests are caught before they start. Use when the user asks what to A/B test, wants a CRO roadmap or testing backlog, asks how long a test needs to run or how many visitors it needs, or has a list of ideas to prioritise.
license: MIT
compatibility: Python 3.8+ standard library only.
metadata:
  author: Saizul Amin
  version: "0.1.0"
---

# A/B test ideas

Tests should come from evidence, have one primary metric and enough traffic to reach a
decision. Many small sites cannot detect small lifts: ship obvious fixes, test bold ones.

Paths below are relative to this skill's folder (in Claude Code: `${CLAUDE_SKILL_DIR}`).

## When to use

- "What should we A/B test?", "build a CRO roadmap", "prioritise these ideas"
- "How long should this test run?", "how many visitors do we need?"
- After `landing-page-audit` or `heatmap-and-analytics-reading`, to turn findings into tests

## When not to use

- Reading results of a finished test in depth (sequential testing, Bayesian analysis):
  use a statistics/analytics skill; this skill sizes and prioritises tests
- Setting up a testing tool or tagging: tool documentation
- Obvious bugs (broken form, missing viewport): fix them, do not test them

## Workflow

1. **Gather evidence** before ideas: audit findings, funnel drop-offs, heatmap and
   recording observations, form analytics, survey and sales-call quotes. Each idea must
   point to one piece of evidence.
2. **Write ideas into a CSV** (start from [assets/ideas-template.csv](assets/ideas-template.csv)
   or `python3 scripts/ice_backlog.py --template > ideas.csv`). Columns: idea, page,
   change, audience, metric, evidence, impact, confidence, ease (1-10), baseline
   (conversion rate), weekly_visitors.
   Score with the rubric in [references/ice-and-sizing.md](references/ice-and-sizing.md);
   be strict on confidence (8+ only with direct evidence).
3. **Rank and size.**
   ```bash
   python3 scripts/ice_backlog.py ideas.csv
   python3 scripts/ice_backlog.py ideas.csv --mde 0.15 --max-weeks 4 --top 10
   python3 scripts/ice_backlog.py ideas.csv --method product --format csv > backlog.csv
   python3 scripts/ice_backlog.py ideas.csv --json --strict
   ```
   `--mde` is the relative lift to detect (0.2 = +20%). Exit 2 = invalid input (scores
   outside 1-10, non-numeric values); with `--strict`, exit 1 when any idea is flagged.
4. **Decide per idea:**
   - High ICE and testable in the time limit: test it.
   - `underpowered`: test a bolder version, test on a higher-traffic page or a higher
     funnel metric (form starts), or ship it and monitor (just-do-it).
   - `no-evidence`: research first or lower confidence.
5. **Write a test plan** for the top 1-3: hypothesis, variants (one main change each),
   primary metric, guardrail metrics (lead quality, bounce rate, revenue per visitor),
   audience and device, sample size, duration in full weeks (at least 1-2 business
   cycles), and the stopping rule: do not stop early when it "looks significant".
6. **After the test:** record result, learning and next idea in the CSV (`status`).

## Output

```
| # | Idea | I | C | E | ICE | Sample/variant | Weeks | Flags |
| 1 | Cut form to 4 fields | 8 | 8 | 7 | 7.67 | 17511 | 8.8 | underpowered |
| 2 | Outcome CTA label | 6 | 7 | 10 | 7.67 | 13450 | 6.7 | underpowered |

1. Because we saw 62% abandon after field 3, we believe that removing company, website
   and job title fields on /contact for mobile visitors will increase form submissions.

Recommendation: at 4,000 visitors/week a +20% lift takes ~9 weeks. Ship the CTA label
(low risk), and test the form change with form starts -> submissions as the metric,
or as a bolder 2-field form (+40% MDE: ~2.5 weeks).
```
