"""Small approved FD special pool with checked identities and explicit sources.

Ratings and traits are original game balance. Sources substantiate the identity,
position, era or award; they do not purport to measure the numerical attributes.
"""
import json
import sqlite3
from pathlib import Path
from ratings import ATTR, estimate_target
from playstyles import STYLES

def build(root, season_candidates):
    root=Path(root)
    data=json.loads((root/'special_evidence.json').read_text(encoding='utf-8'))
    if not data['rating_method'].startswith('FD original'):
        raise ValueError('special rating method')
    catalog=sqlite3.connect((root/'fd.sqlite').resolve().as_uri()+'?mode=ro',uri=True)
    ratings=sqlite3.connect((root/'fd_ratings.sqlite').resolve().as_uri()+'?mode=ro',uri=True)
    history=sqlite3.connect((root/'fd_history.sqlite').resolve().as_uri()+'?mode=ro',uri=True)
    candidates={(c['person_id'],c['season'],c['club']):c for c in season_candidates}
    known_styles={row[0]:row[4] for row in STYLES}
    cards=[]
    try:
        for entry in data['icons']:
            identity=catalog.execute('SELECT name,birth_date FROM people WHERE id=?',(entry['person_id'],)).fetchone()
            if identity!=(entry.get('catalog_name',entry['name']),entry['birth_date']):
                raise ValueError('icon identity mismatch: '+entry['person_id'])
            ovr,values=estimate_target(entry['position'],entry['target_ovr'])
            if ovr!=entry['target_ovr']: raise ValueError('icon OVR not reproducible')
            # Futbin-style Icon card: no year on the card. Entries with
            # display_era carry it instead of the internal reference era;
            # entries without it (the 6 original icons) keep their era.
            display_era=entry.get('display_era',entry['era'])
            cards.append(dict(id='icon:'+entry['person_id'],person_id=entry['person_id'],name=entry['name'],
                era=display_era,season=display_era,club=None,league=None,nation=entry['nation'],
                position=entry['position'],ovr=ovr,attributes=dict(zip(ATTR,values)),
                styles=entry['styles'],kind='icon',approved=True,facecard=None,
                evidence=entry['source'],rating_status='simulation_estimate'))
        for entry in data['seasons']:
            candidate=candidates.get((entry['person_id'],entry['season'],entry['club']))
            if not candidate or candidate['name']!=entry['name'] or candidate['award_rank']!=entry['award_rank']:
                raise ValueError('historical candidate mismatch: '+entry['person_id'])
            name=history.execute('SELECT name FROM people WHERE id=?',(entry['person_id'],)).fetchone()
            if name!=(entry['name'],): raise ValueError('historical identity mismatch')
            values=dict(ratings.execute('SELECT attribute,value FROM attributes WHERE version_id=?',(candidate['source_version_id'],)))
            if set(values)!=set(ATTR): raise ValueError('historical attributes missing')
            cards.append(dict(id=entry['kind']+':'+candidate['source_version_id'],
                source_version_id=candidate['source_version_id'],person_id=entry['person_id'],
                name=entry['name'],era=entry['season'],season=entry['season'],club=entry['club'],
                league=None,nation=None,position=candidate['position'],ovr=candidate['ovr'],
                attributes=values,styles={},kind=entry['kind'],approved=True,facecard=None,
                evidence=entry['source'],award_rank=entry['award_rank'],rating_status='simulation_estimate'))
    finally:
        catalog.close();ratings.close();history.close()
    if len({c['id'] for c in cards})!=len(cards): raise ValueError('duplicate specials')
    for card in cards:
        if not card['evidence'].startswith(('https://www.fifa.com/','https://publications.fifa.com/','https://www.uefa.com/')):
            raise ValueError('invalid special source')
        for style in card['styles']:
            if style not in known_styles or (card['position']=='GK')!=(known_styles[style]=='GK'):
                raise ValueError('invalid special trait')
    return cards
