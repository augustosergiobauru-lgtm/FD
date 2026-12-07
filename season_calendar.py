"""Persistent double round-robin seasons, independent of UI."""
class SeasonCalendar:
    def __init__(self,db):
        self.db=db
        db.executescript("""
        CREATE TABLE IF NOT EXISTS fd_season(id TEXT PRIMARY KEY,user_club TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS fd_fixture(season TEXT REFERENCES fd_season(id),round INTEGER,home TEXT,away TEXT,hg INTEGER,ag INTEGER,PRIMARY KEY(season,round,home,away),CHECK(home<>away),CHECK((hg IS NULL AND ag IS NULL) OR (hg>=0 AND ag>=0 AND hg IS NOT NULL AND ag IS NOT NULL)));
        """)
    def create(self,season,clubs,user_club):
        clubs=list(clubs)
        if not season or len(clubs)<2 or len(set(clubs))!=len(clubs) or user_club not in clubs or any(not isinstance(c,str) or not c for c in clubs): raise ValueError('clubs')
        ring=clubs+([None] if len(clubs)%2 else [])
        n=len(ring)
        fixtures=[]
        for r in range(n-1):
            for i in range(n//2):
                a,b=ring[i],ring[-1-i]
                if a is None or b is None:continue
                if (r+i)%2:a,b=b,a
                fixtures.extend([(season,r+1,a,b),(season,r+n,b,a)])
            ring=[ring[0],ring[-1]]+ring[1:-1]
        with self.db:
            self.db.execute('INSERT INTO fd_season VALUES(?,?)',(season,user_club))
            self.db.executemany('INSERT INTO fd_fixture(season,round,home,away) VALUES(?,?,?,?)',fixtures)
    def next_fixture(self,season):
        return self.db.execute('SELECT f.round,f.home,f.away FROM fd_fixture f JOIN fd_season s ON s.id=f.season WHERE f.season=? AND f.hg IS NULL AND (f.home=s.user_club OR f.away=s.user_club) ORDER BY f.round LIMIT 1',(season,)).fetchone()
    def record(self,season,round_no,home,away,hg,ag):
        if any(type(x)!=int or x<0 for x in (hg,ag)):raise ValueError('score')
        with self.db:
            row=self.db.execute('SELECT hg,ag FROM fd_fixture WHERE season=? AND round=? AND home=? AND away=?',(season,round_no,home,away)).fetchone()
            if row is None:raise ValueError('fixture')
            if row!=(None,None):
                if row!=(hg,ag):raise ValueError('result locked')
                return False
            self.db.execute('UPDATE fd_fixture SET hg=?,ag=? WHERE season=? AND round=? AND home=? AND away=?',(hg,ag,season,round_no,home,away))
            return True
    def standings(self,season):
        table={}
        for h,a,hg,ag in self.db.execute('SELECT home,away,hg,ag FROM fd_fixture WHERE season=?',(season,)):
            for c in (h,a):table.setdefault(c,dict(club=c,played=0,wins=0,draws=0,losses=0,gf=0,ga=0,points=0))
            if hg is None:continue
            for c,g,f in ((h,hg,ag),(a,ag,hg)):
                t=table[c];t['played']+=1;t['gf']+=g;t['ga']+=f
                t['wins']+=int(g>f);t['draws']+=int(g==f);t['losses']+=int(g<f);t['points']+=3 if g>f else int(g==f)
        for t in table.values():t['gd']=t['gf']-t['ga']
        return sorted(table.values(),key=lambda t:(-t['points'],-t['gd'],-t['gf'],t['club']))
