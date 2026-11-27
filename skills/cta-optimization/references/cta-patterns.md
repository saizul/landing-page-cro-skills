# CTA patterns

## Copy patterns

| Situation | Weak | Better |
| --- | --- | --- |
| Lead form for a service | Submit / Contact us | Get my free quote / Request a callback |
| Free trial | Sign up | Start my 14-day free trial |
| Demo / consultation | Book now | Book a 15-minute call |
| Pricing | Learn more | See plans and pricing |
| Download | Download | Get the checklist (PDF) |
| E-commerce | Buy | Add to cart - ships tomorrow |
| Newsletter | Subscribe | Send me the weekly tips |
| Local service on mobile | Contact | Call now / Chat on WhatsApp |
| Bangla audience | Submit | ফ্রি কোট নিন / কল করুন |

Rules:

1. Start with a verb; name the outcome, not the action ("Get my plan" not "Submit").
2. 2-5 words on the button; put reassurance in microcopy under it.
3. Same label for the same action everywhere; different actions get different labels.
4. The label must be true about the next step (no "Instant quote" in front of a 3-day wait).
5. Icon-only buttons need `aria-label`; analytics and screen readers read it.

## Microcopy under the button

- "No credit card required" / "Cancel anytime"
- "Takes 30 seconds" / "3 quick questions"
- "We reply within 1 business day" / "Reply on WhatsApp in under 1 hour"
- "Join 1,200 businesses" (proof right at the decision point)

## Hierarchy and placement

- One primary CTA style (solid, high-contrast colour used nowhere else).
- At most one secondary style (outline or text link): call, WhatsApp, "See pricing".
- Primary CTA in the first screen next to the headline, after each proof block and at
  the end. On long pages, a sticky bottom bar on mobile.
- Tap target at least 44x44 px with space around it; full-width buttons on phones.
- Remove navigation and unrelated links from paid-traffic landing pages.

## Click-to-call and WhatsApp

```html
<a class="btn" href="tel:+8801712345678">Call +880 1712-345678</a>
<a class="btn btn-secondary" href="https://wa.me/8801712345678?text=Hi%2C%20I%27d%20like%20a%20quote">
  Chat on WhatsApp</a>
```

`wa.me` takes the number in international format without `+`, spaces or dashes. Track
both as conversions (click events) in analytics.

## Flags from list_ctas.py

| Flag | Meaning | Fix |
| --- | --- | --- |
| vague | label is in the vague list ("Submit", "Click here", "Learn more"...) | verb + outcome |
| empty | no text, aria-label, title or image alt | add text or `aria-label` |
| long | more than `--max-words` words (default 6) | 2-5 words + microcopy |
| dead-link | CTA-styled link to `#`, `javascript:` or no href | real URL/anchor or `<button>` |
| same-label | one label, several destinations | one label per destination |
| generic-submit | form submit says Submit/Send/Go/Continue | say what the visitor gets |

Known limits: buttons injected by JavaScript are not in saved HTML from curl; save the
rendered DOM from the browser instead.
