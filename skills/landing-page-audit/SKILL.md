---
name: landing-page-audit
description: Audit a landing page, service page or sales page for conversion problems with a deterministic script on the saved HTML - H1 presence and length, a call to action above the fold, number of competing CTAs, form field count, social proof (testimonials, ratings, customer counts, logos, review schema), trust markers (guarantees, privacy link, contact details), page weight (HTML size, scripts, render-blocking tags, images), meta title/description, viewport and lang - then a prioritised fix list. Use when the user asks to review, audit, roast or "CRO" a landing page, asks why a page does not convert or get leads, shares a page URL or HTML file, or before launching paid traffic to a page.
license: MIT
compatibility: Python 3.8+ standard library only. Works offline on a saved HTML file; never fetches the page.
metadata:
  author: Saizul Amin
  version: "0.1.0"
---

# Landing page audit

A fast, repeatable first pass over a page. The script finds the mechanical problems; you
add judgement about the offer, the audience and the copy.

Paths below are relative to this skill's folder (in Claude Code: `${CLAUDE_SKILL_DIR}`).

## When to use

- "Audit / review / roast this landing page", "why is nobody filling in the form?"
- A page URL or saved `.html` file plus a goal (leads, calls, bookings, sales)
- Before sending ad traffic, or after a redesign, to compare scores
- The starting point for the other skills in this collection

## When not to use

- Headline rewrite only: `value-proposition-writer`
- Button copy only: `cta-optimization`; one form only: `lead-form-review`
- Real speed numbers (LCP, INP, CLS): `page-speed-for-conversions` plus PageSpeed Insights
- SEO-only audits of content pages (keywords, internal links): use an SEO skill

## Workflow

1. **Get the goal and the page.** Ask for (or infer) the one conversion that matters:
   form lead, call, WhatsApp chat, booking, purchase. Ask who the traffic is (ads,
   organic, email) and the device split if known.
2. **Save the HTML (read-only).** The user saves it from the browser ("Save page as,
   HTML only") or, for public pages:
   ```bash
   curl -sL -A "Mozilla/5.0" -o page.html https://example.com/landing
   ```
   Pages rendered by JavaScript may be nearly empty with curl: then save from the
   browser after the page loads (DevTools > Elements > copy `<html>` outer HTML).
3. **Run the audit.**
   ```bash
   python3 scripts/audit_page.py page.html
   python3 scripts/audit_page.py page.html --json
   python3 scripts/audit_page.py page.html --fold-chars 400 --fail-on medium
   ```
   Exit 1 = findings at or above `--fail-on` (default `high`), 2 = unreadable file.
   "Above the fold" is a heuristic: the first `--fold-chars` (default 600) characters of
   visible text. Confirm on a 375x812 screenshot when the result matters.
4. **Look at the page yourself** (screenshot or the HTML) for what the script cannot
   judge, using [references/checklist.md](references/checklist.md): is the offer clear in
   5 seconds, does the page match the ad, is there one primary action, does the proof
   sit next to the CTA, does the mobile view hide the CTA under a slider?
5. **Prioritise.** Order fixes by expected impact x ease, not by severity alone:
   1. Message: headline/offer clarity and ad-to-page match
   2. Action: one primary CTA above the fold, repeated after each section
   3. Friction: form fields, phone formats, page speed on mobile
   4. Proof and trust next to the CTA
   5. Hygiene: meta, dimensions, alt text
6. **Hand off** to the specialist skill for each area that needs work (headline,
   CTAs, form, proof, speed) and to `ab-test-ideas` for changes worth testing rather
   than shipping.
7. **Re-run** after changes and show the before/after score and findings.

## Output

```
Landing page audit: bookkeeping.html - score 54/100 (goal: quote requests from Google Ads)

Top 5 fixes (impact x ease)
1. No CTA above the fold on mobile -> move "Get my free quote" under the H1 (cta.above_fold)
2. H1 "Welcome to Ledgerly" says nothing -> "Your books closed by the 10th, every month"
3. 9-field form -> name, email, phone (optional), "What do you need help with?"
4. No proof near the form -> 2 named testimonials + "4.9/5 from 212 Google reviews"
5. 4 render-blocking scripts in <head> -> defer jQuery and the slider; drop the unused pixel

Also: no meta description, 2 images without dimensions, no privacy link by the form.
Worth testing (not just shipping): hero with price vs without -> see ab-test-ideas.
```

The score is a checklist score, not a conversion prediction. Say so when you report it.
