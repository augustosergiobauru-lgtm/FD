"""Tiny, explicitly reviewed FD mappings from public EA attribute examples.

These are FD gameplay traits, not a copy of EA's PlayStyle assignments.
"""
import json
from pathlib import Path
from playstyles import STYLES

def apply(cards, file):
    data=json.loads(Path(file).read_text(encoding='utf-8'))
    if data['status']!='editorial_FD_mapping_from_public_EA_FC27_attribute' or not data['source'].startswith('https://www.ea.com/'):
        raise ValueError('unreviewed style source')
    available={item[0]:item[4] for item in STYLES}
    index={(c['person_id'],c['club']):c for c in cards}
    seen=set()
    for entry in data['entries']:
        key=(entry['person_id'],entry['club'],entry['style'])
        card=index.get(key[:2])
        if key in seen or card is None or card['name']!=entry['name'] or card['position']!=entry['position']:
            raise ValueError('duplicate or unmatched style identity')
        if entry['style'] not in available or (card['position']=='GK')!=(available[entry['style']]=='GK'):
            raise ValueError('style incompatible with position')
        if entry['level']!=1 or not entry['observed'].strip():
            raise ValueError('unsupported style evidence')
        seen.add(key)
        card['styles'][entry['style']]=1
        card.setdefault('style_provenance',{})[entry['style']]={
            'source':data['source'],'observed':entry['observed'],
            'method':'FD editorial inference from EA FC27 attribute, not EA PlayStyle'}
    return len(seen)
