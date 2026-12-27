#!/usr/bin/env python3
"""build_edits.py: the occasion-wear landing pages and the brand offer page.

Writes, from the live Loupe catalog:

  * edits/<slug>/index.html   one page per occasion edit in EDITS
  * edits/index.html          the list of edits
  * for-brands/index.html     what a label gets, free and paid
  * sitemap.xml               the entries for the pages above, nothing else

WHY OCCASION WEAR. Dresses are the category Loupe's own users approve most, and
"what do I wear to this wedding" is a search with a date attached to it.

HOW A PIECE GETS ON A PAGE. The catalog has a name, a category, colour tags and a
price; it has no description. So every rule reads the piece's NAME, and the page
copy says so. Rules lean towards leaving a piece out: a bridal white dress on a
wedding guest page is worse than a shorter page. No label can pay to be here, and
no label takes more than PER_LABEL places.

Deterministic: the same catalog gives byte-identical files.

Usage:
    python tools/build_edits.py [--catalog PATH] [--dry-run]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys

import build_brand_pages as B

EDITS_DIR = os.path.join(B.SITE_ROOT, "edits")
FOR_BRANDS_PATH = os.path.join(B.SITE_ROOT, "for-brands", "index.html")

PER_LABEL = 2
PAGE_SIZE = 36
MIN_PIECES = 12  # a thinner edit is not published; an existing page is left alone

BRAND_EMAIL = "tryloupeapp@gmail.com"  # already the published address on /index/
REPORT_PRICE = 250
MONTHLY_PRICE = 295

# Never on an occasion page: samples, preorders and gift cards cannot be relied on
# for a date, and the rest are not what the page promises.
NOT_READY = r"sample|pre[- ]?order|gift|rental|made to order|made-to-order"
CASUAL = (
    r"\bknit|sweater|crochet|\btees?\b|t-?shirt|polo|shirt ?dress|crewneck|denim|\bjeans?\b|twill|"
    r"pinafore|swim|cover[- ]?up|beach|sarong|tunic|hoodie|overall|kaftan|\brib|\btank|racer|"
    r"night|sleep|robe\b|apron|romper|jumpsuit|playsuit|gingham|cotton|linen|broderie|kufiya|shemagh|"
    r"utility|turtleneck|duster|\btop\b|skirt"
)
PALE = (
    r"bridal|bride|wedding|white|ivory|ecru|cream|bone|pearl|vanilla|coconut|snow|milk|egg|oat|"
    r"chalk|blanc|champagne|natural|nude|sand\b"
)
DRESSY = (
    r"gown|maxi|midi|\bslip|silk|satin|bias|lace|chiffon|halter|column|strapless|drap|cowl|ruch|"
    r"organza|velvet|floral|sequin|\bbow\b|rosette"
)


def named(p: dict, pattern: str) -> bool:
    return re.search(pattern, p["name"], re.IGNORECASE) is not None


def is_dressy(p: dict) -> bool:
    return p["category"] == "dresses" and named(p, DRESSY) and not named(p, CASUAL)


def is_guest_dress(p: dict) -> bool:
    return (
        is_dressy(p)
        and not named(p, PALE)
        and not named(p, r"\bmini\b|babydoll|sheer|mesh")
        and "white" not in p.get("colorTags", [])
    )


EDITS = [
    {
        "slug": "wedding-guest-dresses",
        "name": "Wedding guest dresses",
        "title": "Wedding Guest Dresses From Independent Labels",
        "h1": "Wedding guest dresses from labels worth knowing.",
        "lead": "Midis, maxis, slips and gowns from small labels, with nothing bridal white. Every link goes to the label's own shop.",
        "tip": "Check the dress code on the invitation first, then the label's shipping time. Small labels often ship from their own studio, so leave a couple of weeks.",
        "rule": is_guest_dress,
    },
    {
        "slug": "wedding-guest-dresses-under-200",
        "name": "Wedding guest dresses under $200",
        "title": "Wedding Guest Dresses Under $200 From Independent Labels",
        "h1": "Wedding guest dresses under $200.",
        "lead": "The same independent labels, with every dress under $200 before shipping and duties.",
        "tip": "Prices are converted to US dollars. A label outside the US may add duties at checkout, so look at the total before you commit.",
        "rule": lambda p: is_guest_dress(p) and p["price"] < 200,
    },
    {
        "slug": "black-tie-gowns",
        "name": "Gowns for black tie",
        "title": "Black Tie Gowns From Independent Designers",
        "h1": "Gowns for black tie, from independent designers.",
        "lead": "Floor-length gowns from designers who make them in small runs. Nothing here is bridal white.",
        "tip": "Gowns are often cut long for heels. Ask the label about length before ordering, and leave time for a hem.",
        "rule": lambda p: p["category"] == "dresses" and named(p, r"\bgown") and not named(p, PALE)
        and not named(p, CASUAL) and "white" not in p.get("colorTags", []),
    },
    {
        "slug": "party-mini-dresses",
        "name": "Mini dresses for a party",
        "title": "Party Mini Dresses From Independent Labels",
        "h1": "Mini dresses for a party.",
        "lead": "Short dresses for birthdays, dinners and the last hour of the night, from labels most people have not met yet.",
        "tip": "Independent labels size differently from one another. Use each shop's own size chart, not your usual size.",
        "rule": lambda p: p["category"] == "dresses" and named(p, r"\bmini\b") and not named(p, CASUAL),
    },
    {
        "slug": "lace-and-corset-tops",
        "name": "Lace and corset tops",
        "title": "Lace and Corset Tops From Independent Labels",
        "h1": "Lace and corset tops worth building an outfit around.",
        "lead": "Lace, corsets and bustiers from independent labels, for the night when a dress is too much.",
        "tip": "Corsets run by bust and waist, so measure both. If you are between sizes, ask the label how much the lacing gives.",
        "rule": lambda p: p["category"] == "tops" and named(p, r"\blace\b|corset|bustier")
        and not named(p, r"lace[- ]?up|\bbra\b|bralette|thong|brief|boyleg|bodysuit|sock|\btees?\b|t-shirt|bikini|shawl|abaya|denim|leotard|polo|windbreaker"),
    },
]

PAGE_STYLE = """
.wrap.crumb{padding-left:24px;padding-right:24px;}
.bhero h1{line-height:1.12;}
.card .br{font-size:12px;color:var(--muted);margin-bottom:2px;}
.note{color:var(--muted);max-width:64ch;}
.offer{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin-top:22px;}
@media(max-width:860px){.offer{grid-template-columns:1fr;}}
.tier{background:var(--white);border:1px solid var(--line);border-radius:16px;padding:24px;display:flex;flex-direction:column;}
.tier h3{font-size:19px;letter-spacing:-.3px;}
.tier .amt{font-size:30px;letter-spacing:-.8px;margin:8px 0 2px;}
.tier ul{margin:16px 0 22px;padding-left:18px;}
.tier li{margin-bottom:8px;}
.tier .btn{margin-top:auto;justify-content:center;}
.plain{max-width:64ch;padding-left:18px;}
.plain li{margin-bottom:10px;}
:focus-visible{outline:2px solid var(--ink);outline-offset:3px;}
"""


def live_pieces(catalog: dict) -> list[dict]:
    """Available, sold by the label itself, and usable on an occasion page."""
    out = []
    for items in B.build_brand_groups(catalog).values():
        for p in items:
            if named(p, NOT_READY) or any(x.search(p["name"]) for x in B.BANNED_PATTERNS):
                continue
            if not p.get("price") or not p.get("imageUrl") or not p.get("affiliateUrl"):
                continue
            out.append(p)
    return out


def pick(pieces: list[dict], rule) -> list[dict]:
    """Newest first, one place per label per round, so the top of the page is varied."""
    matching = sorted((p for p in pieces if rule(p)), key=lambda p: p["id"])
    matching.sort(key=lambda p: p.get("publishedAt") or "", reverse=True)
    by_label: dict[str, list[dict]] = {}
    seen_names = set()
    for p in matching:
        # "Harmony Midi Dress - Sage" and "- Red" are one design; show it once.
        design = (p["brand"], re.split(r"\s+[-|–]\s*|\s+in\s+", p["name"], flags=re.I)[0].strip().lower())
        if design in seen_names or len(by_label.get(p["brand"], [])) >= PER_LABEL:
            continue
        seen_names.add(design)
        by_label.setdefault(p["brand"], []).append(p)
    rounds = [[items[i] for items in by_label.values() if len(items) > i] for i in range(PER_LABEL)]
    return [p for r in rounds for p in r][:PAGE_SIZE]


def shop_url(p: dict, slug: str) -> str:
    url = p["affiliateUrl"]
    if "utm_campaign=app" in url:
        return url.replace("utm_campaign=app", f"utm_campaign=edit-{slug}")
    return f"{url}{'&' if '?' in url else '?'}utm_campaign=edit-{slug}"


def shell(title: str, desc: str, path: str, crumb: str, body: str, ld: dict | None = None) -> str:
    t, d, url = B.esc(title), B.esc(desc), f"{B.SITE_BASE}{path}"
    ld_html = ""
    if ld:
        # "</" is escaped so that a piece's name can never close the script tag.
        ld_html = '<script type="application/ld+json">' + json.dumps(ld).replace("</", "<\\/") + "</script>"
    return "\n".join([
        '<!DOCTYPE html><html lang="en"><head>',
        '<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">',
        '<meta name="apple-itunes-app" content="app-id=6781137336">',
        f"<title>{t}</title>",
        f'<meta name="description" content="{d}">',
        '<link rel="icon" type="image/png" href="/icon.png">',
        f'<link rel="canonical" href="{url}">',
        f'<meta property="og:title" content="{t}"><meta property="og:description" content="{d}">',
        f'<meta property="og:type" content="website"><meta property="og:url" content="{url}">',
        f'<meta property="og:image" content="{B.OG_IMAGE}">',
        '<meta name="twitter:card" content="summary_large_image">',
        B.FONTS_LINK,
        ld_html,
        "<style>", B.BASE_STYLE + PAGE_STYLE, "</style></head><body>",
        B.HEADER_HTML,
        f'<div class="wrap crumb"><a href="/">Loupe</a> / {crumb}</div>',
        "<main>", body, "</main>",
        B.FOOTER_HTML,
        B.ANDROID_ROUTE_TAG + "\n</body></html>\n",
    ])


def card(p: dict, slug: str) -> str:
    name, brand = B.esc(p["name"]), B.esc(p["brand"])
    return (
        f'<a class="card" href="{B.esc(shop_url(p, slug))}" target="_blank" rel="noopener nofollow sponsored">'
        f'<div class="ph"><img src="{B.esc(p["imageUrl"])}" alt="{name} by {brand}" loading="lazy" '
        'width="300" height="400"></div>'
        f'<div class="m"><div class="br">{brand}</div><div class="nm">{name}</div>'
        f'<div class="pr">${p["price"]:,}</div></div></a>'
    )


def render_edit(edit: dict, picks: list[dict], live: list[dict]) -> str:
    slug = edit["slug"]
    labels = sorted({p["brand"] for p in picks}, key=str.lower)
    low, high = min(p["price"] for p in picks), max(p["price"] for p in picks)
    desc = f'{edit["lead"]} {len(picks)} pieces from {len(labels)} labels, ${low:,} to ${high:,}.'
    others = "".join(f'<a href="/edits/{o["slug"]}/">{B.esc(o["name"])}</a>' for o in live if o is not edit)
    # The brand directory is rebuilt by hand, so a newer label may not have a page yet.
    chips = "".join(
        f'<a href="/brands/{B.slugify(b)}.html">{B.esc(b)}</a>' for b in labels
        if os.path.exists(os.path.join(B.BRANDS_DIR, f"{B.slugify(b)}.html")))
    body = (
        '<section class="bhero"><div class="wrap">'
        f'<div class="eyebrow">Occasion edit</div><h1 class="serif">{B.esc(edit["h1"])}</h1><p class="lead">{B.esc(edit["lead"])}</p>'
        f'<p class="muted">{len(picks)} pieces from {len(labels)} labels, ${low:,} to ${high:,}.</p>'
        '</div></section><section><div class="wrap"><div class="grid">'
        + "".join(card(p, slug) for p in picks)
        + '</div></div></section><section class="block"><div class="wrap">'
        f'<h2 class="serif h2">Before you order</h2><p class="note">{B.esc(edit["tip"])}</p>'
        '<p class="note" style="margin-top:12px">We sort this page by the name each label gives a piece, newest first, '
        f"with at most {PER_LABEL} pieces per label. Labels cannot pay to appear here.</p>"
        f'<div class="cta-row"><a href="{B.APP_STORE_URL}" target="_blank" rel="noopener" class="btn">'
        "Swipe more on Loupe</a></div></div></section>"
        '<section class="block" style="padding-top:0"><div class="wrap"><h2 class="serif h2">Get to know the labels</h2>'
        f'<div class="simrow" style="margin-top:16px">{chips}</div>'
        f'<h2 class="serif h2" style="margin-top:40px">More edits</h2><div class="simrow" style="margin-top:16px">{others}</div>'
        "</div></section>"
    )
    ld = {
        "@context": "https://schema.org", "@type": "CollectionPage", "name": edit["title"],
        "url": f"{B.SITE_BASE}/edits/{slug}/", "description": desc,
        "mainEntity": {"@type": "ItemList", "numberOfItems": len(picks), "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": f'{p["name"]} by {p["brand"]}'}
            for i, p in enumerate(picks)]},
    }
    crumb = f'<a href="/edits/">Edits</a> / {B.esc(edit["name"])}'
    return shell(f'{edit["title"]} | Loupe', desc, f"/edits/{slug}/", crumb, body, ld)


def covers(live: list[dict], picks: dict[str, list[dict]]) -> dict[str, str]:
    """One photo per edit, never the same one twice: the edits overlap, so the
    first piece of one is often the first piece of the next."""
    used: dict[str, str] = {}
    for e in live:
        photos = [p["imageUrl"] for p in picks[e["slug"]]]
        used[e["slug"]] = next((u for u in photos if u not in used.values()), photos[0])
    return used


def render_edits_index(live: list[dict], picks: dict[str, list[dict]]) -> str:
    cover = covers(live, picks)
    tiles = "".join(
        f'<a class="card" href="/edits/{e["slug"]}/"><div class="ph"><img src="{B.esc(cover[e["slug"]])}" '
        f'alt="" loading="lazy" width="300" height="400"></div><div class="m"><div class="nm">{B.esc(e["name"])}</div>'
        f'<div class="pr">{len(picks[e["slug"]])} pieces</div></div></a>' for e in live)
    lead = "What to wear when there is a date on the calendar, from independent labels only."
    body = (
        '<section class="bhero"><div class="wrap"><div class="eyebrow">Occasion edits</div><h1 class="serif">Dressed for the occasion.</h1>'
        f'<p class="lead">{lead}</p></div></section>'
        f'<section style="padding-bottom:56px"><div class="wrap"><div class="grid">{tiles}</div></div></section>'
    )
    return shell("Occasion Wear From Independent Labels | Loupe", lead, "/edits/", "Edits", body)


def mail(subject: str) -> str:
    return f"mailto:{BRAND_EMAIL}?subject=" + subject.replace(" ", "%20")


def render_for_brands() -> str:
    lead = (
        "Loupe reads the public shelf of independent womenswear labels every day. "
        "We can show you where your prices and range sit against labels like yours."
    )
    body = (
        '<section class="bhero"><div class="wrap"><div class="eyebrow">For brands</div><h1 class="serif">See how you price against your real peers.</h1>'
        f'<p class="lead">{lead}</p><div class="cta-row"><a class="btn" href="{mail("Free Loupe card")}">'
        'Ask for your free card</a><a class="btn btn-ghost" href="/index/">Read the public Index</a></div></div></section>'
        '<section class="block" style="padding-top:0"><div class="wrap"><h2 class="serif h2">What it costs</h2>'
        '<div class="offer">'
        '<div class="tier"><h3>Listed on Loupe</h3><div class="amt serif">Free</div><p class="muted">No commission on your sales</p>'
        "<ul><li>Your pieces in the app and on this site, linked to your own shop</li>"
        "<li>A private card with your numbers next to everyone else's</li><li>Leave whenever you like</li></ul>"
        f'<a class="btn btn-ghost" href="{mail("List our label on Loupe")}">Ask to be listed</a></div>'
        f'<div class="tier"><h3>Price check report</h3><div class="amt serif">${REPORT_PRICE}</div><p class="muted">Once, for one label</p>'
        "<ul><li>Where you price in each category, against labels like yours</li>"
        "<li>How much the labels around you mark down, and how often</li>"
        "<li>The shape of your range beside theirs</li><li>A 30 minute call to go through it</li></ul>"
        f'<a class="btn" href="{mail("Price check report")}">Ask for a report</a></div>'
        f'<div class="tier"><h3>Peer watch</h3><div class="amt serif">${MONTHLY_PRICE}</div><p class="muted">Per month. Not open yet</p>'
        "<ul><li>The report, updated every month</li><li>A peer group you choose</li></ul>"
        "<p>We will open this once a few labels tell us they want it. No card needed to join the list.</p><br>"
        f'<a class="btn btn-ghost" href="{mail("Peer watch list")}">Join the list</a></div>'
        '</div></div></section><section class="block" style="padding-top:0"><div class="wrap">'
        '<h2 class="serif h2">What money does not buy</h2><ul class="plain" style="margin-top:16px">'
        "<li>A better place in the feed. Loupe has no ads, and paying changes nothing about who sees your pieces.</li>"
        "<li>Another label's private numbers. We only use what is public on each shop.</li>"
        "<li>Your sales figures. We see prices, sizes and what is in stock, so nothing here estimates your revenue.</li>"
        "</ul></div></section>"
    )
    return shell("Loupe for Brands: Pricing Benchmarks for Independent Labels", lead, "/for-brands/", "For brands", body)


def update_sitemap(raw: str, paths: list[str]) -> str:
    entries = re.findall(r"<url>.*?</url>", raw, re.S)
    head, tail = raw[: raw.index("<url>")], raw[raw.rindex("</url>") + len("</url>"):]
    ours = re.compile(rf"<loc>{re.escape(B.SITE_BASE)}/(?:edits|for-brands)/")
    kept = [e for e in entries if not ours.search(e)]
    return head + "".join(kept) + "".join(f"<url><loc>{B.SITE_BASE}{p}</loc></url>" for p in paths) + tail


def build(catalog: dict) -> tuple[dict[str, str], dict[str, list[dict]]]:
    """Every file to write, and the pieces chosen for each edit."""
    pieces = live_pieces(catalog)
    picks = {e["slug"]: pick(pieces, e["rule"]) for e in EDITS}
    live = [e for e in EDITS if len(picks[e["slug"]]) >= MIN_PIECES]
    if not live:
        raise RuntimeError("no edit has enough pieces; the catalog looks wrong, so nothing was written")
    files = {os.path.join(EDITS_DIR, e["slug"], "index.html"): render_edit(e, picks[e["slug"]], live) for e in live}
    files[os.path.join(EDITS_DIR, "index.html")] = render_edits_index(live, picks)
    files[FOR_BRANDS_PATH] = render_for_brands()
    B.check_banned_words(files)
    with open(B.SITEMAP_PATH, encoding="utf-8") as f:
        raw = f.read()
    files[B.SITEMAP_PATH] = update_sitemap(raw, ["/for-brands/", "/edits/"] + [f'/edits/{e["slug"]}/' for e in live])
    return files, picks


def main() -> int:
    ap = argparse.ArgumentParser(description="Build the occasion edits and the brand offer page.")
    ap.add_argument("--catalog", default=None, help="Path to a local catalog.json (else downloads the live URL).")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    files, picks = build(B.load_catalog(args.catalog))
    changed = 0
    for path, content in files.items():
        if not args.dry_run:
            os.makedirs(os.path.dirname(path), exist_ok=True)
        changed += B.write_if_changed(path, content, args.dry_run)[1]
    for slug, chosen in picks.items():
        state = "" if len(chosen) >= MIN_PIECES else "  (too thin, not published)"
        print(f"{slug}: {len(chosen)} pieces, {len({p['brand'] for p in chosen})} labels{state}")
    print(f"{changed} of {len(files)} files changed{' (dry run)' if args.dry_run else ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
