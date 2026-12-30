#!/usr/bin/env python3
"""Safety check for the site. Nothing is published by a form unless this passes.

python3 tools/check.py          check the files in this folder
python3 tools/check.py --live   check that the live site still matches them
"""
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
OUTSIDE = {"https://www.sendwave.com/"}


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
            self.csp = True
        if tag in ("iframe", "object", "embed", "base"):
            self.bad.append(f"<{tag}> is not allowed")
        if tag == "script" and a.get("src", "script.js").lstrip("/") != "script.js":
            self.bad.append(f"script from {a['src']}")
        if tag == "script" and not a.get("src"):
            self.inline = True
        if tag == "form" and a.get("action") != FORM_ACTION:
            self.bad.append(f"form sends to {a.get('action')}")
        for k, v in attrs:
            if k.startswith("on"):
                self.bad.append(f"code inside a tag: {k}")
            if k in ("href", "src", "action", "formaction") and re.match(r"\s*(javascript|data|http):", v or "", re.I):
                self.bad.append(f"unsafe address: {v[:60]}")
        for k in ("href", "src"):
            if a.get(k):
                self.links.append(a[k])


def check_files():
    problems, pages = [], {}
    for path in sorted(ROOT.glob("*.html")):
        text = path.read_text(encoding="utf-8")
        if path.name.startswith("google"):
            continue
        p = Page()
        p.feed(text)
        pages[path.name] = p
        problems += [f"{path.name}: {b}" for b in p.bad]
        if not p.csp:
            problems.append(f"{path.name}: browser protection line is missing")
    for name, p in pages.items():
        for link in p.links:
            if re.match(r"(mailto|tel):", link):
                continue
            if link.startswith("https:"):
                if link not in OUTSIDE and not link.startswith((f"https://{HOST}/", FORM_ACTION)):
                    problems.append(f"{name}: unknown outside link {link}")
                continue
            target, _, anchor = link.partition("#")
            target = target.split("?")[0].lstrip("/") or ("index.html" if link.startswith("/") else name)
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
    names = [p.name for p in ROOT.glob("*.html")] + ["script.js", "brand.css", "styles.css"]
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
