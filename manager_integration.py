"""Desktop/build-time integration harness; not a Python runtime for Android."""
import json
from pathlib import Path
from real_catalog import RealCatalog
from manager_session import ManagerSession
from manager_match import ManagerMatches
from match import Tactics

def run(ratings, history, save, season, club, output):
    catalog = RealCatalog(ratings, history)
    session = None
    try:
        cards = catalog.cards(season)
        # Explicit technical test coach, not an asserted real coach profile.
        coach = {'id':'test-coach','tactics':{'formation':'4-4-2'}}
        session = ManagerSession(save, cards, seed=17)
        matches = ManagerMatches(session, [coach], [])
        if not session.inventory():
            session.manager.starter(coach['id'], '4-4-2')
            matches.squad.save([r[0] for r in session.inventory()])
        opponent = catalog.team(club, season, Tactics())
        result = matches.play('integration-001', opponent, seed=19)
        payload = {'schema':1,'season':season,'opponent':opponent.name,
                   'coins':session.manager.balance(),'result':result,
                   'provisional':True,'catalog_count':len(cards)}
        Path(output).write_text(json.dumps(payload, ensure_ascii=False), encoding='utf-8')
        return payload
    finally:
        if session: session.close()
        catalog.close()

if __name__ == '__main__':
    import argparse
    p=argparse.ArgumentParser()
    for name in ('ratings','history','save','season','club','output'):
        p.add_argument(name)
    a=p.parse_args()
    print(json.dumps(run(**vars(a)),ensure_ascii=False))
