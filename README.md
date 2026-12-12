# Skrollmates.com

Free financial calculators for India, plus the page for the ChatShield: Privacy Blur, Quick Replies & Tasks Chrome extension.
The site is static HTML (no build step) hosted on Cloudflare at https://skrollmates.com.

## Folder structure

```
/
├── index.html                  Home page (search + full calculator catalog)
├── 404.html                    Not-found page
├── calculators/
│   ├── index.html              All calculators hub
│   ├── loans/                  EMI, home, personal, car, two-wheeler, LAP, repo rate impact,
│   │                           home loan eligibility, loan prepayment
│   ├── investments/            SIP, lumpsum, step-up SIP, SWP, mutual fund, fund returns (live NAV), CAGR
│   ├── savings/                FD, RD, PPF, EPF, SSY, NPS, Post Office schemes
│   ├── tax/                    Income tax, salary, HRA, TDS, GST, gratuity
│   ├── trading/                Brokerage, margin, stock average
│   └── tools/                  IFSC code finder, currency converter (live data)
├── extensions/                 ChatShield extension page
├── guides/                     Repo rate guide, latest interest rates
├── legal/                      Site privacy policy and per-extension privacy policies
├── assets/
│   ├── css/
│   │   ├── main.css            Design tokens, header, footer, home, shared UI (every page)
│   │   ├── calculator.css      Shared calculator layout (all non-loan calculators)
│   │   └── emi-calculator.css  Loan/EMI calculator layout
│   ├── js/
│   │   ├── main.js             Navigation, FAQ accordion, search, chart theme (every page)
│   │   ├── emi-calculator.js   Loan/EMI calculator logic
│   │   └── indian-number-format.js  ₹ / lakh-crore formatting helpers
│   └── images/
│       ├── brand/              Logo and app icons
│       └── extensions/         Extension icon and screenshots
├── _redirects                  Redirect and folder-rewrite rules (generated, see below)
├── wrangler.jsonc              Cloudflare hosting config
├── .assetsignore               Repo files that are not published (tools/, docs/, README)
├── tools/sitegen.py            Generates shared header, footer, catalog, sitemap, redirects
├── docs/design-notes/          Earlier design notes and archived stylesheets
└── CNAME, robots.txt, sitemap.xml, manifest.json, ads.txt, favicon.ico
    and the Google verification file (these must stay at the root)
```

## Shared layout: `tools/sitegen.py`

The header, footer, breadcrumbs, `<head>` assets and the calculator catalog are
identical on every page, so they are generated from one list in
`tools/sitegen.py` and written between HTML comment markers, for example:

```html
<!-- site-header:start --> … <!-- site-header:end -->
```

Don't edit the content between markers by hand. Change `tools/sitegen.py`,
then run:

```sh
python3 tools/sitegen.py          # rewrite pages, sitemap.xml and _redirects
python3 tools/sitegen.py --check  # exit 1 if anything is out of date
```

### Adding a calculator

1. Copy an existing page in the same folder (for example
   `calculators/savings/fd-calculator.html`) and change the content, title,
   description and canonical URL.
2. Add one line for it to `CATEGORIES` in `tools/sitegen.py`.
3. Run `python3 tools/sitegen.py`. The menu, footer, home page, hub page,
   breadcrumb, sitemap and "Related calculators" block all pick it up, and the
   "N free calculators" count on the home page is updated.
4. Optional: add extra search words for it to `SEARCH_KEYWORDS`, and pick its
   related pages in `RELATED` (otherwise pages from the same category are used).

### Share links

`assets/js/main.js` adds "Share on WhatsApp" and "Copy link" buttons to every
calculator. The link carries only the inputs the visitor changed, as query
parameters named after the input `id`s (for example
`sip-calculator.html?monthlyAmount=10000&tenure=15`). On load, the page fills
those inputs and presses the page's `.calc-btn`. Mark an input with
`data-no-share` to leave it out.

## Live data

These pages fetch data in the browser from free public APIs that need no key.
Never add an API key to this public repository.

| Page | Source |
| --- | --- |
| Fund returns (live NAV) | api.mfapi.in (AMFI NAV history) |
| IFSC code finder | ifsc.razorpay.com |
| Currency converter | open.er-api.com (its attribution link must stay on the page) |

## Rates to update by hand

- **Every quarter** (the government announces small savings rates near the end of
  each quarter): `guides/interest-rates.html`, the `SCHEMES` table in
  `calculators/savings/post-office-schemes.html`, and the PPF/SSY default rates.
- **After each RBI policy meeting:** the repo rate in `guides/interest-rates.html`,
  `guides/repo-rates.html` and `calculators/loans/repo-rate-impact.html`.
- **Each year:** EPF interest rate, and tax slabs after the Budget.

## Old URLs

Before December 2026 every page lived at the site root (e.g. `/sip-calculator.html`).
`sitegen.py` writes a permanent (301) redirect for each old address into the
`_redirects` file, so it doesn't need editing.

## Hosting (Cloudflare)

The repo is deployed as a Cloudflare Worker with static assets, configured in
`wrangler.jsonc`:

- `html_handling: "none"` serves `/page.html` exactly as requested. Cloudflare's
  default would redirect it to `/page`, which would not match the `.html`
  canonical URLs. Because of this, folder URLs such as `/calculators/` are
  mapped to their `index.html` by rewrite rules in `_redirects`.
- `not_found_handling: "404-page"` serves `404.html` for unknown URLs.
- `.assetsignore` keeps `tools/`, `docs/`, `README.md` and the config files off
  the website. Its patterns start with `/` so they match only at the repo root
  (`tools/` alone would also hide `calculators/tools/`).

**Set up once:** in the Cloudflare dashboard, go to Workers & Pages → Create →
Import a repository, and pick this repo. No build command is needed; the deploy
command is `npx wrangler deploy`. Then add `skrollmates.com` under the Worker's
Settings → Domains & Routes. After that, every push to `main` deploys.

**Deploy from your computer instead** (Node 20+):

```sh
npx wrangler login
npx wrangler deploy
```

## Local preview

All links are root-relative (`/assets/...`), so serve the folder rather than
opening files directly:

```sh
python3 -m http.server 8000   # then open http://localhost:8000
```

To test exactly as Cloudflare serves it (redirects, rewrites, 404 page):

```sh
npx wrangler dev   # then open http://localhost:8787
```
