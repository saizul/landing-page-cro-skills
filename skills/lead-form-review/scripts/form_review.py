#!/usr/bin/env python3
"""Review the lead forms in a saved HTML page for friction and data quality.

Per form it reports every visible field (type, name, label, required,
autocomplete, pattern) and checks:

  * field count and how many are required; optional fields not marked
  * fields without a real label (placeholder-only, or nothing at all)
  * missing or disabled autocomplete on name, email, phone, address fields
  * email fields that are not type=email, phone fields that are not type=tel,
    phone fields typed as number (drops the leading 0 and the +)
  * phone pattern/maxlength that rejects valid numbers for the countries you
    serve; Bangladesh (+880) samples are built in, plus international E.164
  * privacy / no-spam note near the form, generic submit text, GET forms that
    put personal data in the URL, CAPTCHA friction, long selects, confirm-email

Test a phone regex on its own with --phone-pattern REGEX.

Read-only and offline. Exit codes: 0 = no findings at or above --fail-on,
1 = findings, 2 = error.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

SEVERITIES = ["info", "low", "medium", "high"]
PHONE_SAMPLES = {
    "BD": [
        ("+8801712345678", True),
        ("01712345678", True),
        ("8801712345678", False),
        ("+880 1712-345678", False),
        ("01912 345678", False),
    ],
    "INTL": [("+447911123456", True), ("+14155550123", True), ("+919812345678", False)],
    "US": [("4155550123", True), ("(415) 555-0123", False), ("+14155550123", False)],
}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
HIDDEN = {"hidden", "submit", "button", "reset", "image"}
PRIVACY_RE = re.compile(
    r"privacy|never (share|sell)|no spam|don't spam|unsubscribe|gdpr|we respect your|your data|"
    r"গোপনীয়তা",
    re.I,
)
GENERIC_SUBMIT = {"submit", "send", "go", "ok", "send message", "submit form", "enter", "continue", "next", ""}
CAPTCHA_RE = re.compile(r"g-recaptcha|h-captcha|cf-turnstile|captcha", re.I)
OPTIONAL_RE = re.compile(r"optional|\(opt\)|ঐচ্ছিক", re.I)
KIND_RULES = [
    ("email", re.compile(r"e-?mail", re.I), "email"),
    ("phone", re.compile(r"phone|mobile|tel|whatsapp|cell|contact.?number", re.I), "tel"),
    ("company", re.compile(r"company|organi[sz]ation|business", re.I), "organization"),
    ("address", re.compile(r"address|street|city|zip|postal|postcode", re.I), "street-address"),
    (
        "name",
        re.compile(r"(^|[\s_-])(full.?name|first(.?name)?|last(.?name)?|surname|fname|lname|name)($|[\s_-])", re.I),
        "name",
    ),
]


def field_kind(field: dict) -> str:
    if field["type"] == "email":
        return "email"
    if field["type"] == "tel":
        return "phone"
    hay = f"{field['name']} {field['id']} {field['autocomplete']}"
    for kind, rx, _ in KIND_RULES:
        if rx.search(hay):
            return kind
    for text in (field["label"], field["placeholder"]):
        for kind, rx, _ in KIND_RULES:
            if text and rx.search(text):
                return kind
    return "other"


class FormParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.forms: list[dict] = []
        self._form: dict | None = None
        self._labels: list[dict] = []
        self.label_for: dict[str, str] = {}
        self.ids_text: dict[str, list[str]] = {}
        self._id_stack: list[str] = []
        self._select: dict | None = None
        self._button: dict | None = None
        self._skip = 0
        self._after: dict | None = None
        self.captcha_anywhere = False

    def handle_starttag(self, tag, attrs_list):  # noqa: PLR0912
        a = {k.lower(): (v or "") for k, v in attrs_list}
        if tag in ("script", "style", "template"):
            self._skip += 1
            if tag == "script" and CAPTCHA_RE.search(a.get("src", "")):
                self.captcha_anywhere = True
        if a.get("id") and tag not in VOID:
            self._id_stack.append((tag, a["id"]))
            self.ids_text.setdefault(a["id"], [])
        if CAPTCHA_RE.search(a.get("class", "")) and self._form is not None:
            self._form["captcha"] = True
        if tag == "form":
            self._after = None
            self._form = {
                "id": a.get("id") or a.get("name") or f"form-{len(self.forms) + 1}",
                "action": a.get("action", ""),
                "method": (a.get("method") or "get").lower(),
                "fields": [],
                "submit_text": None,
                "text": [],
                "after_text": [],
                "captcha": False,
            }
        elif tag == "label":
            self._labels.append({"for": a.get("for", ""), "text": [], "fields": []})
        elif tag in ("input", "select", "textarea") and self._form is not None:
            itype = (a.get("type") or "text").lower() if tag == "input" else tag
            if tag == "input" and itype in ("submit", "image"):
                if self._form["submit_text"] is None:
                    self._form["submit_text"] = a.get("value") or "Submit"
                return
            if itype in HIDDEN:
                return
            field = {
                "tag": tag,
                "type": itype,
                "name": a.get("name", ""),
                "id": a.get("id", ""),
                "required": "required" in a or a.get("aria-required") == "true",
                "autocomplete": a.get("autocomplete", ""),
                "placeholder": a.get("placeholder", ""),
                "pattern": a.get("pattern"),
                "maxlength": a.get("maxlength", ""),
                "inputmode": a.get("inputmode", ""),
                "aria_label": a.get("aria-label", ""),
                "aria_labelledby": a.get("aria-labelledby", ""),
                "label": "",
                "options": 0,
            }
            self._form["fields"].append(field)
            if self._labels:
                self._labels[-1]["fields"].append(field)
            if tag == "select":
                self._select = field
        elif tag == "option" and self._select is not None:
            self._select["options"] += 1
        elif tag == "button" and self._form is not None:
            if (a.get("type") or "submit").lower() == "submit":
                self._button = {"text": [], "aria": a.get("aria-label", "")}

    def handle_startendtag(self, tag, attrs_list):
        self.handle_starttag(tag, attrs_list)

    def handle_endtag(self, tag):
        if tag in ("script", "style", "template") and self._skip:
            self._skip -= 1
        for i in range(len(self._id_stack) - 1, -1, -1):
            if self._id_stack[i][0] == tag:
                del self._id_stack[i]
                break
        if tag == "label" and self._labels:
            lab = self._labels.pop()
            text = " ".join(" ".join(lab["text"]).split())
            if lab["for"]:
                self.label_for[lab["for"]] = text
            for field in lab["fields"]:
                field["label"] = field["label"] or text
        elif tag == "select":
            self._select = None
        elif tag == "button" and self._button is not None and self._form is not None:
            text = " ".join(" ".join(self._button["text"]).split()) or self._button["aria"]
            if self._form["submit_text"] is None:
                self._form["submit_text"] = text
            self._button = None
        elif tag == "form" and self._form is not None:
            self.forms.append(self._form)
            self._after = self._form
            self._form = None

    def handle_data(self, data):
        if self._skip:
            return
        clean = " ".join(data.split())
        if not clean:
            return
        for lab in self._labels:
            lab["text"].append(clean)
        for _, ident in self._id_stack:
            self.ids_text[ident].append(clean)
        if self._button is not None:
            self._button["text"].append(clean)
        if self._form is not None:
            self._form["text"].append(clean)
        elif self._after is not None and sum(len(t) for t in self._after["after_text"]) < 400:
            self._after["after_text"].append(clean)

    def close(self):
        super().close()
        if self._form is not None:
            self.forms.append(self._form)
            self._form = None
        for form in self.forms:
            for field in form["fields"]:
                if not field["label"] and field["id"] in self.label_for:
                    field["label"] = self.label_for[field["id"]]
                if not field["label"] and field["aria_labelledby"]:
                    parts = [" ".join(self.ids_text.get(i, [])) for i in field["aria_labelledby"].split()]
                    field["label"] = " ".join(p for p in parts if p)
                if not field["label"] and field["aria_label"]:
                    field["label"] = field["aria_label"]


def html_pattern_to_regex(pattern: str) -> re.Pattern:
    """HTML pattern attributes are implicitly anchored: ^(?:pattern)$."""
    return re.compile(rf"^(?:{pattern})$")


def check_phone_pattern(pattern: str | None, maxlength: str, countries: list[str]) -> list[dict]:
    """Return a result per sample: does the browser accept it?"""
    rx = None
    error = None
    if pattern:
        try:
            rx = html_pattern_to_regex(pattern)
        except re.error as exc:
            error = str(exc)
    results = []
    for country in countries:
        for sample, must in PHONE_SAMPLES.get(country, []):
            reasons = []
            if rx is not None and not rx.match(sample):
                reasons.append("pattern")
            if maxlength.isdigit() and len(sample) > int(maxlength):
                reasons.append(f"maxlength={maxlength}")
            results.append(
                {
                    "country": country,
                    "sample": sample,
                    "accepted": not reasons,
                    "must_accept": must,
                    "reason": " + ".join(reasons),
                    "error": error,
                }
            )
    return results


def add(findings, form, field, check, severity, message, fix=""):
    findings.append(
        {"form": form, "field": field, "check": check, "severity": severity, "message": message, "fix": fix}
    )


def review(html: str, countries: list[str], max_fields: int = 5) -> dict:  # noqa: PLR0912
    p = FormParser()
    p.feed(html)
    p.close()
    findings: list[dict] = []
    for form in p.forms:
        fid = form["id"]
        fields = form["fields"]
        n = len(fields)
        if n == 0:
            continue
        if n > max_fields + 4:
            add(
                findings,
                fid,
                None,
                "fields.count",
                "high",
                f"{n} visible fields",
                f"cut to {max_fields} or fewer: name, email/phone, one qualifying question",
            )
        elif n > max_fields:
            add(
                findings,
                fid,
                None,
                "fields.count",
                "medium",
                f"{n} visible fields (target {max_fields} or fewer)",
                "remove fields you can ask on the first call; or split into two steps",
            )
        required = [f for f in fields if f["required"]]
        optional = [f for f in fields if not f["required"]]
        if optional and not any(OPTIONAL_RE.search(f["label"] + " " + f["placeholder"]) for f in optional):
            if required:
                add(
                    findings,
                    fid,
                    None,
                    "fields.optional_unmarked",
                    "low",
                    f"{len(optional)} optional field(s) are not marked optional",
                    "mark the few optional fields '(optional)' instead of starring the required ones",
                )
        if not required:
            add(
                findings,
                fid,
                None,
                "fields.none_required",
                "low",
                "no field is required: empty submissions will reach your inbox",
                "add required to the contact field(s) you need to reply",
            )
        kinds = [field_kind(f) for f in fields]
        for f, kind in zip(fields, kinds):
            label = f["label"] or f["name"] or f["id"] or f["type"]
            if not f["label"]:
                if f["placeholder"]:
                    add(
                        findings,
                        fid,
                        label,
                        "label.placeholder_only",
                        "medium",
                        f"'{f['placeholder']}' is only a placeholder; it disappears while typing",
                        "add a visible <label for=...> above the field",
                    )
                else:
                    add(
                        findings,
                        fid,
                        label,
                        "label.missing",
                        "high",
                        "field has no label at all",
                        "add a visible <label>; screen readers announce nothing",
                    )
            if kind in ("email", "phone", "name", "company", "address"):
                ac = f["autocomplete"].lower()
                expected = {
                    "email": "email",
                    "phone": "tel",
                    "name": "name",
                    "company": "organization",
                    "address": "street-address",
                }[kind]
                if ac in ("off", "false", "nope"):
                    add(
                        findings,
                        fid,
                        label,
                        "autocomplete.off",
                        "medium",
                        f'autocomplete="{ac}" on a {kind} field',
                        f'use autocomplete="{expected}" so phones fill it in one tap',
                    )
                elif not ac:
                    add(
                        findings,
                        fid,
                        label,
                        "autocomplete.missing",
                        "low",
                        f"{kind} field has no autocomplete",
                        f'add autocomplete="{expected}"',
                    )
            if kind == "email" and f["type"] not in ("email",):
                add(
                    findings,
                    fid,
                    label,
                    "type.email",
                    "medium",
                    f"email field is type={f['type']}",
                    'use type="email" for the right keyboard and basic validation',
                )
            if kind == "phone":
                if f["type"] == "number":
                    add(
                        findings,
                        fid,
                        label,
                        "phone.type_number",
                        "high",
                        "phone field is type=number: drops leading 0 and '+', shows spinners",
                        'use type="tel" inputmode="tel"',
                    )
                elif f["type"] not in ("tel",):
                    add(
                        findings,
                        fid,
                        label,
                        "phone.type",
                        "low",
                        f"phone field is type={f['type']}",
                        'use type="tel" for the phone keypad',
                    )
                results = check_phone_pattern(f["pattern"], f["maxlength"], countries)
                f["phone_samples"] = results
                if results and results[0]["error"]:
                    add(
                        findings,
                        fid,
                        label,
                        "phone.pattern_invalid",
                        "medium",
                        f"pattern could not be compiled: {results[0]['error']}",
                    )
                rejected_must = [r for r in results if r["must_accept"] and not r["accepted"]]
                rejected_fmt = [r for r in results if not r["must_accept"] and not r["accepted"]]
                if rejected_must:
                    samples = ", ".join(f"{r['sample']} ({r['country']}, {r['reason']})" for r in rejected_must)
                    add(
                        findings,
                        fid,
                        label,
                        "phone.rejects_valid",
                        "high",
                        f"valid numbers are rejected: {samples}",
                        'accept +880 and local 01 formats, e.g. pattern="^(\\+?880|0)1[3-9]\\d{8}$", '
                        "or drop the pattern and normalise on the server",
                    )
                elif rejected_fmt:
                    samples = ", ".join(r["sample"] for r in rejected_fmt)
                    add(
                        findings,
                        fid,
                        label,
                        "phone.strict_format",
                        "info",
                        f"formatted input is rejected: {samples}",
                        "strip spaces and dashes before validating, or allow them in the pattern",
                    )
            if f["tag"] == "select" and f["options"] > 20:
                add(
                    findings,
                    fid,
                    label,
                    "select.long",
                    "low",
                    f"select with {f['options']} options",
                    "default to the most common choice or use a searchable/autocomplete input",
                )
            if re.search(r"confirm|repeat|verify", f"{f['name']} {f['label']}", re.I) and kind == "email":
                add(
                    findings,
                    fid,
                    label,
                    "fields.confirm_email",
                    "low",
                    "confirm-email field adds friction",
                    "drop it; show the address back on the thank-you page instead",
                )
        submit = form["submit_text"]
        if submit is None:
            add(
                findings,
                fid,
                None,
                "submit.missing",
                "medium",
                "no submit button found",
                'add <button type="submit"> with an outcome label',
            )
        elif submit.strip().lower() in GENERIC_SUBMIT:
            add(
                findings,
                fid,
                None,
                "submit.generic",
                "low",
                f"submit button says '{submit or '(empty)'}'",
                "name the outcome: 'Get my free quote', 'Send my request'",
            )
        near = " ".join(form["text"] + form["after_text"])
        if not PRIVACY_RE.search(near):
            add(
                findings,
                fid,
                None,
                "privacy.note",
                "medium",
                "no privacy or no-spam note near the form",
                "add one line under the button: 'We reply within 1 business day. No spam.' + privacy link",
            )
        if form["method"] == "get" and any(k in ("email", "phone", "name") for k in kinds):
            add(
                findings,
                fid,
                None,
                "method.get",
                "medium",
                "form uses GET: personal data ends up in URLs and logs",
                'use method="post"',
            )
        if form["captcha"]:
            add(
                findings,
                fid,
                None,
                "captcha.visible",
                "info",
                "CAPTCHA widget on the form adds friction",
                "prefer an invisible check (honeypot field, Turnstile managed/invisible mode)",
            )
        for key in ("text", "after_text"):
            form.pop(key)
    return {"forms": p.forms, "findings": findings}


def format_text(r: dict) -> str:
    out = []
    if not r["forms"]:
        return "No forms found."
    for form in r["forms"]:
        out.append(
            f"Form '{form['id']}' ({form['method'].upper()} {form['action'] or '(no action)'}) - "
            f"{len(form['fields'])} fields, {sum(f['required'] for f in form['fields'])} required, "
            f"submit: {form['submit_text']!r}"
        )
        for f in form["fields"]:
            req = "*" if f["required"] else " "
            extra = f" pattern={f['pattern']}" if f["pattern"] else ""
            out.append(
                f"  {req} {f['type']:9} {f['name'] or f['id'] or '-':14} label={f['label'] or '-'!r} "
                f"autocomplete={f['autocomplete'] or '-'}{extra}"
            )
        out.append("")
        for x in [x for x in r["findings"] if x["form"] == form["id"]]:
            where = f"{x['field']}: " if x["field"] else ""
            out.append(f"  {x['severity'].upper():6} {x['check']}: {where}{x['message']}")
            if x["fix"]:
                out.append(f"         -> {x['fix']}")
        out.append("")
    return "\n".join(out).rstrip()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Review lead forms in a saved HTML page (fields, labels, phone formats).")
    ap.add_argument("path", nargs="?", help="saved HTML file, or - for stdin")
    ap.add_argument(
        "--countries",
        default="BD",
        help="phone samples to test, comma-separated: BD, INTL, US (default BD; add INTL if you "
        "take leads from abroad)",
    )
    ap.add_argument("--max-fields", type=int, default=5, help="visible field target (default 5)")
    ap.add_argument("--phone-pattern", help="test only this HTML pattern regex against the phone samples")
    ap.add_argument(
        "--fail-on",
        choices=[*SEVERITIES, "never"],
        default="medium",
        help="exit 1 when a finding has at least this severity (default medium)",
    )
    ap.add_argument("--json", action="store_true", help="print JSON")
    args = ap.parse_args(argv)
    countries = [c.strip().upper() for c in args.countries.split(",") if c.strip()]
    unknown = [c for c in countries if c not in PHONE_SAMPLES]
    if unknown:
        print(f"error: unknown country sample set(s): {', '.join(unknown)}", file=sys.stderr)
        return 2
    if args.phone_pattern is not None:
        results = check_phone_pattern(args.phone_pattern, "", countries)
        if results and results[0]["error"]:
            print(f"error: invalid pattern: {results[0]['error']}", file=sys.stderr)
            return 2
        bad = [r for r in results if r["must_accept"] and not r["accepted"]]
        if args.json:
            print(json.dumps({"pattern": args.phone_pattern, "samples": results, "ok": not bad}, indent=2))
        else:
            for r in results:
                need = "must accept" if r["must_accept"] else "nice to accept"
                state = "accepted" if r["accepted"] else "REJECTED"
                print(f"{r['country']:5} {r['sample']:20} {state:9} ({need})")
        return 1 if bad else 0
    if not args.path:
        ap.error("path is required unless --phone-pattern is used")
    try:
        html = sys.stdin.read() if args.path == "-" else Path(args.path).read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    r = review(html, countries, args.max_fields)
    if args.json:
        print(json.dumps(r, indent=2))
    else:
        print(format_text(r))
    if args.fail_on == "never":
        return 0
    t = SEVERITIES.index(args.fail_on)
    return 1 if any(SEVERITIES.index(x["severity"]) >= t for x in r["findings"]) else 0


if __name__ == "__main__":
    sys.exit(main())
