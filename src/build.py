#!/usr/bin/env python3
"""Static site generator for ecopergola.uk.

Usage:  python3 src/build.py          (writes the site into ./public)

- Guides in src/guides/*.md with a future `date:` are skipped until that date,
  so the scheduled GitHub Action publishes them automatically.
- sitemap.xml <lastmod> only changes when a page's content changes
  (hashes are kept in src/lastmod.json).
"""
import datetime as dt
import hashlib
import html
import json
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
OUT = os.path.join(ROOT, "public")
sys.path.insert(0, SRC)

from data import SITE, SERVICES, GENERAL_FAQS, PROJECTS, TRACK_RECORD, CLIENTS, IMG, img  # noqa: E402

TODAY = dt.date.fromisoformat(os.environ.get("BUILD_DATE", dt.date.today().isoformat()))
D = SITE["domain"]
ASSET_V = "4"
PAGES = []  # (path, html, priority, changefreq)
e = html.escape
WA = f"https://wa.me/{SITE['whatsapp']}?text=" + "Hello%20Eco%20Pergola%2C%20I%27d%20like%20a%20quote%20for%20"


def wa_link(topic="a project"):
    return WA + topic.replace(" ", "%20").replace("&", "%26")


# ---------------------------------------------------------------- partials
LOGO = """<svg class="logo-mark" viewBox="0 0 44 44" aria-hidden="true"><rect x="7" y="17" width="3.2" height="22" rx="1"/><rect x="33.8" y="17" width="3.2" height="22" rx="1"/><rect x="4" y="14" width="36" height="3.2" rx="1"/><g class="slats"><rect x="7" y="4" width="3" height="9" rx="1" transform="rotate(32 8.5 8.5)"/><rect x="14.5" y="4" width="3" height="9" rx="1" transform="rotate(32 16 8.5)"/><rect x="22" y="4" width="3" height="9" rx="1" transform="rotate(32 23.5 8.5)"/><rect x="29.5" y="4" width="3" height="9" rx="1" transform="rotate(32 31 8.5)"/></g></svg>"""

ICON = {
    "phone": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6.6 10.8a15.1 15.1 0 0 0 6.6 6.6l2.2-2.2c.3-.3.7-.4 1-.2 1.1.4 2.3.6 3.6.6.6 0 1 .4 1 1V20c0 .6-.4 1-1 1A17 17 0 0 1 3 4c0-.6.4-1 1-1h3.5c.6 0 1 .4 1 1 0 1.3.2 2.5.6 3.6.1.3 0 .7-.2 1z"/></svg>',
    "wa": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2a10 10 0 0 0-8.6 15l-1.4 5 5.1-1.3A10 10 0 1 0 12 2zm0 18.2a8.2 8.2 0 0 1-4.2-1.1l-.3-.2-3 .8.8-2.9-.2-.3A8.2 8.2 0 1 1 12 20.2zm4.5-6.1c-.2-.1-1.5-.7-1.7-.8-.2-.1-.4-.1-.6.1l-.8 1c-.1.2-.3.2-.5.1a6.7 6.7 0 0 1-3.3-2.9c-.3-.4.2-.4.7-1.4.1-.2 0-.3 0-.5l-.8-1.8c-.2-.5-.4-.4-.6-.4h-.5a1 1 0 0 0-.7.3 3 3 0 0 0-.9 2.2c0 1.3.9 2.5 1.1 2.7.1.2 1.8 2.8 4.4 3.9 1.6.7 2.3.8 3.1.6.5-.1 1.5-.6 1.7-1.2.2-.6.2-1.1.1-1.2 0-.1-.2-.2-.4-.3z"/></svg>',
    "mail": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 5h18a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1H3a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1zm9 7.2L4.3 7H4v.6l8 5.4 8-5.4V7h-.3z"/></svg>',
    "pin": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2a7 7 0 0 0-7 7c0 5.2 7 13 7 13s7-7.8 7-13a7 7 0 0 0-7-7zm0 9.5A2.5 2.5 0 1 1 12 6.5a2.5 2.5 0 0 1 0 5z"/></svg>',
    "arrow": '<svg class="arr" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h13M13 6l6 6-6 6" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    "clock": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm.8 10.4 3.6 2.1-.8 1.3-4.4-2.6V6.5h1.6z"/></svg>',
}


def picture(key, alt, w=1200, h=None, cls="", eager=False, sizes="100vw"):
    widths = [480, 800, 1200, 1800]
    widths = [x for x in widths if x <= max(w, 480)] or [480]
    ratio = (h / w) if h else None
    def u(x):
        return img(key, x, int(x * ratio) if ratio else None)
    srcset = ", ".join(f"{u(x)} {x}w" for x in widths)
    attrs = 'fetchpriority="high"' if eager else 'loading="lazy"'
    dims = f'width="{w}" height="{h}"' if h else f'width="{w}" height="{int(w*0.66)}"'
    return (f'<img class="{cls}" src="{u(w)}" srcset="{srcset}" sizes="{sizes}" alt="{e(alt)}" '
            f'{dims} {attrs} decoding="async">')


def nav_html(active=""):
    groups = {}
    for s in SERVICES:
        groups.setdefault(s["group"], []).append(s)
    cols = ""
    for g, items in groups.items():
        links = "".join(f'<li><a href="/{s["slug"]}/">{e(s["name"])}</a></li>' for s in items)
        cols += f'<div class="mega-col"><p class="mega-h">{e(g)}</p><ul>{links}</ul></div>'
    def a(href, label, key):
        cur = ' aria-current="page"' if key == active else ""
        return f'<a href="{href}"{cur}>{label}</a>'
    return f"""
<a class="skip" href="#main">Skip to content</a>
<header class="site-header" data-header>
  <div class="wrap header-in">
    <a class="brand" href="/" aria-label="{e(SITE['name'])} home">{LOGO}<span class="brand-word">eco<b>pergola</b></span></a>
    <nav class="nav" aria-label="Main">
      <div class="has-mega">
        <a href="/services/" class="{ 'on' if active=='services' else '' }">Services</a>
        <div class="mega"><div class="mega-in">{cols}
          <a class="mega-feature" href="/louvered-pergolas/">{picture('patio_couch','Louvered pergola',480,320,sizes='240px')}<span>Louvered pergolas <small>Motorised roofs for every season</small></span></a>
        </div></div>
      </div>
      {a('/projects/','Projects','projects')}
      {a('/about/','About','about')}
      {a('/guides/','Guides','guides')}
      {a('/contact/','Contact','contact')}
    </nav>
    <div class="header-cta">
      <a class="hdr-phone" href="tel:{SITE['phone']}">{ICON['phone']}<span>{SITE['phone_display']}</span></a>
      <a class="btn btn-sm" href="/contact/">Free site visit</a>
      <button class="burger" aria-label="Open menu" aria-expanded="false" data-burger><span></span><span></span></button>
    </div>
  </div>
</header>
<div class="mnav" data-mnav hidden>
  <nav class="wrap" aria-label="Mobile">
    <a href="/services/">Services</a>
    {''.join(f'<a class="sub" href="/{s["slug"]}/">{e(s["name"])}</a>' for s in SERVICES)}
    <a href="/projects/">Projects</a><a href="/about/">About</a><a href="/guides/">Guides</a><a href="/contact/">Contact</a>
    <div class="mnav-cta"><a class="btn" href="tel:{SITE['phone']}">Call {SITE['phone_display']}</a><a class="btn btn-ghost" href="{wa_link()}" rel="noopener">WhatsApp us</a></div>
  </nav>
</div>"""


def footer_html():
    svc = "".join(f'<li><a href="/{s["slug"]}/">{e(s["name"])}</a></li>' for s in SERVICES[:7])
    svc2 = "".join(f'<li><a href="/{s["slug"]}/">{e(s["name"])}</a></li>' for s in SERVICES[7:])
    return f"""
<footer class="site-footer">
  <div class="wrap">
    <div class="foot-top">
      <p class="foot-big reveal">Let's build something<br><em>that lasts.</em></p>
      <div class="foot-actions reveal">
        <a class="btn btn-light" href="/contact/">Book a free site visit {ICON['arrow']}</a>
        <a class="link-light" href="{wa_link()}" rel="noopener">{ICON['wa']} Chat on WhatsApp</a>
      </div>
    </div>
    <div class="foot-grid">
      <div>
        <a class="brand brand-light" href="/">{LOGO}<span class="brand-word">eco<b>pergola</b></span></a>
        <p class="foot-about">Aluminium, glass and architectural metal works. Designed, fabricated and installed by our own team from Al Quoz, Dubai.</p>
        <p class="iso">ISO 9001 · ISO 14001 · ISO 45001</p>
      </div>
      <div><p class="foot-h">Services</p><ul>{svc}</ul></div>
      <div><p class="foot-h">More</p><ul>{svc2}<li><a href="/projects/">Projects</a></li><li><a href="/guides/">Guides</a></li><li><a href="/about/">About us</a></li></ul></div>
      <div class="foot-contact">
        <p class="foot-h">Contact</p>
        <p>{ICON['pin']}<span>{e(SITE['street'])}, {e(SITE['city'])}, UAE<br>{e(SITE['po_box'])}</span></p>
        <p>{ICON['phone']}<a href="tel:{SITE['phone']}">{SITE['phone_display']}</a></p>
        <p>{ICON['mail']}<a href="mailto:{SITE['email']}">{SITE['email']}</a></p>
        <p>{ICON['clock']}<span>{SITE['hours']}</span></p>
      </div>
    </div>
    <div class="foot-bottom">
      <p>© {TODAY.year} {e(SITE['legal_name'])}. All rights reserved.</p>
      <p><a href="/privacy/">Privacy</a> · <a href="/sitemap.xml">Sitemap</a> · Also at <a href="https://ecopergola.ae" rel="noopener">ecopergola.ae</a> and <a href="https://www.ecosmartline.com" rel="noopener">ecosmartline.com</a></p>
      <p>Developed by <a href="https://heptix.ae/" rel="noopener">Heptix Technologies</a> · <a href="tel:+971589021050">+971 58 902 1050</a></p>
    </div>
  </div>
</footer>
<div class="dock" aria-label="Quick contact">
  <a href="tel:{SITE['phone']}">{ICON['phone']}<span>Call</span></a>
  <a href="{wa_link()}" rel="noopener" class="dock-wa">{ICON['wa']}<span>WhatsApp</span></a>
  <a href="/contact/">{ICON['mail']}<span>Quote</span></a>
</div>
<a class="wa-float" href="{wa_link()}" rel="noopener" aria-label="Chat with us on WhatsApp">{ICON['wa']}</a>
<script src="/assets/site.js?v={ASSET_V}" defer></script>"""


def org_schema():
    return {
        "@context": "https://schema.org",
        "@type": ["LocalBusiness", "HomeAndConstructionBusiness"],
        "@id": D + "/#business",
        "name": SITE["name"],
        "legalName": SITE["legal_name"],
        "url": D + "/",
        "logo": D + "/assets/logo.svg",
        "image": img("hero", 1200),
        "description": "Aluminium pergolas, louvered pergolas, glass rooms, doors, windows, curtain walls, skylights and glass works in Dubai and the UAE.",
        "telephone": SITE["phone"],
        "email": SITE["email"],
        "priceRange": "AED AED",
        "address": {"@type": "PostalAddress", "streetAddress": SITE["street"] + ", " + SITE["po_box"],
                    "addressLocality": SITE["city"], "addressRegion": SITE["region"], "addressCountry": SITE["country"]},
        "geo": {"@type": "GeoCoordinates", "latitude": SITE["lat"], "longitude": SITE["lng"]},
        "openingHoursSpecification": [{"@type": "OpeningHoursSpecification",
                                       "dayOfWeek": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"],
                                       "opens": "08:00", "closes": "18:00"}],
        "areaServed": [{"@type": "City", "name": a} for a in ["Dubai", "Abu Dhabi", "Sharjah", "Ajman", "Ras Al Khaimah"]],
        "sameAs": SITE["same_as"],
        "contactPoint": {"@type": "ContactPoint", "telephone": SITE["phone"], "contactType": "sales",
                         "areaServed": "AE", "availableLanguage": ["English", "Arabic", "Urdu", "Hindi"]},
        "hasOfferCatalog": {"@type": "OfferCatalog", "name": "Services", "itemListElement": [
            {"@type": "Offer", "itemOffered": {"@type": "Service", "name": s["name"], "url": f"{D}/{s['slug']}/"}} for s in SERVICES]},
    }


def crumbs_schema(items):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": D + u} for i, (n, u) in enumerate(items)]}


def faq_schema(faqs):
    return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]}


def crumbs_html(items):
    parts = []
    for i, (n, u) in enumerate(items):
        parts.append(f'<a href="{u}">{e(n)}</a>' if i < len(items) - 1 else f'<span aria-current="page">{e(n)}</span>')
    return '<nav class="crumbs" aria-label="Breadcrumb">' + '<i>/</i>'.join(parts) + '</nav>'


def page(path, title, desc, body, active="", schemas=(), og_image=None, noindex=False,
         priority="0.7", changefreq="monthly", og_type="website", extra_head=""):
    canonical = D + path
    og_image = og_image or img("hero", 1200, 630)
    ld = "".join(f'<script type="application/ld+json">{json.dumps(s, ensure_ascii=False)}</script>'
                 for s in [org_schema(), *schemas])
    body_cls = "" if ('class="hero"' in body or 'class="svc-hero"' in body) else "page-light"
    robots = "noindex, follow" if noindex else "index, follow, max-image-preview:large, max-snippet:-1"
    doc = f"""<!doctype html>
<html lang="en" class="no-js">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{canonical}">
<meta name="robots" content="{robots}">
<meta name="theme-color" content="#14181a">
<meta name="msvalidate.01" content="2725906AF4D955A384011A9A158DD5C8">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="{e(SITE['name'])}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{e(og_image)}">
<meta property="og:locale" content="en_GB">
<meta name="twitter:card" content="summary_large_image">
<meta name="geo.region" content="AE-DU">
<meta name="geo.placename" content="Dubai">
<meta name="geo.position" content="{SITE['lat']};{SITE['lng']}">
<meta name="ICBM" content="{SITE['lat']}, {SITE['lng']}">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/favicon.ico" sizes="32x32">
<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
<link rel="alternate" type="application/rss+xml" title="Eco Pergola guides" href="{D}/guides/feed.xml">
<link rel="preconnect" href="https://images.unsplash.com" crossorigin>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=Manrope:wght@400;500;600;700&display=swap">
<link rel="stylesheet" href="/assets/site.css?v={ASSET_V}">
{extra_head}{ld}
</head>
<body class="{body_cls}">
{nav_html(active)}
<main id="main">
{body}
</main>
{footer_html()}
</body>
</html>
"""
    PAGES.append((path, doc, priority, changefreq, noindex))


def quote_form(topic="", compact=False):
    opts = "".join(f'<option{" selected" if s["name"]==topic else ""}>{e(s["name"])}</option>' for s in SERVICES)
    return f"""
<form class="qform{' qform-compact' if compact else ''}" action="/contact.php" method="post" data-form novalidate>
  <div class="f-row">
    <label><span>Name</span><input name="name" autocomplete="name" required maxlength="80"></label>
    <label><span>Phone / WhatsApp</span><input name="phone" type="tel" autocomplete="tel" required maxlength="30" placeholder="+971"></label>
  </div>
  <div class="f-row">
    <label><span>Email</span><input name="email" type="email" autocomplete="email" maxlength="120"></label>
    <label><span>Service</span><select name="service"><option value="">Choose a service</option>{opts}<option>Other</option></select></label>
  </div>
  <label><span>Location</span><input name="location" maxlength="80" placeholder="e.g. Dubai Hills Estate"></label>
  <label><span>Tell us about the project</span><textarea name="message" rows="4" maxlength="2000" placeholder="Size, timing, anything you have in mind"></textarea></label>
  <label class="hp" aria-hidden="true">Website<input name="website" tabindex="-1" autocomplete="off"></label>
  <input type="hidden" name="ts" value="">
  <input type="hidden" name="page" value="">
  <div class="f-foot">
    <button class="btn" type="submit">Request free site visit {ICON['arrow']}</button>
    <p class="f-note">We reply within one working day. Prefer chat? <a href="{wa_link(topic or 'a project')}" rel="noopener">WhatsApp us</a>.</p>
  </div>
  <p class="f-status" role="status" aria-live="polite"></p>
</form>"""


def faq_html(faqs):
    return '<div class="faq">' + "".join(
        f'<details class="reveal"><summary>{e(q)}<i></i></summary><div><p>{e(a)}</p></div></details>' for q, a in faqs) + "</div>"


def service_card(s, i=0):
    return f"""<a class="svc-card reveal" style="--d:{(i%3)*90}ms" href="/{s['slug']}/">
  <div class="svc-img">{picture(s['image'], s['name'], 800, 1000, sizes='(max-width:700px) 90vw, 33vw')}</div>
  <div class="svc-meta"><span class="svc-group">{e(s['group'])}</span><h3>{e(s['name'])}</h3><p>{e(s['lead'])}</p><span class="more">Explore {ICON['arrow']}</span></div>
</a>"""


def cta_band(topic=""):
    return f"""
<section class="section cta-band" id="quote">
  <div class="wrap cta-grid">
    <div class="cta-copy reveal">
      <p class="eyebrow">Free site visit</p>
      <h2 class="h2">Tell us about your space. <em>We'll come and measure.</em></h2>
      <p>One of our engineers visits, takes measurements, shows samples and talks through options. You receive a clear written quotation, with no obligation.</p>
      <ul class="cta-points"><li>Own workshop in Al Quoz</li><li>Own installation crew</li><li>Written, itemised quotation</li></ul>
      <div class="cta-direct">
        <a href="tel:{SITE['phone']}">{ICON['phone']} {SITE['phone_display']}</a>
        <a href="{wa_link(topic or 'a project')}" rel="noopener">{ICON['wa']} WhatsApp</a>
        <a href="mailto:{SITE['email']}">{ICON['mail']} {SITE['email']}</a>
      </div>
    </div>
    <div class="reveal" style="--d:120ms">{quote_form(topic)}</div>
  </div>
</section>"""


# ---------------------------------------------------------------- guides
def md(text):
    def inline(t):
        t = e(t, quote=False)
        t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
        t = re.sub(r"\[(.+?)\]\((.+?)\)", r'<a href="\2">\1</a>', t)
        return t
    out, lst = [], []
    def flush():
        if lst:
            out.append("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in lst) + "</ul>")
            lst.clear()
    for block in text.strip().split("\n\n"):
        lines = block.strip().split("\n")
        if all(l.startswith("- ") for l in lines):
            lst.extend(l[2:] for l in lines); flush(); continue
        flush()
        b = block.strip()
        if b.startswith("## "):
            h = b[3:]
            out.append(f'<h2 id="{re.sub(r"[^a-z0-9]+", "-", h.lower()).strip("-")}">{inline(h)}</h2>')
        else:
            out.append(f"<p>{inline(' '.join(lines))}</p>")
    flush()
    return "\n".join(out)


def load_guides():
    gs = []
    for fn in sorted(os.listdir(os.path.join(SRC, "guides"))):
        if not fn.endswith(".md"):
            continue
        raw = open(os.path.join(SRC, "guides", fn), encoding="utf-8").read()
        _, fm, body = raw.split("---", 2)
        meta = dict(l.split(": ", 1) for l in fm.strip().split("\n"))
        meta["slug"] = fn[:-3]
        meta["date"] = dt.date.fromisoformat(meta["date"])
        meta["html"] = md(body)
        meta["words"] = len(body.split())
        gs.append(meta)
    gs = [g for g in gs if g["date"] <= TODAY]
    return sorted(gs, key=lambda g: g["date"], reverse=True)


def guide_card(g, i=0):
    return f"""<a class="g-card reveal" style="--d:{(i%3)*90}ms" href="/guides/{g['slug']}/">
  <div class="g-img">{picture(g['image'], g['title'], 800, 520, sizes='(max-width:700px) 90vw, 33vw')}</div>
  <p class="g-date"><time datetime="{g['date'].isoformat()}">{g['date'].strftime('%d %b %Y')}</time> · {max(2, g['words']//200)} min read</p>
  <h3>{e(g['title'])}</h3><p>{e(g['desc'])}</p></a>"""


# ---------------------------------------------------------------- pages
def build_home(guides):
    svc_cards = "".join(service_card(s, i) for i, s in enumerate(SERVICES[:6]))
    marquee_items = "".join(f"<span>{e(s['name'])}</span><i>✦</i>" for s in SERVICES)
    gallery = "".join(
        f'<figure class="gal-item reveal" style="--d:{(i%3)*80}ms">{picture(k, t, 900, 1100 if i%3==1 else 700, sizes="(max-width:700px) 90vw, 33vw")}<figcaption><b>{e(t)}</b><span>{e(c)}</span></figcaption></figure>'
        for i, (t, c, k) in enumerate(PROJECTS[:6]))
    steps = [("Site visit", "We measure, listen and bring samples. Free and without obligation."),
             ("Design & drawings", "Shop drawings and 3D views, checked against your plans and community rules."),
             ("Fabrication", "Cut, welded and powder coated in our Al Quoz workshop."),
             ("Installation", "Our own crew installs, following ISO 45001 safety procedures."),
             ("Handover & care", "Testing, walk through and maintenance support after handover.")]
    steps_html = "".join(f'<li class="reveal" style="--d:{i*90}ms"><span class="step-n">0{i+1}</span><h3>{t}</h3><p>{d}</p></li>' for i, (t, d) in enumerate(steps))
    areas = "".join(f"<li>{e(a)}</li>" for a in SITE["areas"])
    guide_cards = "".join(guide_card(g, i) for i, g in enumerate(guides[:3]))
    lp = next(s for s in SERVICES if s["slug"] == "louvered-pergolas")
    specs = "".join(f"<div><dt>{e(k)}</dt><dd>{e(v)}</dd></div>" for k, v in lp["specs"])
    body = f"""
<section class="hero" data-hero>
  <div class="hero-media">{picture('hero', 'Shaded outdoor terrace with pergola, seating and pool view', 1800, 1100, cls='hero-img', eager=True)}</div>
  <div class="hero-shade"></div>
  <div class="wrap hero-in">
    <p class="eyebrow eyebrow-light hero-kicker"><span class="dot"></span>Aluminium &amp; glass specialists · Dubai, UAE</p>
    <h1 class="hero-title" data-split>Outdoor rooms,<br>doors and glass<br><em>built for the Gulf sun.</em></h1>
    <p class="hero-sub">Pergolas, louvered roofs, glass rooms, doors, windows and facades. Designed, fabricated and installed by one team from our own workshop in Al Quoz.</p>
    <div class="hero-ctas">
      <a class="btn btn-light" href="/contact/">Book a free site visit {ICON['arrow']}</a>
      <a class="btn btn-ghost-light" href="{wa_link('a pergola')}" rel="noopener">{ICON['wa']} WhatsApp {SITE['phone_display']}</a>
    </div>
  </div>
  <div class="hero-foot wrap">
    <div class="stat"><b data-count="10">10</b><span>+ years in UAE construction</span></div>
    <div class="stat"><b data-count="100">100</b><span>+ clients served</span></div>
    <div class="stat"><b>3×</b><span>ISO certified management</span></div>
    <a class="scroll-cue" href="#intro" aria-label="Scroll to content"><span></span></a>
  </div>
</section>

<div class="marquee" aria-hidden="true"><div class="marquee-track">{marquee_items}{marquee_items}</div></div>

<section class="section intro" id="intro">
  <div class="wrap intro-grid">
    <div>
      <p class="eyebrow reveal">Eco Pergola</p>
      <h2 class="h2 statement reveal">We make the parts of a building people touch, look through and live under. <em>Frames, glass and shade, made properly.</em></h2>
    </div>
    <div class="intro-side reveal" style="--d:120ms">
      <p>Eco Pergola Technical Services is an aluminium, glass and architectural metal works company based in Al Quoz, Dubai. One team handles measurement, drawings, fabrication, delivery and installation, so there is a single point of responsibility from the first visit to the last bolt.</p>
      <p>We work for homeowners, architects, developers and contractors, on everything from a single shower screen to the facade of a commercial building.</p>
      <a class="text-link" href="/about/">About the company {ICON['arrow']}</a>
    </div>
  </div>
  <div class="wrap intro-pics">
    <div class="pic-a reveal-img">{picture('villa_reflect','Modern villa with large glass windows',1200,800,sizes='(max-width:700px) 95vw, 60vw')}</div>
    <div class="pic-b reveal-img" style="--d:150ms">{picture('pergola_garden','Pergola framing a garden view',700,900,sizes='(max-width:700px) 60vw, 30vw')}</div>
  </div>
</section>

<section class="section services" id="services">
  <div class="wrap">
    <div class="sec-head">
      <div><p class="eyebrow reveal">What we build</p><h2 class="h2 reveal">Services</h2></div>
      <a class="text-link reveal" href="/services/">All {len(SERVICES)} services {ICON['arrow']}</a>
    </div>
    <div class="svc-grid">{svc_cards}</div>
  </div>
</section>

<section class="section feature dark">
  <div class="wrap feature-grid">
    <div class="feature-media reveal-img">{picture('patio_couch','Louvered pergola over an outdoor lounge',1200,1400,sizes='(max-width:900px) 95vw, 50vw')}</div>
    <div class="feature-copy">
      <p class="eyebrow eyebrow-light reveal">Most requested</p>
      <h2 class="h2 reveal">Louvered pergolas. <em>Open the roof, or close it.</em></h2>
      <p class="reveal">{e(lp['body'][0])}</p>
      <dl class="specs reveal">{specs}</dl>
      <div class="reveal"><a class="btn btn-light" href="/louvered-pergolas/">See louvered pergolas {ICON['arrow']}</a></div>
    </div>
  </div>
</section>

<section class="section process">
  <div class="wrap">
    <div class="sec-head"><div><p class="eyebrow reveal">How we work</p><h2 class="h2 reveal">From survey to handover, <em>one team.</em></h2></div></div>
    <ol class="steps">{steps_html}</ol>
  </div>
</section>

<section class="section gallery-sec">
  <div class="wrap">
    <div class="sec-head"><div><p class="eyebrow reveal">Ideas &amp; finishes</p><h2 class="h2 reveal">Spaces we create</h2></div><a class="text-link reveal" href="/projects/">See more {ICON['arrow']}</a></div>
    <div class="gallery">{gallery}</div>
  </div>
</section>

<section class="section trust">
  <div class="wrap trust-grid">
    <div class="reveal"><p class="eyebrow">Track record</p><h2 class="h2">Trusted on homes, hotels and <em>flagship stores.</em></h2></div>
    <div class="reveal" style="--d:100ms">
      <ul class="tags">{''.join(f'<li>{e(t)}</li>' for t in TRACK_RECORD)}</ul>
      <p class="muted small">Developers and contractors we have worked with include {', '.join(CLIENTS[:-1])} and {CLIENTS[-1]}.</p>
      <div class="certs"><div><b>ISO 9001:2015</b><span>Quality</span></div><div><b>ISO 14001:2015</b><span>Environment</span></div><div><b>ISO 45001:2018</b><span>Health &amp; safety</span></div></div>
    </div>
  </div>
</section>

<section class="section areas dark-soft">
  <div class="wrap areas-grid">
    <div class="reveal"><p class="eyebrow">Where we work</p><h2 class="h2">Across Dubai and <em>the Emirates.</em></h2><p class="muted">From our workshop in Al Quoz we reach most of Dubai within the hour. Projects in Abu Dhabi, Sharjah and the northern Emirates are welcome.</p></div>
    <ul class="area-list reveal" style="--d:100ms">{areas}</ul>
  </div>
</section>

<section class="section">
  <div class="wrap">
    <div class="sec-head"><div><p class="eyebrow reveal">Guides</p><h2 class="h2 reveal">Before you buy</h2></div><a class="text-link reveal" href="/guides/">All guides {ICON['arrow']}</a></div>
    <div class="g-grid">{guide_cards}</div>
  </div>
</section>

<section class="section faq-sec">
  <div class="wrap faq-grid">
    <div><p class="eyebrow reveal">FAQ</p><h2 class="h2 reveal">Good questions</h2><p class="muted reveal">Can't see yours? <a href="{wa_link('a question')}" rel="noopener">Ask us on WhatsApp</a>.</p></div>
    {faq_html(GENERAL_FAQS)}
  </div>
</section>
{cta_band()}"""
    website = {"@context": "https://schema.org", "@type": "WebSite", "@id": D + "/#website", "url": D + "/",
               "name": SITE["name"], "publisher": {"@id": D + "/#business"}}
    page("/", "Aluminium Pergolas, Glass & Facades in Dubai | Eco Pergola",
         "Eco Pergola designs and installs aluminium pergolas, louvered pergolas, glass rooms, doors, windows and curtain walls in Dubai and the UAE. Free site visit.",
         body, schemas=[website, faq_schema(GENERAL_FAQS)], priority="1.0", changefreq="weekly")


def build_services():
    cards = "".join(service_card(s, i) for i, s in enumerate(SERVICES))
    body = f"""
<section class="page-hero">
  <div class="wrap">{crumbs_html([('Home','/'),('Services','/services/')])}
    <h1 class="h1" data-split>Everything in aluminium <em>and glass.</em></h1>
    <p class="lead">{len(SERVICES)} services, one team. Pick a category to see options, finishes and answers to common questions.</p>
  </div>
</section>
<section class="section pt0"><div class="wrap"><div class="sec-head"><h2 class="h2 reveal">All services</h2></div><div class="svc-grid">{cards}</div></div></section>
{cta_band()}"""
    page("/services/", "Services: Pergolas, Doors, Windows & Glass | Eco Pergola",
         "Aluminium pergolas, louvered pergolas, glass rooms, bifold and sliding doors, windows, curtain walls, skylights, balustrades and shower glass in Dubai.",
         body, active="services", schemas=[crumbs_schema([("Home", "/"), ("Services", "/services/")])], priority="0.9")

    for s in SERVICES:
        feats = "".join(f'<div class="feat reveal" style="--d:{i*70}ms"><span class="feat-n">0{i+1}</span><h3>{e(t)}</h3><p>{e(d)}</p></div>' for i, (t, d) in enumerate(s["features"]))
        specs = "".join(f"<div><dt>{e(k)}</dt><dd>{e(v)}</dd></div>" for k, v in s["specs"])
        gal = "".join(f'<figure class="reveal-img" style="--d:{i*100}ms">{picture(k, s["name"]+" example", 900, 700, sizes="(max-width:700px) 90vw, 33vw")}</figure>' for i, k in enumerate(s["gallery"]))
        related = [x for x in SERVICES if x["group"] == s["group"] and x is not s][:3]
        if len(related) < 3:
            related += [x for x in SERVICES if x is not s and x not in related][:3 - len(related)]
        rel = "".join(service_card(x, i) for i, x in enumerate(related))
        body_p = "".join(f'<p class="reveal">{e(p)}</p>' for p in s["body"])
        if s.get("ae"):
            u, before, anchor, after = s["ae"]
            body_p += f'<p class="reveal">{e(before)}<a href="{e(u)}">{e(anchor)}</a>{e(after)}</p>'
        faqs = s["faqs"] + GENERAL_FAQS[:2]
        cr = [("Home", "/"), ("Services", "/services/"), (s["name"], f"/{s['slug']}/")]
        body = f"""
<section class="svc-hero">
  <div class="svc-hero-media">{picture(s['image'], s['name'] + ' in Dubai', 1800, 1000, cls='hero-img', eager=True)}</div>
  <div class="hero-shade"></div>
  <div class="wrap svc-hero-in">
    {crumbs_html(cr)}
    <p class="eyebrow eyebrow-light">{e(s['group'])}</p>
    <h1 class="h1" data-split>{e(s['name'])} <em>in Dubai</em></h1>
    <p class="hero-sub">{e(s['lead'])}</p>
    <div class="hero-ctas"><a class="btn btn-light" href="#quote">Get a free quote {ICON['arrow']}</a><a class="btn btn-ghost-light" href="{wa_link(s['name'])}" rel="noopener">{ICON['wa']} WhatsApp</a></div>
  </div>
</section>
<section class="section">
  <div class="wrap svc-body">
    <div class="prose">{body_p}</div>
    <aside class="spec-card reveal" style="--d:120ms"><p class="eyebrow">At a glance</p><dl class="specs specs-light">{specs}</dl>
      <a class="btn btn-block" href="#quote">Request site visit</a><a class="call-line" href="tel:{SITE['phone']}">{ICON['phone']} {SITE['phone_display']}</a></aside>
  </div>
</section>
<section class="section pt0"><div class="wrap"><div class="sec-head"><h2 class="h2 reveal">Key features</h2></div><div class="feat-grid">{feats}</div></div></section>
<section class="section pt0"><div class="wrap"><div class="svc-gal">{gal}</div><p class="muted small center">Images are illustrative of styles and finishes.</p></div></section>
<section class="section faq-sec">
  <div class="wrap faq-grid">
    <div><p class="eyebrow reveal">FAQ</p><h2 class="h2 reveal">{e(s['name'])}: <em>questions</em></h2></div>
    {faq_html(faqs)}
  </div>
</section>
<section class="section pt0"><div class="wrap"><div class="sec-head"><h2 class="h2 reveal">Related services</h2></div><div class="svc-grid">{rel}</div></div></section>
{cta_band(s['name'])}"""
        svc_schema = {"@context": "https://schema.org", "@type": "Service", "name": s["name"],
                      "serviceType": s["name"], "description": s["desc"], "url": f"{D}/{s['slug']}/",
                      "image": img(s["image"], 1200), "provider": {"@id": D + "/#business"},
                      "areaServed": {"@type": "AdministrativeArea", "name": "United Arab Emirates"}}
        page(f"/{s['slug']}/", s["title"], s["desc"], body, active="services",
             schemas=[svc_schema, crumbs_schema(cr), faq_schema(faqs)], og_image=img(s["image"], 1200, 630), priority="0.9")


def build_projects():
    cats = sorted({c for _, c, _ in PROJECTS})
    filt = '<button class="on" data-filter="*">All</button>' + "".join(f'<button data-filter="{e(c)}">{e(c)}</button>' for c in cats)
    gallery = "".join(
        f'<figure class="gal-item reveal" data-cat="{e(c)}" style="--d:{(i%3)*80}ms">{picture(k, t, 900, 1100 if i%3==1 else 700, sizes="(max-width:700px) 90vw, 33vw")}<figcaption><b>{e(t)}</b><span>{e(c)}</span></figcaption></figure>'
        for i, (t, c, k) in enumerate(PROJECTS))
    body = f"""
<section class="page-hero">
  <div class="wrap">{crumbs_html([('Home','/'),('Projects','/projects/')])}
    <h1 class="h1" data-split>Spaces <em>we create.</em></h1>
    <p class="lead">A look at the kind of outdoor rooms, openings and facades we design and build. For photos of a specific completed project, ask us on WhatsApp.</p>
  </div>
</section>
<section class="section pt0">
  <div class="wrap">
    <div class="filters" role="group" aria-label="Filter">{filt}</div>
    <div class="gallery" data-gallery>{gallery}</div>
    <p class="muted small center">Images are illustrative of styles and finishes.</p>
  </div>
</section>
<section class="section trust dark-soft">
  <div class="wrap trust-grid">
    <div class="reveal"><p class="eyebrow">Selected references</p><h2 class="h2">Recent work includes</h2></div>
    <div class="reveal"><ul class="tags">{''.join(f'<li>{e(t)}</li>' for t in TRACK_RECORD)}</ul>
    <p class="muted small">Developers and contractors we have worked with include {', '.join(CLIENTS[:-1])} and {CLIENTS[-1]}.</p></div>
  </div>
</section>
{cta_band()}"""
    page("/projects/", "Projects & Ideas | Pergolas, Glass and Facades | Eco Pergola",
         "Ideas for pergolas, louvered roofs, glass rooms, folding doors, balustrades and facades, plus selected references from Eco Pergola in Dubai.",
         body, active="projects", schemas=[crumbs_schema([("Home", "/"), ("Projects", "/projects/")])], priority="0.7")


def build_about():
    brands = ["Schuco", "Gutmann", "Alumil", "EFP by Kommerling", "Altest"]
    body = f"""
<section class="page-hero">
  <div class="wrap">{crumbs_html([('Home','/'),('About','/about/')])}
    <h1 class="h1" data-split>Made in Al Quoz. <em>Installed across the Emirates.</em></h1>
    <p class="lead">Eco Pergola Technical Services LLC designs, fabricates and installs aluminium, glass and architectural metal works for homes and commercial buildings.</p>
  </div>
</section>
<section class="section pt0">
  <div class="wrap about-grid">
    <div class="reveal-img">{picture('villa_night','Modern villa at night with glazing and pool',1200,1400,sizes='(max-width:900px) 95vw, 50vw')}</div>
    <div class="prose">
      <h2 class="h2 reveal">More than ten years of <em>getting the details right.</em></h2>
      <p class="reveal">We started as a small fabrication team and grew into a full service aluminium and glass contractor with our own workshop in Al Quoz Industrial Area 3. Today we have delivered work for more than a hundred clients, from villa owners to developers and international brands.</p>
      <p class="reveal">What has not changed is how we work: the same company that measures your space also draws it, builds it and installs it. There is no chain of subcontractors and no confusion over who is responsible.</p>
      <p class="reveal">We use proven European systems from {', '.join(brands[:-1])} and {brands[-1]}, and fabricate our own designs where a project needs something bespoke.</p>
      <div class="certs reveal"><div><b>ISO 9001:2015</b><span>Quality management</span></div><div><b>ISO 14001:2015</b><span>Environmental</span></div><div><b>ISO 45001:2018</b><span>Health &amp; safety</span></div></div>
    </div>
  </div>
</section>
<section class="section dark">
  <div class="wrap">
    <div class="sec-head"><div><p class="eyebrow eyebrow-light reveal">By the numbers</p><h2 class="h2 reveal">A workshop, a crew, <em>and a habit of finishing.</em></h2></div></div>
    <div class="numbers">
      <div class="reveal"><b data-count="10">10</b><span>+ years in UAE construction</span></div>
      <div class="reveal" style="--d:90ms"><b data-count="100">100</b><span>+ clients</span></div>
      <div class="reveal" style="--d:180ms"><b data-count="{len(SERVICES)}">{len(SERVICES)}</b><span>product categories</span></div>
      <div class="reveal" style="--d:270ms"><b>6</b><span>days a week, 8:00 to 18:00</span></div>
    </div>
  </div>
</section>
<section class="section faq-sec"><div class="wrap faq-grid"><div><p class="eyebrow reveal">FAQ</p><h2 class="h2 reveal">About working with us</h2></div>{faq_html(GENERAL_FAQS)}</div></section>
{cta_band()}"""
    page("/about/", "About Eco Pergola | Aluminium & Glass Company in Dubai",
         "Eco Pergola Technical Services LLC: 10+ years designing, fabricating and installing aluminium, glass and metal works from our Al Quoz workshop in Dubai.",
         body, active="about", schemas=[crumbs_schema([("Home", "/"), ("About", "/about/")]), faq_schema(GENERAL_FAQS)], priority="0.6")


def build_contact():
    body = f"""
<section class="page-hero">
  <div class="wrap">{crumbs_html([('Home','/'),('Contact','/contact/')])}
    <h1 class="h1" data-split>Let's talk about <em>your space.</em></h1>
    <p class="lead">Book a free site visit, ask for a quotation or just ask a question. The fastest way to reach us is WhatsApp.</p>
  </div>
</section>
<section class="section pt0">
  <div class="wrap contact-grid">
    <div class="reveal">{quote_form()}</div>
    <aside class="contact-cards reveal" style="--d:120ms">
      <a class="c-card c-wa" href="{wa_link()}" rel="noopener">{ICON['wa']}<span><b>WhatsApp</b>{SITE['phone_display']}</span></a>
      <a class="c-card" href="tel:{SITE['phone']}">{ICON['phone']}<span><b>Call</b>{SITE['phone_display']}</span></a>
      <a class="c-card" href="mailto:{SITE['email']}">{ICON['mail']}<span><b>Email</b>{SITE['email']}</span></a>
      <div class="c-card">{ICON['pin']}<span><b>Workshop &amp; office</b>{e(SITE['street'])}, Dubai, UAE · {e(SITE['po_box'])}</span></div>
      <div class="c-card">{ICON['clock']}<span><b>Hours</b>{SITE['hours']}</span></div>
    </aside>
  </div>
</section>
<section class="map-wrap">
  <iframe title="Map of Al Quoz Industrial Area 3, Dubai" loading="lazy" referrerpolicy="no-referrer-when-downgrade"
    src="https://maps.google.com/maps?q=Al%20Quoz%20Industrial%20Area%203%2C%20Dubai&z=14&output=embed"></iframe>
</section>"""
    cp = {"@context": "https://schema.org", "@type": "ContactPage", "url": D + "/contact/", "about": {"@id": D + "/#business"}}
    page("/contact/", "Contact Eco Pergola | Free Site Visit in Dubai",
         f"Call or WhatsApp {SITE['phone_display']}, email {SITE['email']} or send the form to book a free site visit. Workshop in Al Quoz, Dubai.",
         body, active="contact", schemas=[cp, crumbs_schema([("Home", "/"), ("Contact", "/contact/")])], priority="0.8")


def build_guides(guides):
    cards = "".join(guide_card(g, i) for i, g in enumerate(guides))
    body = f"""
<section class="page-hero">
  <div class="wrap">{crumbs_html([('Home','/'),('Guides','/guides/')])}
    <h1 class="h1" data-split>Guides <em>and advice.</em></h1>
    <p class="lead">Plain answers about pergolas, glass and aluminium in the UAE, written by the people who build them.</p>
  </div>
</section>
<section class="section pt0"><div class="wrap"><div class="sec-head"><h2 class="h2 reveal">Latest guides</h2></div><div class="g-grid">{cards}</div></div></section>
{cta_band()}"""
    page("/guides/", "Pergola, Door & Glass Guides for the UAE | Eco Pergola",
         "Buying guides and practical advice on pergolas, louvered roofs, bifold doors, windows, balustrades and facades in Dubai and the UAE.",
         body, active="guides", schemas=[crumbs_schema([("Home", "/"), ("Guides", "/guides/")])], priority="0.7", changefreq="weekly")

    by_slug = {s["slug"]: s for s in SERVICES}
    for g in guides:
        svc = by_slug.get(g.get("service", ""))
        others = [x for x in guides if x is not g][:3]
        cr = [("Home", "/"), ("Guides", "/guides/"), (g["title"], f"/guides/{g['slug']}/")]
        side = ""
        if svc:
            side = f"""<aside class="g-side reveal"><p class="eyebrow">Related service</p>{service_card(svc)}</aside>"""
        body = f"""
<article>
<section class="page-hero article-hero">
  <div class="wrap narrow">{crumbs_html(cr)}
    <p class="g-date"><time datetime="{g['date'].isoformat()}">{g['date'].strftime('%d %B %Y')}</time> · {max(2, g['words']//200)} min read</p>
    <h1 class="h1 h1-article" data-split>{e(g['title'])}</h1>
    <p class="lead">{e(g['desc'])}</p>
  </div>
</section>
<div class="wrap article-img reveal-img">{picture(g['image'], g['title'], 1800, 900, eager=True)}</div>
<section class="section">
  <div class="wrap article-grid">
    <div class="prose article-body">{g['html']}</div>
    {side}
  </div>
</section>
</article>
<section class="section pt0"><div class="wrap"><div class="sec-head"><h2 class="h2 reveal">Keep reading</h2></div><div class="g-grid">{''.join(guide_card(o, i) for i, o in enumerate(others))}</div></div></section>
{cta_band(svc['name'] if svc else '')}"""
        art = {"@context": "https://schema.org", "@type": "Article", "headline": g["title"], "description": g["desc"],
               "image": img(g["image"], 1200), "datePublished": g["date"].isoformat(), "dateModified": g["date"].isoformat(),
               "author": {"@type": "Organization", "name": SITE["name"], "url": D + "/"},
               "publisher": {"@id": D + "/#business"}, "mainEntityOfPage": f"{D}/guides/{g['slug']}/"}
        t = g.get("seo_title") or g["title"]
        page(f"/guides/{g['slug']}/", t + " | Eco Pergola" if len(t) <= 45 else t, g["desc"], body, active="guides",
             schemas=[art, crumbs_schema(cr)], og_image=img(g["image"], 1200, 630), og_type="article", priority="0.6")


def build_misc():
    page("/privacy/", "Privacy Policy | Eco Pergola Dubai", "How Eco Pergola collects, uses and protects the information you send through this website, including quote requests and WhatsApp messages.", f"""
<section class="page-hero"><div class="wrap narrow">{crumbs_html([('Home','/'),('Privacy','/privacy/')])}<h1 class="h1">Privacy policy</h1></div></section>
<section class="section pt0"><div class="wrap narrow prose">
<p>This website is operated by {e(SITE['legal_name'])}, {e(SITE['street'])}, Dubai, UAE.</p>
<h2>What we collect</h2><p>When you send the contact form we receive your name, phone number, email, location and message. We use these only to reply to your enquiry and prepare a quotation.</p>
<h2>How it is stored</h2><p>Enquiries are delivered to our business mailbox. We do not sell or share your details with third parties for marketing.</p>
<h2>Third parties</h2><p>Pages load images from Unsplash, fonts from Google Fonts and an embedded Google Map on the contact page. These services may log your IP address in line with their own policies.</p>
<h2>Your rights</h2><p>To ask what we hold about you, or to have it deleted, email <a href="mailto:{SITE['email']}">{SITE['email']}</a>.</p>
<p class="muted">Last updated {TODAY.strftime('%B %Y')}.</p>
</div></section>""", priority="0.2", changefreq="yearly")
    page("/thank-you/", "Thank you | Eco Pergola", "Your enquiry has been sent.", f"""
<section class="page-hero"><div class="wrap narrow center"><h1 class="h1">Thank you. <em>We'll be in touch.</em></h1>
<p class="lead">Your enquiry has reached our team. We usually reply within one working day. For anything urgent, message us on WhatsApp.</p>
<p><a class="btn" href="{wa_link()}" rel="noopener">{ICON['wa']} WhatsApp {SITE['phone_display']}</a></p></div></section>""", noindex=True)
    page("/404.html", "Page not found | Eco Pergola", "This page could not be found.", f"""
<section class="page-hero"><div class="wrap narrow center"><p class="eyebrow">404</p><h1 class="h1">This page has <em>moved or gone.</em></h1>
<p class="lead">Try one of these instead.</p><p><a class="btn" href="/">Home</a> <a class="btn btn-ghost" href="/services/">Services</a> <a class="btn btn-ghost" href="/contact/">Contact</a></p></div></section>""", noindex=True)


# ---------------------------------------------------------------- output
def write_all(guides):
    if os.path.isdir(OUT):
        for name in os.listdir(OUT):
            p = os.path.join(OUT, name)
            shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
    else:
        os.makedirs(OUT)
    static = os.path.join(SRC, "static")
    for dirpath, _, files in os.walk(static):
        rel = os.path.relpath(dirpath, static)
        os.makedirs(os.path.join(OUT, rel), exist_ok=True)
        for f in files:
            shutil.copy2(os.path.join(dirpath, f), os.path.join(OUT, rel, f))

    lm_path = os.path.join(SRC, "lastmod.json")
    lastmod = json.load(open(lm_path)) if os.path.exists(lm_path) else {}
    urls = []
    for path, doc, prio, freq, noindex in PAGES:
        target = os.path.join(OUT, path.lstrip("/"))
        if path.endswith("/"):
            target = os.path.join(target, "index.html")
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "w", encoding="utf-8") as f:
            f.write(doc)
        if noindex:
            continue
        stable = re.sub(r"©\s*\d{4}|Last updated [A-Za-z]+ \d{4}", "", doc)
        h = hashlib.sha1(stable.encode()).hexdigest()
        if lastmod.get(path, {}).get("hash") != h:
            lastmod[path] = {"hash": h, "date": TODAY.isoformat()}
        urls.append((path, lastmod[path]["date"], prio, freq))
    lastmod = {k: v for k, v in lastmod.items() if any(u[0] == k for u in urls)}
    json.dump(lastmod, open(lm_path, "w"), indent=1, sort_keys=True)

    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for path, d, prio, freq in sorted(urls, key=lambda u: (-float(u[2]), u[0])):
        sm.append(f"  <url><loc>{D}{path}</loc><lastmod>{d}</lastmod><changefreq>{freq}</changefreq><priority>{prio}</priority></url>")
    sm.append("</urlset>")
    open(os.path.join(OUT, "sitemap.xml"), "w").write("\n".join(sm) + "\n")

    items = "".join(f"""<item><title>{e(g['title'])}</title><link>{D}/guides/{g['slug']}/</link><guid>{D}/guides/{g['slug']}/</guid>
<pubDate>{dt.datetime.combine(g['date'], dt.time(8)).strftime('%a, %d %b %Y %H:%M:%S +0400')}</pubDate><description>{e(g['desc'])}</description></item>""" for g in guides)
    os.makedirs(os.path.join(OUT, "guides"), exist_ok=True)
    open(os.path.join(OUT, "guides", "feed.xml"), "w").write(
        f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Eco Pergola guides</title><link>{D}/guides/</link>'
        f'<description>Guides on pergolas, glass and aluminium in the UAE</description><language>en</language>{items}</channel></rss>\n')

    open(os.path.join(OUT, "urls.txt"), "w").write("\n".join(D + u[0] for u in urls) + "\n")
    print(f"Built {len(PAGES)} pages, {len(guides)} guides published, {len(urls)} URLs in sitemap.")


def main():
    guides = load_guides()
    build_home(guides)
    build_services()
    build_projects()
    build_about()
    build_contact()
    build_guides(guides)
    build_misc()
    write_all(guides)


if __name__ == "__main__":
    main()
