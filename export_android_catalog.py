"""Export a compact, attributed, offline Godot catalog from the SQLite sources."""
import argparse
import json
from pathlib import Path
from real_catalog import RealCatalog

def export(ratings, history, season, output):
    catalog = RealCatalog(ratings, history)
    try:
        cards = sorted(catalog.cards(season), key=lambda c: c['id'])
        if not cards:
            raise ValueError('empty season')
        payload = {'schema': 1, 'season': season, 'provisional': True, 'cards': cards}
        Path(output).write_text(json.dumps(payload, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
        return len(cards)
    finally:
        catalog.close()

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    for name in ('ratings', 'history', 'season', 'output'):
        p.add_argument(name)
    print(export(**vars(p.parse_args())))
