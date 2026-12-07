import sqlite3, pathlib, unittest
ROOT=pathlib.Path(__file__).resolve().parent
class History(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(ROOT/'fd_history.sqlite')
        self.db.execute('ATTACH DATABASE ? AS catalog',(str(ROOT/'fd.sqlite'),))
    def tearDown(self): self.db.close()
    def test_integrity(self):
        self.assertEqual(self.db.execute('PRAGMA main.integrity_check').fetchone()[0],'ok')
        self.assertEqual(self.db.execute('PRAGMA main.foreign_key_check').fetchall(),[])
    def test_provenance(self):
        self.assertEqual(self.db.execute("SELECT count(*) FROM squads WHERE source_revid IS NULL OR source_title IS NULL OR source_lang IS NULL").fetchone()[0],0)
    def test_links(self):
        self.assertEqual(self.db.execute('SELECT count(*) FROM main.people p LEFT JOIN catalog.people c ON p.catalog_id=c.id WHERE p.catalog_id IS NOT NULL AND (c.id IS NULL OR c.wikidata<>p.id)').fetchone()[0],0)
    def test_scope(self):
        self.assertEqual(self.db.execute('SELECT count(distinct season) FROM squads').fetchone()[0],27)
        self.assertGreater(self.db.execute('SELECT count(*) FROM coach_tenures').fetchone()[0],0)
    def test_no_duplicates(self):
        self.assertEqual(self.db.execute('SELECT count(*) FROM (SELECT season,competition,club_id,person_id,stint FROM squads GROUP BY 1,2,3,4,5 HAVING count(*)>1)').fetchone()[0],0)
if __name__=='__main__': unittest.main()
