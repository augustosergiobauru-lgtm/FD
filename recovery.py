"""Offline recovery rules; inventory grants must come from trusted game rewards."""
class Recovery:
    def __init__(self,db):
        self.db=db
        db.executescript("""
        CREATE TABLE IF NOT EXISTS manager_condition(owned_id INTEGER PRIMARY KEY,energy REAL NOT NULL CHECK(energy BETWEEN 0 AND 100),injured INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS recovery_item(kind TEXT PRIMARY KEY CHECK(kind IN ('fitness','medical')),quantity INTEGER NOT NULL CHECK(quantity>=0));
        CREATE TABLE IF NOT EXISTS recovery_round(round_id TEXT PRIMARY KEY);
        """)
    def rest(self,round_id,participants):
        """Once per completed regular fixture, recover unused owned cards."""
        if not round_id: raise ValueError('round')
        used=set(participants)
        with self.db:
            if not self.db.execute('SELECT 1 FROM manager_match_result WHERE id=?',(round_id,)).fetchone(): raise ValueError('unknown fixture')
            if not self.db.execute('INSERT OR IGNORE INTO recovery_round VALUES(?)',(round_id,)).rowcount:return False
            for (oid,) in self.db.execute('SELECT id FROM owned_card').fetchall():
                if oid not in used:
                    self.db.execute('UPDATE manager_condition SET energy=min(100,energy+25) WHERE owned_id=?',(oid,))
            return True
    def grant(self,kind,quantity):
        if kind not in ('fitness','medical') or type(quantity)!=int or quantity<=0: raise ValueError('item')
        with self.db:
            self.db.execute('INSERT INTO recovery_item VALUES(?,?) ON CONFLICT(kind) DO UPDATE SET quantity=quantity+excluded.quantity',(kind,quantity))
    def use(self,kind,oid):
        if kind not in ('fitness','medical'): raise ValueError('item')
        with self.db:
            if not self.db.execute('SELECT 1 FROM owned_card WHERE id=?',(oid,)).fetchone(): raise ValueError('not owned')
            row=self.db.execute('SELECT energy,injured FROM manager_condition WHERE owned_id=?',(oid,)).fetchone()
            if not row or (kind=='fitness' and row[0]>=100) or (kind=='medical' and not row[1]): raise ValueError('no treatment needed')
            if not self.db.execute('UPDATE recovery_item SET quantity=quantity-1 WHERE kind=? AND quantity>0',(kind,)).rowcount: raise ValueError('no item')
            if kind=='fitness': self.db.execute('UPDATE manager_condition SET energy=min(100,energy+40) WHERE owned_id=?',(oid,))
            else: self.db.execute('UPDATE manager_condition SET injured=0 WHERE owned_id=?',(oid,))
