#!/usr/bin/env python3
"""Tests for build_edits.py. Run: python tools/test_edits.py"""

import re
import unittest

import build_brand_pages as B
import build_edits as E


def piece(name, brand="Label", price=150, category="dresses", colors=("black",), **extra):
    pid = f"{brand}-{name}".lower().replace(" ", "-")
    return {
        "id": pid, "brand": brand, "name": name, "price": price, "category": category,
        "colorTags": list(colors), "available": True, "publishedAt": "2026-12-01",
        "imageUrl": "https://img.example/a.jpg",
        "affiliateUrl": "https://shop.example/p?utm_source=loupe&utm_campaign=app", **extra,
    }


def catalog(n=20, **extra):
    return {"products": [piece("Silk Midi Dress", brand=f"Label {i}", **extra) for i in range(n)]}


class Rules(unittest.TestCase):
    def test_nothing_pale_reaches_a_wedding_guest_page(self):
        for name in ("Silk Gown in Ivory", "Bridal Slip", "Lace Midi - Off-White", "Satin Maxi Cream"):
            self.assertFalse(E.is_guest_dress(piece(name)), name)
        self.assertFalse(E.is_guest_dress(piece("Silk Midi", colors=("white",))))

    def test_casual_and_short_dresses_stay_off(self):
        for name in ("Linen Midi Dress", "Denim Maxi", "Lace Mini Dress", "Racer Maxi Dress"):
            self.assertFalse(E.is_guest_dress(piece(name)), name)

    def test_a_dressy_midi_gets_on(self):
        self.assertTrue(E.is_guest_dress(piece("Silk Midi Dress - Red", colors=("red",))))


class Picking(unittest.TestCase):
    def test_unavailable_retailer_sample_and_preorder_pieces_are_left_out(self):
        bad = [piece("Silk Midi A", available=False), piece("Silk Midi B", retailer="Shop"),
               piece("Sample: Silk Midi"), piece("Silk Midi - PRE ORDER"), piece("Silk Midi - Preorder")]
        self.assertEqual(E.live_pieces({"products": bad}), [])

    def test_one_label_cannot_fill_the_page_and_colours_of_one_design_show_once(self):
        many = [piece(f"Silk Midi {i}") for i in range(9)]
        self.assertEqual(len(E.pick(many, E.is_guest_dress)), E.PER_LABEL)
        same = [piece("Rosa Silk Midi - Red"), piece("Rosa Silk Midi - Blue")]
        self.assertEqual(len(E.pick(same, E.is_guest_dress)), 1)


class Pages(unittest.TestCase):
    def test_thin_edits_are_not_published_and_an_empty_catalog_writes_nothing(self):
        files, _ = E.build(catalog())
        self.assertFalse(any("lace-and-corset-tops" in p for p in files))
        with self.assertRaises(RuntimeError):
            E.build({"products": []})

    def test_same_catalog_gives_the_same_bytes(self):
        self.assertEqual(E.build(catalog())[0], E.build(catalog())[0])

    def test_every_brand_link_goes_to_a_page_that_exists(self):
        page = E.render_edit(E.EDITS[0], [piece("Silk Midi", brand="No Such Label Here")], E.EDITS)
        self.assertNotIn("/brands/no-such-label-here.html", page)

    def test_edits_that_share_a_first_piece_get_different_covers(self):
        def shot(n):
            return {"imageUrl": f"https://cdn.shopify.com/{n}.jpg"}
        two = [{"slug": "a"}, {"slug": "b"}, {"slug": "c"}]
        got = E.covers(two, {"a": [shot(1)], "b": [shot(1), shot(2)], "c": [shot(1)]})
        self.assertNotEqual(got["a"], got["b"])
        self.assertEqual(got["c"], shot(1)["imageUrl"])  # nothing else to show

    def test_a_lace_windbreaker_is_not_a_lace_top(self):
        rule = next(e["rule"] for e in E.EDITS if e["slug"] == "lace-and-corset-tops")
        self.assertTrue(rule({"category": "tops", "name": "Lace Kite Top"}))
        self.assertFalse(rule({"category": "tops", "name": "Lace and stud windbreaker"}))

    def test_names_are_escaped(self):
        cat = catalog()
        cat["products"].append(piece('Silk Midi </script><b>"x"', brand="Evil"))
        page = next(v for k, v in E.build(cat)[0].items() if k.endswith("wedding-guest-dresses/index.html"))
        self.assertNotIn("</script><b>", page)

    def test_sitemap_keeps_every_other_entry_and_is_stable(self):
        with open(B.SITEMAP_PATH, encoding="utf-8") as f:
            raw = f.read()
        base = E.update_sitemap(raw, [])
        once = E.update_sitemap(raw, ["/for-brands/", "/edits/"])
        self.assertEqual(once, E.update_sitemap(once, ["/for-brands/", "/edits/"]))
        self.assertEqual(once.count("<url>"), base.count("<url>") + 2)

    def test_no_em_dash_in_our_copy(self):
        pages = [E.render_for_brands()]
        for page in pages:
            body = re.search(r"<main>.*</main>", page, re.S).group(0)
            self.assertNotIn("\u2014", body)
        for e in E.EDITS:
            self.assertNotIn("\u2014", e["title"] + e["h1"] + e["lead"] + e["tip"])

    def test_pages_follow_the_site_style(self):
        # A label above every headline, flat colors, and prices in the heading font.
        for page in E.build(catalog())[0].values():
            if "<main>" not in page:
                continue
            self.assertRegex(page, r'<div class="eyebrow">[^<]+</div><h1 class="serif">')
            self.assertNotIn("gradient", page)
        self.assertEqual(E.render_for_brands().count('class="amt serif"'), 3)


if __name__ == "__main__":
    unittest.main()
