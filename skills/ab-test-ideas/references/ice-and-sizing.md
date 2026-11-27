# ICE scoring and test sizing

## ICE rubric (1-10)

| Score | Impact | Confidence | Ease |
| --- | --- | --- | --- |
| 9-10 | changes the main decision for most visitors (offer, price, form length) | direct evidence: past test, strong data from this page | copy/config change, under 1 hour |
| 6-8 | clear friction point on a key step | indirect evidence: heatmaps, recordings, survey | a day of design/dev |
| 3-5 | visible but secondary element | best practice, competitor does it | several days, multiple teams |
| 1-2 | cosmetic | gut feeling | weeks, new tooling |

- Mean ICE (default) keeps one weak dimension from killing an idea; product ICE
  (`--method product`) punishes ideas weak on any dimension. Pick one and keep it.
- Score in a group and compare later against results to calibrate.
- PIE (potential, importance, ease) works the same way: put potential in `impact`,
  importance in `confidence` if you prefer it; document the choice.

## Hypothesis template

> Because we saw **[evidence]**, we believe that **[change]** on **[page]** for
> **[audience]** will increase **[metric]**. We will know when **[metric]** changes by
> **[MDE]** after **[N] visitors per variant**.

One primary metric per test. Add guardrails: lead quality (sales-qualified rate),
revenue per visitor, refund rate, bounce rate.

## Sample size

`ice_backlog.py` uses the two-sided two-proportion z-test:

n per variant = (z(1-alpha/2) * sqrt(2 * pbar * (1 - pbar)) + z(power) * sqrt(p1(1-p1) + p2(1-p2)))^2 / (p2 - p1)^2

with p1 = baseline, p2 = baseline * (1 + MDE), pbar = (p1 + p2) / 2. Weeks =
2 * n / weekly visitors (two variants, 50/50 split).

Rules of thumb at alpha 0.05, power 0.8:

| Baseline | MDE +10% | MDE +20% | MDE +40% |
| --- | --- | --- | --- |
| 1% | ~163,000 | ~43,000 | ~12,000 |
| 3% | ~53,000 | ~14,000 | ~3,800 |
| 10% | ~15,000 | ~3,800 | ~1,100 |

(visitors per variant, rounded). Low-traffic sites should test bigger changes, test
higher in the funnel (CTA clicks, form starts) or use sequential/Bayesian tools with care.

## Running tests well

- Run whole weeks (weekday/weekend mix); at least 1-2 weeks even with enough traffic.
- Do not peek and stop at the first significant day; decide the duration up front.
- Check sample ratio mismatch (50/50 split should be close to 50/50).
- Exclude internal traffic and bots; QA both variants on mobile and desktop.
- Client-side tools: keep anti-flicker timeouts short (see `page-speed-for-conversions`).
- Document every test: hypothesis, dates, traffic, result, decision, learning.

## Idea sources by finding

| Finding | Test idea |
| --- | --- |
| Few CTA clicks, scroll maps show visitors reach the CTA | CTA copy/offer, risk reversal under the button |
| Visitors do not scroll past the hero | headline/offer clarity, move proof up |
| Form starts high, submits low | fewer fields, two-step form, phone format fix |
| Mobile converts far below desktop | sticky CTA bar, click-to-call/WhatsApp, speed |
| Rage clicks on non-links | make the element a link, or remove the affordance |
| Pricing page exits | add comparison, FAQ on objections, guarantee |
