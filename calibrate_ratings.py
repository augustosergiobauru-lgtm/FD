"""FD step 3: calibrate OVR with FC 26 and PlayStyles with FC 27.

The FD catalog base (OpenFootball/Reep) is NOT replaced. FC 26/FC 27 are
only used to calibrate the overall and to add PlayStyles where there is a
safe unique match on (normalized name, normalized club, broad position),
with nationality as a tie-breaker when several candidates share the key.
Without a safe match, the version is left untouched and listed in the
report as pending.

- OVR: from FC 26 (Hugging Face Kishohar/footballIQ, ea_fc26_players.csv,
  overallRating). The 8 attributes are recomputed with the existing
  ratings.estimate_target(pos, ovr) formula, and versions.method records
  the calibration. Special cards (method != FD-v0.2) are never touched.
- PlayStyles: from FC 27 first (Kaggle dahipoomjj/ea-fc-27, includes
  PlayStyles and FC IQ), FC 26 as fallback. Only clear semantic EA -> FD
  mappings are used (EA_TO_FD); unmapped styles are listed, not guessed.
  Level: PlayStyle+ -> 3, base PlayStyle -> 2. Styles are inserted with
  approved=1 so RealCatalog.cards() picks them up, with evidence citing
  the dataset, FC id, EA style and the FD match.
- Source files are pinned in fc_sources.json (URL + sha256) and are
  downloaded by fetch.py into raw/; this script never downloads.
"""
import sqlite3, pathlib, csv, json, unicodedata, re, zipfile, io, sys
ROOT=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from nation_codes import normalize_code
import ratings

BROAD={'GK':'GK','CB':'DF','LCB':'DF','RCB':'DF','LB':'DF','RB':'DF','LWB':'DF','RWB':'DF',
 'CDM':'MF','CM':'MF','CAM':'MF','LM':'MF','RM':'MF','LW':'FW','RW':'FW','ST':'FW','CF':'FW'}
# EA PlayStyle -> FD style id (only clear semantic matches; see playstyles.py).
EA_TO_FD={
 'Finesse Shot':'curve','Power Shot':'distance','Low Driven Shot':'clinical','Low Driven':'clinical',
 'Chip Shot':'curve','First Touch':'first_touch','Technical':'dribbler','Rapid':'sprint',
 'Quick Step':'burst','Trickster':'improvise','Long Ball Pass':'switch','Long Ball':'switch',
 'Tiki Taka':'short_pass','Incisive Pass':'vision','Whipped Pass':'cross','Intercept':'intercept',
 'Bruiser':'strength','Block':'wall','Jockey':'mark','Anticipate':'anticipate','Relentless':'engine',
 'Aerial Fortress':'aerial','Acrobatic':'volley','Gamechanger':'comeback','Inventive':'vision',
 'Press Proven':'calm','Precision Header':'header','Dead Ball':'specialist',
 'Sweeper Keeper':'sweeper','Far Reach':'reach','Cross Claimer':'claim','Deflector':'reflex',
 'Rush Out':'sweeper','1v1 Close Down':'sweeper'}
GK_STYLES={'sweeper','reach','claim','reflex','distribution'}

def norm_name(s):
    if not s: return ''
    s=unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode('ascii')
    return re.sub(r'[^a-z ]','',s.lower()).strip()
STOP={'fc','ac','afc','cf','cfc','acf','sc','ssc','asd','calcio','club','deportivo','sporting',
 'olympique','borussia','real','us','as','ss','cd','ud','ca','rc','ec','de','aj'}
ALIASES={'internazionale':'inter','inter milan':'inter','ac milan':'milan',
 'fc barcelona':'barcelona','paris saint-germain':'psg','paris st germain':'psg',
 'tottenham hotspur':'tottenham','wolverhampton wanderers':'wolves',
 'brighton and hove albion':'brighton','manchester united':'man utd',
 'manchester city':'man city','nottingham forest':'nottm forest',
 'borussia dortmund':'dortmund','borussia monchengladbach':'gladbach',
 'eintracht frankfurt':'frankfurt','rb leipzig':'leipzig','bayer leverkusen':'leverkusen',
 'sporting cp':'sporting','sl benfica':'benfica','fc porto':'porto',
 'atletico madrid':'atletico','athletic club':'athletic','athletic bilbao':'athletic','real betis':'betis',
 'real sociedad':'sociedad','sevilla fc':'sevilla','valencia cf':'valencia',
 'villarreal cf':'villarreal','getafe cf':'getafe','celta vigo':'celta',
 'espanyol':'espanyol','osasuna':'osasuna','alaves':'alaves','las palmas':'las palmas',
 'mallorca':'mallorca','rayo vallecano':'rayo','girona fc':'girona',
 'leganes':'leganes','valladolid':'valladolid','sao paulo':'sao paulo',
 'atletico mineiro':'atletico mg','vasco da gama':'vasco','internacional':'internacional'}
def norm_club(s):
    if not s: return ''
    t=unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode('ascii').lower()
    t=t.replace('.','')  # 'F.C.' -> 'FC', so the token is removed below
    t=re.sub(r'[^a-z0-9 ]',' ',t)
    t=' '.join(t.split())
    if t in ALIASES: return ALIASES[t]
    toks=[x for x in t.split() if x not in STOP and not x.isdigit()]
    t=' '.join(toks)
    return ALIASES.get(t,t)

def split_styles(s):
    return [x.strip() for x in (s or '').split(',') if x.strip()]

def load_fc26(path):
    out=[]
    with open(path,encoding='utf-8') as f:
        for r in csv.DictReader(f):
            names={norm_name(r['commonName']),norm_name(r['firstName']+' '+r['lastName'])}
            names.discard('')
            out.append({'id':r['id'],'names':names,'club':norm_club(r['team']),
                'pos':BROAD.get((r['position'] or '').strip()),
                'ovr':int(r['overallRating']),'nat':normalize_code(r['nationality']),
                'base':split_styles(r['playStyles']),'plus':[x.rstrip('+') for x in split_styles(r['playStylesPlus'])]})
    return out
def load_fc27(path):
    out=[]
    with open(path,encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            pos=(r['positions'] or '').split(',')[0].strip()
            out.append({'id':r['eaId'],'names':{norm_name(r['player_name']),norm_name(r['full_name'])},
                'club':norm_club(r['club']),'pos':BROAD.get(pos),
                'ovr':int(r['overall']),'nat':normalize_code(r['nation']),
                'base':split_styles(r['playstyles_base']),'plus':split_styles(r['playstyles_plus'])})
    return out

def match(fd, rows):
    """Unique match on (name, club, broad position); nationality breaks ties."""
    cand=[r for r in rows if r['pos']==fd['pos'] and r['club']==fd['club'] and (fd['names'] & r['names'])]
    if len(cand)==1: return cand[0]
    if len(cand)>1 and fd.get('nat'):
        nat=[r for r in cand if r['nat']==fd['nat']]
        if len(nat)==1: return nat[0]
    return None

def main():
    db=sqlite3.connect(ROOT/'fd_ratings.sqlite')
    db.execute('ATTACH DATABASE ? AS history',(str(ROOT/'fd_history.sqlite'),))
    db.execute('ATTACH DATABASE ? AS base',(str(ROOT/'fd.sqlite'),))
    db.execute("""CREATE TABLE IF NOT EXISTS version_calibration(
        version_id TEXT PRIMARY KEY, source TEXT, fc_id TEXT, fc_overall INTEGER,
        fd_overall INTEGER, old_overall INTEGER, fc_name TEXT, fc_club TEXT,
        match_key TEXT, ovr_changed INTEGER)""")
    # Recreate if an earlier failed run left a table with the wrong shape.
    cols={r[1]:r[2] for r in db.execute('PRAGMA table_info(version_calibration)')}
    if cols.get('version_id')!='TEXT' or 'old_overall' not in cols:
        db.execute('DROP TABLE version_calibration')
        db.execute("""CREATE TABLE version_calibration(
            version_id TEXT PRIMARY KEY, source TEXT, fc_id TEXT, fc_overall INTEGER,
            fd_overall INTEGER, old_overall INTEGER, fc_name TEXT, fc_club TEXT,
            match_key TEXT, ovr_changed INTEGER)""")
    sources=json.loads((ROOT/'fc_sources.json').read_text(encoding='utf-8'))
    fc26=load_fc26(ROOT/sources['fc26']['file'])
    fc27=load_fc27(ROOT/sources['fc27']['file'])
    # FD style beneficiary lookup
    bene={row[0]:row[1] for row in db.execute('SELECT id,beneficiary FROM playstyles')}
    report={'fc26_rows':len(fc26),'fc27_rows':len(fc27),'versions_total':0,
        'ovr_matched':0,'ovr_changed':0,'ovr_unchanged':0,'ovr_ambiguous':0,'ovr_unmatched':0,
        'styles_from_fc27':0,'styles_from_fc26_fallback':0,'styles_inserted':0,
        'styles_skipped_unmapped':{},'styles_skipped_position':0,'styles_versions':0,
        'pending_ovr_75plus':[],'ambiguous_names':[]}
    versions=list(db.execute("""SELECT v.id,v.person_id,v.club_id,v.position,v.overall,
        p.name,c.title,s.nationality FROM versions v
        JOIN history.people p ON p.id=v.person_id JOIN history.clubs c ON c.id=v.club_id
        LEFT JOIN history.squads s ON s.person_id=v.person_id AND s.club_id=v.club_id AND s.season=v.season
        WHERE v.season='2026/27' AND v.method='FD-v0.2'"""))
    report['versions_total']=len(versions)
    for vid,pid,club,pos,ovr,name,title,nat in versions:
        fd={'names':{norm_name(name)},'club':norm_club(title),'pos':pos,'nat':normalize_code(nat) if nat else None}
        m26=match(fd,fc26); m27=match(fd,fc27)
        # OVR from FC26 only
        if m26:
            report['ovr_matched']+=1
            changed=1 if m26['ovr']!=ovr else 0
            new_ovr=ovr
            if changed:
                new_ovr,values=ratings.estimate_target(pos,m26['ovr'])
                db.execute('UPDATE versions SET overall=?,method=? WHERE id=?',(new_ovr,'FC26-calibrated',vid))
                for a,v in zip(ratings.ATTR,values):
                    db.execute('UPDATE attributes SET value=? WHERE version_id=? AND attribute=?',(v,vid,a))
                report['ovr_changed']+=1
            else: report['ovr_unchanged']+=1
            db.execute('INSERT OR REPLACE INTO version_calibration VALUES (?,?,?,?,?,?,?,?,?,?)',
                (vid,'FC26',m26['id'],m26['ovr'],new_ovr,ovr,None,m26['club'],'name+club+position',changed))
        else:
            # distinguish ambiguous (several candidates) from no candidate
            cand=[r for r in fc26 if r['pos']==pos and r['club']==fd['club'] and (fd['names'] & r['names'])]
            if len(cand)>1: report['ovr_ambiguous']+=1; report['ambiguous_names'].append((pid,name,title))
            else: report['ovr_unmatched']+=1
            if ovr>=75: report['pending_ovr_75plus'].append((pid,name,title,pos,ovr))
        # PlayStyles: FC27 first, FC26 fallback
        src=None; style_rows=[]
        if m27: src='FC27'; style_rows=[(s,3) for s in m27['plus']]+[(s,2) for s in m27['base']]
        elif m26: src='FC26'; style_rows=[(s,3) for s in m26['plus']]+[(s,2) for s in m26['base']]
        if src:
            m=m27 or m26
            if src=='FC27': report['styles_from_fc27']+=1
            else: report['styles_from_fc26_fallback']+=1
            seen={}
            for ea,level in style_rows:
                fd_style=EA_TO_FD.get(ea)
                if not fd_style:
                    report['styles_skipped_unmapped'][ea]=report['styles_skipped_unmapped'].get(ea,0)+1; continue
                if (fd_style in GK_STYLES) != (pos=='GK'):
                    report['styles_skipped_position']+=1; continue
                seen[fd_style]=max(seen.get(fd_style,0),level)
            if seen:
                report['styles_versions']+=1
                for style_id,level in seen.items():
                    ev=json.dumps({'source':src,'fc_id':m['id'],'ea_style':[k for k,v in EA_TO_FD.items() if v==style_id][0],'fd_style':style_id,'level':level,'match':'name+club+position'},ensure_ascii=False)
                    db.execute('INSERT OR IGNORE INTO version_playstyles VALUES (?,?,?,?,1)',(vid,style_id,level,ev))
                    report['styles_inserted']+=db.execute('SELECT changes()').fetchone()[0]
    deltas=[r[0]-r[1] for r in db.execute('SELECT fc_overall,old_overall FROM version_calibration')]
    if deltas:
        import statistics
        report['ovr_delta_fc26_minus_fd']={'mean':round(statistics.mean(deltas),2),'median':statistics.median(deltas),'min':min(deltas),'max':max(deltas)}
    db.commit(); db.close()
    (ROOT/'calibration_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k not in ('pending_ovr_75plus','ambiguous_names')},ensure_ascii=False,indent=2))
    print('pending_ovr_75plus:',len(report['pending_ovr_75plus']),'ambiguous:',len(report['ambiguous_names']))
if __name__=='__main__': main()
