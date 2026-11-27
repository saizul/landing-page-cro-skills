---
name: social-proof-and-trust
description: Find, grade and improve social proof and trust signals on landing and service pages - an inventory script on the saved HTML finds testimonials and grades them (name, role/company, photo, specific result), ratings and review counts, schema.org AggregateRating, review widgets (Trustpilot, Google reviews, G2), client logos, customer counts, press mentions, guarantees and risk reversal, security and certification badges, contact details and policy links; a checklist then covers collecting testimonials ethically, placement next to CTAs, guarantees that convert and local trust signals. Use when the user asks to add testimonials, reviews, logos, trust badges or a guarantee, says visitors "don't trust us", has a new business without reviews, or wants proof placed better on a page.
license: MIT
compatibility: Python 3.8+ standard library only. Works offline on a saved HTML file.
metadata:
  author: Saizul Amin
  version: "0.1.0"
---

# Social proof and trust

Proof only works when it is specific, attributable and next to the decision. Never
invent or "improve" testimonials, ratings or numbers.

Paths below are relative to this skill's folder (in Claude Code: `${CLAUDE_SKILL_DIR}`).

## When to use

- "Add testimonials / reviews / trust badges", "visitors don't trust us"
- A page with anonymous quotes ("Great service! - John") or no proof at all
- A new business that needs proof without many customers yet
- Writing a guarantee or risk-reversal line

## When not to use

- Reputation management and replying to reviews: out of scope
- Review schema for SEO rich results only: use an SEO/structured-data skill
- Overall page review: `landing-page-audit` (it detects proof markers too)

## Workflow

1. **Inventory what exists (read-only).**
   ```bash
   python3 scripts/proof_inventory.py page.html
   python3 scripts/proof_inventory.py page.html --json --fail-on medium
   ```
   Exit 1 = findings at or above `--fail-on` (default `high`). Also ask what proof exists
   off the page: Google/Facebook reviews, client list, case studies, awards, press,
   years in business, numbers served.
2. **Grade it** against [references/checklist.md](references/checklist.md). A strong
   testimonial has a full name, role/company, photo, a specific result and addresses an
   objection. A strong number has a source ("4.9/5 from 212 Google reviews").
3. **Fill the gaps** with real material only:
   - Ask 5 recent happy customers 3 questions (template in the checklist); get written
     permission to publish name, photo and company.
   - New business: founder story with photo, credentials, process transparency, a
     strong guarantee, pilot-customer results, "as featured" only if true.
4. **Place proof at decision points:** a one-line proof next to the hero CTA
   (rating or customer count), logos under the hero, the testimonial that answers the
   main objection right above the form, guarantee next to the button.
5. **Write the guarantee** with a clear promise, timeframe and remedy ("If your books
   are not closed by the 10th, that month is free"). Confirm the user will honour it.
6. **Deliver** the HTML blocks (testimonial cards, rating line, guarantee box) and, if
   reviews are real and on-page, the `AggregateRating`/`Review` JSON-LD. Re-run the
   script to show the new inventory.

## Output

```
Proof inventory: services.html - score 47/100
Testimonials: 2, both anonymous ("Great work! - A happy client"), no photos, no results
Ratings: none; logos: 0; guarantee: none; contact: email only; no privacy link

Plan
1. Above the form: Nadia Rahman, Owner, Rahman Foods (photo) - "Month-end went from 9
   days to 2." (ask permission; she already wrote this in a Google review)
2. Under the hero CTA: "4.9/5 from 212 Google reviews" linking to the Google profile
3. Logo strip: 5 client logos (permission list attached)
4. Guarantee box next to the button: "Books closed by the 10th or the month is free"
5. Footer: phone + WhatsApp, office address, trade licence number, privacy policy

Do not publish: the two anonymous quotes (cannot be verified).
```
