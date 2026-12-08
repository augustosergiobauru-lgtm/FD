import csv, hashlib, json, tempfile, unittest
from pathlib import Path
from player_profiles import apply_profiles

class ProfilesTest(unittest.TestCase):
    def test_exact_identity_and_conflict(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"people.csv"; m=Path(d)/"manifest.json"
            with p.open("w",newline="") as f:
                w=csv.writer(f);w.writerow(["key_wikidata","height_cm","position_detail"])
                w.writerows([["Q1","186.0","Right-Back"],["Q2","180","Centre-Forward"],["Q3","180","Goalkeeper"],["Q3","190","Goalkeeper"]])
            m.write_text(json.dumps({"reep":{"sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"revision":"test"}}))
            cards=[{"person_id":"Q1","position":"DF"},{"person_id":"Q2","position":"MF"},{"person_id":"Q3","position":"GK"},{"person_id":"Q4","position":"FW"}]
            self.assertEqual(apply_profiles(cards,p,m),{"height_cm":2,"position_detail":2,"position_conflict":1})
            self.assertEqual(cards[0]["profile"]["height_cm"],186)
            self.assertNotIn("position_detail",cards[1]["profile"])
            self.assertNotIn("height_cm",cards[2]["profile"])
            self.assertNotIn("profile",cards[3])
            p.write_text("changed")
            with self.assertRaises(ValueError): apply_profiles(cards,p,m)
