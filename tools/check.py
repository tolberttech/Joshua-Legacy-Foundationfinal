#!/usr/bin/env python3
"""Safety check for the site. Nothing is published by a form unless this passes.

python3 tools/check.py          check the files in this folder
python3 tools/check.py --live   check that the live site still matches them
"""
import json
import re
import socket
import ssl
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOST = "joshualegacyfoundation.org"

# Locked on purpose. Someone who can edit content must not be able to redirect
# money or messages, so a change here has to be made by hand, in this file too.
FORM_ACTION = "https://formsubmit.co/tolbertinnovationhub@gmail.com"
SENDWAVE = {"Recipient Contact Number": "+231 772 257 667", "Legal Recipient Name": "John Magero"}
JS_FLAG = "document.documentElement.classList.add('js')"
OUTSIDE = {"https://www.sendwave.com/", "https://tolbertinnovationhub.org/"}
YOUTUBE = re.compile(r"https://www\.youtube\.com/watch\?v=[\w-]{11}")
# The Studio is the only page that may talk to GitHub and Grandpa AI
STUDIO = "studio.html"
STUDIO_CSP = ("default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; media-src 'self' blob:; "
              "font-src 'self'; connect-src 'self' https://api.github.com https://joshua-legacy-assistant.vercel.app; frame-src 'self'; base-uri 'none'; form-action 'none'")
UPLOADS = {".webp": (b"RIFF", 8), ".jpg": (b"\xff\xd8\xff", 8), ".mp4": (b"ftyp", 41), ".webm": (b"\x1a\x45\xdf\xa3", 41),
           ".pdf": (b"%PDF", 41), ".docx": (b"PK", 41), ".xlsx": (b"PK", 41), ".pptx": (b"PK", 41)}  # first bytes, most MB


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.links, self.bad, self.csp = set(), [], [], False
        self.inline = False

    def handle_data(self, data):
        if self.inline and data != JS_FLAG:
            self.bad.append("a script written inside the page")

    def handle_endtag(self, tag):
        if tag == "script":
            self.inline = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.add(a["id"])
        if tag == "meta" and (a.get("http-equiv") or "").lower() == "content-security-policy":
            self.csp = a.get("content")
        if tag in ("iframe", "object", "embed", "base"):
            self.bad.append(f"<{tag}> is not allowed")
        if tag == "script" and a.get("src", "script.js").lstrip("/") not in ("script.js", "chat.js"):
            self.bad.append(f"script from {a['src']}")
        if tag == "script" and not a.get("src"):
            self.inline = True
        if tag == "form" and a.get("action") != FORM_ACTION and a != {"class": "gp-form"}:
            self.bad.append(f"form sends to {a.get('action')}")
        for k, v in attrs:
            if k.startswith("on"):
                self.bad.append(f"code inside a tag: {k}")
            if k in ("href", "src", "action", "formaction") and re.match(r"\s*(javascript|data|http):", v or "", re.I):
                self.bad.append(f"unsafe address: {v[:60]}")
        for k in ("href", "src"):
            if a.get(k):
                self.links.append(a[k])


def check_uploads():
    problems = []
    for path in (ROOT / "assets" / "uploads").iterdir():
        if path.name == ".gitkeep":
            continue
        start, most = UPLOADS.get(path.suffix, (None, 0))
        data = b"" if path.is_symlink() else path.read_bytes()
        if not start or start not in data[:12] or not re.fullmatch(r"[a-z0-9-]+\.[a-z0-9]+", path.name):
            problems.append(f"{path.name}: this kind of file is not allowed")
        elif len(data) > most * 1024 * 1024:
            problems.append(f"{path.name}: larger than {most} MB")
        elif path.suffix in (".webp", ".jpg") and (b"Exif\0\0" in data[:4096] or b"EXIF" in data[-70000:]):
            problems.append(f"{path.name}: the photo still holds camera or location data")
    return problems


def check_access():
    """The password for everyone: only encrypted numbers, exactly as studio.js writes them, or nothing."""
    try:
        v = json.loads((ROOT / "studio-access.json").read_text(encoding="utf-8"))
        ok = v == {} or (set(v) == {"salt", "iv", "data"} and len(v["salt"]) == 16 and len(v["iv"]) == 12 and 36 <= len(v["data"]) <= 400
                         and all(type(n) is int and 0 <= n < 256 for part in v.values() for n in part))
    except (OSError, ValueError, TypeError):
        ok = False
    return [] if ok else ["studio-access.json: not a valid password file"]


def check_files():
    problems, pages = check_uploads() + check_access(), {}
    for path in sorted(ROOT.glob("*.html")):
        text = path.read_text(encoding="utf-8")
        if path.name.startswith("google"):
            continue
        p = Page()
        p.feed(text)
        pages[path.name] = p
        if path.name == STUDIO:
            if p.csp != STUDIO_CSP or sorted(re.findall(r"<script[^>]*>", text)) != ['<script src="studio.js">'] or "<form action" in text:
                problems.append("studio.html: its protections were changed")
            continue
        problems += [f"{path.name}: {b}" for b in p.bad]
        if not p.csp:
            problems.append(f"{path.name}: browser protection line is missing")
    for name, p in pages.items():
        for link in p.links:
            if re.match(r"(mailto|tel):", link):
                continue
            if link.startswith("https:"):
                if name != STUDIO and link not in OUTSIDE and not YOUTUBE.fullmatch(link) and not link.startswith((f"https://{HOST}/", FORM_ACTION)):
                    problems.append(f"{name}: unknown outside link {link}")
                continue
            target, _, anchor = link.partition("#")
            target = target.split("?")[0].lstrip("/") or ("index.html" if link.startswith("/") else name)
            if "." not in target:  # the address of a page, such as about
                target += ".html"
            if not (ROOT / target).is_file():
                problems.append(f"{name}: broken link {link}")
            elif anchor and target in pages and anchor not in pages[target].ids:
                problems.append(f"{name}: broken link {link}")
    money = (ROOT / "support-donate.html").read_text(encoding="utf-8")
    for label, value in SENDWAVE.items():
        found = re.findall(rf"<label>{label}</label>\s*<p>(.*?)</p>", money)
        if found != [value]:
            problems.append(f"support-donate.html: {label} is {found}, expected {value}")
    print(len(pages), "pages checked")
    return problems


def fetch(name):
    for wait in (0, 3, 8):
        time.sleep(wait)
        try:
            with urllib.request.urlopen(f"https://{HOST}/{name}?check={int(time.time())}", timeout=20) as r:
                if r.read() == (ROOT / name).read_bytes():
                    return None
                problem = f"live {name} is different from the approved version"
        except OSError as e:
            problem = f"live {name} could not be read: {e}"
    return problem


def check_live():
    names = [p.name for p in ROOT.glob("*.html")] + ["script.js", "brand.css", "styles.css", "studio.js", "studio.css", "studio-access.json", "studio-words.json", "chat.js"]
    names += ["grandpa-facts.txt"] if (ROOT / "grandpa-facts.txt").exists() else []
    with ThreadPoolExecutor(6) as pool:
        problems = [p for p in pool.map(fetch, names) if p]
    with socket.create_connection((HOST, 443), 20) as s, ssl.create_default_context().wrap_socket(s, server_hostname=HOST) as t:
        days = (ssl.cert_time_to_seconds(t.getpeercert()["notAfter"]) - time.time()) / 86400
    if days < 14:
        problems.append(f"the security certificate runs out in {days:.0f} days")
    print(len(names), "live files checked; certificate has", int(days), "days left")
    return problems


if __name__ == "__main__":
    found = check_live() if "--live" in sys.argv else check_files()
    print("\n".join(found) or "no problems")
    sys.exit(bool(found))
