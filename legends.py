"""Curated historical cards. No invented ratings or automatic publication."""
import json
def init(db):
    db.execute("""CREATE TABLE IF NOT EXISTS legend_card(
      id TEXT PRIMARY KEY, person_id TEXT NOT NULL, era TEXT NOT NULL,
      kind TEXT NOT NULL CHECK(kind IN ('icon','hero','historical')),
      club TEXT, position TEXT NOT NULL CHECK(position IN ('GK','DF','MF','FW')),
      ovr INTEGER NOT NULL CHECK(ovr BETWEEN 1 AND 99),
      attributes TEXT NOT NULL, playstyles TEXT NOT NULL,
      evidence TEXT NOT NULL, facecard TEXT,
      approved INTEGER NOT NULL DEFAULT 0 CHECK(approved IN (0,1)),
      UNIQUE(person_id,era,kind),
      CHECK(approved=0 OR (facecard IS NOT NULL AND length(trim(facecard))>0))
    )""")
    db.commit()

def register(db,card):
    attrs=card['attributes']
    keys={'pace','finishing','passing','dribbling','defending','physical','mentality','goalkeeping'}
    if set(attrs)!=keys or any(type(v)!=int or not 1<=v<=99 for v in attrs.values()): raise ValueError('attributes')
    styles=card['playstyles']
    if not isinstance(styles,dict) or any(type(v)!=int or not 1<=v<=3 for v in styles.values()): raise ValueError('playstyles')
    if not str(card['evidence']).strip() or not str(card['era']).strip(): raise ValueError('evidence and era required')
    with db:
        db.execute('INSERT INTO legend_card VALUES(?,?,?,?,?,?,?,?,?,?,?,0)',(
          card['id'],card['person_id'],card['era'],card['kind'],card.get('club'),
          card['position'],card['ovr'],json.dumps(attrs),json.dumps(styles),
          card['evidence'],card.get('facecard')))

def approved_pool(db,kind=None,min_ovr=1):
    rows=db.execute('SELECT id,person_id,era,kind,club,position,ovr,attributes,playstyles,facecard FROM legend_card WHERE approved=1 AND ovr>=? AND (? IS NULL OR kind=?)',(min_ovr,kind,kind))
    keys=('id','person_id','era','kind','club','position','ovr','attributes','playstyles','facecard')
    return [dict(zip(keys,(*r[:7],json.loads(r[7]),json.loads(r[8]),r[9]))) for r in rows]
