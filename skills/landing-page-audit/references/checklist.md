# Landing page review checklist

Use alongside `scripts/audit_page.py`. The script covers the items marked (auto).

## 5-second test (look at the first screen only, on a phone)

- [ ] What is offered, for whom, and what happens next is clear without scrolling
- [ ] Headline names the outcome, not the company (auto: H1 present and length)
- [ ] One primary CTA is visible (auto: CTA above the fold, heuristic)
- [ ] The hero image shows the product, result or a real person, not stock handshakes
- [ ] No auto-rotating slider in the hero (each slide halves attention, and they load slowly)

## Message match

- [ ] The headline repeats the promise of the ad, email or search query that brought the visitor
- [ ] Price, location or offer from the ad is visible on the page
- [ ] One page per audience/offer; no generic home page as an ad destination

## Action

- [ ] One primary action, the same label everywhere (auto: number of distinct CTA labels)
- [ ] Secondary action at most one (call or WhatsApp is common for local services)
- [ ] CTA repeated after each major section on long pages (auto: long page with one CTA)
- [ ] Click-to-call `tel:` and WhatsApp `https://wa.me/<number>` links on mobile for service businesses
- [ ] Navigation removed or reduced on paid-traffic pages

## Friction

- [ ] Form has 3-5 fields (auto: field count); run `lead-form-review`
- [ ] Mobile layout: tap targets at least 44x44 px, no horizontal scroll, readable 16px text
- [ ] No pop-up in the first seconds; exit-intent at most
- [ ] Page loads fast on 4G (run `page-speed-for-conversions` and PageSpeed Insights)

## Proof and trust

- [ ] Named testimonials with photo and a specific result (auto: markers found)
- [ ] Ratings with source and count, logos, numbers ("1,200+ clients")
- [ ] Guarantee or risk reversal; privacy link next to the form (auto)
- [ ] Real contact details: phone, address, business registration where relevant

## Hygiene (auto)

- [ ] `<title>` 30-60 characters, meta description 120-160
- [ ] `<meta name="viewport" content="width=device-width, initial-scale=1">`
- [ ] `lang` on `<html>`; one H1
- [ ] Images with width/height and alt; hero image not lazy-loaded

## Check IDs from audit_page.py

| Check | Severity | Meaning |
| --- | --- | --- |
| meta.title / meta.title_length | high / low | missing or odd-length title |
| meta.description / _length | medium / low | missing or odd-length description |
| meta.viewport / meta.viewport_zoom | high / medium / low | no responsive viewport, or zoom blocked |
| meta.lang, meta.noindex | low / info | no lang; page excluded from search |
| headline.missing / multiple / long / short | high / low / medium / low | H1 problems |
| cta.missing / above_fold / too_many / not_repeated | high / high / medium / low | CTA problems |
| form.fields / form.empty | medium / low | more than 7 visible fields; form without fields |
| proof.missing | high | no testimonials, ratings, counts, logos or review schema |
| trust.missing / trust.privacy | medium | no trust markers; form without privacy link |
| weight.html / inline_js / scripts / render_blocking / total | medium / low | page weight |
| images.dimensions / alt / lazy_hero | low / low / medium | image problems |

Known false positives: CTAs rendered only by JavaScript are invisible in saved HTML from
curl; icon fonts or SVG-only buttons need `aria-label` to be detected; "above the fold"
counts characters, not pixels, so a huge hero image can push a CTA down without the
script noticing.
