"""Export a compact, attributed, offline Godot catalog from the SQLite sources."""
import argparse
import json
from pathlib import Path
from real_catalog import RealCatalog

def export(ratings, history, season, output, performance=None, profiles=None, manifest="sources.json"):
    catalog = RealCatalog(ratings, history)
    try:
        cards = sorted(catalog.cards(season), key=lambda c: c['id'])
        if not cards:
            raise ValueError('empty season')
        if performance:
            from performance_ratings import apply
            apply(cards, season, performance)
        if profiles:
            from player_profiles import apply_profiles
            apply_profiles(cards, profiles, manifest)
        from season_metadata import add_metadata, award_prior
        metadata = add_metadata(cards, history, ratings, season)
        award_prior(cards, ratings, season)
        payload = {'schema': 1, 'season': season, 'provisional': True, 'cards': cards, **metadata}
        Path(output).write_text(json.dumps(payload, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
        return len(cards)
    finally:
        catalog.close()

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    for name in ('ratings', 'history', 'season', 'output'):
        p.add_argument(name)
    p.add_argument('--performance')
    p.add_argument('--profiles')
    p.add_argument('--manifest', default='sources.json')
    print(export(**vars(p.parse_args())))
