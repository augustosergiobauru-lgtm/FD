"""Read-only adapter for attributed season data and provisional ratings."""
import json, sqlite3
from pathlib import Path
from match import FORMATIONS, Player, Team, Tactics
# Explicit football-nationality synonyms, not citizenship guesses.
NATION_ALIASES = {
    'GER':'DEU','Germany':'DEU','Allemagne':'DEU','Vlag van Duitsland':'DEU',
    'France':'FRA','Vlag van Frankrijk':'FRA','Drapeau de la France':'FRA',
    'Brazil':'BRA','Brésil':'BRA','Argentina':'ARG','Argentine':'ARG',
    'España':'ESP','Espagne':'ESP','Francia':'FRA','Vlag van Spanje':'ESP',
    'Japan':'JPN','Japon':'JPN','Vlag van Japan':'JPN',
    'Vlag van België':'BEL','Belgique':'BEL','Belgium':'BEL',
    'NED':'NLD','Vlag van Nederland':'NLD','Pays-Bas':'NLD',
    'POR':'PRT','Portugal':'PRT','CHI':'CHL','Chile':'CHL',
    'URU':'URY','Uruguay':'URY','United States':'USA','États-Unis':'USA',
    'England':'ENG','Angleterre':'ENG','DEN':'DNK','Danemark':'DNK','Denmark':'DNK',
    'CRO':'HRV','Croatia':'HRV','GRE':'GRC','Greece':'GRC','SUI':'CHE','Suisse':'CHE',
    'PAR':'PRY','Paraguay':'PRY','RSA':'ZAF','KSA':'SAU','ALG':'DZA',
    'Sénégal':'SEN','Maroc':'MAR','Morocco':'MAR','Algérie':'DZA',
    'Perú':'PER','Peru':'PER','Colombia':'COL','Egypt':'EGY','Qatar':'QAT',
    'Serbia':'SRB','Romania':'ROU','Norway':'NOR','Poland':'POL',
}
def normalize_nation(value):
    if not value or not value.strip(): return None
    value = value.strip()
    return NATION_ALIASES.get(value,value)

ATTR={'pace','finishing','passing','dribbling','defending','physical','mentality','goalkeeping'}
class RealCatalog:
    def __init__(self,ratings,history):
        self.db=sqlite3.connect(Path(ratings).resolve().as_uri()+'?mode=ro',uri=True)
        self.db.create_function('fd_nation',1,normalize_nation,deterministic=True)
        self.db.execute('ATTACH DATABASE ? AS history',(Path(history).resolve().as_uri()+'?mode=ro',))
    def cards(self,season,club=None):
        sql="""WITH membership AS (
        SELECT person_id,club_id,season,
        CASE WHEN count(DISTINCT CASE WHEN c.level IN (1,2) AND c.country NOT IN ('AFR','ASI','EUR','SAM','WLD') THEN s.competition END)=1
             THEN min(CASE WHEN c.level IN (1,2) AND c.country NOT IN ('AFR','ASI','EUR','SAM','WLD') THEN s.competition END) END league,
        CASE WHEN count(DISTINCT fd_nation(nationality))=1 THEN min(fd_nation(nationality)) END nation,
        count(DISTINCT fd_nation(nationality)) nation_count
        FROM history.squads s JOIN history.competitions c ON c.code=s.competition
        WHERE season=? GROUP BY person_id,club_id,season)
        SELECT v.id,v.person_id,v.club_id,v.position,v.overall,v.confidence,p.name,
        m.league,m.nation,m.nation_count,a.attribute,a.value
        FROM versions v JOIN history.people p ON p.id=v.person_id
        JOIN attributes a ON a.version_id=v.id
        LEFT JOIN membership m ON m.person_id=v.person_id AND m.club_id=v.club_id AND m.season=v.season
        WHERE v.season=?"""
        args=[season,season]
        if club is not None:sql+=' AND v.club_id=?';args.append(club)
        cards={}
        for vid,pid,cid,pos,ovr,confidence,name,league,nation,nation_count,key,value in self.db.execute(sql,args):
            c=cards.setdefault(vid,dict(id=vid,person_id=pid,club=cid,position=pos,ovr=ovr,confidence=confidence,name=name,league=league,nation=nation,nation_source='season_roster' if nation else ('conflicting' if nation_count else 'missing'),attributes={},styles={}))
            c['attributes'][key]=value
        # Only fill absent evidence, never override conflicting current records.
        # A prior-season record is a provisional chemistry label, not proof of current nationality.
        if len(season)==7 and season[:4].isdigit() and season[4]=='/':
            year=int(season[:4])
            previous=[f"{y}/{(y+1)%100:02d}" for y in (year-1,year-2)]
            prior=dict(self.db.execute("""SELECT person_id,min(fd_nation(nationality))
                FROM history.squads WHERE season IN (?,?)
                GROUP BY person_id HAVING count(DISTINCT fd_nation(nationality))=1""",previous))
            for card in cards.values():
                if card['nation_source']=='missing' and card['person_id'] in prior:
                    card['nation']=prior[card['person_id']]
                    card['nation_source']='prior_two_seasons'
        if self.db.execute("SELECT 1 FROM sqlite_master WHERE name='version_playstyles' AND type='table'").fetchone():
            for vid,style,level,evidence in self.db.execute('SELECT version_id,style_id,level,evidence FROM version_playstyles WHERE approved=1'):
                if vid in cards:
                    cards[vid]['styles'][style]=level
                    cards[vid].setdefault('style_provenance',{})[style]=json.loads(evidence)
        return [c for c in cards.values() if set(c['attributes'])==ATTR]
    def team(self,club,season,tactics):
        if not isinstance(tactics,Tactics):raise ValueError('explicit tactics required')
        cards=sorted(self.cards(season,club),key=lambda c:(-c['ovr'],c['id']))
        used=set();players=[]
        for role in FORMATIONS[tactics.formation]:
            c=next((c for c in cards if c['position']==role and c['person_id'] not in used),None)
            if c is None:raise ValueError('incomplete positional roster')
            used.add(c['person_id'])
            players.append(Player(c['id'],role,c['attributes'],c['styles']))
        row=self.db.execute('SELECT title FROM history.clubs WHERE id=?',(club,)).fetchone()
        if not row:raise ValueError('club')
        return Team(row[0],players,tactics)
    def close(self):self.db.close()

