#!/usr/bin/env python3
"""
Skrollmates site tool — single source of truth for site-wide markup.

Every page keeps its own content, but the shared pieces live here and are
written into each page between HTML comment markers:

    <!-- site-head:start -->       fonts, icons, manifest, main.css
    <!-- site-header:start -->     top navigation (with the current page marked)
    <!-- site-footer:start -->     footer with links to every calculator
    <!-- breadcrumb:start -->      breadcrumb + BreadcrumbList JSON-LD
    <!-- catalog:start -->         calculator card grid (home + /calculators/)

It also regenerates sitemap.xml and the _redirects file (Cloudflare format) that keeps
the old root-level URLs (e.g. /sip-calculator.html) working.

Usage (from the repo root):
    python3 tools/sitegen.py          # sync every page, sitemap and redirects
    python3 tools/sitegen.py --check  # exit 1 if anything is out of date

To add a calculator: create the page, add one entry to CATEGORIES below,
then run the script.
"""
import datetime
import html
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://skrollmates.com"
YEAR = datetime.date.today().year

# --------------------------------------------------------------------------
# Catalog
# --------------------------------------------------------------------------
# (file name, short name, card description, popular?)
CATEGORIES = [
    {
        "id": "loans",
        "name": "Loans & EMI",
        "blurb": "Plan repayments with EMI schedules, pre-EMI interest and charts.",
        "pages": [
            ("emi-calculator.html", "EMI Calculator", "Monthly EMI, pre-EMI interest and a full repayment schedule.", True),
            ("home-loan.html", "Home Loan EMI", "EMI, total interest and amortisation for home loans.", True),
            ("personal-loan.html", "Personal Loan EMI", "Compare tenures and see the true cost of a personal loan.", False),
            ("car-loan.html", "Car Loan EMI", "Work out the EMI and interest on a new or used car loan.", False),
            ("two-wheeler-loan.html", "Two-Wheeler Loan EMI", "EMI and interest for bike and scooter loans.", False),
            ("lap-loan.html", "Loan Against Property", "EMI and repayment schedule for LAP loans.", False),
            ("repo-rate-impact.html", "Repo Rate Impact", "How a repo rate change moves your home loan EMI or tenure.", True),
            ("home-loan-eligibility.html", "Home Loan Eligibility", "How much home loan you can get on your salary.", True),
            ("loan-prepayment.html", "Loan Prepayment", "Interest saved by a part payment: cut EMI or tenure.", False),
        ],
    },
    {
        "id": "investments",
        "name": "Investments",
        "blurb": "Project mutual fund and SIP growth with compounding charts.",
        "pages": [
            ("sip-calculator.html", "SIP Calculator", "Future value of monthly SIPs, with a goal planner.", True),
            ("lumpsum-calculator.html", "Lumpsum Calculator", "Growth of a one-time investment over time.", False),
            ("step-up-sip-calculator.html", "Step-Up SIP", "SIP returns when you raise the amount every year.", False),
            ("swp-calculator.html", "SWP Calculator", "How long a corpus lasts with monthly withdrawals.", False),
            ("mf-calculator.html", "Mutual Fund Returns", "SIP vs lumpsum returns after expense ratio.", False),
            ("fund-returns.html", "Fund Returns (Live NAV)", "Real SIP and lumpsum returns of any mutual fund from its actual NAV history.", True),
            ("cagr-calculator.html", "CAGR Calculator", "Annual growth rate of any investment, with real return.", False),
        ],
    },
    {
        "id": "savings",
        "name": "Savings & Deposits",
        "blurb": "Maturity values for deposits and government savings schemes.",
        "pages": [
            ("fd-calculator.html", "FD Calculator", "Fixed deposit maturity and interest, with tax.", True),
            ("rd-calculator.html", "RD Calculator", "Recurring deposit maturity, year by year.", False),
            ("ppf-calculator.html", "PPF Calculator", "15-year PPF maturity and yearly balance.", True),
            ("epf-calculator.html", "EPF Calculator", "Retirement corpus from employee + employer EPF.", False),
            ("ssy-calculator.html", "Sukanya Samriddhi", "SSY maturity and milestones for your daughter.", False),
            ("nps-calculator.html", "NPS Calculator", "NPS corpus, lump sum and monthly pension at retirement.", False),
            ("post-office-schemes.html", "Post Office Schemes", "SCSS, NSC, KVP, MIS, Time Deposit and RD returns.", False),
        ],
    },
    {
        "id": "tax",
        "name": "Tax & Salary",
        "blurb": "Income tax under both regimes, salary breakup, HRA, TDS and GST.",
        "pages": [
            ("income-tax-calculator.html", "Income Tax Calculator", "Compare old vs new regime tax liability.", True),
            ("salary-calculator.html", "Salary Calculator", "CTC to in-hand salary with deductions.", False),
            ("hra-calculator.html", "HRA Calculator", "HRA exemption and tax saved on rent.", False),
            ("tds-calculator.html", "TDS Calculator", "TDS on salary, interest, rent and more.", False),
            ("gst-calculator.html", "GST Calculator", "Add or remove GST with CGST/SGST split.", False),
            ("gratuity-calculator.html", "Gratuity Calculator", "Gratuity amount and tax under the new labour codes.", False),
        ],
    },
    {
        "id": "trading",
        "name": "Trading",
        "blurb": "Charges, margin and averaging for stock market traders.",
        "pages": [
            ("brokerage-calculator.html", "Brokerage Calculator", "Brokerage, STT, GST and net P&L per trade.", False),
            ("margin-calculator.html", "Margin Calculator", "Margin and leverage across segments.", False),
            ("stock-average-calculator.html", "Stock Average", "Average buy price across multiple purchases.", False),
        ],
    },
    {
        "id": "tools",
        "name": "Money Tools",
        "blurb": "Live lookups for everyday banking and money tasks.",
        "pages": [
            ("ifsc-code-finder.html", "IFSC Code Finder", "Bank, branch, address and MICR for any IFSC code.", False),
            ("currency-converter.html", "Currency Converter", "Today's rates for the rupee against 160+ currencies.", False),
        ],
    },
]

# Extra search words for a calculator card (matched by the search box, not shown)
SEARCH_KEYWORDS = {
    "home-loan-eligibility.html": "how much loan can i get salary foir income eligible amount housing loan ltv down payment",
    "loan-prepayment.html": "part payment prepay foreclosure reduce emi reduce tenure interest saved home loan close early",
    "cagr-calculator.html": "compound annual growth rate return percentage stock investment growth rule of 72 doubling",
    "nps-calculator.html": "national pension system pension retirement annuity tier 1 80ccd lump sum withdrawal",
    "post-office-schemes.html": "scss senior citizen nsc kvp kisan vikas patra mis monthly income time deposit td rd small savings",
    "gratuity-calculator.html": "gratuity formula 15/26 labour code payment of gratuity act retirement resignation basic da",
    "ifsc-code-finder.html": "ifsc micr bank branch code address neft rtgs imps swift lookup search",
    "currency-converter.html": "usd inr dollar rupee euro pound dirham aed exchange rate forex convert",
    "fund-returns.html": "live nav today mutual fund performance historical actual xirr cagr trailing returns "
                         "index fund nifty flexi cap small cap direct plan scheme",
    "repo-rate-impact.html": "rbi mpc policy rate hike cut increase decrease interest rate change "
                             "floating rate ebr eblr mclr home loan tenure extension",
}

# Hand-picked "Related calculators" for each page (file names; pages not in
# the catalog yet are skipped, and same-category pages fill any gaps).
RELATED = {
    "emi-calculator.html": ["home-loan.html", "loan-prepayment.html", "home-loan-eligibility.html", "repo-rate-impact.html"],
    "home-loan.html": ["home-loan-eligibility.html", "loan-prepayment.html", "repo-rate-impact.html", "hra-calculator.html"],
    "personal-loan.html": ["emi-calculator.html", "loan-prepayment.html", "car-loan.html", "two-wheeler-loan.html"],
    "car-loan.html": ["two-wheeler-loan.html", "personal-loan.html", "emi-calculator.html", "loan-prepayment.html"],
    "two-wheeler-loan.html": ["car-loan.html", "personal-loan.html", "emi-calculator.html", "loan-prepayment.html"],
    "lap-loan.html": ["home-loan.html", "emi-calculator.html", "loan-prepayment.html", "repo-rate-impact.html"],
    "repo-rate-impact.html": ["home-loan.html", "loan-prepayment.html", "emi-calculator.html", "fd-calculator.html"],
    "home-loan-eligibility.html": ["home-loan.html", "emi-calculator.html", "salary-calculator.html", "repo-rate-impact.html"],
    "loan-prepayment.html": ["home-loan.html", "repo-rate-impact.html", "emi-calculator.html", "sip-calculator.html"],
    "sip-calculator.html": ["step-up-sip-calculator.html", "fund-returns.html", "lumpsum-calculator.html", "mf-calculator.html"],
    "lumpsum-calculator.html": ["sip-calculator.html", "cagr-calculator.html", "fund-returns.html", "fd-calculator.html"],
    "step-up-sip-calculator.html": ["sip-calculator.html", "fund-returns.html", "nps-calculator.html", "swp-calculator.html"],
    "swp-calculator.html": ["sip-calculator.html", "lumpsum-calculator.html", "nps-calculator.html", "fd-calculator.html"],
    "mf-calculator.html": ["fund-returns.html", "sip-calculator.html", "cagr-calculator.html", "step-up-sip-calculator.html"],
    "fund-returns.html": ["sip-calculator.html", "mf-calculator.html", "cagr-calculator.html", "step-up-sip-calculator.html"],
    "cagr-calculator.html": ["fund-returns.html", "lumpsum-calculator.html", "stock-average-calculator.html", "mf-calculator.html"],
    "fd-calculator.html": ["rd-calculator.html", "post-office-schemes.html", "ppf-calculator.html", "tds-calculator.html"],
    "rd-calculator.html": ["fd-calculator.html", "post-office-schemes.html", "ppf-calculator.html", "sip-calculator.html"],
    "ppf-calculator.html": ["ssy-calculator.html", "epf-calculator.html", "nps-calculator.html", "post-office-schemes.html"],
    "epf-calculator.html": ["ppf-calculator.html", "nps-calculator.html", "gratuity-calculator.html", "salary-calculator.html"],
    "ssy-calculator.html": ["ppf-calculator.html", "post-office-schemes.html", "sip-calculator.html", "fd-calculator.html"],
    "nps-calculator.html": ["epf-calculator.html", "ppf-calculator.html", "swp-calculator.html", "income-tax-calculator.html"],
    "post-office-schemes.html": ["fd-calculator.html", "ppf-calculator.html", "ssy-calculator.html", "rd-calculator.html"],
    "income-tax-calculator.html": ["salary-calculator.html", "hra-calculator.html", "tds-calculator.html", "nps-calculator.html"],
    "salary-calculator.html": ["income-tax-calculator.html", "hra-calculator.html", "epf-calculator.html", "gratuity-calculator.html"],
    "hra-calculator.html": ["income-tax-calculator.html", "salary-calculator.html", "home-loan.html", "tds-calculator.html"],
    "tds-calculator.html": ["income-tax-calculator.html", "fd-calculator.html", "salary-calculator.html", "gst-calculator.html"],
    "gst-calculator.html": ["income-tax-calculator.html", "tds-calculator.html", "brokerage-calculator.html"],
    "gratuity-calculator.html": ["epf-calculator.html", "salary-calculator.html", "income-tax-calculator.html", "nps-calculator.html"],
    "brokerage-calculator.html": ["margin-calculator.html", "stock-average-calculator.html", "cagr-calculator.html"],
    "margin-calculator.html": ["brokerage-calculator.html", "stock-average-calculator.html", "cagr-calculator.html"],
    "stock-average-calculator.html": ["brokerage-calculator.html", "margin-calculator.html", "cagr-calculator.html"],
    "ifsc-code-finder.html": ["currency-converter.html", "fd-calculator.html", "emi-calculator.html", "tds-calculator.html"],
    "currency-converter.html": ["ifsc-code-finder.html", "fund-returns.html", "gst-calculator.html", "income-tax-calculator.html"],
}

# Calculators that used to live at the site root; only these get /old-name.html redirects.
LEGACY_CALCULATORS = {
    "emi-calculator.html", "home-loan.html", "personal-loan.html", "car-loan.html", "two-wheeler-loan.html",
    "lap-loan.html", "sip-calculator.html", "lumpsum-calculator.html", "step-up-sip-calculator.html",
    "swp-calculator.html", "mf-calculator.html", "fd-calculator.html", "rd-calculator.html", "ppf-calculator.html",
    "epf-calculator.html", "ssy-calculator.html", "income-tax-calculator.html", "salary-calculator.html",
    "hra-calculator.html", "tds-calculator.html", "gst-calculator.html", "brokerage-calculator.html",
    "margin-calculator.html", "stock-average-calculator.html",
}

# Non-calculator pages: path -> (title, breadcrumb parent title or None)
OTHER_PAGES = {
    "index.html": "Home",
    "calculators/index.html": "All Calculators",
    "extensions/index.html": "Extensions",
    "extensions/whatsapp-extension.html": "ChatShield",
    "extensions/aws-credential-bridge.html": "AWS Credential Bridge",
    "guides/repo-rates.html": "RBI Repo Rate",
    "guides/interest-rates.html": "Latest Interest Rates",
    "legal/privacy-policy.html": "Privacy Policy",
    "legal/aws-credential-bridge-privacy-policy.html": "AWS Credential Bridge Privacy Policy",
    "legal/chatshield-privacy-policy.html": "ChatShield Privacy Policy",
    "404.html": "Page not found",
}

# Pages that lived at the site root before the restructure.
LEGACY_ROOT_PAGES = {
    "whatsapp-extension.html": "/extensions/whatsapp-extension.html",
    "repo-rates.html": "/guides/repo-rates.html",
    "privacy-policy.html": "/legal/privacy-policy.html",
    # Privacy policy URL registered on the AWS Credential Bridge Chrome Web Store listing
    "aws-credential-bridge/privacy-policy.html": "/legal/aws-credential-bridge-privacy-policy.html",
}

ICONS = {
    # 24x24 stroke icons (Lucide-style), currentColor
    "loans": '<path d="M3 21h18"/><path d="M5 21V10l7-5 7 5v11"/><path d="M10 21v-6h4v6"/>',
    "investments": '<path d="M3 17l6-6 4 4 8-8"/><path d="M14 7h7v7"/>',
    "savings": '<rect x="3" y="6" width="18" height="13" rx="2"/><path d="M3 10h18"/><path d="M16 15h2"/>',
    "tax": '<path d="M6 3h9l4 4v14H6z"/><path d="M14 3v5h5"/><path d="M9 13h6M9 17h4"/>',
    "trading": '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
    "tools": '<circle cx="12" cy="12" r="9"/><path d="M14.8 9a2.6 2.6 0 0 0-2.3-1.2h-1a2.2 2.2 0 0 0 0 4.4h1a2.2 2.2 0 0 1 0 4.4h-1A2.6 2.6 0 0 1 9.2 15"/><path d="M12 6.5v1.3M12 16.6v1.4"/>',
    "chevron": '<path d="m6 9 6 6 6-6"/>',
    "arrow": '<path d="M5 12h14"/><path d="m13 6 6 6-6 6"/>',
}


def icon(name, cls="icon", size=24):
    return (f'<svg class="{cls}" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
            f'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" '
            f'aria-hidden="true">{ICONS[name]}</svg>')


def calc_url(cat_id, filename):
    return f"/calculators/{cat_id}/{filename}"


def all_calculators():
    for cat in CATEGORIES:
        for filename, name, desc, popular in cat["pages"]:
            yield cat, filename, name, desc, popular


def legacy_redirects():
    """Old root URL -> new URL."""
    out = {f: calc_url(cat["id"], f) for cat, f, *_ in all_calculators() if f in LEGACY_CALCULATORS}
    out.update(LEGACY_ROOT_PAGES)
    return out


def page_paths():
    paths = [calc_url(cat["id"], f).lstrip("/") for cat, f, *_ in all_calculators()]
    return list(OTHER_PAGES) + paths


def url_for(path):
    """Public URL for a repo-relative page path."""
    if path == "index.html":
        return "/"
    if path.endswith("/index.html"):
        return "/" + path[: -len("index.html")]
    return "/" + path


# --------------------------------------------------------------------------
# Shared blocks
# --------------------------------------------------------------------------
HEAD = """<!-- site-head:start -->
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap">
    <link rel="icon" href="/favicon.ico" sizes="any">
    <link rel="icon" href="/assets/images/brand/skrollmates-128.png" type="image/png" sizes="128x128">
    <link rel="apple-touch-icon" href="/assets/images/brand/skrollmates-192.png">
    <link rel="manifest" href="/manifest.json">
    <meta name="theme-color" content="#0f766e">
    <link rel="stylesheet" href="/assets/css/main.css">
    <!-- site-head:end -->"""


def render_header(current_url):
    def link(href, label, cls=""):
        cur = ' aria-current="page"' if href == current_url else ""
        c = f' class="{cls}"' if cls else ""
        return f'<a href="{href}"{c}{cur}>{html.escape(label)}</a>'

    cols = []
    in_calcs = current_url.startswith("/calculators/")
    for cat in CATEGORIES:
        items = "\n".join(
            f"                                <li>{link(calc_url(cat['id'], f), name)}</li>"
            for f, name, _d, _p in cat["pages"]
        )
        cols.append(f"""                        <div class="mega-col">
                            <p class="mega-title">{icon(cat['id'], 'icon icon-sm')}{html.escape(cat['name'])}</p>
                            <ul>
{items}
                            </ul>
                        </div>""")
    cols_html = "\n".join(cols)
    calc_cur = ' data-current="true"' if in_calcs else ""

    def nav_link(href, label):
        cur = ' aria-current="page"' if href == current_url else ""
        if href != "/" and href.endswith("/") and current_url.startswith(href) and href != current_url:
            cur = ' data-current="true"'
        return f'<a class="nav-link" href="{href}"{cur}>{label}</a>'

    return f"""<!-- site-header:start -->
    <a class="skip-link" href="#main">Skip to content</a>
    <header class="site-header">
        <div class="container header-inner">
            <a class="logo" href="/" aria-label="Skrollmates home">
                <img src="/assets/images/brand/skrollmates.webp" alt="" width="32" height="32">
                <span>Skrollmates</span>
            </a>
            <button class="nav-toggle" type="button" aria-expanded="false" aria-controls="site-nav" aria-label="Open menu">
                <span></span><span></span><span></span>
            </button>
            <nav id="site-nav" class="site-nav" aria-label="Main">
                <ul class="nav-list">
                    <li class="nav-item has-mega">
                        <button class="nav-link mega-toggle" type="button" aria-expanded="false"{calc_cur}>Calculators {icon('chevron', 'icon icon-xs chevron')}</button>
                        <div class="mega">
{cols_html}
                        </div>
                    </li>
                    <li class="nav-item">{nav_link('/guides/interest-rates.html', 'Latest Rates')}</li>
                    <li class="nav-item">{nav_link('/extensions/', 'Extensions')}</li>
                </ul>
                <a class="btn btn-primary btn-sm nav-cta" href="/calculators/">All calculators</a>
            </nav>
        </div>
    </header>
    <!-- site-header:end -->"""


def render_footer():
    cols = []
    for cat in CATEGORIES:
        items = "\n".join(
            f'                        <li><a href="{calc_url(cat["id"], f)}">{html.escape(name)}</a></li>'
            for f, name, _d, _p in cat["pages"]
        )
        cols.append(f"""                <div class="footer-col">
                    <p class="footer-title">{html.escape(cat['name'])}</p>
                    <ul>
{items}
                    </ul>
                </div>""")
    cols_html = "\n".join(cols)
    return f"""<!-- site-footer:start -->
    <footer class="site-footer">
        <div class="container footer-grid">
            <div class="footer-brand">
                <a class="logo" href="/">
                    <img src="/assets/images/brand/skrollmates.webp" alt="" width="32" height="32">
                    <span>Skrollmates</span>
                </a>
                <p>Free, private financial calculators for India. Everything runs in your browser — nothing you type is stored or sent anywhere.</p>
                <ul class="footer-links">
                    <li><a href="/guides/interest-rates.html">Latest Interest Rates</a></li>
                    <li><a href="/guides/repo-rates.html">RBI Repo Rate</a></li>
                    <li><a href="/extensions/whatsapp-extension.html">ChatShield extension</a></li>
                    <li><a href="/extensions/aws-credential-bridge.html">AWS Credential Bridge</a></li>
                    <li><a href="/legal/privacy-policy.html">Privacy Policy</a></li>
                </ul>
            </div>
{cols_html}
        </div>
        <div class="container footer-bottom">
            <p>&copy; {YEAR} Skrollmates.com. All rights reserved.</p>
            <p>Results are estimates for planning only and are not financial advice.</p>
        </div>
    </footer>
    <!-- site-footer:end -->"""


def render_breadcrumb(path):
    """Breadcrumb for calculator pages (and the calculators hub)."""
    crumbs = [("Home", "/")]
    if path.startswith("calculators/") and path != "calculators/index.html":
        cat_id, filename = path.split("/")[1:3]
        cat = next(c for c in CATEGORIES if c["id"] == cat_id)
        name = next(n for f, n, *_ in cat["pages"] if f == filename)
        crumbs += [("Calculators", "/calculators/"), (cat["name"], f"/calculators/#{cat_id}"), (name, None)]
    elif path.startswith("extensions/") and path != "extensions/index.html":
        crumbs += [("Extensions", "/extensions/"), (OTHER_PAGES[path], None)]
    else:
        crumbs.append((OTHER_PAGES[path], None))

    items = []
    for label, href in crumbs:
        if href:
            items.append(f'<li><a href="{href}">{html.escape(label)}</a></li>')
        else:
            items.append(f'<li aria-current="page">{html.escape(label)}</li>')
    ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": label,
             **({"item": SITE + href} if href else {"item": SITE + url_for(path)})}
            for i, (label, href) in enumerate(crumbs)
        ],
    }
    return f"""<!-- breadcrumb:start -->
        <nav class="breadcrumb" aria-label="Breadcrumb"><ol>{''.join(items)}</ol></nav>
        <script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
        <!-- breadcrumb:end -->"""


def render_catalog():
    sections = []
    for cat in CATEGORIES:
        cards = "\n".join(
            f"""                <a class="tool-card" href="{calc_url(cat['id'], f)}" data-search="{html.escape((name + ' ' + desc + ' ' + cat['name'] + ' ' + SEARCH_KEYWORDS.get(f, '')).strip().lower())}">
                    <span class="tool-card-title">{html.escape(name)}</span>
                    <span class="tool-card-desc">{html.escape(desc)}</span>
                    {icon('arrow', 'icon icon-sm tool-card-arrow')}
                </a>"""
            for f, name, desc, _p in cat["pages"]
        )
        sections.append(f"""        <section class="catalog-section" id="{cat['id']}" aria-labelledby="cat-{cat['id']}">
            <div class="catalog-head">
                <span class="cat-icon">{icon(cat['id'])}</span>
                <div>
                    <h2 id="cat-{cat['id']}">{html.escape(cat['name'])}</h2>
                    <p>{html.escape(cat['blurb'])}</p>
                </div>
            </div>
            <div class="tool-grid">
{cards}
            </div>
        </section>""")
    body = "\n".join(sections)
    return f"""<!-- catalog:start -->
{body}
        <p class="catalog-empty" hidden>No calculator matches your search. Try “loan”, “tax” or “SIP”.</p>
        <!-- catalog:end -->"""


def render_related(path):
    if not path.startswith("calculators/") or path == "calculators/index.html":
        return None
    filename = path.split("/")[-1]
    by_file = {f: (cat, name, desc) for cat, f, name, desc, _p in all_calculators()}
    if filename not in by_file:
        return None
    own_cat = by_file[filename][0]
    picks = [f for f in RELATED.get(filename, []) if f in by_file and f != filename]
    for f, *_ in own_cat["pages"]:
        if len(picks) >= 4:
            break
        if f != filename and f not in picks:
            picks.append(f)
    cards = "\n".join(
        f"""                <a class="tool-card" href="{calc_url(by_file[f][0]['id'], f)}">
                    <span class="tool-card-title">{html.escape(by_file[f][1])}</span>
                    <span class="tool-card-desc">{html.escape(by_file[f][2])}</span>
                    {icon('arrow', 'icon icon-sm tool-card-arrow')}
                </a>"""
        for f in picks[:4]
    )
    return f"""<!-- related:start -->
        <section class="related" aria-labelledby="related-title">
            <h2 id="related-title">Related calculators</h2>
            <div class="tool-grid">
{cards}
            </div>
        </section>
        <!-- related:end -->"""


def calculator_count():
    return sum(1 for cat, *_ in all_calculators() if cat["id"] != "tools")


def render_popular():
    chips = "\n".join(
        f'                <a class="chip" href="{calc_url(cat["id"], f)}">{html.escape(name)}</a>'
        for cat, f, name, _d, popular in all_calculators() if popular
    )
    return f"""<!-- popular:start -->
{chips}
                <!-- popular:end -->"""


# --------------------------------------------------------------------------
# Writers
# --------------------------------------------------------------------------
def replace_block(text, name, block):
    pattern = re.compile(rf"<!-- {name}:start -->.*?<!-- {name}:end -->", re.S)
    if not pattern.search(text):
        return text
    return pattern.sub(lambda _m: block, text, count=1)


def sync_page(path):
    full = os.path.join(ROOT, path)
    with open(full, encoding="utf-8") as fh:
        text = fh.read()
    url = url_for(path)
    new = replace_block(text, "site-head", HEAD)
    new = replace_block(new, "site-header", render_header(url))
    new = replace_block(new, "site-footer", render_footer())
    if "<!-- breadcrumb:start -->" in new:
        new = replace_block(new, "breadcrumb", render_breadcrumb(path))
    new = replace_block(new, "catalog", render_catalog())
    new = replace_block(new, "popular", render_popular())
    if path == "404.html":
        new = replace_block(new, "legacy-redirects", render_legacy_script())
    related = render_related(path)
    if related:
        if "<!-- related:start -->" not in new:
            new = new.replace("\n    </main>", "\n        <!-- related:start --><!-- related:end -->\n    </main>", 1)
        new = replace_block(new, "related", related)
    if path == "index.html":
        n = calculator_count()
        new = re.sub(r"\b\d+ free (financial )?calculators", lambda m: f"{n} free {m.group(1) or ''}calculators", new)
    return full, text, new


def last_modified(path):
    """Date the page last changed: today if it has uncommitted edits, else its last commit date."""
    today = datetime.date.today().isoformat()
    try:
        dirty = subprocess.run(["git", "status", "--porcelain", "--", path], cwd=ROOT,
                               capture_output=True, text=True, check=True).stdout.strip()
        if dirty:
            return today
        date = subprocess.run(["git", "log", "-1", "--format=%cs", "--", path], cwd=ROOT,
                              capture_output=True, text=True, check=True).stdout.strip()
        return date or today
    except (OSError, subprocess.CalledProcessError):
        return today


def render_sitemap():
    entries = []
    for path in page_paths():
        if path == "404.html":
            continue
        priority = "1.0" if path == "index.html" else "0.9" if path.startswith("calculators/") else "0.6"
        freq = "weekly" if path in ("index.html", "calculators/index.html") else "monthly"
        if path.startswith("legal/"):
            priority, freq = "0.3", "yearly"
        entries.append(f"""  <url>
    <loc>{SITE}{url_for(path)}</loc>
    <lastmod>{last_modified(path)}</lastmod>
    <changefreq>{freq}</changefreq>
    <priority>{priority}</priority>
  </url>""")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "\n".join(entries) + "\n</urlset>\n")


def render_redirects():
    """Cloudflare-style _redirects file: permanent redirects from old root URLs."""
    lines = ["# Generated by tools/sitegen.py. Do not edit by hand.",
             "# Old root-level URLs (before December 2026) -> current URLs."]
    for old_name, new_url in sorted(legacy_redirects().items()):
        lines.append(f"/{old_name} {new_url} 301")
    # The host serves /page.html as-is (html_handling "none"), so folder URLs
    # need explicit rewrites to their index.html.
    lines.append("# Folder URLs -> their index.html.")
    for path in page_paths():
        if path.endswith("index.html"):
            folder = "/" + path[: -len("index.html")]
            if folder != "/":
                lines.append(f"{folder.rstrip('/')} {folder} 301")
            lines.append(f"{folder} /{path} 200")
    return "\n".join(lines) + "\n"


def render_legacy_script():
    """Old root URL -> new URL map for 404.html. GitHub Pages ignores
    _redirects, so the 404 page sends visitors on old links to the new page."""
    table = {"/" + old: new for old, new in sorted(legacy_redirects().items())}
    return f"""<!-- legacy-redirects:start -->
    <script>
        (function () {{
            var moved = {json.dumps(table, indent=12)[:-1]}        }};
            var to = moved[location.pathname];
            if (to) location.replace(to + location.search + location.hash);
        }})();
    </script>
    <!-- legacy-redirects:end -->"""


def main():
    check = "--check" in sys.argv
    changed = []

    def write(full, old_text, new_text):
        if old_text != new_text:
            changed.append(os.path.relpath(full, ROOT))
            if not check:
                with open(full, "w", encoding="utf-8") as fh:
                    fh.write(new_text)

    for path in page_paths():
        if os.path.exists(os.path.join(ROOT, path)):
            write(*sync_page(path))
        else:
            print(f"warning: missing page {path}", file=sys.stderr)

    sitemap = os.path.join(ROOT, "sitemap.xml")
    old = open(sitemap, encoding="utf-8").read() if os.path.exists(sitemap) else ""
    new_sitemap = render_sitemap()
    # --check ignores lastmod-only differences so it stays stable day to day;
    # a normal run refreshes the dates.
    strip = lambda t: re.sub(r"<lastmod>.*?</lastmod>", "", t)
    if strip(old) != strip(new_sitemap) or (not check and old != new_sitemap):
        write(sitemap, old, new_sitemap)

    redirects = os.path.join(ROOT, "_redirects")
    old = open(redirects, encoding="utf-8").read() if os.path.isfile(redirects) else ""
    write(redirects, old, render_redirects())

    if check:
        if changed:
            print("Out of date:\n  " + "\n  ".join(changed))
            sys.exit(1)
        print("Everything is in sync.")
    else:
        print(f"Updated {len(changed)} file(s)." + ("\n  " + "\n  ".join(changed) if changed else ""))


if __name__ == "__main__":
    main()
