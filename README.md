# The Joshua Legacy Foundation website

Static site served by GitHub Pages from `main`. No build step is needed to publish.

To update news, testimonials, team, contact details or fund goals, see [EDITING.md](EDITING.md).

## Files

- `index.html`, `about.html`, `stemach.html`, `heritage.html`, `culture.html`, `community.html`, `flagship.html`, `news.html`, `programs.html`, `get-involved.html`, `contact.html`: the pages in the website content document
- The other `.html` pages are the earlier site, restyled in the new brand
- `styles.css`: base styles for the earlier pages
- `brand.css`: the brand system, type scale and layout rules for every page; loaded last
- `assets/fonts/`: Bricolage Grotesque (headings) and Figtree (text), SIL Open Font License
- `assets/scene/`: the river landscape (banks, palms, canoe, stars) used in the crossing, page headers and footer
- `script.js`: menu, forms, the river crossing on the home page, reveal on scroll
- `assets/brand/`: logos as SVG (`logo`, `mark` and `stemach`, each with a `-reversed` version for purple backgrounds), favicon and share image
- `assets/photos/`: photographs and illustrations
- `assets/team/`: team portraits
- `sitemap.xml`: written by `tools/build_layout.py` for search engines

## Brand

| Colour | Hex |
| --- | --- |
| Purple | `#280068` |
| Gold | `#D7A74F` |
| Lime | `#C7B40E` |
| Palm green | `#5F721C` |

Headings use Bricolage Grotesque. Text uses Figtree.

## Changing the header, menu or footer

They are shared by every page. Edit the templates in `tools/build_layout.py`, then run:

```bash
python3 tools/build_layout.py
```

Do not edit the copies between `<!-- layout:... -->` comments; the script replaces them.

## Content and safety

- `content/*.json`: news, testimonials, team, and the contact details and fund goals used on every page
- `tools/content.py`: checks that content and turns it into page sections; all of it is treated as plain text
- `tools/from_issue.py` and `.github/workflows/publish.yml`: publish a change sent with one of the GitHub forms
- `tools/check.py`: broken links, unknown scripts and outside links, form destinations and the locked SendWave details. It runs on every change, and every Monday it also compares the live site with this repository.
- `studio.html`, `studio.js`, `studio.css`: the editing screen. It has no server: it uses the person's own GitHub key, saves to the `studio` branch, and `publish.yml` takes only `content/*.json` and `assets/uploads/` from there
- `assistant/`: the Vercel project for Ask Joshua Legacy Foundation (Root Directory `assistant`, secret `GRANDPA_API_KEY`). It also lets the Studio use Grandpa AI (`assistant/api/studio.js`), only for someone whose GitHub code may change this repository. `chat.js` is the chat box. Set `ASSISTANT` in `tools/build_layout.py` to turn it on; `grandpa-facts.txt` is the fact sheet made at every build
- `studio-access.json`: the shared Studio password. It holds a GitHub code encrypted with five random words (PBKDF2, 600,000 rounds, AES-GCM), or `{}` when off. `studio-words.json` is the BIP39 English word list (MIT)
- `tools/test_studio.mjs`: checks that the Studio preview and the real pages are drawn the same. Run it after changing `studio.js` or `tools/content.py`
- The header templates include a Content-Security-Policy, so a browser refuses scripts that are not part of the site. A new outside service must be added to `CSP` in `tools/build_layout.py`.

## Forms

Forms are delivered by FormSubmit to the address in `FORM_ACTION` (`tools/build_layout.py`) and in each page's form `action`. The first message sent from the live site triggers an activation email; click the link in it once.
