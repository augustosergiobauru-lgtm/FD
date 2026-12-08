"""Prepare review-only historical cards from existing seasonal award evidence."""
import argparse
import json
import sqlite3
from pathlib import Path

def candidates(ratings, history):
    with sqlite3.connect(Path(ratings).resolve().as_uri()+'?mode=ro',uri=True) as db:
        db.execute('ATTACH DATABASE ? AS history',(Path(history).resolve().as_uri()+'?mode=ro',))
        rows=db.execute("""
            SELECT v.id,v.person_id,p.name,v.club_id,v.season,v.position,v.overall,v.award_rank
            FROM versions v JOIN history.people p ON p.id=v.person_id
            WHERE v.confidence='award_supported' AND v.award_rank BETWEEN 1 AND 30
            AND v.overall>=85
            ORDER BY v.person_id,v.season,v.club_id
        """).fetchall()
    groups={}
    for vid,pid,name,club,season,pos,ovr,rank in rows:
        groups.setdefault((pid,season),[]).append({
            'source_version_id':vid,'person_id':pid,'name':name,'club':club,
            'season':season,'position':pos,'ovr':ovr,'award_rank':rank})
    result=[]
    for (pid,season),items in groups.items():
        if len(items)!=1:
            continue # multiple club versions require manual selection
        item=items[0]
        result.append(dict(item,id='historical:'+item['source_version_id'],
            kind='historical',approved=False,facecard=None,
            evidence={'source':'OpenFootballBase-Data / Wikipedia contributors',
                      'license':'CC BY-SA 4.0','award':'Ballon d’Or',
                      'rank':item['award_rank'],'season':season},
            review_status='pending_identity_art_and_rating'))
    return result

def export(ratings, history, output):
    cards=candidates(ratings,history)
    Path(output).write_text(json.dumps({'schema':1,'review_only':True,'cards':cards},
        ensure_ascii=False,indent=2),encoding='utf-8')
    return len(cards)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('ratings','history','output'): p.add_argument(name)
    print(export(**vars(p.parse_args())))
