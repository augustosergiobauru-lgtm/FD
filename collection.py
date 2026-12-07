"""Offline collection queries; no destructive duplicate handling."""
from collections import Counter
class Collection:
    def __init__(self,manager):
        self.db=manager.db
        self.catalog={str(c['id']):c for c in manager.catalog}
        self.db.execute("CREATE TABLE IF NOT EXISTS card_favorite(owned_id INTEGER PRIMARY KEY REFERENCES owned_card(id) ON DELETE CASCADE)")
        self.db.commit()
    def players(self,search='',position=None,rarity=None,club=None,nation=None,min_ovr=1,duplicates=False,favorites=False):
        from manager import rarity as standard_rarity
        rows=self.db.execute('SELECT o.id,o.version_id,o.first_owner,EXISTS(SELECT 1 FROM card_favorite f WHERE f.owned_id=o.id) FROM owned_card o').fetchall()
        counts=Counter(str(r[1]) for r in rows)
        result=[]
        for oid,vid,first,favorite in rows:
            c=self.catalog.get(str(vid))
            if c is None:continue
            r=c.get('kind') or c.get('rarity') or standard_rarity(c['ovr'])
            if search.casefold() not in str(c.get('name','')).casefold():continue
            if position and c['position']!=position:continue
            if rarity and r!=rarity:continue
            if club and c.get('club')!=club:continue
            if nation and c.get('nation')!=nation:continue
            if c['ovr']<min_ovr or duplicates and counts[str(vid)]<2 or favorites and not favorite:continue
            result.append(dict(c,owned_id=oid,first_owner=bool(first),favorite=bool(favorite),copies=counts[str(vid)],rarity=r))
        return sorted(result,key=lambda c:(-c['ovr'],str(c.get('name','')).casefold(),c['owned_id']))
    def favorite(self,owned_id,value=True):
        with self.db:
            if not self.db.execute('SELECT 1 FROM owned_card WHERE id=?',(owned_id,)).fetchone():raise ValueError('not owned')
            if value:self.db.execute('INSERT OR IGNORE INTO card_favorite VALUES(?)',(owned_id,))
            else:self.db.execute('DELETE FROM card_favorite WHERE owned_id=?',(owned_id,))
    def summary(self):
        rows=self.db.execute('SELECT version_id FROM owned_card').fetchall()
        counts=Counter(str(r[0]) for r in rows)
        return dict(total=len(rows),unique_versions=len(counts),extra_copies=sum(n-1 for n in counts.values()),unresolved=sum(n for k,n in counts.items() if k not in self.catalog))
