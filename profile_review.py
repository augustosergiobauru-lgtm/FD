"""Reviewed overrides, kept separate from generated estimates."""
import json
from match import Player,Tactics
ATTR=('pace','finishing','passing','dribbling','defending','physical','mentality','goalkeeping')
class ProfileReview:
    def __init__(self,db):
        self.db=db
        db.executescript("""
        CREATE TABLE IF NOT EXISTS reviewed_player(version_id TEXT PRIMARY KEY REFERENCES versions(id),attributes TEXT NOT NULL,styles TEXT NOT NULL,evidence TEXT NOT NULL,approved INTEGER NOT NULL DEFAULT 0 CHECK(approved IN (0,1)));
        CREATE TABLE IF NOT EXISTS reviewed_coach(person_id TEXT NOT NULL,season TEXT NOT NULL,tactics TEXT NOT NULL,evidence TEXT NOT NULL,approved INTEGER NOT NULL DEFAULT 0 CHECK(approved IN (0,1)),PRIMARY KEY(person_id,season));
        """)
    def player(self,version_id,attributes,styles,evidence,approved=False):
        row=self.db.execute('SELECT position FROM versions WHERE id=?',(version_id,)).fetchone()
        if not row or set(attributes)!=set(ATTR) or any(type(v)!=int for v in attributes.values()) or not isinstance(evidence,str) or not evidence.strip():raise ValueError('profile')
        Player(version_id,row[0],attributes,styles)
        with self.db:
            self.db.execute('INSERT INTO reviewed_player VALUES(?,?,?,?,?) ON CONFLICT(version_id) DO UPDATE SET attributes=excluded.attributes,styles=excluded.styles,evidence=excluded.evidence,approved=excluded.approved',(version_id,json.dumps(attributes),json.dumps(styles),evidence,int(bool(approved))))
    def coach(self,person_id,season,tactics,evidence,approved=False):
        if not season or not isinstance(evidence,str) or not evidence.strip() or not self.db.execute('SELECT 1 FROM coach_profiles WHERE person_id=?',(person_id,)).fetchone():raise ValueError('coach profile')
        t=Tactics(**tactics)
        with self.db:
            self.db.execute('INSERT INTO reviewed_coach VALUES(?,?,?,?,?) ON CONFLICT(person_id,season) DO UPDATE SET tactics=excluded.tactics,evidence=excluded.evidence,approved=excluded.approved',(person_id,season,json.dumps(vars(t)),evidence,int(bool(approved))))
    def approved_player(self,version_id):
        row=self.db.execute('SELECT attributes,styles FROM reviewed_player WHERE version_id=? AND approved=1',(version_id,)).fetchone()
        return dict(attributes=json.loads(row[0]),styles=json.loads(row[1])) if row else None
    def approved_coach(self,person_id,season):
        row=self.db.execute('SELECT tactics FROM reviewed_coach WHERE person_id=? AND season=? AND approved=1',(person_id,season)).fetchone()
        return Tactics(**json.loads(row[0])) if row else None
