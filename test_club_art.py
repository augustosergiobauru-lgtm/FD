import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from PIL import Image
from club_art import build


ROOT = Path(__file__).parent


class ClubArtBatch(unittest.TestCase):
    def test_first_alphabetical_batch_is_reproducible_and_offline(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder)
            self.assertEqual(build(ROOT / "club_art_sources.json", target, 20),
                             {"clubs": 3, "crests": 3, "kits": 6})
            data = json.loads((target / "index.json").read_text())
            self.assertEqual([c["id"] for c in data["clubs"]], ["Q162251", "Q8466", "Q104770"])
            self.assertEqual(set(data["clubs"][0]["kits"]), {"home", "away"})
            self.assertEqual(data["clubs"][0]["visual_reference"]["regions"]["home"],
                             [526, 0, 393, 724])
            self.assertEqual((target / "Q162251_reference_sheet.png").read_bytes(),
                             (ROOT / "art_sources/heidenheim_approved_reference.png").read_bytes())
            self.assertTrue(all(set(c["kits"]) == {"home", "away"} for c in data["clubs"]))
            self.assertEqual(data["clubs"][2]["crest_license"], "CC-BY-SA-4.0")
            catalog = json.loads((target / "kits_catalog.json").read_text())
            self.assertEqual({item["visual_status"] for item in catalog if item["club"] == "Q162251"},
                             {"detailed_reference"})
            self.assertEqual({item["visual_status"] for item in catalog if item["club"] != "Q162251"},
                             {"draft_small_sprite"})
            with Image.open(target / "Q162251_crest.png") as crest:
                self.assertEqual(crest.size, (96, 120))
                self.assertGreater(len(crest.getcolors(12000)), 5)
            with Image.open(target / "Q162251_home_kit.png") as uniform:
                self.assertEqual(uniform.size, (64, 96))
                self.assertEqual(uniform.getpixel((0, 0))[3], 0)
            self.assertEqual({p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                              for p in target.iterdir()},
                             {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                              for p in (ROOT / "godot/art/clubs").iterdir()
                              if p.is_file() and not p.name.endswith(".import")})

    def test_rejects_tampered_source_and_out_of_order_queue(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            shutil.copytree(ROOT / "art_sources", root / "art_sources")
            shutil.copyfile(ROOT / "club_art_queue_2026-27.csv",
                            root / "club_art_queue_2026-27.csv")
            ledger = json.loads((ROOT / "club_art_sources.json").read_text())
            local = root / "club_art_sources.json"
            local.write_text(json.dumps(ledger))
            (root / "art_sources/heidenheim_home_body.png").write_bytes(b"bad")
            with self.assertRaisesRegex(ValueError, "hash"):
                build(local, root / "out", 2)
            shutil.copyfile(ROOT / "art_sources/heidenheim_home_body.png",
                            root / "art_sources/heidenheim_home_body.png")
            ledger["clubs"].reverse()
            local.write_text(json.dumps(ledger))
            with self.assertRaisesRegex(ValueError, "alphabetical"):
                build(local, root / "out", 2)
            ledger["clubs"].reverse()
            ledger["clubs"][0]["kits"][0]["license"] = "unknown"
            local.write_text(json.dumps(ledger))
            with self.assertRaisesRegex(ValueError, "policy"):
                build(local, root / "out", 2)
            ledger["clubs"][0]["kits"][0]["license"] = "CC0-1.0"
            ledger["clubs"][2]["crest"].pop("attribution")
            local.write_text(json.dumps(ledger))
            with self.assertRaisesRegex(ValueError, "share alike"):
                build(local, root / "out", 20)
            ledger["clubs"][2]["crest"]["attribution"] = "1. FC Köln"
            ledger["clubs"][0]["visual_reference"]["sha256"] = "wrong"
            local.write_text(json.dumps(ledger))
            with self.assertRaisesRegex(ValueError, "reference hash"):
                build(local, root / "out", 20)


if __name__ == "__main__":
    unittest.main()
