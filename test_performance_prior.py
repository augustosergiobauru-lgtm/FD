import sqlite3
import tempfile
import unittest
from pathlib import Path
from ratings import ATTR
from performance_ratings import apply

class PriorTest(unittest.TestCase):
    def test_current_priority_and_exact_club(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"e.sqlite"
            with sqlite3.connect(path) as db:
                db.execute("CREATE TABLE evidence(person_id,club_id,season,apps,goals)")
                db.executemany("INSERT INTO evidence VALUES (?,?,?,?,?)",[
                    ("Q1","Q10","2026/27",20,6),("Q1","Q10","2025/26",30,30),
                    ("Q2","Q10","2025/26",30,30),("Q3","Q99","2025/26",30,30),
                    ("Q4","Q10","2025/26",9,9)])
            cards=[dict(person_id=f"Q{i}",club="Q10",position="FW",ovr=70,attributes=dict.fromkeys(ATTR,70)) for i in range(1,5)]
            self.assertEqual(apply(cards,"2026/27",path),2)
            self.assertEqual(cards[0]['performance_estimate']['participation_delta'],3)
            self.assertNotIn('finishing',cards[0]['performance_estimate'])
            self.assertEqual(cards[1]["performance_estimate"]["finishing"]["weight"],.5)
            self.assertEqual(cards[1]["performance_estimate"]["finishing"]["evidence_season"],"2025/26")
            self.assertNotIn("performance_estimate",cards[2])
            self.assertNotIn("performance_estimate",cards[3])
