"""Read, check and render the editable content in content/*.json.

Everything is treated as plain text: HTML typed into a field is shown as
typed, never run. A value that breaks a rule stops the build.
"""
import json
import re
from datetime import date
from html import escape, unescape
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
             "photo": (0, 120), "photo_description": (0, 200), "video": (0, 120), "video_link": (0, 60),
             "document": (0, 120), "document_title": (0, 120)},
    "testimonials": {"words": (1, 1200), "name": (1, 80), "role": (0, 120)},
    "team": {"name": (1, 80), "role": (1, 120), "group": (1, 12), "text": (1, 2000), "photo": (0, 120)},
    "media": {"title": (1, 120), "type": (1, 10), "file": (0, 120), "video_link": (0, 60), "description": (0, 300)},
}
PICTURE = re.compile(r"assets/((uploads|team|photos)/[a-z0-9-]+\.(webp|jpg)|(brand|scene)/[a-z0-9-]+\.(webp|svg|png))")  # already on a page, so it can be put back
PHOTO = re.compile(r"assets/(uploads|team|photos)/[a-z0-9-]+\.(webp|jpg)")
VIDEO = re.compile(r"assets/uploads/[a-z0-9-]+\.(mp4|webm)")
DOCUMENT = re.compile(r"assets/uploads/[a-z0-9-]+\.(pdf|docx|xlsx|pptx)")
YOUTUBE = re.compile(r"https://www\.youtube\.com/watch\?v=[\w-]{11}")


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
        kinds = {"photo": PHOTO, "video": VIDEO, "document": DOCUMENT}
        if name == "media":
            need(r["type"].lower() in kinds and r["type"].istitle(), "type must be Photo, Video or Document")
            need(bool(r.get("file")) != bool(r.get("video_link")), f"{where}: add one file, or one YouTube link")
            need(not r.get("video_link") or r["type"] == "Video", f"{where}: only a video can have a YouTube link")
            kinds = {"file": kinds[r["type"].lower()]}
        for f, rule in kinds.items():
            if r.get(f):
                need(rule.fullmatch(r[f]) and (ROOT / r[f]).is_file(), f"{where}: {f} not found")
        need(not r.get("video_link") or YOUTUBE.fullmatch(r["video_link"]), f"{where}: the video link must be a YouTube link")
    if name == "news":
        for r in rows:
            try:
                need(re.fullmatch(r"\d{4}-\d\d-\d\d", r["date"]), "")
                date.fromisoformat(r["date"])
            except (ValueError, ContentError):
                raise ContentError(f"“{r['date']}” is not a date. Write it like 2027-01-31")
            need(r["kind"] in ("News", "Event"), "kind must be News or Event")
            need(not r.get("photo") or r.get("photo_description"), "a photo needs a short description")
            need(not r.get("document") or r.get("document_title"), "a document needs a name")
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


def outside(url, text):
    return f'<a class="text-link" href="{url}" target="_blank" rel="noopener noreferrer">{text}</a>'


# studio.js draws the same sections for the preview. Change both together; tools/test_studio.mjs compares them.
def news():
    rows = sorted(items("news"), key=lambda r: r["date"], reverse=True)
    if not rows:
        return NO_NEWS
    out = ""
    for r in rows:
        pic = (f'<div class="pic"><img src="{r["photo"]}" alt="{escape(r["photo_description"])}" loading="lazy"></div>' if r.get("photo") else "")
        place = f" &middot; {escape(r['place'])}" if r.get("place") else ""
        out += (f'<article class="post{" has-pic" if pic else ""}">{pic}<div class="prose"><p class="post-meta">{r["kind"]} &middot; '
                f'<time datetime="{r["date"]}">{nice_date(r["date"])}</time>{place}</p><h3>{escape(r["title"])}</h3>{paras(r["text"])}{extras(r)}</div></article>')
    return ('<section class="band"><div class="wrap"><div class="section-top"><h2 class="h-xl">Announcements and events</h2></div>'
            f'<div class="posts">{out}</div></div></section>')


def extras(r):
    out = ""
    if r.get("video"):
        out += f'<video controls preload="metadata" src="{r["video"]}"></video>'
    if r.get("video_link"):
        out += f'<p>{outside(r["video_link"], "Watch the video on YouTube")}</p>'
    if r.get("document"):
        out += f'<p><a class="text-link" href="{r["document"]}">{escape(r["document_title"])}</a></p>'
    return out


def media():
    rows = items("media")
    if not rows:
        return '<section class="band"><div class="wrap"><p class="lead">We haven&rsquo;t added any photos, videos or documents yet.</p></div></section>'
    out = ""
    for kind, heading in (("Photo", "Photos"), ("Video", "Videos"), ("Document", "Documents")):
        cells = ""
        for r in rows:
            if r["type"] != kind:
                continue
            title = escape(r["title"])
            about = f'<span>{escape(r["description"])}</span>' if r.get("description") else ""
            if kind == "Photo":
                cells += f'<figure><img src="{r["file"]}" alt="{escape(r.get("description") or r["title"])}" loading="lazy"><figcaption><b>{title}</b>{about}</figcaption></figure>'
            elif r.get("file") and kind == "Video":
                cells += f'<figure><video controls preload="metadata" src="{r["file"]}"></video><figcaption><b>{title}</b>{about}</figcaption></figure>'
            elif kind == "Video":
                cells += f'<figure><figcaption>{outside(r["video_link"], title)}{about}</figcaption></figure>'
            else:
                cells += f'<li><a class="text-link" href="{r["file"]}">{title}</a><i>{r["file"].rsplit(".", 1)[1].upper()}</i>{about}</li>'
        if cells:
            box = f'<ul class="papers">{cells}</ul>' if kind == "Document" else f'<div class="shots">{cells}</div>'
            out += f'<section class="band"><div class="wrap"><div class="section-top"><h2 class="h-xl">{heading}</h2></div>{box}</div></section>'
    return out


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


BODIES = {"news.html": news, "testimonials.html": testimonials, "team.html": team, "media.html": media}
# Settings change only the email on the SendWave page: tools/check.py locks its payment details.
LOCKED_PAGE = "support-donate.html"


def tel(phone):
    return phone.replace(" ", "")


# Words and pictures on a page, numbered in order. studio.js uses the same rule to number them.
PIECES = re.compile(r"<!--[\s\S]*?-->|<(script|style|svg|select|textarea)\b[\s\S]*?</\1>|<[^>]+>|[^<]+")


def edit_page(html, edits):
    """Change numbered words and pictures. The page's code cannot be changed this way."""
    todo = {("text" if "text" in e else "image", e.get("text", e.get("image"))): e for e in edits}
    need(len(todo) == len(edits), "The same words were changed twice.")
    known = json.loads(APPLIED.read_text(encoding="utf-8")).values()
    a, b = html.index("<main"), html.rindex("</main>")
    count, skip, out = {"text": 0, "image": 0}, False, []
    for m in PIECES.finditer(html[a:b]):
        s = m.group()
        if s.startswith("<!--"):
            skip = {"<!-- layout:content -->": True, "<!-- /layout:content -->": False}.get(s, skip)
        elif not skip and (s.startswith("<img") or (s[0] != "<" and s.strip())):
            kind = "image" if s[0] == "<" else "text"
            e = todo.pop((kind, count[kind]), None)
            count[kind] += 1
            if e and kind == "text":
                new = e["new"]
                need(e["old"] == s, "This page was changed by someone else in the meantime. Reload the Studio and try again.")
                need(isinstance(new, str) and new.strip() and len(new) <= 3000, "Words on a page cannot be empty or longer than 3,000 characters.")
                need(all(unescape(s).count(v) == new.count(v) for v in known),
                     "Phone numbers, the email, the address and fund goals are changed under Contact details, so every page stays the same.")
                s = s[:len(s) - len(s.lstrip())] + escape(" ".join(new.split())) + s[len(s.rstrip()):]
            elif e:
                need(f' src="{e["old"]}"' in s, "This page was changed by someone else in the meantime. Reload the Studio and try again.")
                need(PICTURE.fullmatch(e["src"]) and (ROOT / e["src"]).is_file(), "The new picture was not found.")
                need(isinstance(e["alt"], str) and len(e["alt"]) <= 200, "The picture description is too long.")
                w, h = int(e["width"]), int(e["height"])
                need(0 < w <= 4000 and 0 < h <= 4000, "The picture size is wrong.")
                s = re.sub(r' (src|alt|width|height)="[^"]*"', "", s)
                s = f'<img src="{e["src"]}" alt="{escape(e["alt"])}" width="{w}" height="{h}"' + s[4:]
        out.append(s)
    need(not todo, "Some of the words you changed are no longer on the page. Reload the Studio and try again.")
    return html[:a] + "".join(out) + html[b:]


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
