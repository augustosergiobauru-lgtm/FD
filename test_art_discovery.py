import unittest

from art_discovery import COMMONS_API, WIKIDATA_API, chunks, club_slug, discover, review_html


class DiscoveryTest(unittest.TestCase):
    def test_slug_and_fifty_title_batches(self):
        self.assertEqual(club_slug("1. FC Köln", "Q104770"), "koeln")
        self.assertEqual(club_slug("ACF Fiorentina", "Q2052"), "fiorentina")
        self.assertEqual(club_slug("AFC Bournemouth", "Q19568"), "bournemouth")
        self.assertEqual([len(part) for part in chunks(list(range(121)))], [50, 50, 21])

    def test_candidates_never_become_approved_assets(self):
        rows = [{"index": "0", "id": "Q162251", "clube": "1. FC Heidenheim"},
                {"index": "1", "id": "Q8466", "clube": "1. FC Kaiserslautern"}]
        calls = []

        def fetch(base, params):
            calls.append((base, params))
            if base == WIKIDATA_API:
                return {"entities": {
                    "Q162251": {"claims": {"P154": [{"mainsnak": {"datavalue": {"value": "Heidenheim.svg"}}}]}},
                    "Q8466": {"claims": {}},
                }}
            assert base == COMMONS_API
            names = params["titles"].split("|")
            assert len(names) <= 50
            pages = {}
            for i, title in enumerate(names):
                if title not in ("File:Heidenheim.svg", "File:Kit_body_heidenheim2627h.png"):
                    continue
                pages[str(i)] = {"title": title.replace("_", " "), "imageinfo": [{
                    "sha1": "abc", "url": "https://upload.wikimedia.org/example",
                    "extmetadata": {"LicenseShortName": {"value": "CC0 1.0"},
                                    "Artist": {"value": "<a>Example author</a>"},
                                    "Restrictions": {"value": "trademarked"}},
                }]}
            return {"query": {"pages": pages}}

        result = discover(rows, fetch)
        self.assertEqual(result["status"], "candidates_only")
        self.assertEqual(len(result["clubs"][0]["logo_candidates"]), 1)
        self.assertEqual(result["clubs"][0]["kit_candidates"].keys(), {"home"})
        self.assertEqual(result["clubs"][0]["logo_candidates"][0]["review_status"],
                         "needs_file_page_and_design_review")
        self.assertEqual(result["clubs"][0]["logo_candidates"][0]["artist_claim"], "Example author")
        self.assertEqual(result["clubs"][1]["kit_candidates"], {})
        self.assertEqual([call[0] for call in calls], [WIKIDATA_API, COMMONS_API])
        sheet = review_html(result)
        self.assertIn("Heidenheim", sheet)
        self.assertIn("Restrições: trademarked", sheet)
        self.assertIn("Sem candidato", sheet)
        self.assertNotIn("review_status\": \"approved", sheet)


if __name__ == "__main__":
    unittest.main()
