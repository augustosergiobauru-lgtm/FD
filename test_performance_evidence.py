import sqlite3
import tempfile
import unittest
from pathlib import Path
from performance_evidence import build
import duckdb

class PerformanceEvidence(unittest.TestCase):
    def test_exact_identity_and_ambiguity(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'stat_club').mkdir()
            (root/'manifest.json').write_text('{"generated_at":"test"}')
            with sqlite3.connect(root/'ratings.sqlite') as db:
                db.execute('CREATE TABLE versions(id,person_id,club_id,season)')
                db.executemany('INSERT INTO versions VALUES (?,?,?,?)', [
                    ('a','Q1','Q2','2026/27'),('b','Q3','Q2','2026/27'),('c','Q4','Q2','2026/27')])
            d=duckdb.connect()
            d.execute("""CREATE TABLE stats(player_qid VARCHAR,club_qid VARCHAR,season VARCHAR,competition_group VARCHAR,apps INTEGER,goals INTEGER,assists INTEGER)""")
            d.execute("""INSERT INTO stats VALUES
                ('Q1','Q2','2026–27','League',12,5,NULL),
                ('Q1','Q2','2026–27','Cup',5,3,2),
                ('Q3','Q2','2026–27','League',10,2,1),
                ('Q3','Q2','2026–27','League',11,2,1),
                ('Q4','Q9','2026–27','League',10,5,2)""")
            d.execute('COPY stats TO ? (FORMAT PARQUET)',[str(root/'stat_club'/'fixture.parquet')])
            d.close()
            report=build(root/'ratings.sqlite',root,root/'out.sqlite')
            self.assertEqual(report['matched'],1)
            with sqlite3.connect(root/'out.sqlite') as db:
                self.assertEqual(db.execute('SELECT version_id,apps,goals,assists FROM evidence').fetchall(),[('a',12,5,None)])
            with self.assertRaises(FileExistsError):
                build(root/'ratings.sqlite',root,root/'out.sqlite')
