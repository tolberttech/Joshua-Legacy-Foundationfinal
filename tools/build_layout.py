#!/usr/bin/env python3
"""Put the shared head tags, icons, header, menu and footer into every page.

Run from the repository root:  python3 tools/build_layout.py

Edit the templates below, never the copies inside the pages: everything
between <!-- layout:NAME --> and <!-- /layout:NAME --> is replaced on each run.
"""
import base64
import hashlib
import re
from html import unescape
import sys
from pathlib import Path

import content

ROOT = Path(__file__).resolve().parent.parent
try:
    SET = content.settings()
except content.ContentError as e:
    sys.exit(f"Content problem: {e}")

# Header on computers: links, and buttons that open a panel of links.
# A panel is (title, sentence, overview link, [(column heading or "", [(href, text, note)])]).
ABOUT = [
    ("about.html", "About us", "Our story, values and approach"),
    ("corporate-profile.html", "Corporate profile", "Who we are, in one place"),
    ("team.html", "Our team", "The people who lead and advise us"),
    ("goals.html", "Our goals", "The roadmap to 2035"),
    ("impact.html", "Our impact", "What we plan to change"),
    ("stories.html", "Youth pathways", "From struggle to leadership"),
]
MAIN_PROGRAMS = [
    ("stemach.html", "STEMACH", ""),
    ("heritage.html", "Heritage Community Development", ""),
    ("culture.html", "Culture &amp; Heritage", ""),
    ("community.html", "Community Transformation", ""),
]
AREAS = [
    ("program-science.html", "Science &amp; Environment", ""),
    ("program-technology.html", "Technology &amp; Digital Literacy", ""),
    ("program-engineering.html", "Engineering &amp; Innovation", ""),
    ("program-leadership.html", "Leadership &amp; Civic Education", ""),
    ("program-arts.html", "Arts, Culture &amp; Heritage", ""),
    ("program-life-skills.html", "Life Skills &amp; Entrepreneurship", ""),
    ("program-health.html", "Healthcare &amp; Community Wellness", ""),
    ("program-moral-formation.html", "Spiritual &amp; Moral Formation", ""),
]
PROJECTS = [
    ("education-city.html", "Education City", "A proposed 5,000-acre campus"),
    ("scholarship-fund.html", "Scholarship Fund", f"Goal: {SET['scholarship_goal']}"),
    ("incubation-fund.html", "Business Incubation Fund", f"Goal: {SET['incubation_goal']}"),
    ("smart-growth.html", "Smart Growth Communities", "Infrastructure and enterprise together"),
    ("performing-arts.html", "Performing Arts Network", "Kendejah and Liberian performers"),
    ("identity-project.html", "Liberia Identity Project", "Culture, art, heritage and history"),
]
PRIMARY = [
    ("About", ("The foundation", "Leading communities from wilderness to promise.",
               ("about.html", "About us"), [("", ABOUT[:3]), ("", ABOUT[3:])])),
    ("Programs", ("Programs", "Science, skills and leadership, rooted in Liberian culture.",
                  ("programs.html", "See all programs"),
                  [("Main programs", MAIN_PROGRAMS), ("Program areas", AREAS)])),
    ("Projects", ("Projects", "What we are working to build across Liberia.",
                  ("projects.html", "See all projects"), [("", PROJECTS[:3]), ("", PROJECTS[3:])])),
    ("Get involved", "get-involved.html"),
    ("Testimonials", "testimonials.html"),
    ("News", "news.html"),
    ("Contact", "contact.html"),
]
# The files page joins the menu once there is something on it
try:
    FILES = [("media.html", "Photos &amp; files")] if content.load("media") else []
except content.ContentError as e:
    sys.exit(f"Content problem: {e}")
_links = lambda xs: [(h, n) for h, n, _ in xs]
MENU = [
    ("Foundation", [("index.html", "Home")] + _links(ABOUT)),
    ("Programs", [("programs.html", "All programs")] + _links(MAIN_PROGRAMS)),
    ("Projects", [("projects.html", "All projects")] + _links(PROJECTS)),
    ("Take part", [
        ("get-involved.html", "Get involved"), ("support.html", "Support us"),
        ("news.html", "News &amp; events"), ("testimonials.html", "Testimonials"),
        *FILES, ("contact.html", "Contact us"),
    ]),
]
# Which header button is marked for pages that sit under a panel
SECTION = {h: "About" for h, _, _ in ABOUT}
SECTION.update({h: "Programs" for h, _, _ in MAIN_PROGRAMS + AREAS})
SECTION.update({h: "Projects" for h, _, _ in PROJECTS})
SECTION.update({"programs.html": "Programs", "projects.html": "Projects", "flagship.html": "Projects",
                "addition.html": "Programs"})
PAGES = [h for _, links in MENU for h, _ in links] + [h for h, _, _ in AREAS] + [
    "flagship.html", "addition.html", "challenge.html", "get-in-touch.html", "support-donate.html",
    "privacy.html", "404.html",
] + ([] if FILES else ["media.html"])

SITE = "https://joshualegacyfoundation.org"
EMAIL = SET["email"]
PHONE, TEL = SET["phone_main"], content.tel(SET["phone_main"])
PHONE2, TEL2 = SET["phone_second"], content.tel(SET["phone_second"])
ADDRESS, TOWN = content.escape(SET["address"]), content.escape(SET["town"])
FORM_ACTION = "https://formsubmit.co/tolbertinnovationhub@gmail.com"

ICONS = {
    "stop": '<rect x="7" y="7" width="10" height="10" rx="2" fill="currentColor"/>',
    "down": '<path d="M12 5v14M6 13l6 6 6-6"/>',
    "chevron": '<path d="m6 9 6 6 6-6"/>',
    "arrow-right": '<path d="M5 12h14M13 5l7 7-7 7"/>',
    "arrow-left": '<path d="M19 12H5M11 19l-7-7 7-7"/>',
    "x": '<path d="M18 6 6 18M6 6l12 12"/>',
    "map-pin": '<path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/>',
    "mail": '<rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 7-10 6L2 7"/>',
    "phone": '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.8 19.8 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.12 4.2 2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.13.96.36 1.9.7 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.91.34 1.85.57 2.81.7A2 2 0 0 1 22 16.92Z"/>',
    "user": '<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>',
    "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/>',
    "user-plus": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M19 8v6M22 11h-6"/>',
    "quote": '<path d="M3 21c3 0 7-1 7-8V5c0-1.25-.76-2.02-2-2H4c-1.25 0-2 .75-2 1.97V11c0 1.25.75 2 2 2h1c0 2.5-1 4.5-3 5"/><path d="M15 21c3 0 7-1 7-8V5c0-1.25-.76-2.02-2-2h-4c-1.25 0-2 .75-2 1.97V11c0 1.25.75 2 2 2h1c0 2.5-1 4.5-3 5"/>',
    "flask": '<path d="M9 3h6M10 3v6.5L4.6 18.8A1.5 1.5 0 0 0 5.9 21h12.2a1.5 1.5 0 0 0 1.3-2.2L14 9.5V3M7.5 15h9"/>',
    "build": '<path d="M2 20h20M4 20V9l8-6 8 6v11M9 20v-6h6v6M10 9h4"/>',
    "palette": '<path d="M12 22a10 10 0 1 1 10-10c0 2.8-2.2 4-4 4h-2a2 2 0 0 0-1.5 3.3A1.6 1.6 0 0 1 12 22Z"/><circle cx="7.5" cy="11" r="1"/><circle cx="10.5" cy="7" r="1"/><circle cx="15.5" cy="7.5" r="1"/>',
    "crown": '<path d="M3 7l5 5 4-7 4 7 5-5-2 11H5L3 7ZM5 21h14"/>',
    "trending": '<path d="M22 7l-8.5 8.5-5-5L2 17M16 7h6v6"/>',
    "sunrise": '<path d="M12 2v7M4.9 10.9l1.4 1.4M2 18h2M20 18h2M19.1 10.9l-1.4 1.4M22 22H2M8 6l4-4 4 4M16 18a4 4 0 0 0-8 0"/>',
    "heart-pulse": '<path d="M19 14c1.5-1.46 3-3.2 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/><path d="M3.2 12h6.3l.5-1 2 4.5 2-7 1.5 3.5h5.3"/>',
    "heart": '<path d="M19 14c1.5-1.46 3-3.2 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/>',
    "globe": '<circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10Z"/>',
    "music": '<path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/>',
    "landmark": '<path d="M3 22h18M6 18v-7M10 18v-7M14 18v-7M18 18v-7M12 2l9 5H3l9-5ZM4 18h16"/>',
    "weave": '<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18M3 15h18M9 3v18M15 3v18"/>',
    "book": '<path d="M2 4h6a4 4 0 0 1 4 4v13a3 3 0 0 0-3-3H2V4ZM22 4h-6a4 4 0 0 0-4 4v13a3 3 0 0 1 3-3h7V4Z"/>',
    "sprout": '<path d="M7 20h10M10 20c5.5-2.5.8-6.4 3-10M9.5 9.4c1.1.8 1.8 2.2 2.3 3.7-2 .4-3.5.4-4.8-.3-1.2-.6-2.3-1.9-3-4.2 2.8-.5 4.4 0 5.5.8ZM14.1 6a7 7 0 0 0-1.1 4c1.9-.1 3.3-.6 4.3-1.4 1-1 1.6-2.3 1.7-4.6-2.7.1-4 1-4.9 2Z"/>',
    "wheat": '<path d="M2 22 16 8M3.5 12.5 5 11l1.5 1.5a3.5 3.5 0 0 1 0 5L5 19l-1.5-1.5a3.5 3.5 0 0 1 0-5ZM7.5 8.5 9 7l1.5 1.5a3.5 3.5 0 0 1 0 5L9 15l-1.5-1.5a3.5 3.5 0 0 1 0-5ZM11.5 4.5 13 3l1.5 1.5a3.5 3.5 0 0 1 0 5L13 11l-1.5-1.5a3.5 3.5 0 0 1 0-5ZM20 2h2v2a4 4 0 0 1-4 4h-2V6a4 4 0 0 1 4-4Z"/>',
    "handshake": '<path d="m11 17 2 2a1 1 0 1 0 3-3"/><path d="m14 14 2.5 2.5a1 1 0 1 0 3-3l-3.88-3.88a3 3 0 0 0-4.24 0l-.88.88a1 1 0 1 1-3-3l2.81-2.81a5.8 5.8 0 0 1 7.06-.87l.47.28a2 2 0 0 0 1.42.25L21 4"/><path d="m21 3 1 11h-2M3 3 2 14l6.5 6.5a1 1 0 1 0 3-3M3 4h8"/>',
    "message": '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v10Z"/>',
    "cross": '<path d="M12 2v20M6 8h12"/>',
    "graduation": '<path d="M22 10 12 5 2 10l10 5 10-5ZM6 12v5c3 3 9 3 12 0v-5"/>',
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10Z"/>',
    "coins": '<path d="M12 2v20M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/>',
    "send": '<path d="m22 2-7 20-4-9-9-4 20-7ZM22 2 11 13"/>',
    "monitor": '<rect x="2" y="3" width="20" height="14" rx="2"/><path d="M8 21h8M12 17v4"/>',
    "refresh": '<path d="M21 12a9 9 0 0 1-15.5 6.2L3 16M3 12a9 9 0 0 1 15.5-6.2L21 8M21 3v5h-5M3 21v-5h5"/>',
    "rocket": '<path d="M4.5 16.5c-1.5 1.26-2 5-2 5s3.74-.5 5-2c.71-.84.7-2.13-.09-2.91a2.18 2.18 0 0 0-2.91-.09ZM12 15l-3-3a22 22 0 0 1 2-3.95A12.88 12.88 0 0 1 22 2c0 2.72-.78 7.5-6 11a22.35 22.35 0 0 1-4 2ZM9 12H4s.55-3.03 2-4c1.62-1.08 5 0 5 0M12 15v5s3.03-.55 4-2c1.08-1.62 0-5 0-5"/>',
    "target": '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/>',
    "home": '<path d="M3 10l9-7 9 7v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V10ZM9 22V12h6v10"/>',
    "pen": '<path d="M12 20h9M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5Z"/>',
    "vase": '<path d="M9 2h6M10 2v3c-3 2-5 5-5 9a7 7 0 0 0 14 0c0-4-2-7-5-9V2M6 13h12"/>',
    "sparkles": '<path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9L12 3ZM19 15l.9 2.1L22 18l-2.1.9L19 21l-.9-2.1L16 18l2.1-.9L19 15Z"/>',
    "bowl": '<path d="M3 11h18a9 9 0 0 1-18 0ZM7 21h10M9 7c0-1 1-1 1-2s-1-1-1-2M13 7c0-1 1-1 1-2s-1-1-1-2"/>',
    "dna": '<path d="M2 15c6.67-6 13.33 0 20-6M9 22c1.8-2 2.52-4 2.81-6M15 2c-1.8 2-2.52 4-2.81 6M17 6l-2.5-2.5M14 8l-1-1M7 18l2.5 2.5M3.5 14.5l.5.5M20 9l.5.5M6.5 12.5l1 1M16.5 10.5l1 1M10 16l1.5 1.5"/>',
    "scale": '<path d="M12 3v18M7 21h10M3 7h18M6 7l-3 7a3 3 0 0 0 6 0L6 7M18 7l-3 7a3 3 0 0 0 6 0l-3-7"/>',
    "megaphone": '<path d="M3 11v3a1 1 0 0 0 1 1h3l5 4V6L7 10H4a1 1 0 0 0-1 1ZM16 9a4 4 0 0 1 0 6M19 6a8 8 0 0 1 0 12"/>',
    "lightbulb": '<path d="M9 18h6M10 22h4M15.09 14c.18-.98.65-1.74 1.41-2.5A4.65 4.65 0 0 0 18 8 6 6 0 0 0 6 8c0 1 .23 2.23 1.5 3.5A4.61 4.61 0 0 1 8.91 14"/>',
    "star": '<path class="icon-fill" fill="currentColor" stroke="none" d="M12 2.2l2.9 6.3 6.9.7-5.2 4.6 1.5 6.8L12 17.1l-6.1 3.5 1.5-6.8-5.2-4.6 6.9-.7L12 2.2Z"/>',
}


def icon(name):
    return f'<svg class="icon" aria-hidden="true"><use href="#i-{name}"/></svg>'


JS_FLAG = "document.documentElement.classList.add('js')"
# Address of the small server that holds the Grandpa AI key (assistant/api/chat.js, on Vercel). Empty means the chat box is off.
ASSISTANT = "https://joshua-legacy-assistant.vercel.app/api/chat"
if ASSISTANT and not re.fullmatch(r"https://[a-z0-9-]+\.vercel\.app/api/chat", ASSISTANT):
    sys.exit("ASSISTANT must be an address like https://name.vercel.app/api/chat")
NO_CHAT = {"404.html", "support-donate.html"}
# What the browser may load. Anything else, such as a script slipped into a page, is refused.
CSP = "; ".join((
    "default-src 'none'",
    "script-src 'self' 'sha256-" + base64.b64encode(hashlib.sha256(JS_FLAG.encode()).digest()).decode() + "'",
    "style-src 'self' 'unsafe-inline'", "img-src 'self' data:", "media-src 'self'", "font-src 'self'",
    "connect-src https://formsubmit.co" + (" " + ASSISTANT if ASSISTANT else ""), "form-action https://formsubmit.co", "base-uri 'none'"))
HEAD = f"""<meta http-equiv="Content-Security-Policy" content="{CSP}">
  <meta name="theme-color" content="#280068">
  <link rel="icon" type="image/svg+xml" href="assets/brand/favicon.svg">
  <link rel="preload" href="assets/fonts/bricolage-grotesque.woff2" as="font" type="font/woff2" crossorigin>
  <link rel="preload" href="assets/fonts/figtree.woff2" as="font" type="font/woff2" crossorigin>
  <link rel="stylesheet" href="styles.css">
  <link rel="stylesheet" href="brand.css">
  <script>{JS_FLAG}</script>"""


def sprite():
    symbols = "".join(
        f'<symbol id="i-{n}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
        f'stroke-linecap="round" stroke-linejoin="round">{b}</symbol>' for n, b in ICONS.items())
    return f'<svg width="0" height="0" style="position:absolute" aria-hidden="true">{symbols}</svg>'


def panel(label, data, page):
    title, text, (href, more), columns = data
    key = label.lower()
    cols = ""
    for heading, links in columns:
        items = "".join(
            f'<li><a href="{h}"{" aria-current=" + chr(34) + "page" + chr(34) if h == page else ""}>'
            f'<b>{n}</b>{"<span>" + d + "</span>" if d else ""}</a></li>' for h, n, d in links)
        cols += f'<div{" class=" + chr(34) + "wide" + chr(34) if len(links) > 6 else ""}>{"<h3>" + heading + "</h3>" if heading else ""}<ul>{items}</ul></div>'
    here = " here" if SECTION.get(page) == label else ""
    return (f'<li><button class="nav-btn{here}" type="button" aria-expanded="false" aria-controls="sub-{key}">{label}{icon("chevron")}</button>'
            f'<div class="sub" id="sub-{key}" hidden><div class="sub-in"><div class="sub-lead"><h2>{title}</h2><p>{text}</p>'
            f'<a class="text-link" href="{href}">{more}{icon("arrow-right")}</a></div>{cols}</div></div></li>')


def header(page):
    cur = lambda h, p: ' aria-current="page"' if h == p else ""
    nav = "".join(
        f'<li><a href="{d}"{cur(d, page)}>{n}</a></li>' if isinstance(d, str) else panel(n, d, page)
        for n, d in PRIMARY)
    groups = "".join(
        f'<div><h2>{title}</h2><ul>' + "".join(f'<li><a href="{h}"{cur(h, page)}>{t}</a></li>' for h, t in links) + "</ul></div>"
        for title, links in MENU)
    return f"""<a class="skip-link" href="#main">Skip to content</a>
  <header class="site-header" id="navbar">
    <div class="wrap">
      <a class="brand" href="index.html"><img src="assets/brand/logo.svg" alt="The Joshua Legacy Foundation, home" width="594" height="263"></a>
      <nav class="site-nav" aria-label="Primary"><ul>{nav}</ul></nav>
      <a class="btn btn-primary btn-donate" href="support.html">Support us</a>
      <button class="menu-btn" id="menuToggleBtn" type="button" aria-expanded="false" aria-controls="navDrawer"><span class="bars" aria-hidden="true"></span>Menu</button>
    </div>
  </header>
  <div class="site-menu" id="navDrawer" role="dialog" aria-modal="true" aria-label="Site menu" hidden>
    <div class="wrap menu-top">
      <a class="brand" href="index.html"><img src="assets/brand/logo-reversed.svg" alt="The Joshua Legacy Foundation, home" width="594" height="263"></a>
      <button class="menu-close" id="drawerCloseBtn" type="button">{icon("x")}Close</button>
    </div>
    <nav class="wrap menu-groups" aria-label="All pages">{groups}</nav>
    <div class="wrap menu-foot"><a href="mailto:{EMAIL}">{EMAIL}</a><a href="tel:{TEL}">{PHONE}</a><a href="tel:{TEL2}">{PHONE2}</a><span>{TOWN}</span></div>
  </div>"""


def footer():
    cols = "".join(
        f'<div><h3>{title}</h3><ul>' + "".join(f'<li><a href="{h}">{t}</a></li>' for h, t in links) + "</ul></div>"
        for title, links in MENU)
    return f"""<footer class="site-footer">
    <div class="wrap">
      <div class="foot-top">
        <div class="foot-brand">
          <img src="assets/brand/logo-reversed.svg" alt="The Joshua Legacy Foundation" width="594" height="263" loading="lazy">
          <p>Leading communities from wilderness to promise.</p>
        </div>
        <form class="newsletter-form" action="{FORM_ACTION}" method="POST" data-subject="Newsletter sign-up">
          <input type="text" name="_honey" tabindex="-1" autocomplete="off" aria-hidden="true" style="display:none">
          <label for="newsletter-email">Get news from the foundation by email</label>
          <div class="news-row"><input type="email" id="newsletter-email" name="email" placeholder="you@example.com" autocomplete="email" required><button type="submit" class="btn btn-gold">Subscribe</button></div>
          <p class="form-status" role="status" aria-live="polite"></p>
        </form>
      </div>
      <div class="foot-links">{cols}
        <div><h3>Contact</h3><ul><li>{ADDRESS}</li><li><a href="tel:{TEL}">{PHONE}</a></li><li><a href="tel:{TEL2}">{PHONE2}</a></li><li><a href="mailto:{EMAIL}">{EMAIL}</a></li></ul></div>
      </div>
      <div class="foot-legal"><p>&copy; <span id="footerYear">2026</span> The Joshua Legacy Foundation. Registered NGO, Liberia. <a href="privacy.html">Privacy policy</a></p>
      <p>Powered by <a href="https://tolbertinnovationhub.org/" target="_blank" rel="noopener">Tolbert Innovation Hub</a></p></div>
    </div>
  </footer>"""


def chat(page):
    if not ASSISTANT or page in NO_CHAT:
        return ""
    starters = "".join(f"<button type=\"button\"><span>{q}</span>{icon('arrow-right')}</button>" for q in (
        "What does the foundation do?", "When was it founded?", "How can I help or partner?", "How do I start a small business?"))
    return f"""
  <div id="grandpa" data-address="{ASSISTANT}" hidden>
    <button class="gp-open" type="button" aria-expanded="false" aria-controls="gp-panel" aria-label="Ask Joshua Legacy Foundation">{icon("message")}<span>Ask Joshua Legacy<span class="gp-more"> Foundation</span></span></button>
    <section class="gp-panel" id="gp-panel" aria-label="Ask Joshua Legacy Foundation" hidden>
      <div class="gp-head"><img src="assets/brand/mark-reversed.svg" alt="" width="40" height="40"><h2>Ask Joshua Legacy</h2><button class="gp-new" type="button" hidden>New chat</button><button class="gp-close" type="button" aria-label="Close the chat">{icon("x")}</button></div>
      <div class="gp-log" role="log" aria-live="polite" tabindex="0"><div class="gp-hello"><div class="gp-sky"><p class="gp-hi">Hello. What would you like to know?</p><p>Ask about the foundation, or about school, work, health, farming or anything else.</p></div><div class="gp-starters">{starters}</div></div></div>
      <form class="gp-form"><button class="gp-down" type="button" aria-label="Go to the newest message" hidden>{icon("down")}</button><div class="gp-field"><textarea aria-label="Your question" placeholder="Write your question" maxlength="800" rows="1" enterkeyhint="send"></textarea><button class="gp-send" aria-label="Send">{icon("send")}{icon("stop")}</button></div></form>
      <p class="gp-note"><span class="gp-left" role="status"></span>This is a computer program and it can be wrong. Do not share private details. <a href="privacy.html">Privacy</a></p>
    </section>
  </div>
  <script src="chat.js" defer></script>"""


def chat_privacy():
    if not ASSISTANT:
        return ""
    return ("<h2>Ask Joshua Legacy Foundation</h2><p>If you use the chat box, your questions go through our server at Vercel to Grandpa AI (libgrandpaai.com), "
            "which sends them to an AI company, OpenAI or Meta, to write the answers. We do not keep a copy. The chat stays in your browser tab until you close it or choose New chat. "
            "Please do not write private details in it. It is not made for children under 13. "
            "If you do not use the chat box, nothing is sent to them.</p>")


def page_words(page, most, start="<main"):
    """The words a visitor reads on a page, one line for each part, without the menu, buttons and closing links."""
    text = (ROOT / page).read_text(encoding="utf-8")
    text = text[text.index(start):text.rindex("</main>")]
    text = re.sub(r"<(script|style|svg|nav|blockquote|form)\b.*?</\1>", " ", text, flags=re.S)
    text = re.sub(r"</(p|h\d|li|dd|div|section|figcaption)>", "\n", re.sub(r"</dt>", ": ", text))
    lines = [re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", line))).strip() for line in text.split("\n")]
    out = ""
    for line in dict.fromkeys(x for x in lines if len(x) > 2 and not x.startswith(("Home /", "“Write", "Habakkuk 2:2", "<"))):
        if len(out) + len(line) > most:
            break
        out += line + "\n"
    return out.strip()


def facts():
    """What the assistant knows: every page in one line, then the words of the main pages. Made again at every build, so it stays true."""
    lines = [f"Email: {EMAIL}", f"Phones: {PHONE} and {PHONE2}", f"Address: {ADDRESS}",
             f"Goal of the Scholarship Fund: {SET['scholarship_goal']}", f"Goal of the Business Incubation Fund: {SET['incubation_goal']}", "", "PAGES"]
    for page in PAGES:
        if page in {"404.html", "privacy.html", "support-donate.html", "addition.html", "challenge.html", "get-in-touch.html"}:
            continue
        text = (ROOT / page).read_text(encoding="utf-8")
        title = re.search(r"<title>(.*?)</title>", text, re.S)[1].split("|")[0].strip()
        about = re.search(r'<meta name="description" content="([^"]*)"', text)
        about = (about[1] if about else "").replace(" A program of The Joshua Legacy Foundation in Liberia.", "")
        lines.append(f"{title} ({SITE}/{'' if page == 'index.html' else page.removesuffix('.html')}): {about}")
    posts = content.load("news")[:5]
    if posts:
        lines += ["", "LATEST NEWS"] + [f"{p['date']} {p['kind']}: {p['title']}" for p in posts]
    people = re.findall(r"<h3[^>]*>([^<]+)</h3>\s*<p[^>]*>([^<]+)</p>", (ROOT / "team.html").read_text(encoding="utf-8"))
    lines += ["", "TEAM"] + [f"{name.strip()}: {role.strip()}" for name, role in people]
    for page, most, start in (("corporate-profile.html", 1750, "Where it began"), ("goals.html", 1450, "<main"), ("impact.html", 420, "<main"),
                              ("education-city.html", 450, "<main"), ("scholarship-fund.html", 550, "<main"), ("incubation-fund.html", 450, "<main"), ("get-involved.html", 420, "<main")):
        lines += ["", page.removesuffix(".html").replace("-", " ").upper(), page_words(page, most, start)]
    return unescape("\n".join(lines))[:12000] + "\n"  # the server sends this in two parts; see the limits there


def from_root(html):
    """404.html is served at any address, so its links must start at the site root."""
    return re.sub(r'((?:href|src)=")(?![#/]|[a-z]+:)', r"\1/", html)


def clean(html):
    """Addresses without .html: about.html is shown and linked as about. The files keep their names, and old links still work."""
    def short(m):
        start, name = m[1], m[2]
        if name + ".html" not in PAGES:
            return m[0]
        if name == "index":
            return start if start.endswith("/") else start + "/"
        return start + name
    return re.sub(rf'((?:href|content)="(?:{re.escape(SITE)}/|/)?)([a-z0-9-]+)\.html(?=["?#])', short, html)


def sitemap():
    pages = [h for _, links in MENU for h, _ in links] + [h for h, _, _ in AREAS] + [
        "flagship.html", "support-donate.html", "privacy.html"]
    urls = "".join(f"  <url><loc>{SITE}/{'' if p == 'index.html' else p.removesuffix('.html')}</loc></url>\n" for p in pages)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + urls + "</urlset>\n")


def region(name, body):
    return f"<!-- layout:{name} -->\n  {body}\n  <!-- /layout:{name} -->"


def put(html, name, body):
    pat = re.compile(rf"<!-- layout:{name} -->.*?<!-- /layout:{name} -->", re.S)
    if not pat.search(html):
        raise SystemExit(f"missing layout:{name} marker")
    return pat.sub(lambda _: region(name, body), html, count=1)


def rewrite(path, change):
    with open(path, encoding="utf-8", newline="") as fh:
        html = fh.read()
    crlf = "\r\n" in html
    html = change(html.replace("\r\n", "\n"))
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(html.replace("\n", "\r\n") if crlf else html)


def page_edits():
    """Changes to words and pictures on pages, sent by the Studio in content/edits.json."""
    path = content.CONTENT / "edits.json"
    if not path.exists():
        return {}
    edits = content.load("edits")
    allowed = set(PAGES) - {content.LOCKED_PAGE, "404.html"}
    content.need(isinstance(edits, dict) and set(edits) <= allowed, "One of these pages cannot be edited here.")
    out = {}
    for page, rows in edits.items():
        html = (ROOT / page).read_text(encoding="utf-8")
        try:
            out[page] = content.edit_page(html, rows)
        except (KeyError, TypeError, AttributeError, ValueError):
            raise content.ContentError(f"The change to {page} could not be read.")
    return out


def build(page, extra):
    def change(html):
        html = content.swap(html, SET, ["email"] if page == content.LOCKED_PAGE else None)
        for name, body in (("head", HEAD), ("sprite", sprite()), ("header", header(page)), ("footer", footer() + chat(page))):
            html = put(html, name, body)
        if page == "privacy.html":
            html = put(html, "chat", chat_privacy())
        if extra is not None:
            html = put(html, "content", extra)
        return clean(from_root(html) if page == "404.html" else html)
    rewrite(ROOT / page, change)


if __name__ == "__main__":
    # Check all the content first, so a mistake never leaves the site half updated
    try:
        bodies = {page: make() for page, make in content.BODIES.items()}
        edited = page_edits()
    except content.ContentError as e:
        sys.exit(f"Content problem: {e}")
    for page, html in edited.items():
        rewrite(ROOT / page, lambda _: html)
    (content.CONTENT / "edits.json").unlink(missing_ok=True)
    for page in PAGES:
        build(page, bodies.get(page))
    rewrite(ROOT / "script.js", lambda js: content.swap(js, SET))
    (ROOT / "sitemap.xml").write_text(sitemap(), encoding="utf-8")
    if ASSISTANT:
        (ROOT / "grandpa-facts.txt").write_text(facts(), encoding="utf-8")
    content.mark_applied(SET)
    print("updated", len(PAGES), "pages")
