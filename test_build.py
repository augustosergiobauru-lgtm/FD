import sqlite3, pathlib, unittest
class TestCatalog(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(pathlib.Path(__file__).parent/'fd.sqlite')
        self.db.execute('PRAGMA foreign_keys=ON')
    def tearDown(self): self.db.close()
    def test_integrity(self):
        self.assertEqual(self.db.execute('PRAGMA integrity_check').fetchone()[0],'ok')
        self.assertEqual(self.db.execute('PRAGMA foreign_key_check').fetchall(),[])
    def test_populated(self):
        for table in ('players','coaches','clubs','stadiums','leagues'):
            self.assertGreater(self.db.execute('SELECT count(*) FROM '+table).fetchone()[0],0)
    def test_unique_identity(self):
        self.assertEqual(self.db.execute('SELECT count(wikidata)-count(distinct wikidata) FROM people').fetchone()[0],0)
    def test_no_unverified_ratings(self):
        self.assertEqual(self.db.execute('SELECT count(*) FROM attributes').fetchone()[0],0)
    def test_rules(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO careers(id,mode,coins) VALUES ('test','manager',-1)")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO cards(id,rarity) VALUES ('test','gold')")
if __name__=='__main__': unittest.main()
