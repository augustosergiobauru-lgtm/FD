import sqlite3, unittest
from playstyles import install,effect,stamina,train,STYLES
class Styles(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:')
        self.db.executescript("CREATE TABLE versions(id TEXT PRIMARY KEY,position TEXT); INSERT INTO versions VALUES ('a','FW'),('b','GK');")
        install(self.db)
    def tearDown(self): self.db.close()
    def test_catalog(self):
        install(self.db)
        self.assertEqual(self.db.execute('SELECT count(*) FROM playstyles').fetchone()[0],40)
    def test_effect(self):
        self.assertLess(effect(.5,1,.06),effect(.5,3,.06))
        self.assertEqual(effect(0,3,.06),0)
        self.assertEqual(effect(1,3,.06),1)
        self.assertLess(stamina(10,3,.05),stamina(10,1,.05))
    def test_evidence_position(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO version_playstyles VALUES ('a','reflex',1,'review',1)")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO version_playstyles VALUES ('a','curve',2,'',1)")
    def test_training(self):
        with self.assertRaises(ValueError): train(self.db,'c','a','curve','manager',100)
        for i in range(6): result=train(self.db,'c','a','curve','treinador',100)
        self.assertEqual(result,(600,2))
        self.assertEqual(train(self.db,'c','a','curve','treinador',100),(600,2))
        self.assertEqual(train(self.db,'d','a','curve','treinador',100),(100,0))
    def test_distinct_versions(self):
        self.db.execute("INSERT INTO version_playstyles VALUES ('a','curve',3,'curation example',0)")
        self.assertEqual(self.db.execute("SELECT count(*) FROM version_playstyles WHERE approved=1").fetchone()[0],0)
if __name__=='__main__': unittest.main()
