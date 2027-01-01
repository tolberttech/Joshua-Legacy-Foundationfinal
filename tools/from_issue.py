"""Turn a filled-in GitHub form (an issue) into content/*.json.

Reads the event file GitHub gives the workflow. Prints one plain sentence
that is posted back on the issue. Exit codes: 0 done, 1 problem, 3 not one of our forms.
"""
import hashlib
import io
import json
import os
import re
import sys
import urllib.parse
import urllib.request

import content
from content import ContentError, need

MAX_PHOTO = 15 * 1024 * 1024
START = re.compile(r"https://github\.com/user-attachments/assets/[0-9a-f-]{36}")
HOSTS = re.compile(r"github\.com|[a-z0-9-]+\.githubusercontent\.com|github-production-[a-z0-9-]+\.s3\.amazonaws\.com")

FORMS = {
    "news": ["News title", "News or event", "Date", "Place", "Text", "Photo", "What the photo shows", "Permission"],
    "testimonials": ["Their words", "Their name", "Their role and town", "Permission"],
    "team": ["Full name", "Role", "Group", "About this person", "Portrait photo", "Permission"],
    "settings": ["Main phone", "Second phone", "Public email", "Address", "Town and country", "Scholarship Fund goal", "Business Incubation Fund goal"],
    "remove": ["What do you want to remove?", "Exact title or name"],
}


def parse(body):
    body = body.replace("\r\n", "\n")
    for form, labels in FORMS.items():
        if not body.lstrip().startswith(f"### {labels[0]}\n"):
            continue
        out, rest = {}, body.lstrip()
        for i, label in enumerate(labels):
            need(rest.startswith(f"### {label}\n"), f"The “{label}” part of the form is missing.")
            rest = rest[len(label) + 5:]
            following = f"\n### {labels[i + 1]}\n" if i + 1 < len(labels) else None
            end = rest.find(following) if following else len(rest)
            need(end >= 0, "Part of the form is missing.")
            value = rest[:end].strip()
            out[label] = "" if value in ("_No response_", "None") else value
            rest = rest[end + 1:]
        return form, out
    return None, None


class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        u = urllib.parse.urlsplit(newurl)
        need(u.scheme == "https" and HOSTS.fullmatch(u.hostname or ""), "The photo came from an unexpected place.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def download(url):
    with urllib.request.build_opener(SafeRedirect).open(url, timeout=30) as r:
        data = r.read(MAX_PHOTO + 1)
    need(len(data) <= MAX_PHOTO, "The photo is larger than 15 MB. Please send a smaller one.")
    return data


def photo(value, get=download):
    """Fetch the first picture and save a clean copy: resized, with location and camera data removed."""
    if not value:
        return ""
    m = START.search(value)
    need(m, "Please add the photo by choosing a file in the photo box, not by pasting a link.")
    from PIL import Image, ImageOps
    Image.MAX_IMAGE_PIXELS = 60_000_000
    try:
        im = Image.open(io.BytesIO(get(m.group())), formats=("JPEG", "PNG", "WEBP"))
        need(im.width * im.height <= 60_000_000, "The photo is too large.")
        im = ImageOps.exif_transpose(im)
        im = im.convert("RGBA" if im.mode in ("RGBA", "LA", "P") else "RGB")
    except ContentError:
        raise
    except Exception:
        raise ContentError("The photo could not be read. Please use a JPG or PNG file.")
    im.thumbnail((1600, 1600))
    clean = Image.new(im.mode, im.size)
    clean.paste(im)
    buf = io.BytesIO()
    clean.save(buf, "WEBP", quality=82)
    name = f"assets/uploads/{hashlib.sha256(buf.getvalue()).hexdigest()[:16]}.webp"
    (content.ROOT / name).parent.mkdir(parents=True, exist_ok=True)
    (content.ROOT / name).write_bytes(buf.getvalue())
    return name


def line(v):
    return " ".join(v.split())


def same(a, b):
    return line(a).casefold() == line(b).casefold()


def apply(form, v, get=download):
    if "Permission" in v:
        need(re.search(r"- \[[xX]\]", v["Permission"]) and "- [ ]" not in v["Permission"], "Please tick the permission box.")
    if form == "news":
        row = {"title": line(v["News title"]), "kind": v["News or event"], "date": v["Date"], "place": line(v["Place"]),
               "text": v["Text"], "photo": photo(v["Photo"], get), "photo_description": line(v["What the photo shows"])}
        rows = [r for r in content.load("news") if not same(r["title"], row["title"])]
        content.save("news", rows + [row])
        page, what = "news.html", f"“{row['title']}” is on the news page"
    elif form == "testimonials":
        row = {"words": v["Their words"], "name": line(v["Their name"]), "role": line(v["Their role and town"])}
        rows = [r for r in content.load("testimonials") if not same(r["name"], row["name"])]
        content.save("testimonials", rows + [row])
        page, what = "testimonials.html", f"The testimonial from {row['name']} is on the site"
    elif form == "team":
        group = {"Leadership": "leadership", "Operations and advisors": "operations"}.get(v["Group"], "")
        row = {"name": line(v["Full name"]), "role": line(v["Role"]), "group": group, "text": v["About this person"],
               "photo": photo(v["Portrait photo"], get)}
        rows = content.load("team")
        at = next((i for i, r in enumerate(rows) if same(r["name"], row["name"])), None)
        if at is None:
            rows.append(row)
        else:
            row["photo"] = row["photo"] or rows[at].get("photo", "")
            rows[at] = row
        content.save("team", rows)
        page, what = "team.html", f"{row['name']} is on the team page"
    elif form == "settings":
        keys = {"Main phone": "phone_main", "Second phone": "phone_second", "Public email": "email", "Address": "address", "Town and country": "town",
                "Scholarship Fund goal": "scholarship_goal", "Business Incubation Fund goal": "incubation_goal"}
        s = content.load("settings")
        s.update({k: line(v[label]) for label, k in keys.items() if v[label]})
        content.save("settings", s)
        content.settings()
        return "contact.html", "The new details are on every page"
    else:
        kind = {"News or event": ("news", "title"), "Testimonial": ("testimonials", "name"), "Team member": ("team", "name")}
        need(v[FORMS["remove"][0]] in kind, "Please choose what to remove.")
        name, key = kind[v[FORMS["remove"][0]]]
        rows, target = content.load(name), v["Exact title or name"]
        keep = [r for r in rows if not same(r[key], target)]
        need(len(keep) < len(rows), f"Nothing on the site is called “{line(target)}”. Please copy the title or name exactly.")
        content.save(name, keep)
        return f"{name}.html", f"“{line(target)}” is removed"
    content.items(form)
    return page, what


if __name__ == "__main__":
    with open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8") as fh:
        issue = json.load(fh)["issue"]
    try:
        form, values = parse(issue.get("body") or "")
        if not form:
            sys.exit(3)
        page, what = apply(form, values)
        print(f"Done. {what}. It appears in a minute or two: https://joshualegacyfoundation.org/{page.removesuffix('.html')}")
    except ContentError as e:
        print(f"Not published, and nothing on the site changed. {e}\n\nPlease open a new form with this corrected.")
        sys.exit(1)
    except OSError:
        print("Not published, and nothing on the site changed. The photo could not be downloaded. Please open a new form and try again.")
        sys.exit(1)
