"""Career finances and contracts. Monetary values are integer cents."""
class Career:
    def __init__(self,db):
        self.db=db
        db.executescript("""
        CREATE TABLE IF NOT EXISTS career(id INTEGER PRIMARY KEY,club TEXT NOT NULL,balance INTEGER NOT NULL,confidence INTEGER NOT NULL DEFAULT 60 CHECK(confidence BETWEEN 0 AND 100),dismissed INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS career_contract(career_id INTEGER REFERENCES career(id),person TEXT,weekly_wage INTEGER NOT NULL CHECK(weekly_wage>=0),end_week INTEGER NOT NULL,PRIMARY KEY(career_id,person));
        CREATE TABLE IF NOT EXISTS career_ledger(career_id INTEGER REFERENCES career(id),event TEXT,amount INTEGER NOT NULL,PRIMARY KEY(career_id,event));
        """)
    def start(self,club,budget):
        if not club or type(budget)!=int or budget<0: raise ValueError('budget')
        with self.db:
            return self.db.execute('INSERT INTO career(club,balance) VALUES(?,?)',(club,budget)).lastrowid
    def book(self,cid,event,amount):
        if not event or type(amount)!=int: raise ValueError('transaction')
        if not self.db.execute('SELECT 1 FROM career WHERE id=? AND dismissed=0',(cid,)).fetchone(): raise ValueError('career')
        if not self.db.execute('INSERT OR IGNORE INTO career_ledger VALUES(?,?,?)',(cid,event,amount)).rowcount: return False
        self.db.execute('UPDATE career SET balance=balance+? WHERE id=?',(amount,cid))
        return True
    def sign(self,cid,person,fee,wage,week,end_week,event):
        if any(type(v)!=int for v in (fee,wage,week,end_week)) or min(fee,wage,week)<0 or end_week<=week or not person: raise ValueError('contract')
        with self.db:
            row=self.db.execute('SELECT balance FROM career WHERE id=? AND dismissed=0',(cid,)).fetchone()
            if not row or row[0]<fee+wage: raise ValueError('budget')
            if not self.book(cid,event,-fee): raise ValueError('duplicate event')
            self.db.execute('INSERT INTO career_contract VALUES(?,?,?,?)',(cid,person,wage,end_week))
    def weekly_payroll(self,cid,week):
        if type(week)!=int or week<0: raise ValueError('week')
        with self.db:
            wage=self.db.execute('SELECT coalesce(sum(weekly_wage),0) FROM career_contract WHERE career_id=? AND end_week>?',(cid,week)).fetchone()[0]
            return self.book(cid,'payroll:'+str(week),-wage)
    def result(self,cid,match_id,result):
        if result not in ('win','draw','loss') or not match_id: raise ValueError('result')
        with self.db:
            if not self.book(cid,'match:'+match_id,0): return False
            self.db.execute('UPDATE career SET confidence=max(0,min(100,confidence+?)) WHERE id=?',({'win':4,'draw':0,'loss':-6}[result],cid))
            self.db.execute('UPDATE career SET dismissed=1 WHERE id=? AND confidence<=10',(cid,))
        return True
