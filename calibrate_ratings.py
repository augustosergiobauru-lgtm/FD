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

Calibration round 5 (same script, 2026-12-08): J-League + the six
stale-Brasileirao clubs, via pesdb.net Standard base cards.
- J-League (20 clubs): pesdb team pages / club slices are the single
  collection source (pesdb = eFootball base cards, same scale as
  efootballdb base +/-1-2, Standard only; rules R1-R5 in CALIBRATION.md),
  because efootballdb snippets are truncated/unindexed for several
  clubs and full-page fetches fail. efootballdb rows already collected
  (Kashiwa 16533, Kashima 16530, Vissel 16542, Kawasaki 163, Urawa 147,
  Sanfrecce 159) still fill gaps. Coritiba got a FRESH efootballdb team
  page (id=1931, crawled 10 days ago) with real names — recorded in
  raw/efootball_base.csv, not pesdb. Palmeiras/Cruzeiro/Botafogo/
  Internacional/Bragantino got player-by-player pesdb Standard rows
  (player pages, crawls 94-262d); the old fake-name snapshots are NOT
  used and fake names are never mapped to real players by inference.
  Botafogo and Coritiba (pesdb) surfaced no usable Standard OVRs in
  search snippets — they stay pending. Remo stays 0: its eFootball
  squad is fictional in BOTH efootballdb and pesdb (fake names, OVR
  55-57 filler); see CALIBRATION.md for the proposed alternative.
- Formula: the round-4 conversion is KEPT for round 5. Forward
  identity-verified validation on the 21 FC26-vs-eFootball overlap
  pairs (n=21, MAE 3.38, bias -3.19, max|res| 10) does not reproduce
  the round-4 fit (n=56, MAE 1.50) and shows NO extra low-end
  degradation (bias -3.33 below eFoot 71 vs -3.13 in range), so
  refitting on n=21 would be fragile and break consistency with
  round 4's 250 calibrations. Flagged in CALIBRATION.md: a future
  larger identity-verified refit may shift eFootball-derived OVRs
  down ~3.
- Matcher extensions (match_short_source, shared by eFootball and
  pesdb): (a) 1-letter initials are stripped from source names and a
  reversed 2-token alias is added for efootballdb surname-first names
  ('Koga Taiyo' <-> 'Taiyo Koga'); (b) initial-expansion: a source
  name starting with a 1-letter initial matches an FD name whose
  first token starts with that letter and whose remaining tokens are
  equal ('J. Reshaun Sumiyoshi' -> FD 'Jelani Reshaun Sumiyoshi'),
  guarded by FD-side uniqueness of (club, rest, initial); (c) Tier 4
  first-token match: an FD full name whose FIRST token equals a
  single-token source name at the same club, unique, compatible
  position, guarded by FD-side uniqueness of (club, first token)
  ('Sota' -> FD 'Sota Miura'); (d) Tier 5 suffix match: an FD full
  name equal to the last tokens of a longer source name, unique at
  the club ('Andres Hurtado' -> 'Jose Andres Hurtado'), guarded by
  FD-side uniqueness of (club, suffix). Tiers 3/4/5 are cross-checked:
  if they point at different rows the match is ambiguous and rejected.
  pesdb names are western order, so no reversed alias is added there.
- pesdb is tried only when eFootball finds no match, never overwrites
  FC26-calibrated versions, and never double-counts. Its divergence
  audit (pesdb_divergences) is separate from efootball_divergences.
  Vissel Kobe legacy duplicate efootballdb id=158 (stale, higher OVRs)
  is never used; only the fresh id=16542 is recorded.
- Liga MX (394), Segunda (283), Primeira Liga (247), K League 1
  (225) and Saudi (223) pending were NOT collected in this round;
  the method (pesdb team-page query + rules R1-R5 + this matcher)
  is documented so the next round can apply it mechanically.
Calibration round 7 (same script, 2026-12-08): FC27 base items (Rare)
for OVR. The Kaggle FC27 file was already in raw/ but only used for
PlayStyles; it does contain Liga MX and other clubs missing from the FC26
file (Tigres 18, Cruz Azul 18, América 35...). Only rarity 'Rare' rows
are used for OVR — special items (Base Icon/Hero, TOTW, Future Stars,
POTM, Ones to Watch) carry inflated OVRs. Validated on 4,206
identity-verified FC26 overlaps: FC27-FC26 mean +0.88, median 0, MAE
1.83, 75.2% within 2, so the OVR is used directly (no shift), clamped
to [48, 94]. Matching is club (match_idx, compatible positions) then
the name fallback, both with an age-window guard (FC27 ages are Oct
2026: FD birth year must be 2026-age or 2026-age-1). Tried after
FC26/eFootball/pesdb and before FC25 (newer, same EA scale, no drift
correction needed). Never overwrites an earlier source.
- PlayStyles: from FC 27 first (Kaggle dahipoomjj/ea-fc-27, includes
  PlayStyles and FC IQ), FC 26 as fallback. Only clear semantic EA -> FD
  mappings are used (EA_TO_FD); unmapped styles are listed, not guessed.
  Level: PlayStyle+ -> 3, base PlayStyle -> 2. Styles are inserted with
  approved=1 so RealCatalog.cards() picks them up, with evidence citing
  the dataset, FC id, EA style and the FD match.
- Source files are pinned in fc_sources.json (URL + sha256) and are
  downloaded by fetch.py into raw/; this script never downloads.
Calibration round 15 (same script, 2026-12-08): PES 2021 base cards.
The last tier, tried only after FC25, for the versions no newer source
could evidence (1,324 after the league/club cuts). raw/pesdb2021_base.csv
is a curated allow-list of 41 adjudicated rows (not a bulk crawl):
player_name is the FD name, club_fd the FD 2026/27 club, pes_name/pes_team
the name/club as in PES 2021, person_id the FD identity key. The OVR is
used DIRECTLY, clamped to [48, 94], with no scale conversion: on 43
identity-verified PES2021 x FC26 pairs the mean bias (FC26 - PES2021) is
+0.56, MAE of direct use 4.88, vs 6.60 for the eFootball conversion and
4.38 for the OLS fit — the PES 2021 scale is already the EA scale.
Sources: pesdb.net PES 2021 section and pesmaster.com CONSOLE team/player
pages (Mobile pages are never primary: ratings differ by up to +-5);
lowest non-special OVR per player; Standard/base cards only. Identity was
verified per row (name + DOB year + nationality + compatible position);
the tier additionally requires the row's person_id to equal the FD
person_id before applying, so the allow-list cannot match anyone else.
Anachronism: a 2021 OVR is 2021 evidence, not a 2026/27 OVR — rows
excluded when the player changed level a lot since 2021 (see
CALIBRATION.md round 15 and fc_sources.json 'pesdb2021'). method is
'PES2021-calibrated', source 'PES2021', fc_id 'pesdb2021-team-<club-slug>'.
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
    # Hyphens join name parts ('Byeon Jun-soo', 'Al-Dawsari'): split them,
    # otherwise 'jun-soo' collapses to 'junsoo' and never matches 'jun soo'.
    s=s.lower().replace('-',' ')
    return re.sub(r'[^a-z ]','',s).strip()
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
 'lazio':'latium','le havre':'havre','legia warsaw':'legia warszawa','lille osc':'losc lille','la coruna':'deportivo','rc deportivo':'deportivo',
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
 'corinthians paulista':'corinthians',
 # Round 16 (2026-12-09): verified same-club short forms. Each was checked
 # against the FC files: the FC club's rows are the FD club's players
 # (name+DOB+position agree, e.g. Danilo Soares at 'austria' is Austria
 # Lustenau; Ngadeu/Cimpanu at 'chongqing' are Chongqing Tonglianglong;
 # Lajami/Farhan at 'al diriyah' are Diriyah; Ignacio Pais at 'banfield'
 # is Banfield; Yimmi Chara at 'junior' is Atletico Junior). NOT added
 # on purpose (different clubs that clubs_equal would merge): 'brugge'
 # vs 'cercle brugge', 'dinamo' (Bucuresti) vs 'dinamo zagreb',
 # 'dundee' vs 'dundee united', 'santos' vs 'santos laguna', 'nacional'
 # (Madeira) vs 'atl nacional'/'nacional potosi', 'paris sg' vs 'paris',
 # 'bayern munich' vs 'munich' (TSV 1860), 'sociedad b' vs 'sociedad',
 # 'gc zurich' vs 'zurich' (Grasshopper vs FC Zurich).
 'botafogo fr':'botafogo','esporte clube bahia':'bahia',
 'esporte clube vitoria':'vitoria','galatasaray sk':'galatasaray',
 'fenerbahce sk':'fenerbahce','atletico banfield':'banfield',
 'atletico junior':'junior','tigres uanl':'tigres','pumas unam':'pumas',
 'sepsi osk sfantu gheorghe':'sepsi osk',
 'chongqing tonglianglong':'chongqing','diriyah':'al diriyah',
 'austria lustenau':'austria'}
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
    # Round 13: the alias table hands back 'man utd' for Manchester
    # United, but the first branch above already maps utd->united, so
    # without this the two spellings normalised differently ('man utd'
    # vs 'man united') and no Man Utd player ever matched on club.
    t=' '.join(TOKEN_REPLACE.get(x,x) for x in t.split())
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
            try:
                age=int(r['age'])
            except (TypeError,ValueError):
                age=None
            out.append({'id':r['eaId'],'names':{norm_name(r['player_name']),norm_name(r['full_name'])},
                'club':norm_club(r['club']),'pos':BROAD.get(pos),
                'ovr':int(r['overall']),'nat':normalize_code(r['nation']),
                'base':split_styles(r['playstyles_base']),'plus':split_styles(r['playstyles_plus']),
                'rarity':r.get('rarity'),'age':age})
    return out
def load_fc27_rare(path):
    """FC27 base items only (rarity 'Rare'): special items (Base Icon/Hero,
    TOTW, Future Stars, POTM, Ones to Watch...) carry inflated OVRs and are
    never used for calibration. Round 7."""
    return [r for r in load_fc27(path) if r.get('rarity')=='Rare']
def fc27_age_ok(fd_birth_year, fc27_age):
    """FC27 ages are as of the FUT.GG snapshot (2026-10-24)."""
    if fd_birth_year is None or fc27_age is None:
        return True
    return fd_birth_year in (2026-fc27_age-1,2026-fc27_age)

# FC27 full database — calibration round 11 (see docstring / CALIBRATION.md).
# Source: GitHub LakshmiKanth11/EA_FC_ANALYSIS, data/players.csv (19,789
# rows, pulled from EA's public ratings API, snapshot 2026-09-12). Men's
# only (17,849 rows); the Kaggle FC27 file (9,962 rows) is a FUT.GG subset
# of the same game, so the full file is tried AFTER the Kaggle Rare rows
# (newer snapshot) and BEFORE FC25. Same scale as FC26 (validated on
# 12,026 EA-id overlaps: FC27full-FC26 mean +0.77, median 0, MAE 1.82,
# 74.6% within 2), so the OVR is used directly, no shift, clamped to
# [48, 94]. Same guards as the Kaggle file: club match first, then the
# name fallback, both with the age window (ages as of 2026-09-12).
# version_calibration source stays 'FC27' (the audit counts it); the
# match_key carries '(FC27 full; age-checked)' so the two FC27 files
# stay distinguishable.
def load_fc27_full(path):
    import datetime
    snap = datetime.date(2026, 9, 12)
    out = []
    with open(path, encoding='utf-8') as f:
        for r in csv.DictReader(f):
            if r.get('gender') != "Men's Football":
                continue
            names = {norm_name(r.get('common_name')),
                     norm_name((r.get('first_name') or '') + ' ' + (r.get('last_name') or ''))}
            names.discard('')
            try:
                d, m, y = map(int, (r.get('birthdate') or '').split('-'))
                born = datetime.date(y, m, d)
                age = snap.year - born.year - ((snap.month, snap.day) < (born.month, born.day))
                birth_year = y
            except (ValueError, TypeError):
                age, birth_year = None, fc_birth_year(r.get('birthdate'))
            out.append({'id': r.get('player_id'), 'names': names,
                        'club': norm_club(r.get('club')),
                        'pos': BROAD.get((r.get('position') or '').strip()),
                        'ovr': int(r['overall_rating']),
                        'nat': normalize_code(r.get('nationality')),
                        'birth_year': birth_year, 'age': age})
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

# Round 16: FD history names that are a nickname / middle-name form of the
# person's full name in the FC files. Each verified as one person (same
# DOB, same position, same nationality): Mads Valentin = Mads Giersing
# Valentin Pedersen (Wikipedia: full name, Hertha BSC, ex-Augsburg);
# Nacho Sosa = Ignacio Sosa (Nacho is the Spanish nickname for Ignacio);
# Juan Quintero = Juan Fernando Quintero; Ze Carlos = Jose Carlos Reis
# Goncalves (Ze = Jose). Applied in the main loop: fd['names'] gains the
# FC form, so the existing exact-name / fallback tiers can find them.
# A wrong alias here would mis-calibrate a whole version, so this table
# only ever grows by verified cases, never by guessing.
NAME_ALIASES={
 'mads valentin': {'mads pedersen'},
 'nacho sosa': {'ignacio sosa'},
 'juan quintero': {'juan fernando quintero'},
 'ze carlos': {'jose carlos reis goncalves'},
 # Round 16 (coleta Brasil): nomes completos / apelidos verificados por
 # clube+posicao+DOB nas fontes. 'Flaco Lopez' e o apelido de Jose Manuel
 # Lopez (efootballdb Palmeiras CF 76); Luciano Rodriguez Rosales,
 # Emiliano Martinez Toranza e Matheus Bahia Santos sao os nomes completos
 # dos jogadores FD 'Luciano Rodriguez', 'Emiliano Martinez' e
 # 'Matheus Bahia' (pesdb/efootballdb, mesmo clube).
 'jose manuel lopez': {'flaco lopez'},
 'luciano rodriguez': {'luciano rodriguez rosales'},
 'emiliano martinez': {'emiliano martinez toranza'},
 'matheus bahia': {'matheus bahia santos'},
 # Round 16 (coleta Asia): apelidos / nomes completos verificados por
 # clube+posicao (Wikipedia 2026-12-09). Juanpe = Juan Pedro Jimenez
 # Melero (Gamba, n. 1996); Jonathan Junior = Jonathan Luiz Moreira Rosa
 # Junior (V-Varen, n. 1999-04-28); Marcus Indio = Marcus Vinicius
 # Ferreira Teixeira (Nagoya, n. 1998-01-24); Leandro Rocha (nome FD) =
 # Leonardo Miramar Rocha (JEF, n. 1997-05-23, Portugal — a identidade
 # base Q56043697 ja diz Leonardo); Alexandre Pisano = Alex Kouto Horio
 # Pisano (Nagoya GK, n. 2006-01-10). Park Sang-hyeok / Hwang Do-yoon
 # sao variantes de romanizacao coreana (hyuk/hyeok, yun/yoon) do mesmo
 # jogador no mesmo clube.
 'juanpe jimenez': {'juan pedro jimenez melero'},
 'jonathan junior': {'jonathan luiz moreira rosa junior'},
 'marcus indio': {'marcus vinicius ferreira teixeira'},
 'leandro rocha': {'leonardo miramar rocha'},
 'alexandre pisano': {'alex kouto horio pisano'},
 'park sang hyeok': {'park sang hyuk'},
 'hwang do yoon': {'hwang do yun'},
 # Resto (round 16, resto collection): verified via Wikidata/Wikipedia
 # 2026-12-09 — FD short/spelling-variant name -> eFootball/pesdb full name
 'carlos renteria': {'carlos enrique renteria'},        # Wikidata Q5655498
 'jonathan agudelo': {'jhonathan agudelo'},             # Wikidata Q19390374
 'stiven rodriguez': {'andres steven rodriguez'},       # Wikipedia Stiven Rodríguez
 'jhon fredy salazar': {'john fredy salazar'},          # Wikidata Q19832963
 'fabry castro': {'edwin fabricio castro barros'},      # Wikipedia Fabry (footballer)
 'luis quinones': {'luis enrique quinones'},            # Wikidata Q24062428
 'marc vidal': {'marc vicente vidal'},                  # Wikidata Q113169811
 'ton ripoll': {'ton ripoll i molera'},                 # Wikidata Q123905473
 'ramon vila': {'ramon vila rovira'},                   # Wikidata Q129578549
 'victor gidado': {'victor ntino emo gidado'},          # Wikidata Q137799254
 'jesus santiago': {'yellu santiago'},                  # Wikipedia Yellu Santiago
 # Resto run 5 (round 16): Tincho = apelido de Martin Conde Gomez
 # (DOB 2003-03-25 exata do FD, lateral-esquerdo #20 do Castellon)
 'tincho conde': {'tincho'},
}

def _name_compat(fd_toks, fc_toks):
    """Do two token lists describe the same person by name alone?
    The surname (last token) must always match. Then one of: the first
    tokens are compatible (exact, or a verified nickname such as
    ze/jose, nacho/ignacio), or the FC name is a single token equal to
    the FD surname (a common-name form such as 'Carvajal', 'Alcedo',
    'Brau'). A bare subsequence is NOT enough on its own: 'Rhuan
    Gabriel' is not Gabriel of Arsenal, and 'Robert Santos' is not
    Clarismario Santos Rodrigues — the first token must agree too."""
    if not fd_toks or not fc_toks:
        return False
    if fd_toks[-1] != fc_toks[-1]:
        return False
    if len(fc_toks) == 1:
        return True
    if len(fd_toks) == 1:
        return fd_toks[0] == fc_toks[0]
    NICK={'ze':'jose','nacho':'ignacio','jonmi':'jon','pepe':'jose',
          'kiko':'francisco','quique':'enrique','paco':'francisco',
          'manu':'manuel','dani':'daniel','alex':'alejandro',
          'gabi':'gabriel','juanmi':'juan','isma':'ismael'}
    a, b = fd_toks[0], fc_toks[0]
    return a == b or NICK.get(a) == b or NICK.get(b) == a

def match_fallback_v2(fd, rows, year_ok):
    """Round 16 cross-club fallback v2: same person at another club when
    the name is a variant (nickname, middle name dropped/added, spelling)
    that match_fallback's exact-name lookup misses. Guards, all required:
    (1) surname matches AND first token is compatible (exact, nickname,
    or subsequence) — surname-only never matches; (2) compatible broad
    position; (3) birth year agrees (year_ok, e.g. FC27 age window);
    (4) exactly ONE candidate in the whole source file after those
    filters; (5) nationality agrees when both sides know it, EXCEPT an
    exact full-name match with agreeing DOB overrides a nationality
    conflict — the FC26 file itself carries a wrong nationality for at
    least one such player (Imanol Machuca: FC26 says Malaysia, the
    player is Argentine; both the FD base and FC26 share the error,
    while the FD squads say ARG). Returns (row, key) or (None, None)."""
    fd_toks = None
    for n in fd['names']:
        if len(n.split()) >= 2:
            fd_toks = n.split()
            break
    if not fd_toks:
        return None, None
    # Without a birth year there is no DOB to verify against, and a
    # cross-club name-variant match would be a guess (e.g. 'Rhuan
    # Gabriel' is not Gabriel of Arsenal). Require the year.
    if fd.get('birth_year') is None:
        return None, None
    cands = []
    for r in rows:
        if r['pos'] != fd['pos'] and r['pos'] not in COMPAT_POSITIONS.get(fd['pos'], {fd['pos']}):
            continue
        if r.get('birth_year') is None and r.get('age') is None:
            continue
        if not year_ok(fd.get('birth_year'), r):
            continue
        for n in r['names']:
            if _name_compat(fd_toks, n.split()):
                cands.append(r)
                break
    seen = {}
    for r in cands:
        seen[r['id']] = r
    cands = list(seen.values())
    if len(cands) != 1:
        return None, None
    r = cands[0]
    exact = any(fd_toks == n.split() for n in r['names'])
    if fd.get('nat') and r.get('nat') and fd['nat'] != r['nat'] and not exact:
        return None, None
    return r, 'name-variant+DOB (club differs; round 16)'

def match_name_subseq(fd, club_rows, year_ok):
    """Subsequence tier (round 12): an FD full name (>=2 tokens) whose
    tokens are a subsequence of a source name at the SAME club, or the
    same token set in any order (Korean family/given flip, as in FC25).
    Catches players listed with middle names or suffixes the FD name
    omits ('João Carlos Teixeira' vs 'João Carlos Vilaça Teixeira',
    'Franco Romero' vs 'Franco Agustín Romero'). Round 13 also accepts
    the reverse: the source name is a subsequence of the FD name (the
    FD base kept an extra middle name the source drops, e.g. 'Noël
    Aséko Nkili' vs 'Noel Aseko', 'Adrian-Leon Barišić' vs 'Adrian
    Barisic'). Unique source player only; compatible position;
    year_ok(fd_birth_year, row) must hold. Single-token FD names never
    enter. Returns the row or None."""
    fd_toks = None
    for n in fd['names']:
        if len(n.split()) >= 2:
            fd_toks = n.split()
            break
    if not fd_toks:
        return None
    def _subseq(a, b):
        it = iter(b)
        return all(t in it for t in a)
    cands = []
    for r in club_rows:
        if r['pos'] != fd['pos'] and r['pos'] not in COMPAT_POSITIONS.get(fd['pos'], {fd['pos']}):
            continue
        if not year_ok(fd.get('birth_year'), r):
            continue
        for n in r['names']:
            toks = n.split()
            if len(toks) >= 2 and (_subseq(fd_toks, toks) or sorted(fd_toks) == sorted(toks)
                                   or _subseq(toks, fd_toks)):
                cands.append(r)
                break
    uniq = {r['id']: r for r in cands}
    if len(uniq) == 1:
        return next(iter(uniq.values()))
    return None

def _levenshtein(a, b):
    if a == b:
        return 0
    if abs(len(a) - len(b)) > 2:
        return 3
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]

# Round 13 — first-name nickname groups. Each group is one person-name
# family; the FD base uses the nickname while the source uses the full
# name, or the other way round ('Nicolás González' vs source common
# name 'Nico Gonzalez'). The two curated pairs (julian/jeff,
# ridle/bote) are not standard diminutives: they were verified by
# same club + same surname + same position + same birth year in the
# round-13 audit (Jeff Chabot = Julian Chabot, VfB Stuttgart, DF,
# b. 1998; Bote Baku = Ridle Baku, RB Leipzig, b. 1998).
NICK_GROUPS = [
    {'federico', 'fede'}, {'daniel', 'dan', 'dani', 'danny'},
    {'javier', 'javi'}, {'isaac', 'isi'}, {'benjamin', 'ben', 'benny'},
    {'alejandro', 'alex'}, {'alexander', 'alex', 'sasha'},
    {'abdessamad', 'abde'}, {'ezequiel', 'equi'},
    {'nicolas', 'nico'}, {'samuel', 'samu'}, {'timothy', 'timmy'},
    {'julian', 'jeff'}, {'ridle', 'bote'}, {'anastasios', 'tasos'},
    {'enrique', 'kike'}, {'rafael', 'rafa'}, {'sergio', 'sergi'},
    {'mohamed', 'mo'}, {'gabriel', 'gabi'}, {'benedito', 'beni'},
    {'joshua', 'josh'}, {'norberto', 'beto', 'neto'},
    {'roberto', 'beto'}, {'alberto', 'beto'}, {'manuel', 'manu'},
    {'francisco', 'paco', 'kiko'}, {'ignacio', 'nacho'},
    {'jose', 'pepe'}, {'leonardo', 'leo'}, {'joao', 'j'},
    {'mohammed', 'mo'}, {'yusuf', 'yossi'},
]

def same_nick_group(a, b):
    """Two first-name tokens for the same person? Same token, a shared
    nickname group, or one a prefix (>=4 chars) of the other
    ('abde'/'abdessamad')."""
    if not a or not b:
        return False
    if a == b:
        return True
    if len(a) >= 4 and b.startswith(a) or len(b) >= 4 and a.startswith(b):
        return True
    return any(a in g and b in g for g in NICK_GROUPS)

def _club_rows_compat(fd, club_rows, year_ok):
    """Same-club rows with a compatible position and an agreeing
    birth year/age window, de-duplicated by source id."""
    out = {}
    for r in club_rows:
        if r['pos'] != fd['pos'] and r['pos'] not in COMPAT_POSITIONS.get(fd['pos'], {fd['pos']}):
            continue
        if not year_ok(fd.get('birth_year'), r):
            continue
        out[r['id']] = r
    return list(out.values())

def match_nickname(fd, club_rows, year_ok):
    """Round 13: FD first name is a nickname (or the source's is) and
    the remaining FD tokens are a subsequence of the source name
    (either direction, middle names may differ). Same club, compatible
    position, agreeing birth year/age, unique source player only.
    Examples: 'Fede Valverde' -> 'Federico Valverde' (Real Madrid),
    'Isi Palazón' -> 'Isaac Palazón Camacho', 'Ben White' ->
    'Benjamin White', 'Álex Grimaldo' -> 'Alejandro Grimaldo García'."""
    fd_toks = None
    for n in fd['names']:
        if len(n.split()) >= 2:
            fd_toks = n.split()
            break
    if not fd_toks:
        return None
    def _subseq(a, b):
        it = iter(b)
        return all(t in it for t in a)
    cands = []
    for r in _club_rows_compat(fd, club_rows, year_ok):
        for n in r['names']:
            toks = n.split()
            if len(toks) < 2 or not same_nick_group(fd_toks[0], toks[0]):
                continue
            if (_subseq(fd_toks[1:], toks[1:]) or _subseq(toks[1:], fd_toks[1:])
                    or sorted(fd_toks[1:]) == sorted(toks[1:])):
                cands.append(r)
                break
    uniq = {r['id']: r for r in cands}
    if len(uniq) == 1:
        return next(iter(uniq.values()))
    return None

def match_spelling(fd, club_rows, year_ok):
    """Round 13: transliteration variants of the same name at the same
    club ('Yehor Yarmolyuk' vs 'Yehor Yarmoliuk', 'Heorhiy Sudakov'
    vs 'Georgiy Sudakov', 'Vasilis Barkas' vs 'Vasilios Barkas',
    'Stefán Ingi Sigurdarson' vs 'Stefan Ingi Sigurarson'). First
    tokens within edit distance 2 and surnames within 1 (or first
    tokens equal and surname within 1), compatible position, agreeing
    birth year/age, unique source player only."""
    fd_toks = None
    for n in fd['names']:
        if len(n.split()) >= 2:
            fd_toks = n.split()
            break
    if not fd_toks:
        return None
    cands = []
    for r in _club_rows_compat(fd, club_rows, year_ok):
        for n in r['names']:
            toks = n.split()
            if len(toks) < 2:
                continue
            d_first = _levenshtein(fd_toks[0], toks[0])
            d_last = _levenshtein(fd_toks[-1], toks[-1])
            if (d_first <= 2 and d_last <= 1) or (d_first == 0 and d_last <= 1):
                if fd_toks[0] != toks[0] or fd_toks[-1] != toks[-1]:
                    cands.append(r)
                    break
    uniq = {r['id']: r for r in cands}
    if len(uniq) == 1:
        return next(iter(uniq.values()))
    return None

def match_surname_dob(fd, club_rows, year_ok):
    """Round 13: same surname + same club + EXACT position + agreeing
    birth year, unique source player, while the first names differ
    ('Mbwana Samatta' vs source common name 'Ally Samatta' — full
    name Mbwana Ally Samatta; 'Aboubakar Nagida' vs 'Mahamadou
    Nagida' at Rennes, DF, b. 2005). The first-name difference is
    recorded in the match key, so the match stays auditable. The
    guards are deliberately strict, because a bare surname can
    belong to a sibling or namesake at the same club: the FD birth
    year must be known and must agree exactly with the source birth
    year when the source has one (the FC27 age window alone is not
    enough — it let 'Malek El Mala' match his brother 'Said El Mala'
    at Köln, and 'Dani Martínez' match 'Rodrigo Mendoza Martínez'
    at Atlético when the FD birth date was unknown), the position
    must match exactly (not just compatibly), and no other source
    player at the club may share the surname."""
    fd_toks = None
    for n in fd['names']:
        if len(n.split()) >= 2:
            fd_toks = n.split()
            break
    if not fd_toks or fd.get('birth_year') is None:
        return None
    cands = []
    surname_ids = set()
    for r in club_rows:
        for n in r['names']:
            toks = n.split()
            if len(toks) >= 2 and toks[-1] == fd_toks[-1]:
                surname_ids.add(r['id'])
    if len(surname_ids) != 1:
        return None
    for r in _club_rows_compat(fd, club_rows, year_ok):
        if r['pos'] != fd['pos']:
            continue
        if r.get('birth_year') is not None and r['birth_year'] != fd['birth_year']:
            continue
        for n in r['names']:
            toks = n.split()
            if len(toks) >= 2 and toks[-1] == fd_toks[-1] and toks[0] != fd_toks[0] \
                    and not same_nick_group(fd_toks[0], toks[0]):
                cands.append(r)
                break
    uniq = {r['id']: r for r in cands}
    if len(uniq) == 1:
        return next(iter(uniq.values()))
    return None

def match_single_token(fd, club_rows, year_ok, short_counters=None):
    """Round 13: the FD base lists a player by one token only
    ('Yeremay' for Yeremay Hernández Cubas, 'Haitam', 'Rafa', 'Kike',
    'Beto'). The token must equal a token of the source name, or be a
    nickname of the source first name, at the SAME club, compatible
    position, agreeing birth year/age, and the source player must be
    unique at that club for the token. The FD-side uniqueness guards
    (same counters as the eFootball/pesdb short tiers) also apply
    when given."""
    fd_tok = None
    for n in fd['names']:
        if len(n.split()) == 1:
            fd_tok = n
            break
    if not fd_tok or len(fd_tok) < 3:
        return None
    if short_counters is not None:
        fd_first_ctr = short_counters[0]
        if fd_first_ctr.get((fd['club'], fd_tok), 0) != 1:
            return None
    cands = []
    for r in _club_rows_compat(fd, club_rows, year_ok):
        for n in r['names']:
            toks = n.split()
            if fd_tok in toks or (toks and same_nick_group(fd_tok, toks[0])):
                cands.append(r)
                break
    uniq = {r['id']: r for r in cands}
    if len(uniq) == 1:
        return next(iter(uniq.values()))
    return None

def match_fc27(fd, idx27f, f27f_club_rows, idx27r, rare_club_rows):
    """Round 13 re-check matcher: FC27 full first (snapshot
    2026-09-12), then the Kaggle FC27 Rare rows (snapshot 2026-10-24).
    Same-club only (match_idx, subsequence, nickname, surname+DOB,
    spelling, single-token); no cross-club fallback — a player the
    FC27 file lists at another club is a wrong-club finding, not a
    re-calibration. Returns (row, 'FC27full'|'FC27k', match_key,
    other_file_row_or_None) or (None, None, None, None). When both files match the same player and
    their OVRs differ by >=4, the caller must prefer the full file:
    the Kaggle file has 14 corrupted Rare rows whose OVR is ~30
    above the full file (e.g. Dylan Connolly 85 vs 59, Andriano
    Lebib 91 vs 56) — see CALIBRATION.md round 13."""
    year_full = lambda y, r: fc27_age_ok(y, r.get('age'))
    year_rare = lambda y, r: fc27_age_ok(y, r.get('age'))
    full_attempts = []
    rare_attempts = []
    m = match_idx(fd, idx27f)
    if m and year_full(fd.get('birth_year'), m):
        full_attempts.append((m, 'FC27full', 'name+club+position (FC27 full; age-checked)'))
    if not full_attempts:
        m = match_name_subseq(fd, f27f_club_rows.get(fd['club'], []), year_full)
        if m:
            full_attempts.append((m, 'FC27full', 'name-subsequence+club+position (FC27 full; age-checked)'))
    if not full_attempts:
        m = match_nickname(fd, f27f_club_rows.get(fd['club'], []), year_full)
        if m:
            full_attempts.append((m, 'FC27full', 'nickname+club+position (FC27 full; age-checked)'))
    if not full_attempts:
        m = match_surname_dob(fd, f27f_club_rows.get(fd['club'], []), year_full)
        if m:
            full_attempts.append((m, 'FC27full', 'surname+club+position+DOB (FC27 full; age-checked)'))
    if not full_attempts:
        m = match_spelling(fd, f27f_club_rows.get(fd['club'], []), year_full)
        if m:
            full_attempts.append((m, 'FC27full', 'spelling-variant+club+position (FC27 full; age-checked)'))
    if not full_attempts:
        m = match_single_token(fd, f27f_club_rows.get(fd['club'], []), year_full)
        if m:
            full_attempts.append((m, 'FC27full', 'single-token+club+position (FC27 full; age-checked)'))
    m = match_idx(fd, idx27r)
    if m and year_rare(fd.get('birth_year'), m):
        rare_attempts.append((m, 'FC27k', 'name+club+position (FC27 Rare; age-checked)'))
    if not rare_attempts:
        m = match_name_subseq(fd, rare_club_rows.get(fd['club'], []), year_rare)
        if m:
            rare_attempts.append((m, 'FC27k', 'name-subsequence+club+position (FC27 Rare; age-checked)'))
    if not rare_attempts:
        m = match_nickname(fd, rare_club_rows.get(fd['club'], []), year_rare)
        if m:
            rare_attempts.append((m, 'FC27k', 'nickname+club+position (FC27 Rare; age-checked)'))
    if not rare_attempts:
        m = match_surname_dob(fd, rare_club_rows.get(fd['club'], []), year_rare)
        if m:
            rare_attempts.append((m, 'FC27k', 'surname+club+position+DOB (FC27 Rare; age-checked)'))
    if not rare_attempts:
        m = match_spelling(fd, rare_club_rows.get(fd['club'], []), year_rare)
        if m:
            rare_attempts.append((m, 'FC27k', 'spelling-variant+club+position (FC27 Rare; age-checked)'))
    if not rare_attempts:
        m = match_single_token(fd, rare_club_rows.get(fd['club'], []), year_rare)
        if m:
            rare_attempts.append((m, 'FC27k', 'single-token+club+position (FC27 Rare; age-checked)'))
    if full_attempts:
        alt = rare_attempts[0][0] if rare_attempts else None
        return full_attempts[0][0], 'FC27full', full_attempts[0][2], alt
    if rare_attempts:
        return rare_attempts[0][0], 'FC27k', rare_attempts[0][2], None
    return None, None, None, None

# eFootball (Konami) base cards — calibration round 4 (see docstring).
EFOOT_BROAD={'GK':'GK','CB':'DF','RB':'DF','LB':'DF','DMF':'MF','CMF':'MF','AMF':'MF',
 'RMF':'MF','LMF':'MF','RWF':'FW','LWF':'FW','SS':'FW','CF':'FW'}
# Trimmed OLS on players present in both bases (n=56): FC26 = -21.78 +
# 1.329*eFoot (R2=0.815, MAE 1.50, max|res| 3.2; fit range efoot 71-85).
EFOOT_A=-21.78
EFOOT_B=1.329
def efoot_to_fd(ovr):
    return max(48,min(94,round(EFOOT_A+EFOOT_B*ovr)))
def _source_name_forms(raw, reversed_alias):
    """Canonical name forms for an eFootball/pesdb row.
    - canonical: 1-letter tokens (initials like 'A.', 'J.', 'S.') dropped
      ('A. Lopes' -> 'lopes', 'S. Gomez' -> 'gomez').
    - reversed: if exactly 2 tokens remain and reversed_alias is set, the
      surname-first order efootballdb uses for Japanese/Korean names
      ('Koga Taiyo' <-> 'Taiyo Koga'). pesdb names are western order, so
      no reversed alias there.
    - initial: the dropped 1-letter first token, kept so the matcher can
      expand it against the FD first name ('J. Reshaun Sumiyoshi' ->
      FD 'Jelani Reshaun Sumiyoshi'). Returns (forms, initial, core)."""
    nm=norm_name(raw)
    toks=nm.split()
    initial=toks[0] if toks and len(toks[0])==1 else ''
    core=[t for t in toks if len(t)>1]
    forms=set()
    if core:
        forms.add(' '.join(core))
        if reversed_alias and len(core)==2:
            forms.add(' '.join(reversed(core)))
    elif nm:
        forms.add(nm)
    return forms, initial, ' '.join(core)
def _short_row(raw_name, reversed_alias, club, pos, ovr, row_id, team_id, url, nat):
    forms,initial,core=_source_name_forms(raw_name, reversed_alias)
    toks=core.split()
    return {'id':row_id,'names':forms,'first':toks[0] if toks else '',
        'last':toks[-1] if toks else '','initial':initial,'rest':core,
        'club':norm_club(club),'pos':pos,'ovr':ovr,'team_id':team_id,
        'url':url,'nat':nat}
def load_efootball(path):
    out=[]
    with open(path,encoding='utf-8') as f:
        for r in csv.DictReader(f):
            out.append(_short_row(r['player_name'], True, r['club_fd'],
                EFOOT_BROAD.get((r['position'] or '').strip()),
                int(r['efoot_ovr']), 'efootballdb-team-'+r['efootballdb_team_id'],
                r['efootballdb_team_id'], r['source_url'],
                normalize_code(r['nationality']) if r.get('nationality') else None))
    return out
def load_pesdb(path):
    """pesdb.net Standard base cards (round 5). Same scale as efootballdb
    base; columns: player_name,club_fd,position,pesdb_ovr,nationality,
    pesdb_team_url,source_url. The fc_id is a deterministic slug of the
    FD club title (pesdb has no numeric team id in the rows)."""
    out=[]
    with open(path,encoding='utf-8') as f:
        for r in csv.DictReader(f):
            slug=re.sub(r'[^a-z0-9]+','-',norm_club(r['club_fd'])).strip('-')
            core=_source_name_forms(r['player_name'], False)[2]
            out.append(_short_row(r['player_name'], False, r['club_fd'],
                EFOOT_BROAD.get((r['position'] or '').strip()),
                int(r['pesdb_ovr']), 'pesdb:'+slug+':'+core,
                r['club_fd'], r.get('source_url') or r.get('pesdb_team_url',''),
                normalize_code(r['nationality']) if r.get('nationality') else None))
    return out
def build_short_index(rows):
    """(name, broad pos) -> rows; (club, first token) -> rows;
    (club, single token) -> rows; (rest, initial letter) -> rows.
    Shared by eFootball and pesdb (round 5)."""
    import collections
    idx=collections.defaultdict(list)
    first=collections.defaultdict(list)
    single=collections.defaultdict(list)
    initial=collections.defaultdict(list)
    for r in rows:
        for n in r['names']:
            if n: idx[(n,r['pos'])].append(r)
        if r['club'] and r['first']: first[(r['club'],r['first'])].append(r)
        if len(r['names'])==1 and len(next(iter(r['names'])).split())==1:
            single[(r['club'],next(iter(r['names'])))].append(r)
        if r.get('initial') and r.get('rest'):
            initial[(r['rest'],r['initial'])].append(r)
    return idx,first,single,initial
def build_efoot_index(rows):
    return build_short_index(rows)
def match_short_source(fd, indexes, counters, label):
    """Safe short-source (eFootball/pesdb base cards) match. Tier 1:
    exact normalized name + club + broad/compatible position, unique
    (the names set already carries the reversed surname-first alias and
    the initial-stripped form). Tier 1b: initial-expansion — a source
    name whose first token was a 1-letter initial matches an FD name
    whose first token starts with that letter and whose remaining
    tokens equal the source rest, guarded by FD-side uniqueness of
    (club, rest, initial). Tier 2 (FD name is a single token): that
    token is the first token of exactly ONE source player at the same
    club, with compatible position. Tier 3 (FD full name, source
    single-token name): the FD last token equals exactly ONE
    single-token source player at the same club, with compatible
    position. Tier 4 (new, round 5): an FD full name whose FIRST token
    equals a single-token source name at the same club, unique,
    compatible position, guarded by FD-side uniqueness of (club,
    first token) — efootballdb short names are often first names
    ('Sota' -> FD 'Sota Miura'). Tier 5 (new, round 5): an FD full
    name equal to the last tokens of a longer source name, unique at
    the club ('Andres Hurtado' -> 'Jose Andres Hurtado'), guarded by
    FD-side uniqueness of (club, suffix). Tiers 3/4/5 are cross-checked:
    if they point at different rows the match is ambiguous and
    rejected. Nationality narrows ties when both sides know it and
    agree, never invents a match. Returns (row, key) or (None, None)."""
    idx,first,single,initial=indexes
    first_ctr,rest_ctr,suffix_ctr=counters or (None,None,None)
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
    if m: return m,'name+club+position (%s)'%label
    m=_unique(_cands_for(sorted(COMPAT_POSITIONS.get(fd['pos'],{fd['pos']})-{fd['pos']})))
    if m: return m,'name+club+compatible_position (%s)'%label
    fd_names=list(fd['names'])
    if len(fd_names)==1:
        toks=fd_names[0].split()
        if len(toks)==1:
            # Tier 2: single-token FD name, unique first token at the club.
            cands=[r for r in first.get((fd['club'],toks[0]),[]) if _pos_ok(r['pos'])]
            if len(cands)==1:
                m=cands[0]
                if not (fd.get('nat') and m.get('nat') and fd['nat']!=m['nat']):
                    return m,'first-name+club+position (%s; FD single-token name)'%label
            return None, None
        # Tier 1b: initial-expansion.
        if rest_ctr is not None:
            rest=' '.join(toks[1:])
            key=(fd['club'],rest,toks[0][0])
            if rest_ctr.get(key,0)==1:
                cands=[r for r in initial.get((rest,toks[0][0]),[]) if _pos_ok(r['pos'])]
                m=_unique(cands)
                if m: return m,'initial+club+position (%s; source initial expanded)'%label
        # Tiers 3/4/5, cross-checked against each other.
        found={}
        # Tier 3: FD last token == unique single-token source name.
        cands=[r for r in single.get((fd['club'],toks[-1]),[]) if _pos_ok(r['pos'])]
        m3=_unique(cands)
        if m3: found[id(m3)]=(m3,'last-name+club+position (%s; FD full name)'%label)
        # Tier 4: FD first token == unique single-token source name.
        if first_ctr is not None and first_ctr.get((fd['club'],toks[0]),0)==1:
            cands=[r for r in single.get((fd['club'],toks[0]),[]) if _pos_ok(r['pos'])]
            m4=_unique(cands)
            if m4: found[id(m4)]=(m4,'first-name+club+position (%s; FD full name)'%label)
        # Tier 5: FD full name == trailing tokens of a longer source name.
        if suffix_ctr is not None and suffix_ctr.get((fd['club'],tuple(toks)),0)==1:
            cands=[]
            for (n,p),rows in idx.items():
                if p not in COMPAT_POSITIONS.get(fd['pos'],{fd['pos']}): continue
                nt=n.split()
                if len(nt)>len(toks) and tuple(nt[-len(toks):])==tuple(toks):
                    cands.extend(rows)
            m5=_unique(cands)
            if m5: found[id(m5)]=(m5,'suffix+club+position (%s; FD full name is trailing tokens)'%label)
        if len(found)==1:
            return next(iter(found.values()))
        if len(found)>1:
            return None, None
    return None, None
def match_efootball(fd, indexes, counters=None):
    return match_short_source(fd, indexes, counters, 'eFootball base')
def match_pesdb(fd, indexes, counters=None):
    return match_short_source(fd, indexes, counters, 'pesdb base')
def load_pesdb2021(path):
    """PES 2021 Standard base cards (round 15). Curated allow-list, NOT a
    bulk crawl: raw/pesdb2021_base.csv holds only the 41 adjudicated rows
    (player_name = FD name, club_fd = FD 2026/27 club; pes_name/pes_team
    record the name/club as in PES 2021; person_id is the FD identity
    key). OVR is used directly (see round-15 docstring): the PES 2021
    scale is already the EA scale. The matcher is the shared
    match_short_source; the tier additionally checks person_id."""
    out=[]
    with open(path,encoding='utf-8') as f:
        for r in csv.DictReader(f):
            slug=re.sub(r'[^a-z0-9]+','-',norm_club(r['club_fd'])).strip('-')
            core=_source_name_forms(r['player_name'], False)[2]
            row=_short_row(r['player_name'], False, r['club_fd'],
                EFOOT_BROAD.get((r['position'] or '').strip()),
                int(r['pesdb2021_ovr']), 'pesdb2021:'+slug+':'+core,
                r['club_fd'], r.get('source_url') or r.get('pesdb_team_url',''),
                normalize_code(r['nationality']) if r.get('nationality') else None)
            row['person_id']=r.get('person_id') or None
            row['pes_name']=r.get('pes_name') or None
            row['pes_team']=r.get('pes_team') or None
            out.append(row)
    return out
def match_pesdb2021(fd, indexes, counters=None):
    return match_short_source(fd, indexes, counters, 'PES2021 base')

# FC25 SoFIFA — calibration round 6 (see docstring / CALIBRATION.md).
# Source: Hugging Face jmacd867/SoFifa-Dataset-2024, all_fifa_players.csv
# (combined snapshot 2024-11-12, 18,579 players, 51 leagues). The file has
# NO team column ('Joined Team' holds the joined date) and NO nationality
# column, so the league replaces the club as context: a match needs a
# UNIQUE (name, broad/compatible position, league) candidate whose age
# window agrees with the FD birth year (age as of 2024-11-12, so the FD
# birth year must be 2024-age or 2024-age-1). Tiers: exact name; FD name
# tokens a subsequence of the source name ('Yuri Alberto' in
# 'Yuri Alberto Monteiro da Silva'); same token set in any order (Korean
# names flip family/given order: FD 'Byeon Jun-soo' vs 'Jun Soo Byeon');
# single-token FD name = first or last token of the source name.
# EXCLUDED: the 'Série A (Brazil)' subset is FABRICATED — 280 rows, only
# 5 distinct ages (24/28/32/36/40), no real player (no Endrick, Gerson,
# Arrascaeta, Hulk...); it is never loaded. All other leagues were
# spot-checked (real stars + realistic age spread 16-42).
# Scale: FC25 OVR is on the EA scale like FC26, but the snapshot is two
# seasons older. Validated on 3,497 identity-verified FC26 overlaps:
# FC26-FC25 mean +1.11, median +1, MAE 1.78, 74.5% within 2 (OLS fit
# FC26 = 10.52 + 0.864*FC25, MAE 1.70 — barely better, so the simple +1
# shift is used, clamped to [48, 94]). Never overwrites FC26/eFootball/
# pesdb calibrations; tried only after those three fail.
# Round 14 (2026-12-08): six codes fixed — the map used CHN-SL/GRC-SL/
# ARE-PL/SCO-PL/CHE-SL/AUT-BL, but the FD competition codes (club_seasons)
# are CHN-L1/GRC-L1/ARE-L1/SCO-L1/CHE-L1/AUT-L1, so no FC25 row in those
# leagues could ever match. See CALIBRATION.md round 14.
FC25_LEAGUE_TO_COMP={
 'Liga Profesional de Fútbol (Argentina)':'ARG-PD','Major League Soccer (United States)':'USA-MLS',
 'Championship (England)':'ENG-CH','League One (England)':'ENG-L1','League Two (England)':'ENG-L2',
 'La Liga 2 (Spain)':'ESP-SD','La Liga (Spain)':'ESP-LL','Serie A (Italy)':'ITA-SA',
 'Premier League (England)':'ENG-PL','Serie B (Italy)':'ITA-SB','3. Liga (Germany)':'DEU-L3',
 '2. Bundesliga (Germany)':'DEU-B2','Eredivisie (Netherlands)':'NLD-ED','Bundesliga (Germany)':'DEU-BL',
 'Ligue 1 (France)':'FRA-L1','Süper Lig (Türkiye)':'TUR-SL','Primeira Liga (Portugal)':'PRT-PL',
 'Pro League (Saudi Arabia)':'SAU-PL','Ligue 2 (France)':'FRA-L2','Super League (China PR)':'CHN-L1',
 'Ekstraklasa (Poland)':'POL-L1','K League 1 (Korea Republic)':'KOR-L1','Eliteserien (Norway)':'NOR-L1',
 'Pro League (Belgium)':'BEL-PL','Liga I (Romania)':'ROU-L1','Allsvenskan (Sweden)':'SWE-L1',
 'Super League (India)':'IND-SL','Super League (Switzerland)':'CHE-L1','Bundesliga (Austria)':'AUT-L1',
 'A-League Men (Australia)':'AUS-L1','Premiership (Scotland)':'SCO-L1',
 'Premier Division (Republic of Ireland)':'IRL-PD','División Profesional (Paraguay)':'PRY-L1',
 'Primera Division (Chile)':'CHL-L1','Primera División (Uruguay)':'URY-L1',
 'Categoría Primera A (Colombia)':'COL-L1','División de Fútbol Profesional (Bolivia)':'BOL-L1',
 'Serie A (Ecuador)':'ECU-SA','Primera Division (Venezuela)':'VEN-L1','Liga 1 (Peru)':'PER-L1',
 'Super League (Greece)':'GRC-L1','První liga (Czechia)':'CZE-L1',
 'Hrvatska nogometna liga (Croatia)':'HRV-L1','Premier League (Ukraine)':'UKR-L1',
 'Pro League (United Arab Emirates)':'ARE-L1','Nemzeti Bajnokság I (Hungary)':'HUN-L1',
 '1. Division (Cyprus)':'CYP-L1','Veikkausliiga (Finland)':'FIN-L1','Premyer Liqa (Azerbaijan)':'AZE-L1'}
def fc25_to_fd(ovr):
    return max(48,min(94,ovr+1))
def load_fc25(path):
    out=[]
    with open(path,encoding='utf-8') as f:
        for r in csv.DictReader(f):
            if not (r.get('Source_File') or '').startswith('combined'):
                continue
            if r.get('League')=='Série A (Brazil)':
                continue  # fabricated subset, see comment above
            comp=FC25_LEAGUE_TO_COMP.get(r.get('League'))
            if not comp:
                continue
            m=re.match(r'(\d+)',(r.get('Overall Score') or '').strip())
            if not m:
                continue
            try:
                age=int(r.get('Age'))
            except (TypeError,ValueError):
                continue
            poss=set()
            for tok in (r.get('Position') or '').split(','):
                poss.add(BROAD.get(tok.strip()))
            bp=BROAD.get((r.get('Best Position') or '').strip())
            if bp:
                poss.add(bp)
            poss.discard(None)
            nm=norm_name(r.get('Player'))
            out.append({'id':r.get('Player ID'),'name':nm,'toks':nm.split(),
                'poss':poss,'ovr':int(m.group(1)),'age':age,'comp':comp})
    return out
def _fc25_is_subseq(a,b):
    it=iter(b)
    return all(t in it for t in a)
def match_fc25(fd, club_comps, idx_by_comp):
    """fd: main-loop dict (names set, pos, birth_year). club_comps: the FD
    club's 2026/27 competition codes. idx_by_comp: comp -> FC25 rows.
    Returns (row, key) or (None, None)."""
    if not fd.get('names'):
        return None, None
    fd_name=next(iter(fd['names']))
    fd_toks=fd_name.split()
    fd_year=fd.get('birth_year')
    for comp in sorted(club_comps or []):
        ok=[]
        for r in idx_by_comp.get(comp,[]):
            if fd['pos'] not in r['poss'] and not (r['poss'] & COMPAT_POSITIONS.get(fd['pos'],{fd['pos']})):
                continue
            if fd_year is not None and fd_year not in (2024-r['age']-1,2024-r['age']):
                continue
            if r['name']==fd_name:
                tier=1
            elif len(fd_toks)>=2 and _fc25_is_subseq(fd_toks,r['toks']):
                tier=2
            elif len(fd_toks)>=2 and sorted(fd_toks)==sorted(r['toks']):
                tier=2
            elif len(fd_toks)==1 and r['toks'] and fd_toks[0] in (r['toks'][0],r['toks'][-1]):
                tier=3
            else:
                continue
            ok.append((tier,r))
        if not ok:
            continue
        best=min(t for t,_ in ok)
        ok=[r for t,r in ok if t==best]
        if len(ok)==1:
            return ok[0],'name+league+position+age tier%d (FC25 SoFIFA Nov 2024; +1 drift)'%best
        return None, None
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
    # Round 12: club -> rows maps for the subsequence tier (same club,
    # FD name tokens inside a longer source name).
    fc26_club_rows={}
    for _r in fc26:
        fc26_club_rows.setdefault(_r['club'],[]).append(_r)
    # Round 7: FC27 base items (Rare only) for OVR, with an age-window
    # guard (FC27 ages are Oct 2026). See load_fc27_rare/fc27_age_ok.
    fc27rare=[r for r in fc27 if r.get('rarity')=='Rare']
    idx27rare=build_index(fc27rare)
    # Round 4: eFootball base cards (optional — the script still runs the
    # FC rounds when the CSV is absent).
    efoot_rows=[]
    efoot_idx=({}, {}, {}, {})
    if 'efootball' in sources:
        efoot_path=ROOT/sources['efootball']['file']
        if (ROOT/efoot_path).exists():
            efoot_rows=load_efootball(ROOT/efoot_path)
            efoot_idx=build_short_index(efoot_rows)
    # Round 5: pesdb.net Standard base cards (J-League + stale Brasileirao
    # clubs), tried only when eFootball finds no match.
    pesdb_rows=[]
    pesdb_idx=({}, {}, {}, {})
    if 'pesdb' in sources:
        pesdb_path=ROOT/sources['pesdb']['file']
        if (ROOT/pesdb_path).exists():
            pesdb_rows=load_pesdb(ROOT/pesdb_path)
            pesdb_idx=build_short_index(pesdb_rows)
    # Round 15: PES 2021 Standard base cards (curated allow-list, 41
    # rows), tried only after FC25. See load_pesdb2021.
    pesdb2021_rows=[]
    pesdb2021_idx=({}, {}, {}, {})
    if 'pesdb2021' in sources:
        pesdb2021_path=ROOT/sources['pesdb2021']['file']
        if (ROOT/pesdb2021_path).exists():
            pesdb2021_rows=load_pesdb2021(ROOT/pesdb2021_path)
            pesdb2021_idx=build_short_index(pesdb2021_rows)
    # Round 11: FC27 full database (GitHub EA_FC_ANALYSIS, snapshot
    # 2026-09-12, men's only), tried after the Kaggle FC27 Rare rows
    # (newer) and before FC25. See load_fc27_full.
    fc27full_rows = []
    fc27full_idx = {}
    fc27full_club_rows = {}
    if 'fc27full' in sources:
        fc27full_path = ROOT / sources['fc27full']['file']
        if fc27full_path.exists():
            fc27full_rows = load_fc27_full(fc27full_path)
            fc27full_idx = build_index(fc27full_rows)
            fc27full_club_rows = {}
            for _r in fc27full_rows:
                fc27full_club_rows.setdefault(_r['club'], []).append(_r)
    # Round 13: same club->rows map for the Kaggle FC27 Rare rows (the
    # subsequence tier never had one for this file).
    fc27rare_club_rows = {}
    for _r in fc27rare:
        fc27rare_club_rows.setdefault(_r['club'], []).append(_r)
    # Round 6: FC25 SoFIFA (Nov 2024 snapshot), tried only when FC26,
    # eFootball and pesdb all find no match. See load_fc25/match_fc25.
    fc25_rows=[]
    fc25_idx={}
    if 'fc25' in sources:
        fc25_path=ROOT/sources['fc25']['file']
        if (ROOT/fc25_path).exists():
            fc25_rows=load_fc25(ROOT/fc25_path)
            import collections as _c
            fc25_idx=_c.defaultdict(list)
            for _r in fc25_rows:
                fc25_idx[_r['comp']].append(_r)
    # FD club -> 2026/27 competition codes (league context for FC25,
    # which has no team column).
    club_comps={}
    for _season,_comp,_club in db.execute(
            "SELECT season, competition, club_id FROM history.club_seasons WHERE season='2026/27'"):
        club_comps.setdefault(_club,set()).add(_comp)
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
        'efootball_divergences':[],'efootball_by_club':[],
        'pesdb_rows':len(pesdb_rows),'pesdb_matched':0,'pesdb_changed':0,
        'pesdb_unchanged':0,'pesdb_matches':[],'pesdb_single_token_matches':[],
        'pesdb_divergences':[],'pesdb_by_club':[],
        'pesdb2021_rows':len(pesdb2021_rows),'pesdb2021_matched':0,'pesdb2021_changed':0,
        'pesdb2021_unchanged':0,'pesdb2021_matches':[],'pesdb2021_single_token_matches':[],
        'pesdb2021_divergences':[],'pesdb2021_by_club':[],
        'fc25_rows':len(fc25_rows),'fc25_matched':0,'fc25_changed':0,
        'fc25_unchanged':0,'fc25_matches':[],'fc25_by_league':[],
        'fc27ovr_rows':len(fc27rare),'fc27ovr_matched':0,'fc27ovr_changed':0,
        'fc27ovr_unchanged':0,'fc27ovr_matches':[],'fc27ovr_by_club':[],
        'fc27full_rows':len(fc27full_rows),'fc27full_matched':0,'fc27full_changed':0,
        'fc27full_unchanged':0,'fc27full_matches':[],'fc27full_by_club':[],
        'subseq_fc26':0,'subseq_fc27full':0,'subseq_matches':[],
        'r13_matched':0,'r13_changed':0,'r13_unchanged':0,'r13_matches':[],
        'r13_by_source':[],'r13_recheck':{}}
    all_versions=list(db.execute("""SELECT v.id,v.person_id,v.club_id,v.position,v.overall,v.method,
        p.name,c.title,s.nationality,bp.birth_date FROM versions v
        JOIN history.people p ON p.id=v.person_id JOIN history.clubs c ON c.id=v.club_id
        LEFT JOIN history.squads s ON s.person_id=v.person_id AND s.club_id=v.club_id AND s.season=v.season
        LEFT JOIN base.people bp ON bp.id=v.person_id
        WHERE v.season='2026/27'"""))
    report['versions_total']=len(all_versions)
    # Round 5 FD-side uniqueness guards for the short-source tiers:
    # (club, first token), (club, rest tokens, first initial) and
    # (club, trailing-token suffix) over ALL 2026/27 FD versions, so a
    # short name shared by two players at one club can never match.
    import collections
    fd_first_ctr=collections.Counter()
    fd_rest_ctr=collections.Counter()
    fd_suffix_ctr=collections.Counter()
    for _vid,_pid,_club,_pos,_ovr,_method,_name,_title,_nat,_bdate in all_versions:
        _toks=norm_name(_name).split()
        _clubn=norm_club(_title)
        if _toks:
            fd_first_ctr[(_clubn,_toks[0])]+=1
            if len(_toks)>=2:
                fd_rest_ctr[(_clubn,' '.join(_toks[1:]),_toks[0][0])]+=1
                for _k in range(2,len(_toks)+1):
                    fd_suffix_ctr[(_clubn,tuple(_toks[-_k:]))]+=1
    short_counters=(fd_first_ctr,fd_rest_ctr,fd_suffix_ctr)
    versions=[v for v in all_versions if v[5]=='FD-v0.2']
    import collections
    pending_by_club=collections.Counter()
    fc25_by_league=collections.Counter()
    fc27ovr_by_club=collections.Counter()
    fc27full_by_club=collections.Counter()
    r13_by_source=collections.Counter()
    efoot_by_club=collections.Counter()
    pesdb_by_club=collections.Counter()
    pesdb2021_by_club=collections.Counter()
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
        _fd_names={norm_name(name)}
        for _n in list(_fd_names):
            _fd_names |= NAME_ALIASES.get(_n, set())
        fd={'names':_fd_names,'club':norm_club(title),'pos':pos,'nat':normalize_code(nat) if nat else None,'birth_year':fd_year}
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
        if not m26:
            # Round 16: cross-club fallback v2 (name variant + DOB).
            _v2,_v2key=match_fallback_v2(fd, fc26,
                lambda y, r: y is None or r.get('birth_year') is None or y == r['birth_year'])
            if _v2:
                m26=_v2; mkey=_v2key
                report['ovr_fallback_matches']+=1
                if fd_year and _v2.get('birth_year'):
                    report['ovr_fallback_dob_verified']+=1
                if len(report['fallback_sample'])<25:
                    report['fallback_sample'].append([name,title,pos,m26['club'],m26['ovr']])
        if not m26:
            # Round 12: subsequence tier — FD name tokens inside a longer
            # source name at the same club (middle names/suffixes omitted
            # in FD), unique, compatible position, birth year agrees.
            _sub=match_name_subseq(fd, fc26_club_rows.get(fd['club'],[]),
                lambda y, r: y is None or r.get('birth_year') is None or y == r['birth_year'])
            if _sub:
                m26=_sub; mkey='name-subsequence+club+position (FC26)'
                report['subseq_fc26']+=1
                if len(report['subseq_matches'])<400:
                    report['subseq_matches'].append([name,title,pos,ovr,_sub['ovr'],'FC26'])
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
            # Round 13: nickname / spelling-variant / surname+DOB /
            # single-token tiers, FC27 full first, then FC27 Kaggle
            # Rare, then FC26. These catch the players the exact-name
            # tiers miss because the FD base uses a nickname or a
            # transliteration variant ('Fede Valverde', 'Isi Palazón',
            # 'Yehor Yarmolyuk', 'Yeremay', 'Haitam'). Also adds the
            # subsequence tier for the Kaggle Rare club rows, which
            # the earlier rounds never had ('Mujaid Sadick',
            # 'Nathan Saliba', 'João Palhinha').
            r13_row = None; r13_label = None; r13_key = None
            _yfull = lambda y, r: fc27_age_ok(y, r.get('age'))
            _y26 = lambda y, r: y is None or r.get('birth_year') is None or y == r['birth_year']
            _r13_sources = [
                ('FC27full', fc27full_club_rows, _yfull),
                ('FC27k', fc27rare_club_rows, _yfull),
                ('FC26', fc26_club_rows, _y26),
            ]
            for _lab, _club_rows, _yok in _r13_sources:
                _rows = _club_rows.get(fd['club'], [])
                _hit = match_nickname(fd, _rows, _yok)
                _tier = 'nickname'
                if not _hit:
                    _hit = match_spelling(fd, _rows, _yok)
                    _tier = 'spelling-variant'
                if not _hit:
                    _hit = match_surname_dob(fd, _rows, _yok)
                    _tier = 'surname+DOB'
                if not _hit:
                    _hit = match_single_token(fd, _rows, _yok, short_counters)
                    _tier = 'single-token'
                if not _hit and _lab == 'FC27k':
                    _hit = match_name_subseq(fd, _rows, _yok)
                    _tier = 'subsequence'
                if _hit:
                    r13_row = _hit; r13_label = _lab
                    r13_key = '%s+club+position (round 13 %s; %s)' % (
                        _tier, _lab, 'age-checked' if _lab != 'FC26' else 'birth-year-checked')
                    break
            if r13_row is not None:
                _converted = max(48, min(94, r13_row['ovr']))
                report['r13_matched'] += 1
                r13_by_source[_lab] += 1
                _changed = 1 if _converted != ovr else 0
                _new_ovr = ovr
                if _changed:
                    _new_ovr, _values = ratings.estimate_target(pos, _converted)
                    db.execute('UPDATE versions SET overall=?,method=? WHERE id=?',
                               (_new_ovr, 'FC27-calibrated' if r13_label in ('FC27full', 'FC27k') else 'FC26-calibrated', vid))
                    for _a, _v in zip(ratings.ATTR, _values):
                        db.execute('UPDATE attributes SET value=? WHERE version_id=? AND attribute=?', (_v, vid, _a))
                    report['r13_changed'] += 1
                else:
                    report['r13_unchanged'] += 1
                db.execute('INSERT OR REPLACE INTO version_calibration VALUES (?,?,?,?,?,?,?,?,?,?)',
                           (vid, 'FC27' if r13_label in ('FC27full', 'FC27k') else 'FC26',
                            r13_row['id'], _converted, _new_ovr, ovr, None, r13_row['club'], r13_key, _changed))
                if title == 'SC Corinthians Paulista':
                    corinthians['calibrated_this_run'] += 1
                if len(report['r13_matches']) < 400:
                    report['r13_matches'].append([name, title, pos, ovr, _new_ovr, r13_row['ovr'], r13_label, r13_key])
                # PlayStyles flow through the existing block below:
                # Kaggle/FC26 rows carry plus/base; FC27-full rows do
                # not (same as the existing FC27-full tier). Only fill
                # the slot when it is still empty, so an exact-name
                # match found earlier in the loop keeps precedence.
                if 'plus' in r13_row:
                    if r13_label == 'FC27k' and m27 is None:
                        m27 = r13_row; mkey = r13_key
                    elif r13_label == 'FC26' and m26 is None:
                        m26 = r13_row; mkey = r13_key
            # Round 4: eFootball base cards, only for versions FC 26/27
            # could not match. Converted OVR (never the raw base OVR) is
            # the target; FC-calibrated versions never reach this branch.
            m_ef,ef_key=(None,None) if r13_row is not None else match_efootball(fd,efoot_idx,short_counters)
            short_matched = r13_row is not None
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
                short_matched=True
            else:
                # Round 5: pesdb Standard base cards, only when eFootball
                # found nothing. Same conversion, same guards; FC-calibrated
                # versions never reach this branch.
                m_pb,pb_key=match_pesdb(fd,pesdb_idx,short_counters)
                if m_pb:
                    converted=efoot_to_fd(m_pb['ovr'])
                    report['pesdb_matched']+=1
                    pesdb_by_club[title]+=1
                    changed=1 if converted!=ovr else 0
                    new_ovr=ovr
                    if changed:
                        new_ovr,values=ratings.estimate_target(pos,converted)
                        db.execute('UPDATE versions SET overall=?,method=? WHERE id=?',(new_ovr,'pesdb-calibrated',vid))
                        for a,v in zip(ratings.ATTR,values):
                            db.execute('UPDATE attributes SET value=? WHERE version_id=? AND attribute=?',(v,vid,a))
                        report['pesdb_changed']+=1
                    else: report['pesdb_unchanged']+=1
                    pesdb_slug=re.sub(r'[^a-z0-9]+','-',norm_club(title)).strip('-')
                    db.execute('INSERT OR REPLACE INTO version_calibration VALUES (?,?,?,?,?,?,?,?,?,?)',
                        (vid,'pesdb','pesdb-team-'+pesdb_slug,converted,new_ovr,ovr,None,m_pb['club'],pb_key+' (base %d)'%m_pb['ovr'],changed))
                    if title=='SC Corinthians Paulista':
                        corinthians['calibrated_this_run']+=1
                    if len(report['pesdb_matches'])<400:
                        report['pesdb_matches'].append([name,title,pos,ovr,new_ovr,m_pb['ovr'],pb_key])
                    if pb_key.startswith('first-name') or pb_key.startswith('last-name'):
                        report['pesdb_single_token_matches'].append([name,title,pos,ovr,new_ovr,m_pb['ovr'],pb_key])
                    short_matched=True
            if not short_matched:
                # Round 7: FC27 base items (Rare only), tried BEFORE FC25
                # (same EA scale as FC26, one season newer; validated on
                # 4,206 overlaps: FC27-FC26 mean +0.88, median 0, MAE 1.83).
                # Club match first, then the name fallback; both need the
                # age window to agree with the FD birth year. OVR is used
                # directly (no shift: median diff is 0), clamped [48, 94].
                # Special FC27 items are never in idx27rare.
                m27o=None; m27o_key=None
                _cand=match_idx(fd,idx27rare)
                if _cand and fc27_age_ok(fd_year,_cand.get('age')):
                    m27o=_cand
                    m27o_key='name+club+position (FC27 Rare; age-checked)'
                if not m27o:
                    _fb,_fbkey=match_fallback(fd,idx27rare)
                    if _fb and fc27_age_ok(fd_year,_fb.get('age')):
                        m27o=_fb
                        m27o_key='name+nationality+DOB (club differs; FC27 Rare; age-checked)'
                if not m27o:
                    # Round 16: cross-club fallback v2 (name variant + age).
                    _v2,_v2key=match_fallback_v2(fd, fc27rare,
                        lambda y, r: fc27_age_ok(y, r.get('age')))
                    if _v2:
                        m27o=_v2
                        m27o_key=_v2key+' (FC27 Rare; age-checked)'
                if m27o:
                    converted=max(48,min(94,m27o['ovr']))
                    report['fc27ovr_matched']+=1
                    fc27ovr_by_club[title]+=1
                    changed=1 if converted!=ovr else 0
                    new_ovr=ovr
                    if changed:
                        new_ovr,values=ratings.estimate_target(pos,converted)
                        db.execute('UPDATE versions SET overall=?,method=? WHERE id=?',(new_ovr,'FC27-calibrated',vid))
                        for a,v in zip(ratings.ATTR,values):
                            db.execute('UPDATE attributes SET value=? WHERE version_id=? AND attribute=?',(v,vid,a))
                        report['fc27ovr_changed']+=1
                    else: report['fc27ovr_unchanged']+=1
                    db.execute('INSERT OR REPLACE INTO version_calibration VALUES (?,?,?,?,?,?,?,?,?,?)',
                        (vid,'FC27',m27o['id'],converted,new_ovr,ovr,None,m27o['club'],m27o_key,changed))
                    if title=='SC Corinthians Paulista':
                        corinthians['calibrated_this_run']+=1
                    if len(report['fc27ovr_matches'])<400:
                        report['fc27ovr_matches'].append([name,title,pos,ovr,new_ovr,m27o['ovr'],m27o_key])
                    short_matched=True
            if not short_matched:
                # Round 11: FC27 full database (GitHub, snapshot
                # 2026-09-12), tried after the Kaggle Rare rows (newer
                # snapshot) and before FC25. Same guards as round 7
                # (club match, then name fallback, both age-checked);
                # OVR used directly, clamped [48, 94]. source stays
                # 'FC27'; the match_key marks the full file.
                m27f = None; m27f_key = None
                _cand = match_idx(fd, fc27full_idx)
                if _cand and fc27_age_ok(fd_year, _cand.get('age')):
                    m27f = _cand
                    m27f_key = 'name+club+position (FC27 full; age-checked)'
                if not m27f:
                    # Round 12: subsequence tier (same rules as FC26 above,
                    # with the FC27 age window instead of the birth year).
                    _sub = match_name_subseq(fd, fc27full_club_rows.get(fd['club'], []),
                        lambda y, r: fc27_age_ok(y, r.get('age')))
                    if _sub:
                        m27f = _sub
                        m27f_key = 'name-subsequence+club+position (FC27 full; age-checked)'
                        report['subseq_fc27full'] += 1
                        if len(report['subseq_matches']) < 400:
                            report['subseq_matches'].append([name, title, pos, ovr, _sub['ovr'], 'FC27 full'])
                if not m27f:
                    _fb, _fbkey = match_fallback(fd, fc27full_idx)
                    if _fb and fc27_age_ok(fd_year, _fb.get('age')):
                        m27f = _fb
                        m27f_key = 'name+nationality+DOB (club differs; FC27 full; age-checked)'
                if not m27f:
                    # Round 16: cross-club fallback v2 (name variant + age).
                    _v2, _v2key = match_fallback_v2(fd, fc27full_rows,
                        lambda y, r: fc27_age_ok(y, r.get('age')))
                    if _v2:
                        m27f = _v2
                        m27f_key = _v2key + ' (FC27 full; age-checked)'
                if m27f:
                    converted = max(48, min(94, m27f['ovr']))
                    report['fc27full_matched'] += 1
                    fc27full_by_club[title] += 1
                    changed = 1 if converted != ovr else 0
                    new_ovr = ovr
                    if changed:
                        new_ovr, values = ratings.estimate_target(pos, converted)
                        db.execute('UPDATE versions SET overall=?,method=? WHERE id=?', (new_ovr, 'FC27-calibrated', vid))
                        for a, v in zip(ratings.ATTR, values):
                            db.execute('UPDATE attributes SET value=? WHERE version_id=? AND attribute=?', (v, vid, a))
                        report['fc27full_changed'] += 1
                    else:
                        report['fc27full_unchanged'] += 1
                    db.execute('INSERT OR REPLACE INTO version_calibration VALUES (?,?,?,?,?,?,?,?,?,?)',
                        (vid, 'FC27', m27f['id'], converted, new_ovr, ovr, None, m27f['club'], m27f_key, changed))
                    if title == 'SC Corinthians Paulista':
                        corinthians['calibrated_this_run'] += 1
                    if len(report['fc27full_matches']) < 400:
                        report['fc27full_matches'].append([name, title, pos, ovr, new_ovr, m27f['ovr'], m27f_key])
                    short_matched = True
            if not short_matched:
                # Round 6: FC25 SoFIFA, only when FC26/eFootball/pesdb all
                # found nothing. Same guards as the analysis (unique
                # name+league+position+age); OVR is the FC25 value +1 drift,
                # clamped to [48, 94]. Never overwrites an earlier source.
                m25,fc25_key=match_fc25(fd,club_comps.get(club,set()),fc25_idx)
                if m25:
                    converted=fc25_to_fd(m25['ovr'])
                    report['fc25_matched']+=1
                    fc25_by_league[m25['comp']]+=1
                    changed=1 if converted!=ovr else 0
                    new_ovr=ovr
                    if changed:
                        new_ovr,values=ratings.estimate_target(pos,converted)
                        db.execute('UPDATE versions SET overall=?,method=? WHERE id=?',(new_ovr,'FC25-calibrated',vid))
                        for a,v in zip(ratings.ATTR,values):
                            db.execute('UPDATE attributes SET value=? WHERE version_id=? AND attribute=?',(v,vid,a))
                        report['fc25_changed']+=1
                    else: report['fc25_unchanged']+=1
                    db.execute('INSERT OR REPLACE INTO version_calibration VALUES (?,?,?,?,?,?,?,?,?,?)',
                        (vid,'FC25','sofifa-'+str(m25['id']),converted,new_ovr,ovr,None,m25['comp'],fc25_key+' (raw %d)'%m25['ovr'],changed))
                    if title=='SC Corinthians Paulista':
                        corinthians['calibrated_this_run']+=1
                    if len(report['fc25_matches'])<400:
                        report['fc25_matches'].append([name,title,pos,ovr,new_ovr,m25['ovr'],fc25_key])
                    short_matched=True
            if not short_matched:
                # Round 15: PES 2021 base cards (curated allow-list).
                # Only for versions still FD-v0.2 after every newer
                # source failed. OVR used DIRECTLY (the PES 2021 scale
                # is already the EA scale; see docstring), clamped to
                # [48, 94]. The allow-list row must carry the same
                # person_id as the FD version — a name+club+position
                # match on a different person is refused and logged.
                m21,p21_key=match_pesdb2021(fd,pesdb2021_idx,short_counters)
                if m21 and m21.get('person_id') and m21['person_id']!=pid:
                    report['pesdb2021_divergences'].append([name,title,pos,ovr,m21['ovr'],m21.get('person_id'),pid,p21_key])
                    m21=None
                if m21:
                    converted=max(48,min(94,m21['ovr']))
                    report['pesdb2021_matched']+=1
                    pesdb2021_by_club[title]+=1
                    changed=1 if converted!=ovr else 0
                    new_ovr=ovr
                    if changed:
                        new_ovr,values=ratings.estimate_target(pos,converted)
                        db.execute('UPDATE versions SET overall=?,method=? WHERE id=?',(new_ovr,'PES2021-calibrated',vid))
                        for a,v in zip(ratings.ATTR,values):
                            db.execute('UPDATE attributes SET value=? WHERE version_id=? AND attribute=?',(v,vid,a))
                        report['pesdb2021_changed']+=1
                    else: report['pesdb2021_unchanged']+=1
                    pesdb2021_slug=re.sub(r'[^a-z0-9]+','-',norm_club(title)).strip('-')
                    db.execute('INSERT OR REPLACE INTO version_calibration VALUES (?,?,?,?,?,?,?,?,?,?)',
                        (vid,'PES2021','pesdb2021-team-'+pesdb2021_slug,converted,new_ovr,ovr,None,m21['club'],p21_key+' (PES2021 base %d)'%m21['ovr'],changed))
                    if title=='SC Corinthians Paulista':
                        corinthians['calibrated_this_run']+=1
                    if len(report['pesdb2021_matches'])<400:
                        report['pesdb2021_matches'].append([name,title,pos,ovr,new_ovr,m21['ovr'],p21_key])
                    if p21_key.startswith('first-name') or p21_key.startswith('last-name'):
                        report['pesdb2021_single_token_matches'].append([name,title,pos,ovr,new_ovr,m21['ovr'],p21_key])
                    short_matched=True
            if not short_matched:
                # Neither short source matched: distinguish ambiguous (several
                # candidates) from no candidate.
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
    # Round 13 re-check (main leagues only): already-calibrated
    # 2026/27 versions in the 8 main leagues are re-verified against
    # FC27 (full first, then Kaggle Rare) — the newest pinned source.
    # FC27 OVRs differ from FC26 by a median of 0 (MAE 1.82, 74.6%
    # within 2), so 1-point diffs are edition noise and are left
    # alone; |diff| >= 2 is a real divergence and is corrected, with
    # the old and new OVRs recorded. The 10 Ballon d'Or 2026 players
    # are held: their catalog OVR is base + performance + award boost
    # capped at 94 (test_offline_catalog pins Kane 94), so changing
    # the base would move the pinned final; their FC27 values are
    # listed in held_award, not applied. Fresh OVR/method are read
    # from the DB per version, because the main loop above may just
    # have calibrated them in this run. Versions still FD-v0.2 are
    # skipped here (the main loop owns them).
    r13_leagues = {'ENG-PL', 'ESP-LL', 'ITA-SA', 'DEU-BL', 'FRA-L1', 'BRA-SA', 'PRT-PL', 'NLD-ED'}
    r13_club_ids = {club for club, comps in club_comps.items() if comps & r13_leagues}
    r13_club_league = {}
    for _club, _comps in club_comps.items():
        _hit = sorted(_comps & r13_leagues)
        if _hit:
            r13_club_league[_club] = _hit[0]
    try:
        _award = json.loads((ROOT / 'award_2026.json').read_text(encoding='utf-8'))
        award_ids = {r['person_id'] for r in _award['ranking']}
    except Exception:
        award_ids = set()
    # Rodri's 2026/27 version is person Q20994118, but award_2026.json
    # lists Q101251126 (which has no 2026/27 version): an identity
    # split in the base. Hold him by name+club as well; his FC27 OVR
    # (90) equals the current one anyway, so nothing is lost.
    _award_hold_club = {('Rodrigo Hernández', 'FC Barcelona')}
    # Top 100 of the whole bank (by current OVR) are re-checked too,
    # even outside the 8 leagues: a top card must be right wherever
    # its club plays (e.g. Messi, Inter Miami — award-held anyway).
    _top100_vids = {r[0] for r in db.execute(
        """SELECT v.id FROM versions v JOIN history.people p ON p.id=v.person_id
           WHERE v.season='2026/27' ORDER BY v.overall DESC, p.name ASC LIMIT 100""")}
    r13_recheck = {'checked': 0, 'changed': 0, 'diff_1pt_left': 0,
                   'held_award': [], 'divergences': [], 'fc27_disagreements': [],
                   'by_league': {}}
    r13_recheck_league = collections.Counter()
    for _vid, _pid, _club, _pos, _ovr, _method, _name, _title, _nat, _bdate in all_versions:
        if _club not in r13_club_ids and _vid not in _top100_vids:
            continue
        _fresh = db.execute('SELECT overall, method FROM versions WHERE id=?', (_vid,)).fetchone()
        if _fresh is None or _fresh[1] == 'FD-v0.2':
            continue
        _cur_ovr, _cur_method = _fresh
        _fd_year = int(_bdate[:4]) if _bdate and _bdate[:4].isdigit() else None
        _fd = {'names': {norm_name(_name)}, 'club': norm_club(_title), 'pos': _pos,
               'nat': normalize_code(_nat) if _nat else None, 'birth_year': _fd_year}
        _row, _label, _key, _alt = match_fc27(_fd, fc27full_idx, fc27full_club_rows,
                                              idx27rare, fc27rare_club_rows)
        if _row is None:
            continue
        r13_recheck['checked'] += 1
        if _alt is not None and abs(_row['ovr'] - _alt['ovr']) >= 4:
            r13_recheck['fc27_disagreements'].append(
                [_name, _title, _pos, _row['ovr'], _alt['ovr'], _label])
        if _pid in award_ids or (_name, _title) in _award_hold_club:
            r13_recheck['held_award'].append(
                [_name, _title, _pos, _cur_ovr, _row['ovr'], _label])
            continue
        _diff = _row['ovr'] - _cur_ovr
        if abs(_diff) == 1:
            r13_recheck['diff_1pt_left'] += 1
            continue
        if abs(_diff) >= 2:
            _new_ovr, _values = ratings.estimate_target(_pos, max(48, min(94, _row['ovr'])))
            db.execute('UPDATE versions SET overall=?,method=? WHERE id=?',
                       (_new_ovr, 'FC27-calibrated', _vid))
            for _a, _v in zip(ratings.ATTR, _values):
                db.execute('UPDATE attributes SET value=? WHERE version_id=? AND attribute=?', (_v, _vid, _a))
            db.execute('INSERT OR REPLACE INTO version_calibration VALUES (?,?,?,?,?,?,?,?,?,?)',
                       (_vid, 'FC27', _row['id'], _row['ovr'], _new_ovr, _cur_ovr,
                        None, _row['club'], _key + ' (round 13 re-check)', 1))
            if 'plus' in _row and 'base' in _row:
                _seen = {}
                for _ea, _lvl in [(s, 3) for s in _row['plus']] + [(s, 2) for s in _row['base']]:
                    _fs = EA_TO_FD.get(_ea)
                    if not _fs:
                        continue
                    if (_fs in GK_STYLES) != (_pos == 'GK'):
                        continue
                    _seen[_fs] = max(_seen.get(_fs, 0), _lvl)
                if _seen:
                    report['styles_versions'] += 1
                    for _sid, _lvl in _seen.items():
                        _ev = json.dumps({'source': 'FC27', 'fc_id': _row['id'],
                                          'ea_style': [k for k, v in EA_TO_FD.items() if v == _sid][0],
                                          'fd_style': _sid, 'level': _lvl,
                                          'match': _key + ' (round 13 re-check)'}, ensure_ascii=False)
                        db.execute('INSERT OR IGNORE INTO version_playstyles VALUES (?,?,?,?,1)',
                                   (_vid, _sid, _lvl, _ev))
                        report['styles_inserted'] += db.execute('SELECT changes()').fetchone()[0]
            r13_recheck['changed'] += 1
            r13_recheck_league[r13_club_league.get(_club, 'TOP100-outros')] += 1
            r13_recheck['divergences'].append(
                [_name, _title, _pos, _cur_ovr, _new_ovr, _row['ovr'], _diff, _label, _key])
    r13_recheck['by_league'] = [[t, n] for t, n in r13_recheck_league.most_common()]
    report['r13_recheck'] = r13_recheck
    # Recompute pending >=75 from the DB (cumulative, after this run).
    report['pending_ovr_75plus']=[list(r) for r in db.execute("""SELECT v.person_id,p.name,c.title,v.position,v.overall
        FROM versions v JOIN history.people p ON p.id=v.person_id JOIN history.clubs c ON c.id=v.club_id
        WHERE v.season='2026/27' AND v.method='FD-v0.2' AND v.overall>=75""")]
    report['pending_by_club']=[[t,n] for t,n in pending_by_club.most_common(30)]
    report['fc25_by_league']=[[t,n] for t,n in fc25_by_league.most_common()]
    report['fc27ovr_by_club']=[[t,n] for t,n in fc27ovr_by_club.most_common()]
    report['fc27full_by_club']=[[t,n] for t,n in fc27full_by_club.most_common()]
    report['r13_by_source']=[[t,n] for t,n in r13_by_source.most_common()]
    report['efootball_by_club']=[[t,n] for t,n in efoot_by_club.most_common()]
    report['pesdb_by_club']=[[t,n] for t,n in pesdb_by_club.most_common()]
    report['pesdb2021_by_club']=[[t,n] for t,n in pesdb2021_by_club.most_common()]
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
            _m,_k=match_efootball(_fd,efoot_idx,short_counters)
            if _m:
                _conv=efoot_to_fd(_m['ovr'])
                if _conv!=_ovr:
                    report['efootball_divergences'].append([_name,_title,_pos,_ovr,_conv,_m['ovr'],_k])
    # Round 5: same audit for pesdb (audit only, never overwritten).
    if pesdb_rows:
        for _vid,_pid,_club,_pos,_ovr,_method,_name,_title in db.execute("""SELECT v.id,v.person_id,v.club_id,v.position,v.overall,v.method,p.name,c.title FROM versions v
            JOIN history.people p ON p.id=v.person_id JOIN history.clubs c ON c.id=v.club_id
            WHERE v.season='2026/27' AND EXISTS (SELECT 1 FROM version_calibration vc2 WHERE vc2.version_id=v.id AND vc2.source='FC26')"""):
            _fd={'names':{norm_name(_name)},'club':norm_club(_title),'pos':_pos,'nat':None,'birth_year':None}
            _m,_k=match_pesdb(_fd,pesdb_idx,short_counters)
            if _m:
                _conv=efoot_to_fd(_m['ovr'])
                if _conv!=_ovr:
                    report['pesdb_divergences'].append([_name,_title,_pos,_ovr,_conv,_m['ovr'],_k])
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
        'pesdb_matched_total':db.execute("SELECT count(*) FROM version_calibration WHERE source='pesdb'").fetchone()[0],
        'pesdb2021_matched_total':db.execute("SELECT count(*) FROM version_calibration WHERE source='PES2021'").fetchone()[0],
        'fc25_matched_total':db.execute("SELECT count(*) FROM version_calibration WHERE source='FC25'").fetchone()[0],
        'fc25_matched_this_run':report['fc25_matched'],
        'fc25_changed_this_run':report['fc25_changed'],
        'fc27ovr_matched_total':db.execute("SELECT count(*) FROM version_calibration WHERE source='FC27'").fetchone()[0],
        'fc27ovr_matched_this_run':report['fc27ovr_matched'],
        'fc27ovr_changed_this_run':report['fc27ovr_changed'],
        'fc27full_matched_total':db.execute("SELECT count(*) FROM version_calibration WHERE source='FC27' AND match_key LIKE '%FC27 full%'").fetchone()[0],
        'fc27full_matched_this_run':report['fc27full_matched'],
        'fc27full_changed_this_run':report['fc27full_changed'],
        'subseq_matched_total':db.execute("SELECT count(*) FROM version_calibration WHERE match_key LIKE '%subsequence%'").fetchone()[0],
        'subseq_fc26_this_run':report['subseq_fc26'],
        'subseq_fc27full_this_run':report['subseq_fc27full'],
        'efootball_matched_this_run':report['efootball_matched'],
        'efootball_changed_this_run':report['efootball_changed'],
        'pesdb_matched_this_run':report['pesdb_matched'],
        'pesdb_changed_this_run':report['pesdb_changed'],
        'pesdb2021_matched_this_run':report['pesdb2021_matched'],
        'pesdb2021_changed_this_run':report['pesdb2021_changed'],
        'r13_matched_this_run':report['r13_matched'],
        'r13_changed_this_run':report['r13_changed'],
        'r13_recheck_checked_this_run':report['r13_recheck'].get('checked', 0),
        'r13_recheck_changed_this_run':report['r13_recheck'].get('changed', 0),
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
    deltas_pb=[r[0]-r[1] for r in db.execute("SELECT fc_overall,old_overall FROM version_calibration WHERE source='pesdb'")]
    if deltas_pb:
        import statistics
        report['ovr_delta_pesdb_minus_fd']={'mean':round(statistics.mean(deltas_pb),2),'median':statistics.median(deltas_pb),'min':min(deltas_pb),'max':max(deltas_pb)}
    deltas_p21=[r[0]-r[1] for r in db.execute("SELECT fc_overall,old_overall FROM version_calibration WHERE source='PES2021'")]
    if deltas_p21:
        import statistics
        report['ovr_delta_pesdb2021_minus_fd']={'mean':round(statistics.mean(deltas_p21),2),'median':statistics.median(deltas_p21),'min':min(deltas_p21),'max':max(deltas_p21)}
    deltas_27=[r[0]-r[1] for r in db.execute("SELECT fc_overall,old_overall FROM version_calibration WHERE source='FC27'")]
    if deltas_27:
        import statistics
        report['ovr_delta_fc27_minus_fd']={'mean':round(statistics.mean(deltas_27),2),'median':statistics.median(deltas_27),'min':min(deltas_27),'max':max(deltas_27)}
    deltas_25=[r[0]-r[1] for r in db.execute("SELECT fc_overall,old_overall FROM version_calibration WHERE source='FC25'")]
    if deltas_25:
        import statistics
        report['ovr_delta_fc25_minus_fd']={'mean':round(statistics.mean(deltas_25),2),'median':statistics.median(deltas_25),'min':min(deltas_25),'max':max(deltas_25)}
    db.commit(); db.close()
    # Round 8 recorded the divergence resolutions in this same file; the
    # report dict is rebuilt every run, so carry them over instead of
    # wiping them.
    try:
        _old = json.loads((ROOT / 'calibration_report.json').read_text(encoding='utf-8'))
        for _k in ('divergence_resolutions', 'divergence_resolutions_applied'):
            if _k in _old:
                report[_k] = _old[_k]
        # Round 13 re-check results are per-run too (a re-run finds
        # nothing left to correct), so carry them over as well.
        if not report.get('r13_recheck', {}).get('divergences') and _old.get('r13_recheck', {}).get('divergences'):
            report['r13_recheck'] = _old['r13_recheck']
    except (FileNotFoundError, json.JSONDecodeError):
        pass
    (ROOT/'calibration_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k not in ('pending_ovr_75plus','ambiguous_names','club_aliases_applied','pending_by_club','efootball_matches','efootball_single_token_matches','efootball_divergences','efootball_by_club','pesdb_matches','pesdb_single_token_matches','pesdb_divergences','pesdb_by_club','pesdb2021_matches','pesdb2021_single_token_matches','pesdb2021_divergences','pesdb2021_by_club','fc25_matches','fc25_by_league','fc27ovr_matches','fc27ovr_by_club')},ensure_ascii=False,indent=2))
    print('pending_ovr_75plus:',len(report['pending_ovr_75plus']),'ambiguous:',len(report['ambiguous_names']))
    print('pending_by_club top10:', report['pending_by_club'][:10])
    print('efootball_by_club:', report['efootball_by_club'])
    print('efootball_single_token_matches:', report['efootball_single_token_matches'])
    print('efootball_divergences:', report['efootball_divergences'])
    print('pesdb_by_club:', report['pesdb_by_club'])
    print('pesdb_single_token_matches:', report['pesdb_single_token_matches'])
    print('pesdb_divergences:', report['pesdb_divergences'])
    print('pesdb2021_by_club:', report['pesdb2021_by_club'])
    print('pesdb2021_matches:', report['pesdb2021_matches'])
    print('pesdb2021_single_token_matches:', report['pesdb2021_single_token_matches'])
    print('pesdb2021_divergences:', report['pesdb2021_divergences'])
    print('fc25_by_league:', report['fc25_by_league'])
    print('fc27ovr_by_club:', report['fc27ovr_by_club'])
    print('fc27full_by_club:', report['fc27full_by_club'])
    print('subseq_matches:', report['subseq_matches'][:10], 'fc26:', report['subseq_fc26'], 'fc27full:', report['subseq_fc27full'])
    print('fc27full_matches sample:', report['fc27full_matches'][:10])
    print('fc27ovr_matches sample:', report['fc27ovr_matches'][:10])
    print('fc25_matches sample:', report['fc25_matches'][:10])
    print('corinthians:', corinthians)
if __name__=='__main__': main()
