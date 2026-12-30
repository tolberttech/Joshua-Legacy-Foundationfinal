"""Read, check and render the editable content in content/*.json.

Everything is treated as plain text: HTML typed into a field is shown as
typed, never run. A value that breaks a rule stops the build.
"""
import json
import re
from datetime import date
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
APPLIED = ROOT / "tools" / "applied.json"
MONEY = r"USD \d{1,3}(\.\d)? (million|billion)"
SETTINGS = {
    "email": r"[a-z0-9._-]+@joshualegacyfoundation\.org",
    "phone_main": r"\+\d[\d ]{7,18}\d",
    "phone_second": r"\+\d[\d ]{7,18}\d",
    "address": r"[^<>\n]{10,140}",
    "town": r"[^<>\n]{3,60}",
    "scholarship_goal": MONEY,
    "incubation_goal": MONEY,
}
# field: (required, longest length)
FIELDS = {
    "news": {"title": (1, 120), "date": (1, 10), "kind": (1, 10), "text": (1, 4000), "place": (0, 120),
             "photo": (0, 120), "photo_description": (0, 200)},
    "testimonials": {"words": (1, 1200), "name": (1, 80), "role": (0, 120)},
    "team": {"name": (1, 80), "role": (1, 120), "group": (1, 12), "text": (1, 2000), "photo": (0, 120)},
}
PHOTO = re.compile(r"assets/(uploads|team|photos)/[a-z0-9-]+\.webp")


class ContentError(Exception):
    pass


def need(ok, message):
    if not ok:
        raise ContentError(message)


def load(name):
    try:
        return json.loads((CONTENT / f"{name}.json").read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise ContentError(f"content/{name}.json has a typing mistake near line {e.lineno}: {e.msg}")


def save(name, data):
    (CONTENT / f"{name}.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def settings():
    s = load("settings")
    need(isinstance(s, dict) and set(s) == set(SETTINGS), "content/settings.json must keep exactly the same fields")
    for k, rule in SETTINGS.items():
        need(isinstance(s[k], str) and re.fullmatch(rule, s[k]), f"“{s[k]}” is not a valid value for {k}")
    need(len(set(s.values())) == len(s), "two settings have the same value; each phone number and each fund goal must be different")
    return s


def items(name):
    rows, fields = load(name), FIELDS[name]
    need(isinstance(rows, list), f"content/{name}.json must be a list")
    for i, r in enumerate(rows, 1):
        where = f"{name}, item {i}"
        need(isinstance(r, dict) and set(r) <= set(fields), f"{where}: unknown field")
        for f, (required, longest) in fields.items():
            v = r.get(f, "")
            need(isinstance(v, str), f"{where}: {f} must be text")
            need(v.strip() or not required, f"{where}: {f} is empty")
            need(len(v) <= longest, f"{where}: {f} is longer than {longest} characters")
        if r.get("photo"):
            need(PHOTO.fullmatch(r["photo"]) and (ROOT / r["photo"]).is_file(), f"{where}: photo not found")
    if name == "news":
        for r in rows:
            try:
                need(re.fullmatch(r"\d{4}-\d\d-\d\d", r["date"]), "")
                date.fromisoformat(r["date"])
            except (ValueError, ContentError):
                raise ContentError(f"“{r['date']}” is not a date. Write it like 2027-01-31")
            need(r["kind"] in ("News", "Event"), "kind must be News or Event")
            need(not r.get("photo") or r.get("photo_description"), "a photo needs a short description")
    if name == "team":
        need(all(r["group"] in ("leadership", "operations") for r in rows), "group must be leadership or operations")
        need(all(r.get("photo") for r in rows if r["group"] == "leadership"), "leaders need a photo")
    return rows


def paras(text):
    return "".join(f"<p>{escape(' '.join(p.split()))}</p>" for p in re.split(r"\n\s*\n", text.strip()))


def nice_date(d):
    d = date.fromisoformat(d)
    return f"{d:%B} {d.day}, {d.year}"


NO_NEWS = ('<section class="band "><div class="wrap"><div class="split top"><div class="prose"><h2 class="h-xl">Announcements and events</h2>'
           '<p class="lead">We haven&rsquo;t posted any announcements or event dates yet. Subscribe and we&rsquo;ll email you when we do.</p>'
           '<div class="actions"><a class="btn btn-primary" href="#newsletter-email">Subscribe for news</a></div></div><div>'
           '<h2 class="h-lg" style="margin-bottom:1.5rem">What you&rsquo;ll find here</h2><ul class="star-list"><li>News articles</li>'
           '<li>Photo galleries</li><li>An events calendar</li><li>Opportunities for community participation</li></ul></div></div></div></section>')


def news():
    rows = sorted(items("news"), key=lambda r: r["date"], reverse=True)
    if not rows:
        return NO_NEWS
    out = ""
    for r in rows:
        pic = (f'<div class="pic"><img src="{r["photo"]}" alt="{escape(r["photo_description"])}" loading="lazy"></div>' if r.get("photo") else "")
        place = f" &middot; {escape(r['place'])}" if r.get("place") else ""
        out += (f'<article class="post{" has-pic" if pic else ""}">{pic}<div class="prose"><p class="post-meta">{r["kind"]} &middot; '
                f'<time datetime="{r["date"]}">{nice_date(r["date"])}</time>{place}</p><h3>{escape(r["title"])}</h3>{paras(r["text"])}</div></article>')
    return ('<section class="band"><div class="wrap"><div class="section-top"><h2 class="h-xl">Announcements and events</h2></div>'
            f'<div class="posts">{out}</div></div></section>')


def testimonials():
    rows = items("testimonials")
    if not rows:
        return ""
    out = "".join(
        f'<figure><blockquote>{paras(r["words"])}</blockquote><figcaption><b>{escape(r["name"])}</b>'
        f'{"<span>" + escape(r["role"]) + "</span>" if r.get("role") else ""}</figcaption></figure>' for r in rows)
    return ('<section class="band"><div class="wrap"><div class="section-top"><h2 class="h-xl">In their own words</h2></div>'
            f'<div class="voices">{out}</div></div></section>')


def team():
    lead = ops = ""
    for r in items("team"):
        name, role = escape(r["name"]), f'<p class="role">{escape(r["role"])}</p>'
        if r["group"] == "leadership":
            lead += (f'<article class="person"><div class="pic"><img src="{r["photo"]}" alt="{name}" width="320" height="400" loading="lazy"></div>'
                     f'<div><h3>{name}</h3>{role}{paras(r["text"])}</div></article>')
        else:
            ops += f'<div><h3 style="margin-top:0">{name}</h3>{role}{paras(r["text"])}</div>'
    html = f'<section class="band "><div class="wrap">{lead}</div></section>' if lead else ""
    if ops:
        html += ('<section class="band tint"><div class="wrap"><div class="section-top"><h2 class="h-xl">Operations and advisors</h2></div>'
                 f'<div class="trio">{ops}</div></div></section>')
    return html


BODIES = {"news.html": news, "testimonials.html": testimonials, "team.html": team}
# Settings change only the email on the SendWave page: tools/check.py locks its payment details.
LOCKED_PAGE = "support-donate.html"


def tel(phone):
    return phone.replace(" ", "")


def swap(text, new, only=None):
    """Replace every old setting value in a page with the new one."""
    old = json.loads(APPLIED.read_text(encoding="utf-8"))
    pairs = {}
    for k in only or new:
        if old[k] == new[k]:
            continue
        pairs[old[k]] = new[k]
        pairs[escape(old[k])] = escape(new[k])
        if k.startswith("phone"):
            pairs[tel(old[k])] = tel(new[k])
    if not pairs:
        return text
    pat = "|".join(re.escape(k) for k in sorted(pairs, key=len, reverse=True))
    return re.sub(pat, lambda m: pairs[m.group()], text)


def mark_applied(new):
    APPLIED.write_text(json.dumps(new, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
