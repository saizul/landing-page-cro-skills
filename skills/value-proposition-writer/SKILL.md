---
name: value-proposition-writer
description: Write and score value propositions, headlines and subheadlines for landing pages, service pages and ads. Gathers customer, problem, outcome and proof, drafts variants with proven frameworks (outcome + timeframe, problem-agitate-solve, before-after-bridge, "X for Y", jobs-to-be-done, Bangla/local market variants), then scores each headline/subhead pair with a deterministic script - length, jargon and buzzword list, unproven superlatives, specificity (numbers, timeframes, prices, percentages), you-vs-we focus, outcome verbs, readability. Use when the user asks for a better headline, hero copy, tagline, value proposition or USP, says visitors "don't get what we do", wants headline variants for an A/B test, or shares a page whose H1 is vague.
license: MIT
compatibility: Python 3.8+ standard library only.
metadata:
  author: Saizul Amin
  version: "0.1.0"
---

# Value proposition writer

Clear beats clever. The goal is a headline a stranger understands in five seconds and a
subhead that says who it is for, how it works or why to believe it.

Paths below are relative to this skill's folder (in Claude Code: `${CLAUDE_SKILL_DIR}`).

## When to use

- "Rewrite my headline", "hero section copy", "what should the H1 say?"
- A vague H1 ("Welcome to...", "Innovative solutions for your business")
- Headline variants for an A/B test or ad/landing page message match
- Positioning a service against competitors in one sentence

## When not to use

- Button text: `cta-optimization`
- Whole-page structure review: `landing-page-audit`
- Long-form sales copy or blog posts: out of scope; use a copywriting/content skill

## Workflow

1. **Collect the inputs** (ask briefly; do not invent facts):
   - Customer: who exactly, and what they are trying to get done
   - Problem: the pain in their words (reviews, sales calls, support tickets are gold)
   - Outcome: the result, measurable if possible (time, money, risk, effort)
   - Mechanism: how it works, in one line
   - Proof: numbers, clients, guarantee, years, ratings
   - Alternatives: what they use today instead
   Never put a number in a headline that the user has not confirmed.
2. **Score the current headline** to have a baseline:
   ```bash
   python3 scripts/score_headline.py --html page.html
   python3 scripts/score_headline.py --headline "Innovative solutions for growth" --subhead "We help businesses"
   ```
3. **Draft 5-8 variants** with different frameworks from
   [references/frameworks.md](references/frameworks.md) (outcome + timeframe, problem
   first, "X for Y", before/after, objection-killer). Keep each headline 6-12 words; put
   detail in the subhead. For Bangladesh/local audiences consider a Bangla variant and
   local proof (city, bKash/Nagad payment, WhatsApp).
4. **Score all variants** in one run and drop the weak ones:
   ```bash
   python3 scripts/score_headline.py --file variants.txt          # "headline | subhead" per line
   python3 scripts/score_headline.py --file variants.txt --json --min-score 75
   python3 scripts/score_headline.py --file variants.txt --jargon our-banned-words.txt
   ```
   The score checks form, not truth or fit. A 100 can still be wrong for the audience;
   a 70 can be right. Use it to remove jargon and vagueness, then choose with judgement.
5. **Pick 1 recommendation + 2 alternatives**, each with the reasoning (which pain, which
   proof). Offer the two most different ones as an A/B test (see `ab-test-ideas`).
6. **Check message match**: the headline must echo the ad or search query that brings the
   traffic. If there are several ad groups, suggest one headline per ad group.

## Output

```
Current: "Welcome to Synergy Solutions" - 54/100 (no outcome, nothing specific, brand-only)

Recommended
  H1:  Your books closed by the 10th, every month            (score 100)
  Sub: Monthly bookkeeping for small businesses from $149. A named accountant,
       tax-ready reports and no year-end panic.
  Why: owners' top complaint is late numbers; "$149" pre-qualifies; "named accountant"
       answers "will I get a junior?"

Alternatives
  B (problem first): Stop chasing receipts at year-end (score 80, no subhead yet)
  C (proof first):   1,200 small businesses trust us with their books (score 85, no subhead yet)

Test: A vs B on the Google Ads page; primary metric quote requests.
Needs confirmation: is "$149" the current starting price?
```
