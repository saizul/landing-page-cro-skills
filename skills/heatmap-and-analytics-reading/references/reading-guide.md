# Reading heatmaps, recordings and funnels

## Before you read anything

- [ ] Date range: 2-4 full weeks, no big campaign or design change inside it
- [ ] Enough data: roughly 1,000+ page views per device for heatmaps; 100+ users per funnel step
- [ ] Device split: separate mobile and desktop heatmaps (different layouts)
- [ ] Page version: heatmap taken on the current design (tools mix versions after redesigns)
- [ ] Tool sampling and consent: is the tool recording all visits or a sample? Consent
      banners can remove 20-60% of visitors from analytics in some regions

## Scroll maps

- Find the lines where 75%, 50% and 25% of visitors are still on the page.
- Is the primary CTA above the 75% line? Is key proof above the 50% line?
- A sharp drop at one point = a "false bottom" (a full-width image, a footer-like band,
  big whitespace) that looks like the end of the page.
- Long pages are fine if the people who matter scroll; compare converters vs non-converters.

## Click maps

| Pattern | Likely meaning | Action |
| --- | --- | --- |
| Many clicks on non-links (images, headings, price rows) | visitors expect more detail | make it a link or add the detail |
| CTA gets few clicks but is seen (scroll map) | offer or label is weak | CTA copy/offer test |
| Nav links get more clicks than the CTA | visitors look for price, proof or info | answer it on the page; reduce nav |
| Clicks on the logo | visitors want to leave or restart | check message match from the ad |
| Clicks spread over many elements | no clear hierarchy | one primary CTA |

## Rage clicks, dead clicks, quick backs (Clarity terms)

- Rage clicks: repeated clicks in one spot. Often broken buttons, slow responses, or
  elements that look clickable. Watch the recordings.
- Dead clicks: clicks with no effect. Same causes; very common on mobile carousels.
- Quick backs: visitor leaves and returns quickly; content did not match expectation.
- Excessive scrolling: searching for something; check what they finally click.

## Session recordings

- Filter: non-converters on the leaking step, one device at a time.
- Watch 10-20 sessions; write one line per session; count patterns.
- Look for hesitation (cursor hovering near CTA), form field re-typing, error messages,
  zooming on mobile (text too small), and tab switching (comparing competitors).

## Funnels

- Strict funnels count only users who did every step in order; open funnels can show a
  later step with more users. `funnel_report.py` flags increases.
- The biggest absolute loss is usually at the top; the weakest step rate is often more
  fixable. Report both (the script does).
- Compare segments: device, source/medium, campaign, new vs returning, country.
  A segment gap of 10+ points on one step is worth a look.
- Watch for tracking breaks: a step at 98-100% (duplicate events) or at 0% (event missing).

## Form analytics

- Drop-off per field: the field after which most visitors leave.
- Time per field: long time = confusion or lookup (company registration, budget).
- Error rate per field: phone and email patterns are the usual suspects.

## Common misreadings

- Heatmap colours are relative to the page, not absolute: "red" may mean 3 clicks.
- Blended device heatmaps put mobile clicks on desktop coordinates.
- Survivorship: recordings of converters show what worked for people who were going to
  convert anyway.
- Correlation: "visitors who watch the video convert 3x" does not mean the video causes it.
- Small segments swing wildly week to week; check the counts before the percentages.

## Funnel CSV format for funnel_report.py

```csv
segment,step,users
desktop,Landing page view,4000
desktop,Form started,700
desktop,Form submitted,350
mobile,Landing page view,8000
mobile,Form started,600
mobile,Form submitted,170
```

`segment` is optional; `users` may be named sessions, visitors, count, events or value.
