#!/usr/bin/env python3
"""Static affiliate site generator (no API, no third-party packages).

Reads config.json + products.csv and writes a complete site into ./dist
"""
import csv
import datetime
import html
import json
import os
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).parent
DIST = ROOT / "dist"
esc = html.escape
BUTTON_TEXT = "Shop now on AliExpress"
GUIDES = {}
NAV_CATS = []  # (slug, name) pairs for the Categories menu, filled in main()
# Social icons are commented out on purpose; uncomment the block in layout() to show them.
SOCIAL_HTML = """<!--
<ul class="header__social">
    <li class="ss-facebook"><a href="https://facebook.com/"><span class="screen-reader-text">Facebook</span></a></li>
    <li class="ss-twitter"><a href="#0"><span class="screen-reader-text">Twitter</span></a></li>
    <li class="ss-dribbble"><a href="#0"><span class="screen-reader-text">Dribbble</span></a></li>
    <li class="ss-pinterest"><a href="#0"><span class="screen-reader-text">Pinterest</span></a></li>
</ul>
-->"""


def slugify(text):
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:60].strip("-") or "item"


def load_config():
    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    env_url = (os.environ.get("SITE_URL") or os.environ.get("URL") or "").strip()
    cfg["base_url"] = (env_url or cfg.get("base_url", "")).rstrip("/")
    return cfg


def load_products():
    products, used, warnings = [], set(), []
    with open(ROOT / "products.csv", newline="", encoding="utf-8-sig") as f:
        for n, row in enumerate(csv.DictReader(f), start=2):
            row = {(k or "").strip().lower(): (v or "").strip() for k, v in row.items()}
            title, link = row.get("title", ""), row.get("link", "")
            if not title:
                continue
            if not link.startswith("https://") or "aliexpress" not in link:
                warnings.append(f"products.csv line {n}: '{title}' skipped (link must be an https AliExpress affiliate link)")
                continue
            if "REPLACE_ME" in link:
                warnings.append(f"products.csv line {n}: '{title}' still uses a sample link")
            slug, i = slugify(title), 2
            while slug in used:
                slug = f"{slugify(title)}-{i}"
                i += 1
            used.add(slug)
            cat = row.get("category") or "More"
            products.append({
                "title": title, "image": row.get("image", ""), "price": row.get("price", ""),
                "link": link, "category": cat, "cslug": slugify(cat),
                "description": row.get("description", ""), "best_for": row.get("best_for", ""), "why": row.get("why_picked", ""), "slug": slug,
            })
    return products, warnings


CSS = """
:root{--bg:#f6f7f8;--card:#fff;--text:#000;--muted:#7e7e7e;--brand:#33998a;--line:#e4e7ec}
*{box-sizing:border-box}
.wrap{max-width:1050px;margin:0 auto;padding:0 16px}
.cats{display:flex;gap:8px;flex-wrap:wrap;margin:0 0 24px}
.cats a{background:var(--card);border:1px solid var(--line);border-radius:999px;padding:4px 12px;font-size:.85rem;text-decoration:none;color:var(--text)}
.ph{height:100%;min-height:200px;display:flex;align-items:center;justify-content:center;font-size:3rem;background:#eef0f4}
.price{font-weight:700;font-size:1.4rem;margin:0 0 12px}
.btn-wrap{margin-top:16px}
.product{display:grid;grid-template-columns:1fr 1fr;gap:24px;padding:24px 0}
.product .pic{background:#eef0f4;border-radius:12px;overflow:hidden;aspect-ratio:1/1}
.product .pic img{width:100%;height:100%;object-fit:cover}
.small{font-size:.82rem;color:var(--muted)}
.guide h2{font-size:1rem;margin:14px 0 4px}
.tips{margin:0;padding-left:1.2em}
.why{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px;margin:14px 0}
.why p{margin:4px 0 0}
.page{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:20px;margin:24px 0}
@media(max-width:700px){.product{grid-template-columns:1fr}}
"""


def layout(cfg, title, desc, body, prefix, path):
    full_title = title if title == cfg["site_name"] else f"{title} | {cfg['site_name']}"
    canonical = f'<link rel="canonical" href="{esc(cfg["base_url"] + path)}">' if cfg["base_url"] else ""
    year = datetime.datetime.now(datetime.timezone.utc).year
    cat_links = "".join(f'<li><a href="{prefix}category/{s}/">{esc(n)}</a></li>' for s, n in NAV_CATS)
    site = esc(cfg["site_name"])
    home = prefix or "./"  # "" would resolve to the current URL and keep ?q=
    return f"""<!DOCTYPE html>
<html class="no-js" lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(desc)}">
{canonical}
<link rel="stylesheet" href="{prefix}theme/css/base.css">
<link rel="stylesheet" href="{prefix}theme/css/vendor.css">
<link rel="stylesheet" href="{prefix}theme/css/main.css">
<link rel="stylesheet" href="{prefix}style.css">
<script src="{prefix}theme/js/modernizr.js"></script>
</head><body>
<div id="preloader"><div id="loader" class="dots-fade"><div></div><div></div><div></div></div></div>
<div id="top" class="s-wrap site-wrapper">
<header class="s-header">
    <div class="header__top"><div class="header__logo"><a class="site-logo" href="{home}"><img src="{prefix}theme/images/logo.svg" alt="{site}"></a></div></div>
    <nav class="header__nav-wrap">
        <ul class="header__nav">
            <li><a href="{home}">Home</a></li>
            <li class="has-children"><a href="#0">Categories</a><ul class="sub-menu">{cat_links}</ul></li>
            <li><a href="{prefix}about/">About</a></li>
            <li><a href="{prefix}disclosure/">Disclosure</a></li>
            <li><a href="{prefix}privacy/">Privacy</a></li>
        </ul>
        {SOCIAL_HTML}
    </nav>
    <a href="#0" class="header__menu-toggle"><span>Menu</span></a>
</header>
<div class="s-search">
    <div class="search-block">
        <form role="search" method="get" class="search-form" action="{prefix}">
            <label>
                <span class="hide-content">Search for:</span>
                <input type="search" id="q" class="search-field" placeholder="Type Keywords" value="" name="q" title="Search for:" autocomplete="off">
            </label>
            <input type="submit" class="search-submit" value="Search">
        </form>
        <a href="#0" title="Close Search" class="search-close">Close</a>
    </div>
    <a href="#0" class="search-trigger">
        <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" style="fill:rgba(0, 0, 0, 1)"><path d="M10,18c1.846,0,3.543-0.635,4.897-1.688l4.396,4.396l1.414-1.414l-4.396-4.396C17.365,13.543,18,11.846,18,10 c0-4.411-3.589-8-8-8s-8,3.589-8,8S5.589,18,10,18z M10,4c3.309,0,6,2.691,6,6s-2.691,6-6,6s-6-2.691-6-6S6.691,4,10,4z"></path></svg>
        <span>Search</span>
    </a>
    <span class="search-line"></span>
</div>
<div class="s-content">{body}</div>
<footer class="s-footer">
    <div class="row"><div class="column large-full footer__content">
        <div class="footer__copyright">
            <span>&copy; {year} {site}. {esc(cfg.get('price_note', ''))}</span>
            <span>Affiliate disclosure: we earn a commission if you buy through our links, at no extra cost to you.</span>
            <span>As an AliExpress affiliate we earn from qualifying purchases. Product names and images belong to their respective owners.</span>
            <span>Design by <a href="https://www.styleshout.com/" target="_blank" rel="noopener">StyleShout</a></span>
        </div>
    </div></div>
    <div class="go-top"><a class="smoothscroll" title="Back to Top" href="#top"></a></div>
</footer>
</div>
<script src="{prefix}theme/js/jquery-3.2.1.min.js"></script>
<script src="{prefix}theme/js/plugins.js"></script>
<script src="{prefix}theme/js/main.js"></script>
</body></html>"""


def card(p, prefix):
    img = (f'<img src="{esc(p["image"])}" alt="{esc(p["title"])}" loading="lazy" referrerpolicy="no-referrer">'
           if p["image"] else '<div class="ph">&#128241;</div>')
    price = f'<span class="price">{esc(p["price"])}</span>' if p["price"] else ""
    return f"""<article class="masonry__brick entry format-standard" data-s="{esc((p['title'] + ' ' + p['category']).lower())}">
<div class="entry__thumb"><a href="{prefix}product/{p['slug']}/" class="entry__thumb-link">{img}</a></div>
<div class="entry__text">
<div class="entry__header">
<h2 class="entry__title"><a href="{prefix}product/{p['slug']}/">{esc(p['title'])}</a></h2>
<div class="entry__meta"><span class="entry__meta-cat"><a href="{prefix}category/{p['cslug']}/">{esc(p['category'])}</a></span></div>
</div>
<div class="entry__excerpt">{price}</div>
<div class="btn-wrap"><a class="btn btn--primary" href="{esc(p['link'])}" target="_blank" rel="sponsored nofollow noopener">{BUTTON_TEXT}</a></div>
</div></article>"""


def render_guide(name):
    g = GUIDES.get(name)
    if not g:
        return ""
    tips = "".join(f"<li>{esc(t)}</li>" for t in g.get("tips", []))
    tips_html = f'<h2>What to look for</h2><ul class="tips">{tips}</ul>' if tips else ""
    return f'<div class="page guide"><p>{esc(g.get("intro", ""))}</p>{tips_html}</div>'


def why_html(p):
    if not p["why"]:
        return ""
    return f'<div class="why"><strong>Why we picked it</strong><p>{esc(p["why"])}</p></div>'


def write(rel, content):
    path = DIST / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def main():
    global BUTTON_TEXT, GUIDES
    cfg = load_config()
    gp = ROOT / "categories.json"
    GUIDES = json.loads(gp.read_text(encoding="utf-8")) if gp.exists() else {}
    BUTTON_TEXT = esc(cfg.get("button_text") or BUTTON_TEXT)
    products, warnings = load_products()
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()
    write("style.css", CSS)
    shutil.copytree(ROOT / "theme", DIST / "theme")

    cats = {}
    for p in products:
        cats.setdefault(p["cslug"], {"name": p["category"], "items": []})["items"].append(p)
    global NAV_CATS
    NAV_CATS = [(s, c["name"]) for s, c in cats.items()]

    # Home
    chips = "".join(f'<a href="category/{s}/">{esc(c["name"])} ({len(c["items"])})</a>' for s, c in cats.items())
    grid = "".join(card(p, "") for p in products) or "<p>No products yet.</p>"
    script = """<script>
document.getElementById('q').addEventListener('input',function(e){
var t=e.target.value.toLowerCase();
document.querySelectorAll('.masonry__brick').forEach(function(c){c.style.display=c.dataset.s.indexOf(t)>-1?'':'none'});});
var initial=new URLSearchParams(location.search).get('q');
if(initial){var f=document.getElementById('q');f.value=initial;f.dispatchEvent(new Event('input'));}
</script>"""
    body = (f'<div class="cats">{chips}</div><div class="masonry-wrap"><div class="masonry"><div class="grid-sizer"></div>{grid}</div></div>{script}')
    write("index.html", layout(cfg, cfg["site_name"], cfg["tagline"], body, "", "/"))

    # Categories
    for s, c in cats.items():
        g = "".join(card(p, "../../") for p in c["items"])
        b = (f'<header class="listing-header"><h1>{esc(c["name"])}</h1></header>{render_guide(c["name"])}'
             f'<div class="masonry-wrap"><div class="masonry"><div class="grid-sizer"></div>{g}</div></div>')
        write(f"category/{s}/index.html",
              layout(cfg, c["name"], f"{c['name']} picks from {cfg['site_name']}", b, "../../", f"/category/{s}/"))

    # Products
    for p in products:
        related = [r for r in cats[p["cslug"]]["items"] if r["slug"] != p["slug"]][:3]
        rel_html = ("<h2>More like this</h2><div class='masonry-wrap'><div class='masonry'><div class='grid-sizer'></div>" + "".join(card(r, "../../") for r in related) + "</div></div>") if related else ""
        img = (f'<img src="{esc(p["image"])}" alt="{esc(p["title"])}" referrerpolicy="no-referrer">'
               if p["image"] else '<div class="ph">&#128241;</div>')
        price = f'<p class="price">{esc(p["price"])}</p>' if p["price"] else ""
        desc = f'<p>{esc(p["description"])}</p>' if p["description"] else ""
        best = f'<p><strong>Best for:</strong> {esc(p["best_for"])}</p>' if p["best_for"] else ""
        b = (f'<div class="product"><div class="pic">{img}</div><div>'
             f'<a class="cat" href="../../category/{p["cslug"]}/">{esc(p["category"])}</a>'
             f'<h1>{esc(p["title"])}</h1>{price}{desc}{best}{why_html(p)}'
             f'<div class="btn-wrap"><a class="btn btn--primary" href="{esc(p["link"])}" target="_blank" rel="sponsored nofollow noopener">{BUTTON_TEXT}</a></div>'
             f'<p class="small">Prices and availability change. The final price is shown on AliExpress.</p></div></div>{rel_html}')
        write(f"product/{p['slug']}/index.html",
              layout(cfg, p["title"], p["description"] or p["title"], b, "../../", f"/product/{p['slug']}/"))

    # Legal pages
    name = esc(cfg["site_name"])
    contact = f" Contact: {esc(cfg['contact_email'])}." if cfg.get("contact_email") else ""
    write("disclosure/index.html", layout(cfg, "Affiliate Disclosure", "Affiliate disclosure",
          f'<div class="row content__page"><section class="column large-full entry format-standard"><div class="content__page-header"><h1 class="display-1">Affiliate Disclosure</h1></div><p>{name} participates in the AliExpress Affiliate Program. '
          f'When you click a product link and make a purchase, we may earn a commission at no extra cost to you. '
          f'This does not influence the price you pay. Prices and availability can change, so always check the final '
          f'details on AliExpress.{contact}</p></section></div>', "../", "/disclosure/"))
    write("privacy/index.html", layout(cfg, "Privacy Policy", "Privacy policy",
          f'<div class="row content__page"><section class="column large-full entry format-standard"><div class="content__page-header"><h1 class="display-1">Privacy Policy</h1></div><p>{name} does not collect personal information and has no accounts or forms. '
          f'When you click a link you are taken to AliExpress, which has its own privacy policy and may use cookies to credit '
          f'referrals. If analytics or ads are added to this site later, this page will be updated.{contact}</p></section></div>', "../", "/privacy/"))

    # SEO files
    write("about/index.html", layout(cfg, "About", f"About {cfg['site_name']}",
          f'<div class="row content__page"><section class="column large-full entry format-standard">'
          f'<div class="media-wrap"><div><img src="../theme/images/about/about-1000.jpg" alt=""></div></div>'
          f'<div class="content__page-header"><h1 class="display-1">About {name}</h1></div>'
          f'<p class="lead">{name} is a small independent site that collects popular phone and tech accessories from AliExpress: '
          f'chargers, cables, power banks, earbuds, smartwatches, creator gear, repair tools and a few home essentials.</p>'
          f'<h2>How we pick products</h2>'
          f'<p>We browse the AliExpress affiliate catalogue and prefer products with a lot of sales and a high share of positive feedback. '
          f'We group them by category and add short buying guides, so it is easier to know what to look for.</p>'
          f'<h2>What to know before you buy</h2>'
          f'<p>We do not sell anything ourselves. When you tap Shop now, you go to AliExpress, where you pay and where delivery happens. '
          f'We earn a small commission from AliExpress at no extra cost to you. We have not tested every product, '
          f'so read the reviews, check the seller rating and the delivery time on AliExpress before you order. '
          f'Prices and stock change often, and the final price is always the one shown on AliExpress.</p>'
          f'<p>See our <a href="../disclosure/">affiliate disclosure</a> for more.{contact}</p></section></div>', "../", "/about/"))

    if cfg["base_url"]:
        urls = ["/", "/about/", "/disclosure/", "/privacy/"] + [f"/category/{s}/" for s in cats] + [f"/product/{p['slug']}/" for p in products]
        today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
        sm = "".join(f"<url><loc>{esc(cfg['base_url'] + u)}</loc><lastmod>{today}</lastmod></url>" for u in urls)
        write("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>')
        write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {cfg['base_url']}/sitemap.xml\n")
    write(".nojekyll", "")

    print(f"Built {len(products)} products in {len(cats)} categories -> {DIST}")
    for w in warnings:
        print("WARNING:", w)
    if not products:
        sys.exit("No valid products found in products.csv")


if __name__ == "__main__":
    main()
