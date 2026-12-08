"""FD step 3: calibrate OVR with FC 26 and PlayStyles with FC 27.

The FD catalog base (OpenFootball/Reep) is NOT replaced. FC 26/FC 27 are
only used to calibrate the overall and to add PlayStyles where there is a
safe unique match on (normalized name, normalized club, broad position),
with nationality as a tie-breaker when several candidates share the key.
Without a safe match, the version is left untouched and listed in the
report as pending.

Calibration round 2 (same script, 2026-12-08): club aliases + fallback.
- CLUB_CANON (152 aliases) canonicalises club names that differ between
  FD and EA (e.g. "SC Corinthians Paulista" -> "Corinthians",
  EA fake names "Lombardia"/"Latium"/"Milano"/"Bergamo" -> Inter/Lazio/
  Milan/Atalanta); norm_club() also strips parentheticals and maps
  utd->united, munchen->munich. clubs_equal() accepts token-subset
  matches only for distinctive tokens. Aliases were derived empirically
  (>=3 full-name agreements per club pair); transfer clusters and
  degenerate targets were excluded. See CALIBRATION.md.
- Fallback (match_fallback): when the club does not match, a UNIQUE
  full-name (name, broad position) candidate is accepted only if the
  nationality agrees when both are known and the birth year agrees when
  both are known (FD birth year from the Reep base, FC 26 from its
  birthdate). Single-token names never enter the fallback. The match key
  recorded is 'name+position+nationality+DOB (club differs)'.
- Limitation found in round 2: FC 26/27 contain NO Brazilian Serie A
  club at all, so Corinthians (and Santos, Gremio, etc.) cannot be
  calibrated from these sources; only players found at other clubs via
  the fallback were calibrated. See CALIBRATION.md.

Calibration round 3 (same script, 2026-12-08): position-compatible
matching. The round-2 audit found the Olise case: Michael Olise (FD
2026/27, Bayern, FW, OVR 75) never matched FC 26 because FC lists him
as MF (RM) with OVR 86 — the (name, broad position) index key missed
him. Wingers and wing-backs routinely sit on the MF/FW and DF/MF
borders, so match_idx() now tries compatible broad positions
(DF<->MF, MF<->FW; GK only GK) when the exact position finds no unique
club-equal match, and match_fallback() now searches all positions
(still requiring a UNIQUE full name plus nationality and birth-year
agreement when known). OVR comes only from FC 26; position is never
used to invent a rating, only to find the same person.

Calibration round 4 (same script, 2026-12-08): eFootball base cards.
FC 26/27 have no Brasileirao, J-League or several other leagues, so
13,626 versions were still FD-v0.2. The eFootball database (Konami)
does have the Brasileirao, so its STANDARD base cards (never POTM /
special / event cards, which carry inflated OVR 90-93) are used as a
second calibration source, pinned in raw/efootball_base.csv (418 rows,
14 Brasileirao clubs, collected 2026-12-08 from efootballdb.com team
pages; see fc_sources.json). Only versions still FD-v0.2 are touched;
FC26-calibrated versions are never overwritten — where both sources
cover the same player, the disagreement is listed in the report
(`efootball_divergences`) for review, not applied. The eFootball OVR
scale differs from FC/FD, so it is converted with the trimmed OLS fit
on players present in both bases (n=56, FC26 = -21.78 + 1.329*eFoot,
R2=0.815, MAE 1.50, max|res| 3.2; fit range efoot 71-85, so values
below 71 are extrapolation) and clamped to [48, 94] (94 = award-boost
cap). The converted OVR is the target passed to
ratings.estimate_target(); version_calibration records source
'eFootball', fc_id 'efootballdb-team-<id>', fc_overall = converted
OVR, and match_key with the raw base OVR in parentheses. Matching is
name+club+position with the same compatible-position rule, plus two
narrow tiers for short FD names (see match_efootball): a single-token
FD name matches only when its token is the first token of exactly ONE
eFootball player at that club (FD 'Gabriel' -> 'Gabriel Paulista';
FD 'Andre' is rejected at Corinthians because Ramalho, Carrillo and
Luis share the token), and a full FD name matches a single-token
eFootball name only on the unique last token at that club. No
PlayStyles come from eFootball. Six Brasileirao clubs could NOT be
used: Palmeiras, Cruzeiro, Botafogo, Coritiba, Internacional and RB
Bragantino serve stale efootballdb snapshots (crawled 2026-11-16/17,
OVRs ~10 below the fresh scale — re-fetch returns the same cached
copy), and Remo's eFootball squad is fictional (fake names such as
'Batatinha Delfim'), so no real player can match. pesdb.net Standard
cards are the documented fallback for the stale clubs (player-by-player
lookups, not done in this round). pesmaster team pages were NOT used:
their OVRs run ~3-4 above efootballdb base for the same players.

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
# Club canonicalisation (FD normalised name -> FC normalised name).
# Evidence: >=3 full-name players agreeing on (name, broad position) in the
# step-3 audit (see /tmp/alias_analysis.py, run 2026-12-08), plus well-known
# EA fake names (Inter=Lombardia, Lazio=Latium, Milan=Milano,
# Atalanta=Bergamo) and EA abbreviations (Spurs, LAFC, OL, OM, AGF...).
# EXCLUDED on purpose: transfer clusters with no shared token
# ('atlanta united' -> 'river plate', 'sudtirol' -> 'juve stabia'),
# and degenerate targets ('gijon' -> 'r', 'la coruna' -> '').
# NOTE: 'bayern munich' / 'newcastle united' / 'sheffield united' are NOT
# here: the utd->united and munchen->munich token replacements below
# already canonicalise both sides.
CLUB_CANON={
 'aik fotboll':'aik','al ahli saudi':'al ahli','al hilal sfc':'al hilal',
 'al ittihad jeddah':'al ittihad','alaves':'d alaves','albacete balompie':'albacete bp',
 'argentinos juniors':'argentinos jrs','arges pitesti':'arges','asc otelul galati':'otelul galati',
 'atletico belgrano':'belgrano','atletico bucaramanga':'bucaramanga','atletico huracan':'huracan',
 'atletico independiente':'independiente','atletico lanus':'lanus','atletico nacional':'atl nacional',
 'atletico platense':'platense','atletico river plate':'river plate','atletico sarmiento':'sarmiento',
 'atletico tigre':'tigre','atletico velez sarsfield':'velez sarsfield','az alkmaar':'az',
 'beijing guoan':'beijing','besiktas jk':'besiktas','bohemian':'bohemians','bolton wanderers':'bolton',
 'brighton hove albion':'brighton','brugge kv':'brugge','central coast mariners':'central coast',
 'central cordoba santiago del estero':'central cordoba','cercle brugge ksv':'cercle brugge',
 'charlton athletic':'charlton ath','chengdu rongcheng':'chengdu','citta di palermo':'palermo',
 'cs universitatea craiova':'univ craiova','daejeon hana citizen':'daejeon hana',
 'defensa y justicia':'defensa','dinamo bucuresti':'dinamo','djurgardens if fotboll':'djurgardens if',
 'eintracht braunschweig':'braunschweig','estrela da amadora':'estrela amadora',
 'estudiantes la plata':'estudiantes','excelsior rotterdam':'excelsior','fcv farul constanta':'farul constanta',
 'fenerbahce sk football':'fenerbahce','fk csikszereda miercurea ciuc':'fk csikszereda',
 'galatasaray sk football':'galatasaray','gaziantep fk':'gaziantep','gd estoril praia':'estoril praia',
 'genclerbirligi sk':'genclerbirligi','gimnasia y esgrima la plata':'gimnasia','gladbach':'m gladbach',
 'gnk dinamo zagreb':'dinamo zagreb','goztepe sk':'goztepe','grasshopper zurich':'gc zurich',
 'hammarby fotboll':'hammarby if','hnk hajduk split':'hajduk split','if brommapojkarna':'brommapojkarna',
 'ik sirius fotboll':'ik sirius','independiente del valle':'idv','independiente rivadavia':'ind rivadavia',
 'instituto atletico central cordoba':'instituto','inter':'lombardia','ipswich town':'ipswich',
 'istanbul basaksehir fk':'basaksehir','jagiellonia biaystok':'jagiellonia','jeonbuk hyundai motors':'jeonbuk hyundai',
 'kansas city':'kc','kasmpasa sk':'kasmpasa','kfum kameratene oslo':'kfum kameratene','ks cracovia':'cracovia',
 'lazio':'latium','le havre':'havre','legia warsaw':'legia warszawa','lille osc':'losc lille',
 'melbourne victory':'melb victory','milan':'milano','montpellier hsc':'montpellier',
 'nacional football':'nacional','nancy':'nancy lorraine','new england revolution':'new england',
 'new york red bulls':'red bulls','newell s old boys':'newell s','norwich city':'norwich',
 'nottm forest':'nott m forest','odense boldklub':'odense bk','oud heverlee leuven':'oh leuven',
 'oviedo':'r oviedo','paris saint germain':'paris sg','petrolul ploiesti':'petrolul',
 'philadelphia union':'philadelphia','preston north end':'preston','psv eindhoven':'psv',
 'qingdao west coast':'qingdao w coast','queens park rangers':'qpr','racing avellaneda':'racing',
 'racing montevideo':'racing','racing santander':'r racing','racing strasbourg alsace':'strasbourg',
 'rakow czestochowa':'rakow','rapid bucuresti':'rapid','red bull salzburg':'rb salzburg',
 'rheindorf altach':'scr altach','riestra':'dep riestra','royal charleroi':'sp charleroi',
 'royale union saint gilloise':'r union st g','san jose earthquakes':'sj earthquakes',
 'san lorenzo almagro':'san lorenzo','sandefjord fotball':'sandefjord','sarpsborg ff':'sarpsborg',
 'seattle sounders':'sounders','shenzhen peng city':'sz peng city','sk rapid wien':'sk rapid',
 'sk slavia prague':'slavia praha','snderjyske fodbold':'snderjyske','sparta prague':'sparta praha',
 'spvgg greuther furth':'furth','st patrick s athletic':'st pats','sv ried':'sv oberbank ried',
 'sv zulte waregem':'zulte waregem','talleres cordoba':'talleres','tianjin jinmen tiger':'tianjin jmt',
 'troyes':'estac troyes','uc sampdoria':'sampdoria','union santa fe':'union',
 'universidad catolica':'uni catolica','universidad catolica ecuador':'u catolica',
 'universidad chile':'u chile','universitario deportes':'universitario','universitatea cluj':'univ cluj',
 'valladolid':'r valladolid','vancouver whitecaps':'whitecaps','virtus entella':'entella',
 'wellington phoenix':'well phoenix','west bromwich albion':'west brom','west ham united':'west ham',
 'western sydney wanderers':'ws wanderers','zhejiang professional':'zhejiang pro',
 # EA nicknames / abbreviations (verified by >=5 agreeing players each):
 'tottenham':'spurs','los angeles':'lafc','lyonnais':'ol','atalanta bc':'bergamo',
 'aarhus gymnastikforening':'agf','copenhagen':'kbenhavn','marseille':'om',
 'stade lavallois':'laval mfc','helsingin jalkapalloklubi':'hjk helsinki',
 'heart of midlothian':'hearts','hamarkameratene':'hamkam fotball','sint truidense vv':'stvv',
 'corinthians paulista':'corinthians'}
TOKEN_REPLACE={'utd':'united','munchen':'munich'}
GENERIC_CLUB_TOKENS={'rapid','union','city','united','athletic','sporting','real','atletico',
 'deportivo','racing','estudiantes','universidad','club','fc','america','atletico'}
def norm_club(s):
    if not s: return ''
    t=unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode('ascii').lower()
    t=re.sub(r'\([^)]*\)',' ',t)  # '(football)', '(Chile)', '(Jeddah)' ...
    t=t.replace('.','')
    t=re.sub(r'[^a-z0-9 ]',' ',t)
    t=' '.join(t.split())
    if t in ALIASES:
        # ALIASES result is already canonical (e.g. 'sporting cp' -> 'sporting');
        # apply only token replacements (utd->united) and the club-alias
        # table (e.g. 'inter' -> 'lombardia'), never the STOP filter.
        a=' '.join(TOKEN_REPLACE.get(x,x) for x in ALIASES[t].split())
        return CLUB_CANON.get(a,a)
    toks=[TOKEN_REPLACE.get(x,x) for x in t.split() if x not in STOP and not x.isdigit()]
    if not toks:
        # Never return '' for a real name (e.g. bare 'Sporting' is all STOP words).
        toks=[TOKEN_REPLACE.get(x,x) for x in t.split() if not x.isdigit()]
    t=' '.join(toks)
    t=ALIASES.get(t,t)
    return CLUB_CANON.get(t,t)
def clubs_equal(a,b):
    """Club names are the same club? Exact, canon (already applied in
    norm_club), or one token set containing the other (abbreviations such
    as 'brighton' for 'Brighton & Hove Albion'). Single-token subsets only
    count for distinctive tokens, so generic 'rapid'/'union' never merge
    two different clubs."""
    if not a or not b: return False
    if a==b: return True
    ta=set(a.split()); tb=set(b.split())
    small, big = (ta,tb) if len(ta)<=len(tb) else (tb,ta)
    if small and small <= big:
        if len(small)>=2: return True
        tok=next(iter(small))
        if len(tok)>=5 and tok not in GENERIC_CLUB_TOKENS: return True
    return False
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
def split_styles(s):
    return [x.strip() for x in (s or '').split(',') if x.strip()]

def fc_birth_year(s):
    m=re.search(r'(\d{4})',s or '')
    return int(m.group(1)) if m else None

def load_fc26(path):
    out=[]
    with open(path,encoding='utf-8') as f:
        for r in csv.DictReader(f):
            names={norm_name(r['commonName']),norm_name(r['firstName']+' '+r['lastName'])}
            names.discard('')
            out.append({'id':r['id'],'names':names,'club':norm_club(r['team']),
                'pos':BROAD.get((r['position'] or '').strip()),
                'ovr':int(r['overallRating']),'nat':normalize_code(r['nationality']),
                'birth_year':fc_birth_year(r.get('birthdate')),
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

def build_index(rows):
    """(normalised name, broad position) -> FC rows. Matching then looks up
    only the handful of players sharing the name, instead of scanning the
    whole FC file per FD version."""
    import collections
    idx=collections.defaultdict(list)
    for r in rows:
        for n in r['names']:
            if n:
                idx[(n,r['pos'])].append(r)
    return idx

def match_idx(fd, idx):
    """Unique match on (name, broad position) + compatible club (exact,
    canon or token-subset); nationality breaks ties. Returns None unless
    exactly one candidate survives. Round 3: if the exact broad position
    finds no unique club-equal match, compatible positions are tried
    (DF<->MF, MF<->FW; GK only GK) — FC lists wingers as MF and FD as FW
    (e.g. Olise), so position must not block finding the same person."""
    cand=[]
    for n in fd['names']:
        cand.extend(idx.get((n,fd['pos']),[]))
    # de-duplicate by FC id (a row can appear under several names)
    seen={}
    for r in cand:
        seen[r['id']]=r
    cand=list(seen.values())
    cand=[r for r in cand if clubs_equal(fd['club'],r['club'])]
    if len(cand)==1: return cand[0]
    if len(cand)>1 and fd.get('nat'):
        nat=[r for r in cand if r['nat']==fd['nat']]
        if len(nat)==1: return nat[0]
    # Round 3: compatible positions (same club, same person, other side
    # of a winger/wing-back border).
    compat=COMPAT_POSITIONS.get(fd['pos'],{fd['pos']})-{fd['pos']}
    cand2=[]
    for n in fd['names']:
        for p in compat:
            cand2.extend(idx.get((n,p),[]))
    seen2={}
    for r in cand2:
        seen2[r['id']]=r
    cand2=[r for r in seen2.values() if clubs_equal(fd['club'],r['club'])]
    if len(cand2)==1: return cand2[0]
    if len(cand2)>1 and fd.get('nat'):
        nat=[r for r in cand2 if r['nat']==fd['nat']]
        if len(nat)==1: return nat[0]
    return None

# Broad positions that can describe the same player on either side of a
# positional border (wing-backs DF/MF, wingers and attacking mids MF/FW).
# GK never crosses: a goalkeeper is never an outfield match.
COMPAT_POSITIONS={'GK':{'GK'},'DF':{'DF','MF'},'MF':{'DF','MF','FW'},'FW':{'MF','FW'}}

def match(fd, rows):
    """Backwards-compatible slow path (kept for tests/scripts that call it
    directly): build the index and delegate."""
    return match_idx(fd, build_index(rows))

def match_fallback(fd, idx):
    """Fallback when the club does not match: the same person at another
    club (transfer, or a stale FD squad). Only accepts a UNIQUE full-name
    (name, broad position) candidate whose nationality agrees when both are
    known and whose birth year agrees when both are known (FD birth year
    comes from the Reep base, FC26 from its birthdate). Single-token names
    are never accepted here: 'Gabriel' at two clubs is not one person.
    Returns (row, key) or (None, None). Round 3: the name lookup now
    spans all broad positions, not just the FD one — the fallback is
    for a player at another club, and his FC primary position may sit
    on the other side of a border (e.g. winger MF vs FW)."""
    if len(fd['names'])==1 and len(next(iter(fd['names'])).split())<2:
        return None, None
    cand=[]
    for n in fd['names']:
        for p in ('GK','DF','MF','FW'):
            cand.extend(idx.get((n,p),[]))
    cand=list({r['id']:r for r in cand}.values())
    if len(cand)!=1: return None, None
    r=cand[0]
    if fd.get('nat') and r.get('nat') and fd['nat']!=r['nat']: return None, None
    fd_year=fd.get('birth_year')
    fc_year=r.get('birth_year')
    if fd_year and fc_year and fd_year!=fc_year: return None, None
    key='name+nationality+DOB (club/position differ)'
    return r, key

# eFootball (Konami) base cards — calibration round 4 (see docstring).
EFOOT_BROAD={'GK':'GK','CB':'DF','RB':'DF','LB':'DF','DMF':'MF','CMF':'MF','AMF':'MF',
 'RMF':'MF','LMF':'MF','RWF':'FW','LWF':'FW','SS':'FW','CF':'FW'}
# Trimmed OLS on players present in both bases (n=56): FC26 = -21.78 +
# 1.329*eFoot (R2=0.815, MAE 1.50, max|res| 3.2; fit range efoot 71-85).
EFOOT_A=-21.78
EFOOT_B=1.329
def efoot_to_fd(ovr):
    return max(48,min(94,round(EFOOT_A+EFOOT_B*ovr)))
def load_efootball(path):
    out=[]
    with open(path,encoding='utf-8') as f:
        for r in csv.DictReader(f):
            nm=norm_name(r['player_name'])
            out.append({'id':'efootballdb-team-'+r['efootballdb_team_id'],
                'names':{nm},'first':nm.split()[0] if nm else '',
                'last':nm.split()[-1] if nm else '',
                'club':norm_club(r['club_fd']),'pos':EFOOT_BROAD.get((r['position'] or '').strip()),
                'ovr':int(r['efoot_ovr']),'team_id':r['efootballdb_team_id'],
                'url':r['source_url'],
                'nat':normalize_code(r['nationality']) if r.get('nationality') else None})
    return out
def build_efoot_index(rows):
    import collections
    idx=collections.defaultdict(list)       # (name, broad pos) -> rows
    first=collections.defaultdict(list)     # (club, first token) -> rows
    single=collections.defaultdict(list)    # (club, single token) -> rows
    for r in rows:
        for n in r['names']:
            if n: idx[(n,r['pos'])].append(r)
        if r['club'] and r['first']: first[(r['club'],r['first'])].append(r)
        if len(r['names'])==1 and len(next(iter(r['names'])).split())==1:
            single[(r['club'],next(iter(r['names'])))].append(r)
    return idx,first,single
def match_efootball(fd, indexes):
    """Safe eFootball match. Tier 1: exact normalized name + club +
    broad/compatible position, unique. Tier 2 (FD name is a single token):
    that token is the first token of exactly ONE eFootball player at the
    same club, with compatible position (e.g. FD 'Gabriel' -> eFootball
    'Gabriel Paulista'; rejected when the token is shared, e.g. FD 'Andre'
    at Corinthians: Ramalho, Carrillo and Luis). Tier 3 (FD full name,
    eFootball single-token name): the FD last token equals exactly ONE
    single-token eFootball player at the same club, with compatible
    position (e.g. FD 'Guilherme Arana' -> eFootball 'Arana'). Nationality
    narrows ties when both sides know it and agree, never invents a
    match. The CSV clubs are the exact FD titles, so the (club, token)
    buckets use the same norm_club() as the FD side. Returns (row, key)
    or (None, None)."""
    idx,first,single=indexes
    def _pos_ok(p):
        return p==fd['pos'] or p in COMPAT_POSITIONS.get(fd['pos'],{fd['pos']})
    def _unique(cands):
        seen={}
        for r in cands: seen[id(r)]=r
        cands=[r for r in seen.values() if clubs_equal(fd['club'],r['club'])]
        if fd.get('nat'):
            nat=[r for r in cands if r.get('nat') and r['nat']==fd['nat']]
            if len(nat)==1: return nat[0]
            if nat: cands=nat
        if len(cands)==1: return cands[0]
        return None
    def _cands_for(positions):
        out=[]
        for n in fd['names']:
            for p in positions:
                out.extend(idx.get((n,p),[]))
        return out
    m=_unique(_cands_for([fd['pos']]))
    if m: return m,'name+club+position (eFootball base)'
    m=_unique(_cands_for(sorted(COMPAT_POSITIONS.get(fd['pos'],{fd['pos']})-{fd['pos']})))
    if m: return m,'name+club+compatible_position (eFootball base)'
    fd_names=list(fd['names'])
    if len(fd_names)==1:
        toks=fd_names[0].split()
        if len(toks)==1:
            # Tier 2: single-token FD name, unique first token at the club.
            cands=[r for r in first.get((fd['club'],toks[0]),[]) if _pos_ok(r['pos'])]
            if len(cands)==1:
                m=cands[0]
                if not (fd.get('nat') and m.get('nat') and fd['nat']!=m['nat']):
                    return m,'first-name+club+position (eFootball base; FD single-token name)'
            return None, None
        # Tier 3: FD full name, eFootball single-token name = FD last token.
        cands=[r for r in single.get((fd['club'],toks[-1]),[]) if _pos_ok(r['pos'])]
        if len(cands)==1:
            m=cands[0]
            if not (fd.get('nat') and m.get('nat') and fd['nat']!=m['nat']):
                return m,'last-name+club+position (eFootball base; FD full name)'
    return None, None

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
    idx26=build_index(fc26); idx27=build_index(fc27)
    # Round 4: eFootball base cards (optional — the script still runs the
    # FC rounds when the CSV is absent).
    efoot_rows=[]
    efoot_idx=({}, {}, {})
    if 'efootball' in sources:
        efoot_path=ROOT/sources['efootball']['file']
        if (ROOT/efoot_path).exists():
            efoot_rows=load_efootball(ROOT/efoot_path)
            efoot_idx=build_efoot_index(efoot_rows)
    # Cumulative totals BEFORE this run (the report must stay cumulative:
    # earlier runs already calibrated 3,258 versions; this run only touches
    # versions still marked FD-v0.2).
    cal_before=db.execute('SELECT count(*) FROM version_calibration').fetchone()[0]
    try:
        styles_before=db.execute("SELECT count(*) FROM version_playstyles WHERE approved=1").fetchone()[0]
    except Exception:
        styles_before=0
    # FD style beneficiary lookup
    bene={row[0]:row[1] for row in db.execute('SELECT id,beneficiary FROM playstyles')}
    report={'fc26_rows':len(fc26),'fc27_rows':len(fc27),'versions_total':0,
        'ovr_matched':0,'ovr_changed':0,'ovr_unchanged':0,'ovr_ambiguous':0,'ovr_unmatched':0,
        'styles_from_fc27':0,'styles_from_fc26_fallback':0,'styles_inserted':0,
        'styles_skipped_unmapped':{},'styles_skipped_position':0,'styles_versions':0,
        'pending_ovr_75plus':[],'ambiguous_names':[],
        'efootball_rows':len(efoot_rows),'efootball_matched':0,'efootball_changed':0,
        'efootball_unchanged':0,'efootball_matches':[],'efootball_single_token_matches':[],
        'efootball_divergences':[],'efootball_by_club':[]}
    all_versions=list(db.execute("""SELECT v.id,v.person_id,v.club_id,v.position,v.overall,v.method,
        p.name,c.title,s.nationality,bp.birth_date FROM versions v
        JOIN history.people p ON p.id=v.person_id JOIN history.clubs c ON c.id=v.club_id
        LEFT JOIN history.squads s ON s.person_id=v.person_id AND s.club_id=v.club_id AND s.season=v.season
        LEFT JOIN base.people bp ON bp.id=v.person_id
        WHERE v.season='2026/27'"""))
    report['versions_total']=len(all_versions)
    versions=[v for v in all_versions if v[5]=='FD-v0.2']
    import collections
    pending_by_club=collections.Counter()
    efoot_by_club=collections.Counter()
    corinthians={'total':0,'calibrated_this_run':0,'still_unmatched':0,'players':[]}
    for vid,pid,club,pos,ovr,method,name,title,nat,bdate in all_versions:
        if title=='SC Corinthians Paulista':
            corinthians['total']+=1
            corinthians['players'].append(name)
    report['ovr_fallback_matches']=0
    report['ovr_fallback_dob_verified']=0
    report['fallback_sample']=[]
    for vid,pid,club,pos,ovr,method,name,title,nat,bdate in versions:
        fd_year=int(bdate[:4]) if bdate and bdate[:4].isdigit() else None
        fd={'names':{norm_name(name)},'club':norm_club(title),'pos':pos,'nat':normalize_code(nat) if nat else None,'birth_year':fd_year}
        m26=match_idx(fd,idx26); m27=match_idx(fd,idx27)
        mkey='name+club+position'
        if m26 and m26['pos']!=fd['pos']:
            # Round 3: matched on a compatible position (e.g. Olise FD FW
            # vs FC MF). Record it so the provenance is honest.
            mkey='name+club+compatible_position'
        if not m26:
            fb,fbkey=match_fallback(fd,idx26)
            if fb:
                m26=fb; mkey=fbkey
                report['ovr_fallback_matches']+=1
                if fd_year and fb.get('birth_year'):
                    report['ovr_fallback_dob_verified']+=1
                if len(report['fallback_sample'])<25:
                    report['fallback_sample'].append([name,title,pos,m26['club'],m26['ovr']])
        if not m27:
            fb27,_=match_fallback(fd,idx27)
            if fb27: m27=fb27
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
                (vid,'FC26',m26['id'],m26['ovr'],new_ovr,ovr,None,m26['club'],mkey,changed))
            if title=='SC Corinthians Paulista':
                corinthians['calibrated_this_run']+=1
        else:
            # Round 4: eFootball base cards, only for versions FC 26/27
            # could not match. Converted OVR (never the raw base OVR) is
            # the target; FC-calibrated versions never reach this branch.
            m_ef,ef_key=match_efootball(fd,efoot_idx)
            if m_ef:
                converted=efoot_to_fd(m_ef['ovr'])
                report['efootball_matched']+=1
                efoot_by_club[title]+=1
                changed=1 if converted!=ovr else 0
                new_ovr=ovr
                if changed:
                    new_ovr,values=ratings.estimate_target(pos,converted)
                    db.execute('UPDATE versions SET overall=?,method=? WHERE id=?',(new_ovr,'eFootball-calibrated',vid))
                    for a,v in zip(ratings.ATTR,values):
                        db.execute('UPDATE attributes SET value=? WHERE version_id=? AND attribute=?',(v,vid,a))
                    report['efootball_changed']+=1
                else: report['efootball_unchanged']+=1
                db.execute('INSERT OR REPLACE INTO version_calibration VALUES (?,?,?,?,?,?,?,?,?,?)',
                    (vid,'eFootball','efootballdb-team-'+m_ef['team_id'],converted,new_ovr,ovr,None,m_ef['club'],ef_key+' (base %d)'%m_ef['ovr'],changed))
                if title=='SC Corinthians Paulista':
                    corinthians['calibrated_this_run']+=1
                if len(report['efootball_matches'])<400:
                    report['efootball_matches'].append([name,title,pos,ovr,new_ovr,m_ef['ovr'],ef_key])
                if ef_key.startswith('first-name') or ef_key.startswith('last-name'):
                    report['efootball_single_token_matches'].append([name,title,pos,ovr,new_ovr,m_ef['ovr'],ef_key])
            else:
                # distinguish ambiguous (several candidates) from no candidate
                cand=[]
                for n in fd['names']:
                    cand.extend(idx26.get((n,pos),[]))
                cand=[r for r in {r['id']:r for r in cand}.values() if clubs_equal(fd['club'],r['club'])]
                if len(cand)>1: report['ovr_ambiguous']+=1; report['ambiguous_names'].append((pid,name,title))
                else: report['ovr_unmatched']+=1
                pending_by_club[title]+=1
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
                    ev=json.dumps({'source':src,'fc_id':m['id'],'ea_style':[k for k,v in EA_TO_FD.items() if v==style_id][0],'fd_style':style_id,'level':level,'match':mkey},ensure_ascii=False)
                    db.execute('INSERT OR IGNORE INTO version_playstyles VALUES (?,?,?,?,1)',(vid,style_id,level,ev))
                    report['styles_inserted']+=db.execute('SELECT changes()').fetchone()[0]
    # Recompute pending >=75 from the DB (cumulative, after this run).
    report['pending_ovr_75plus']=[list(r) for r in db.execute("""SELECT v.person_id,p.name,c.title,v.position,v.overall
        FROM versions v JOIN history.people p ON p.id=v.person_id JOIN history.clubs c ON c.id=v.club_id
        WHERE v.season='2026/27' AND v.method='FD-v0.2' AND v.overall>=75""")]
    report['pending_by_club']=[[t,n] for t,n in pending_by_club.most_common(30)]
    report['efootball_by_club']=[[t,n] for t,n in efoot_by_club.most_common()]
    # FC-vs-eFootball divergences (audit only, never overwritten): versions
    # already FC26-calibrated at a club the eFootball CSV also covers.
    # Same name+club match as the calibration; a different converted OVR
    # is reported for review, the FC value stays. This also covers the
    # versions whose FC OVR equalled the FD simulation (method still
    # FD-v0.2, but a version_calibration row exists) — e.g. Kaio Cesar,
    # Alan Lescano, Julian Millan and Andre Luis.
    if efoot_rows:
        for _vid,_pid,_club,_pos,_ovr,_method,_name,_title in db.execute("""SELECT v.id,v.person_id,v.club_id,v.position,v.overall,v.method,p.name,c.title FROM versions v
            JOIN history.people p ON p.id=v.person_id JOIN history.clubs c ON c.id=v.club_id
            WHERE v.season='2026/27' AND EXISTS (SELECT 1 FROM version_calibration vc2 WHERE vc2.version_id=v.id AND vc2.source='FC26')"""):
            _fd={'names':{norm_name(_name)},'club':norm_club(_title),'pos':_pos,'nat':None,'birth_year':None}
            _m,_k=match_efootball(_fd,efoot_idx)
            if _m:
                _conv=efoot_to_fd(_m['ovr'])
                if _conv!=_ovr:
                    report['efootball_divergences'].append([_name,_title,_pos,_ovr,_conv,_m['ovr'],_k])
    # still_unmatched: Corinthians versions still FD-v0.2 after this run
    corinthians['still_unmatched']=db.execute("""SELECT count(*) FROM versions v JOIN history.clubs c ON c.id=v.club_id
        WHERE v.season='2026/27' AND c.title='SC Corinthians Paulista' AND v.method='FD-v0.2'""").fetchone()[0]
    report['corinthians']=corinthians
    # Cumulative totals (all runs).
    cal_after=db.execute('SELECT count(*) FROM version_calibration').fetchone()[0]
    try:
        styles_after=db.execute("SELECT count(*) FROM version_playstyles WHERE approved=1").fetchone()[0]
    except Exception:
        styles_after=styles_before+report['styles_inserted']
    report['cumulative']={'ovr_matched_total':cal_after,
        'ovr_matched_before_this_run':cal_before,
        'ovr_matched_this_run':report['ovr_matched'],
        'ovr_changed_this_run':report['ovr_changed'],
        'approved_playstyle_links_total':styles_after,
        'approved_playstyle_links_before_this_run':styles_before,
        'styles_inserted_this_run':report['styles_inserted'],
        'efootball_matched_total':db.execute("SELECT count(*) FROM version_calibration WHERE source='eFootball'").fetchone()[0],
        'fc26_matched_total':db.execute("SELECT count(*) FROM version_calibration WHERE source='FC26'").fetchone()[0],
        'efootball_matched_this_run':report['efootball_matched'],
        'efootball_changed_this_run':report['efootball_changed'],
        'still_fd_v02':db.execute("SELECT count(*) FROM versions WHERE season='2026/27' AND method='FD-v0.2'").fetchone()[0]}
    report['club_aliases_applied']=sorted(CLUB_CANON.items())
    deltas=[r[0]-r[1] for r in db.execute("SELECT fc_overall,old_overall FROM version_calibration WHERE source='FC26'")]
    if deltas:
        import statistics
        report['ovr_delta_fc26_minus_fd']={'mean':round(statistics.mean(deltas),2),'median':statistics.median(deltas),'min':min(deltas),'max':max(deltas)}
    deltas_ef=[r[0]-r[1] for r in db.execute("SELECT fc_overall,old_overall FROM version_calibration WHERE source='eFootball'")]
    if deltas_ef:
        import statistics
        report['ovr_delta_efootball_minus_fd']={'mean':round(statistics.mean(deltas_ef),2),'median':statistics.median(deltas_ef),'min':min(deltas_ef),'max':max(deltas_ef)}
    db.commit(); db.close()
    (ROOT/'calibration_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k not in ('pending_ovr_75plus','ambiguous_names','club_aliases_applied','pending_by_club','efootball_matches','efootball_single_token_matches','efootball_divergences','efootball_by_club')},ensure_ascii=False,indent=2))
    print('pending_ovr_75plus:',len(report['pending_ovr_75plus']),'ambiguous:',len(report['ambiguous_names']))
    print('pending_by_club top10:', report['pending_by_club'][:10])
    print('efootball_by_club:', report['efootball_by_club'])
    print('efootball_single_token_matches:', report['efootball_single_token_matches'])
    print('efootball_divergences:', report['efootball_divergences'])
    print('corinthians:', corinthians)
if __name__=='__main__': main()
