"""Provisional division progression; uses completed persistent seasons."""
REWARDS={5:2000,4:3500,3:5000,2:7500,1:10000}
class Divisions:
    def __init__(self,calendar):
        self.calendar=calendar
        self.db=calendar.db
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS division_progress(id INTEGER PRIMARY KEY CHECK(id=1),division INTEGER NOT NULL CHECK(division BETWEEN 1 AND 5));
        INSERT OR IGNORE INTO division_progress VALUES(1,5);
        CREATE TABLE IF NOT EXISTS division_season(season TEXT PRIMARY KEY REFERENCES fd_season(id),division INTEGER NOT NULL,rank INTEGER NOT NULL,next_division INTEGER NOT NULL,coins INTEGER NOT NULL);
        """)
    def current(self):
        return self.db.execute('SELECT division FROM division_progress WHERE id=1').fetchone()[0]
    def finish(self,season):
        with self.db:
            previous=self.db.execute('SELECT division,rank,next_division,coins FROM division_season WHERE season=?',(season,)).fetchone()
            if previous:return dict(zip(('division','rank','next_division','coins'),previous))
            user=self.db.execute('SELECT user_club FROM fd_season WHERE id=?',(season,)).fetchone()
            if not user or self.db.execute('SELECT 1 FROM fd_fixture WHERE season=? AND hg IS NULL',(season,)).fetchone():raise ValueError('unfinished season')
            standings=self.calendar.standings(season)
            if len(standings)<6:raise ValueError('at least six clubs required')
            rank=next(i for i,t in enumerate(standings,1) if t['club']==user[0])
            division=self.current()
            next_division=max(1,division-1) if rank<=3 else min(5,division+1) if rank>len(standings)-3 else division
            coins=REWARDS[division] if rank==1 else REWARDS[division]//2 if rank<=3 else REWARDS[division]//5
            if not self.db.execute('UPDATE manager_account SET coins=coins+? WHERE id=1 AND coach IS NOT NULL',(coins,)).rowcount:raise ValueError('manager not started')
            self.db.execute('INSERT INTO division_season VALUES(?,?,?,?,?)',(season,division,rank,next_division,coins))
            self.db.execute('UPDATE division_progress SET division=? WHERE id=1',(next_division,))
            return dict(division=division,rank=rank,next_division=next_division,coins=coins)
