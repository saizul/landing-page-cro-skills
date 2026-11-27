---
name: cta-optimization
description: Improve calls to action on landing pages, service pages and emails - lists every button and link on a saved page with its accessible text, destination and position using a script, flags vague labels ("Submit", "Click here", "Learn more", "Read more"), icon-only buttons without text, overlong labels, dead links (#, javascript:), generic form submits and one label pointing to different places, then rewrites CTAs with first-person, outcome-first patterns, placement rules, primary vs secondary hierarchy and click-to-call/WhatsApp CTAs for mobile. Use when the user asks to improve buttons, CTA copy or placement, says people do not click, wants CTA variants to test, or a page has many competing buttons.
license: MIT
compatibility: Python 3.8+ standard library only. Works offline on a saved HTML file.
metadata:
  author: Saizul Amin
  version: "0.1.0"
---

# CTA optimization

A CTA should tell visitors what they get and what happens next. Inventory the page's
buttons first, then fix copy, hierarchy and placement.

Paths below are relative to this skill's folder (in Claude Code: `${CLAUDE_SKILL_DIR}`).

## When to use

- "Improve my buttons", "better CTA text", "nobody clicks Book now"
- A page with many competing buttons, or icon-only buttons
- CTA variants for an A/B test; CTA copy for emails and ads that point to the page

## When not to use

- The form behind the CTA: `lead-form-review`
- Headline and offer: `value-proposition-writer`
- Full page review: `landing-page-audit` (it also counts CTAs)

## Workflow

1. **Know the primary action** (one) and the secondary (at most one, often call or
   WhatsApp). Ask what happens after the click: form, calendar, checkout, chat.
2. **Inventory the page (read-only).**
   ```bash
   python3 scripts/list_ctas.py page.html
   python3 scripts/list_ctas.py page.html --only-flagged
   python3 scripts/list_ctas.py page.html --ctas-only --csv > ctas.csv   # copy review sheet
   python3 scripts/list_ctas.py page.html --json
   ```
   Exit 1 = flags found. Links inside `<nav>` and `<footer>` are listed but only checked
   for missing text. A CTA is a `<button>`, a submit input, a link styled as a button
   (`btn`, `button`, `cta` class or `role=button`), or a `tel:`/`wa.me` link.
3. **Diagnose hierarchy.** Count distinct CTA labels: more than one primary label means
   visitors choose between options instead of acting. Make the primary CTA visually
   dominant and identical in wording across the page.
4. **Rewrite** each flagged CTA with the patterns in
   [references/cta-patterns.md](references/cta-patterns.md):
   - Verb + outcome, 2-5 words: "Get my free quote", "See plans and pricing"
   - First person often helps ("Start my trial"); test it, do not assume
   - Reduce risk next to the button: "No credit card", "Takes 30 seconds", "Reply in 1 hour"
   - Match the next step: do not say "Get started" if the next step is a 12-field form
5. **Placement.** Primary CTA in the first screen next to the headline, again after each
   proof section and at the end; sticky bottom bar or WhatsApp button on mobile for
   service businesses.
6. **Deliver** a before/after table, the HTML changes (labels, `aria-label` for icon
   buttons, real `href`s) and 1-2 variants worth testing (`ab-test-ideas`).
7. **Verify** by re-running `scripts/list_ctas.py` until there are no `vague`, `empty` or
   `dead-link` flags.

## Output

```
22 buttons/links, 9 CTAs, 7 flagged; 7 different CTA labels (too many)

| # | Now | Problem | New |
| 5 | Learn more -> /services | vague | See what's included |
| 8 | (icon) javascript:void(0) | empty, dead-link | <button aria-label="Open chat">, or remove |
| 15 | Submit | generic-submit | Get my free quote |

Hierarchy: primary "Get my free quote" (hero, after testimonials, footer);
secondary "Call +880 1712-345678" (tel: link, mobile sticky bar). Remove
"Download brochure" and "Subscribe" from this page.
Test: "Get my free quote" vs "Get my quote in 24 hours" on the hero button.
```
