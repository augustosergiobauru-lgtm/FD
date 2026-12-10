# FD Round 16 — history research working notes (2026-12-09)

Method: for each case search `"historyQID" name` and `"candidateQID" name`; the search
engine sometimes returns the Wikidata page or Special:EntityData (.n3/.jsonld) with
P569 (DOB) and sitelinks. Link ONLY on matching full DOB or strong corroboration.
Reject ONLY when both sides are identified and differ. Otherwise still_pending.
reep_* candidates cannot be verified via Wikidata -> pending unless unequivocal.

## LINKED (0 so far)

## REJECTED
- Q2094185 Sean Maguire -> Q17712339: history = British actor/singer b. 18 Apr 1976
  Ilford (https://www.wikidata.org/wiki/Q2094185); candidate = footballer, P569
  1994-05-01, en sitelink "Sean Maguire (footballer)". Different people.
- Q2299139 Ben Parker -> Q994163: history = Marvel fictional character Uncle Ben
  (https://www.wikidata.org/wiki/Special:EntityData/Q2299139.jsonld ; Golden confirms
  Wikidata ID Q2299139 = fictional character); candidate = footballer. Different.
- Q65621774 Christian Wiesner -> Q1082299: history = Austrian ichthyologist
  (https://www.wikidata.org/wiki/Q65621774); candidate = German association
  football player, DOB 22 Sep 1981 (https://www.wikidata.org/wiki/Q1082299).
  Different people.
- Q1342300 Mark Jackson -> Q6768218: history = American basketball player/coach
  b. 1 Apr 1965 Brooklyn (Wikidata Q1342300); candidate = English footballer
  Mark Graham Jackson b. 30 Sep 1977 Leeds (https://www.wikidata.org/wiki/Q6768218).
  Different people.
- Q2526170 Dario Šarić -> Q43379383: history Q2526170 = Croatian BASKETBALL
  player Dario Šarić, b. 8 Apr 1994, Šibenik (Wikimedia Commons category
  "Authority file Q2526170"; verifiedhandles.org lists Wikidata Q2526170 for
  the basketball player). Candidate = footballer Dario Šarić b. 30 May 1997,
  Cento, Italy, MF, Antalyaspor, Bosnia NT
  (https://en.wikipedia.org/wiki/Dario_%C5%A0ari%C4%87_(footballer)). Different
  people. REJECTED.
- Q64515469 Lee Jae-wook -> Q117133775: history Q64515469 = the Korean ACTOR
  Lee Jae-wook (Wikimedia Commons file "Lee Jae-wook at Chanel Coco Crush
  Photocall event.jpg" usage lists www.wikidata.org Q64515469 and en.wikipedia
  Lee Jae-wook the actor). Candidate Q117133775 IS the Wikidata page: South
  Korean soccer player, DOB 9 March 2001, 170 cm
  (https://www.wikidata.org/wiki/Q117133775); MF, Ulsan Hyundai → Seongnam FC.
  Different people. REJECTED.

## STILL PENDING (researched, no safe link)
- Q4598156 Adam Hardy -> Q60462216: neither QID surfaced a Wikidata page in search.
  Only notable footballer Adam Hardy b. 22 Feb 1983, Uitenhage, South Africa.
- Q2315329 Francesco D'Aniello -> Q102222959: history = Olympic trap shooter
  b. 21 Mar 1969 Nettuno (https://www.wikidata.org/wiki/Q2315329 ; Olympedia);
  candidate identity not verified in search.
- Q685898 Christoph Büchel -> Q133862296: history = Swiss artist b. 11 Sep 1966
  (https://www.wikidata.org/wiki/Q685898); candidate identity not verified.
- Q363981 Henrik Dettmann -> Q57580275: history = Finnish basketball coach;
  Wikidata DOB 5 Apr 1968 vs Wikipedia 5 Apr 1958 (conflict); candidate unverified.
- Q18097518 Patrick Baumann -> Q686365: history = FIBA secretary general
  b. 5 Aug 1967 Basel (Wikidata Q18097518); candidate identity not verified.
- Q616919 Paul Murphy -> Q16186391: history = Irish politician b. 13 Apr 1983
  Dublin (https://www.wikidata.org/wiki/Q616919 ; OpenSanctions); candidate
  identity not verified in search.
- Q4717521 Alex Morris -> Q111947205: neither QID surfaced a Wikidata page.
  Name search: male footballer Alex Morris, defender, Harborough Town, b. 10 Apr 1999
  (FotMob); also a female Alex Morris (Oklahoma State wingback) and Alex Morris the
  Crewe Alexandra manager exist. Ambiguous — pending.
- Q1960154 Gary Tierney -> Q5526063: neither QID surfaced; no notable footballer
  Gary Tierney found. Pending.
- Q6037541 Murat Özkan -> Q134302972: neither QID surfaced; no notable footballer
  Murat Özkan found (namesakes: TRNC minister Özkan Murat b. 1957, FIDE chess
  player b. 1979, history professor). Pending.
- Q356871 Anderson Silva -> Q66685948: history = MMA fighter "The Spider"
  b. 14 Apr 1975 São Paulo (Wikidata Q356871); candidate identity not verified.
- Q5997541 İbrahim Öztürk -> Q343404: neither QID surfaced. Name search:
  footballer İbrahim Öztürk, Bursaspor defender, b. 21 Jun 1981 (StatMuse);
  also a shooter b. 2 Apr 1978. Pending.
- Q3838134 Luca Franchini -> Q3838141: candidate = footballer Luca Franchini
  b. 31 Dec 1983 Milan, defender, Inter (sitelinks en/it Wikipedia in .jsonld);
  history QID identity not verified despite extra search. Pending.
- Q3093952 Gabriel Ríos -> Q5873557: history = Puerto Rican singer/songwriter
  b. 25 Aug 1978 San Juan (Wikidata Q3093952); candidate identity not verified.
- Q473425 Thomas Rudolph -> Q1621587: history = German luger b. 15 Jun 1970
  Erfurt (Wikidata Q473425, Olympedia); candidate identity not verified.
- Q19661418 Park Sang-Hyeon -> Q16081677: history QID not surfaced. Name search:
  Wikipedia "Park Sang-hyeon" = South Korean sledge hockey player b. 9 Sep 1973;
  footballers Park Sang-hyuk (Gangwon, b. 13 Jun 2002) and Park Sang-hyun
  (centre-back, b. 14 Oct 2005) also exist. Candidate Q16081677 not yet checked.
- Q21448995 Denner -> Q132798667: neither QID surfaced a Wikidata page.
  Multiple footballers named Denner: b. 21 Nov 1993 (Paulino Barbosa, LB),
  b. 30 Dec 1999 (Fernando Melz, MF), b. 25 Feb 2008 (Alves Evangelista
  Pereira, LB, Chelsea). QID identities not corroborated — ambiguous. Pending.
- Q2624417 Renê -> Q137427343: QID searches did not distinguish. Two notable
  footballers named Renê: Renê Rodrigues Martins, LB, b. 14 Sep 1992
  (Fluminense); Carlos Renê de Sousa Ferreira, FW, b. 7 Oct 2003 (Vitória).
  Which QID is which is not corroborated — ambiguous, do not link. Pending.
- Q120726 Don Anding -> Q16150358: history QID search returned only unrelated
  results (MTR contract number Q120726, auction ref); targeted "wikidata" search
  also failed. Candidate Q16150358 IS the Wikidata page: American soccer player,
  DOB 31 May 1991, Amity Harbor NY, forward, Philadelphia Union
  (https://www.wikidata.org/wiki/Q16150358 ; MLS). History identity not verified
  — name match only. Pending.
- Q5258931 Dennis Schmitt -> Q39078948: candidate Q39078948 IS the Wikidata
  page: German soccer player, DOB 27 May 1993, Aschaffenburg, Mainz 05 II /
  Würzburger Kickers (https://www.wikidata.org/wiki/Q39078948 ;
  https://en.wikipedia.org/wiki/Dennis_Schmitt_(footballer)). History QID not
  surfaced (targeted "wikidata" search failed). History identity not verified —
  name match only. Pending.
- Q1851455 Stefano Bonomo -> Q20807010: candidate Q20807010 confirmed via
  Wikimedia Commons category: American soccer player, DOB 25 Jan 1993,
  Hillsborough, US/Italy citizenship, NY Red Bulls II / Sacramento Republic
  (https://commons.wikimedia.org/wiki/Category:Stefano_Bonomo). History QID not
  surfaced (targeted "wikidata" search failed). History identity not verified —
  name match only. Pending.
- Q10332286 Morato -> Q85786276: neither QID surfaced. Two notable footballers
  named Morato: CB b. 30 Jun 2001 (Benfica/Nottm Forest/West Ham, born Francisco
  Morato, Brazil, Portugal nationality) and FW b. 1 Sep 1992 (Al-Wehda, Brazil).
  QID identities not corroborated — ambiguous. Pending.
- Q107521279 Mohammed Hilal -> Q54862586: neither QID surfaced. Namesakes:
  Hilal Mohammed Ibrahim, Qatari defender, DOB disputed (23 May 1993 per
  Sportradar/BeSoccer vs 25 Mar 1993 per FotMob); Mohammed Helal Khalifah
  Al-Nuaimi, Emirati midfielder, b. 10 Aug 1995 (Ajman/Al Ain). QID identities
  not corroborated — ambiguous. Pending.
- Q109479576 Welinton -> Q970674: neither QID surfaced. Three notable
  footballers named Welinton: CB b. 10 Apr 1989 (Souza Silva, Flamengo);
  Welinton Júnior, FW, b. 8 Jun 1993 (Portimonense); winger b. 30 Jun 1999
  (Macedo dos Santos, Santa Clara). QID identities not corroborated —
  ambiguous. Pending.
- Q97188810 David Trivunic -> Q106957501: neither QID surfaced. Only one
  notable David Trivunic: German DM, b. 30 Jan 2001, FC Nöttingen / Karlsruher
  SC youth (Sportradar). History QID identity not verified — name match only.
  Pending. (Not David Trivino, French MF b. 16 Apr 1973, Gueugnon — different
  spelling/person.)
- Q2526170 Dario Šarić -> Q43379383: neither QID surfaced. Footballer Dario
  Šarić b. 30 May 1997, Cento, Italy, MF, Antalyaspor, Bosnia NT
  (https://en.wikipedia.org/wiki/Dario_%C5%A0ari%C4%87_(footballer)). But a
  namesake basketball player Dario Šarić (Croatian, b. 8 Apr 1994) also exists,
  and low Q2526170 may be him. Checking whether Q2526170 = basketball player.
- Q119173276 Serdar Yıldırım -> Q136592032: neither QID surfaced. Footballer
  Serdar Yıldırım (FMInside: DR/MC/AMC, Çayeli Spor 2025, Kahramanmaraş,
  23 Elazığ, Erzurumspor) — no DOB found in results. Namesakes: Sercan
  Yıldırım (FW, b. 5 Apr 1990), Serdar Yıldırım the actor (b. 1 Apr 1984),
  O. Yıldırım (b. 2 Apr 2001). QID identities not corroborated. Pending.
- Q139446026 Odel Offiah -> Q108267783: neither QID surfaced. Only one notable
  Odel Offiah: Odeluga Joshua Offiah, b. 26 Oct 2002, Camden, defender,
  Preston North End (ex Brighton/Blackpool/Hearts)
  (https://en.wikipedia.org/wiki/Odel_Offiah). History QID identity not
  verified — name match only. Pending.
- Q5413053 Cheikh Fall -> Q123553186: history QID not yet checked. Two
  footballers named Cheikh Fall: CM b. 25 Feb 2004 (Pau, ex Saint-Étienne,
  Senegal) and MF b. 1 Jul 2007 (Al Riyadh, Senegal). Candidate QID not yet
  checked. Ambiguous so far. Pending.
- Q141470026 Gian Nardelli -> Q125288311: neither QID surfaced. Only one
  notable Gian Nardelli: CB b. 11 Mar 2000, Reconquista, Argentina;
  Colón/Tigre/Vinotinto/Temperley/Deportivo Cuenca. History QID identity not
  verified — name match only. Pending.
- Q782057 Nicolas Oliveira -> Q120987118: neither QID surfaced. Notable
  "Nicolas Oliveira": full-back b. 6 Feb 2004, Oviedo, Spain, Germany U19,
  Jahn Regensburg (https://en.wikipedia.org/wiki/Nicolas_Oliveira_(footballer,_born_2004)).
  But low history Q782057 (~2013) is unlikely to be a 2004-born player; other
  namesakes exist (Brazilian LB Nicolas b. 15 Jul 2000; striker Nicolas b. 4 Oct
  1989; Nicolás Olivera, Uruguay, b. 17 Feb 1993). QID identities not
  corroborated. Pending.
- Q141385556 Aleksandar Bozhilov -> Q97139901: neither QID surfaced. Only one
  notable Aleksandar Bozhilov: MF b. 23 Feb 2006, Sofia, Bulgaria; Levski /
  CSKA II / Fratria (https://en.wikipedia.org/wiki/Aleksandar_Bozhilov).
  History QID identity not verified — name match only. Pending.
- Q125761309 Breno -> Q118592235: neither QID surfaced. Many Brenos: MF b. 6
  Jun 2004 (Torreense/Vitória); CB b. 22 May 2002 (Vila Nova/Coritiba); DF b.
  25 Jun 2008 (RB Bragantino); DM b. 1 Sep 2000 (Figueirense/Goiás/Botafogo).
  QID identities not corroborated — ambiguous. Pending.
- Q26701442 João Mário -> Q6298271: candidate Q6298271 IS the Wikidata page:
  João Mário Naval da Costa Eduardo, b. 19 Jan 1993, Porto, Portugal, AEK
  Athens, Portugal NT (https://commons.wikimedia.org/wiki/Category:João_Mário;
  papalocal). History QID not surfaced. Multiple João Mários exist (b. 2000 RB
  Porto/Juventus/Fiorentina; b. Jan 1993 MF; b. Oct 1993 FW Bissau-Guinean).
  History identity not verified — name match only. Pending.
- Q131541941 Ahmet Aslan -> Q123202448: neither QID surfaced. Only one notable
  Ahmet Aslan: DM b. 29 Jun 2001, Ankara, Türkiye, Bodrum FK
  (https://en.wikipedia.org/wiki/Ahmet_Aslan_(footballer)). Not Ahmet Arslan
  (b. 30 Mar 1994, German, Aliağa). History QID identity not verified — name
  match only. Pending.
- Q140727021 Ivan Miličević -> Q3804738: neither QID surfaced. Two notable
  Ivan Miličevićs: LB b. 16 Jul 1998, Split, AC Horsens, BIH U21/U19
  (https://en.wikipedia.org/wiki/Ivan_Mili%C4%8Devi%C4%87_(footballer,_born_1998))
  and FW b. 11 Feb 1988, Osijek, SV Prackenbach. QID identities not
  corroborated — ambiguous. Pending.
- Q141494386 Jayder Asprilla -> Q136226300: neither QID surfaced. Only one
  notable Jayder Asprilla: FW b. 20 Mar 2003, Colombia, Atlético Nacional →
  FC Sheriff Tiraspol (UEFA: DOB 20/3/2003, Colombia, FW #19 —
  https://www.uefa.com/uefaconferenceleague/clubs/players/250221248--jayder-asprilla/).
  History QID identity not verified — name match only. Pending.
- Q140318368 Juan Muñoz -> Q107489912: neither QID surfaced. Notable Juan
  Muñoz: FW b. 12 Nov 1995, Utrera, Spain, União Leiria
  (https://en.wikipedia.org/wiki/Juan_Mu%C3%B1oz_(footballer,_born_1995)); also
  a defender b. 11 Jan 1985 (Spanish–Swiss). QID identities not corroborated.
  Pending.
- Q139940162 Tiago Silva -> Q2707729: candidate Q2707729 IS the Wikidata page:
  Tiago Silva dos Santos, b. 4 Apr 1979, Taquari, Brazil, defender,
  Palmeiras/CSKA Sofia/Genk, Bulgaria NT once (biography.guide: "Wikidata:
  Q2707729"). History QID not surfaced. Multiple Tiago Silvas exist (b. 1993 CM
  Al-Shamal; b. 2000 GK Zira; b. 2007 MF Porto B; b. 1979 defender). History
  identity not verified — name match only. Pending.
- Q141494402 Filipe Almeida -> Q122227345: neither QID surfaced. Only one
  notable Filipe Almeida: CB Filipe Rafael Vieira Almeida, b. 5 Jul 1997,
  Famalicão, Portugal, Pyunik (ex Feirense) — note FotMob header says 4 Jul
  1997 but its FAQ/KickoffScore say 5 Jul 1997. History QID identity not
  verified — name match only. Pending.
- Q131516044 Victor Hugo -> Q136412475: neither QID surfaced. Many Victor
  Hugos: MF b. 11 May 2004 (Flamengo/Atlético-MG); MF b. 10 May 2004
  (Ajman/Vitão); LB b. 12 Dec 2008 (Sport Recife); MF b. 22 Aug 2009
  (Botafogo); GK b. 10 Jul 2006 (Sport Recife); DF b. 27 Sep 2001 (Paide).
  QID identities not corroborated — ambiguous. Pending.
- Q140658309 Alexander Robinson -> Q5666230: candidate Q5666230 IS the
  Wikidata page: Costa Rican footballer Alexander Robinson Delgado, DOB
  21 Nov 1988 (https://www.wikidata.org/wiki/Q5666230); CB, San José, Antigua
  (https://en.wikipedia.org/wiki/Alexander_Robinson_(Costa_Rican_footballer)).
  History QID not surfaced. Other namesake: GK b. 9 Mar 2005, Australia,
  Macarthur Bulls. History identity not verified — name match only. Pending.
- Q141496726 Sékou Gassama -> Q56223390: neither QID surfaced. Two distinct
  Sékou Gassamas: RW/MF b. 4 Jan 2001, Mali, Ajman (ex Al-Ain/Kalba/Al Bataeh);
  and FW Sekou Gassama Cissokho b. 6 May 1995, Granollers, Spain, Senegal U20,
  Rasisalai United (ex Valladolid/Málaga/Anorthosis/Eldense)
  (https://en.wikipedia.org/wiki/Sekou_Gassama). QID identities not
  corroborated — ambiguous. Pending.
- Q141752225 Mahmoud Salah -> Q29206737: neither QID surfaced. Two notable
  Mahmoud Salahs: LW b. 22 Sep 2007, El Mahalla, Egypt, Ghazl El Mahalla →
  Al Ahly, Egypt U20 (https://en.wikipedia.org/wiki/Mahmoud_Salah_(footballer,_born_2007));
  and LM b. 10 Oct 1994, Aswan SC (ex Pyramids/Petrojet/ENPPI). QID identities
  not corroborated — ambiguous. Pending.
- Q141302693 Franco Rossi -> Q133481064: neither QID surfaced. Only one
  notable Franco Rossi: FW Franco Andrés Rossi Donazar, b. 26 Jun 2002, Pando,
  Uruguay, Chapecoense (loan from Toluca), ex Cerro Largo/Tacuarembó
  (https://en.wikipedia.org/wiki/Franco_Andr%C3%A9s_Rossi_Donazar). Note:
  SportPremi says "26 February 2002" — likely a typo; Wikipedia/FotMob/
  Sportradar/SoFIFA all say 26 June 2002. History QID identity not verified —
  name match only. Pending.
- Q139892525 Jorge Domínguez -> Q1703802: neither QID surfaced. Multiple Jorge
  Domínguezes: CB b. 21 Dec 2009, Madrid, Atlético Madrid, Spain U17
  (https://en.wikipedia.org/wiki/Jorge_Dom%C3%ADnguez_(footballer,_born_2009));
  FW b. 19/20 Aug 2000 (FotMob gives both dates), Numancia; striker b. 7 Mar
  1959, Buenos Aires, d. 2023 (Boca/Nice). QID identities not corroborated —
  ambiguous. Pending.
- Q142102052 Gabi -> Q97692970: candidate Q97692970 IS the Wikidata page:
  Gabi — Francisca Gabriela Morais da Rocha, Brazilian association football
  player (female) (https://www.wikidata.org/wiki/Special:EntityData/Q97692970.json).
  History QID not surfaced. Many "Gabi" footballers exist: MF b. 18 Apr 2000
  (Casa Pia); DM b. 10 Jul 1983 (Atlético Madrid); Gabriel Magalhães (Arsenal);
  Gabi Nunes FW b. 10 Mar 1997 (Atlético Madrid women). History identity not
  verified — name match only. Pending.
- Q141305899 Alejandro Cárdenas -> Q5486451: history Q141305899 IS the
  Wikidata page: Mexican footballer (born 2006)
  (https://www.wikidata.org/wiki/Q141305899); FW b. 28 Jul 2006, Mérida,
  América (https://en.wikipedia.org/wiki/Alejandro_C%C3%A1rdenas_(footballer)).
  Candidate Q5486451 NOT surfaced — low number could be the indoor-soccer
  Alejandro Cardenas b. 7 Jun 1968, Mexico City. Candidate identity not
  verified — do not link. Pending.
- Q139072797 Gilberto dos Santos -> Q5561416: neither QID surfaced. Many
  Gilbertos: striker Gilberto dos Santos b. 27 Aug 1975 (Lebanon NT);
  DM Gilberto dos Santos Souza Júnior b. 20 Oct 1988; RB Gilberto Junior Leite
  dos Santos b. 27 Mar 2005 (Athletico Paranaense); MF b. 20 Nov 1976
  (Benfica); striker Gilberto b. 5 Jun 1989 (Londrina). QID identities not
  corroborated — ambiguous. Pending.
- Q141494194 Matías Espíndola -> Q10887903: neither QID surfaced as a
  Wikidata page. Single notable player: Matías Román Espíndola, b. 26 Nov
  2003, Florida, Argentina, MF, Tigre -> Deportivo Maldonado -> Necaxa
  (https://en.wikipedia.org/wiki/Mat%C3%ADas_Esp%C3%ADndola). QID identities
  not corroborated (candidate Q10887903 is an old ~2014 number, unverified
  for this player). Pending.
- Q140460559 Mathías Tomás -> Q123396822: neither QID surfaced as a Wikidata
  page. Single notable player: Mathías Adrián Tomás Borges, b. 30 Jan 2001,
  Canelones, Uruguay, MF, Puebla (ex Thun/APOEL/Panserraikos)
  (https://en.wikipedia.org/wiki/Math%C3%ADas_Tom%C3%A1s). QID identities not
  corroborated. Pending.
- Q138508791 Luca Klimowicz -> Q132863140: neither QID surfaced as a Wikidata
  page. Single notable player: Luca Klimowicz, FW b. 19 May 2004, Argentina,
  son of Javier Klimowicz, Instituto -> Imbabura -> Emelec. QID identities
  not corroborated. Pending.
- Q141900624 Andrés González -> Q773975: neither QID surfaced as a Wikidata
  page. Multiple namesakes: FW b. 29 Jun 2006 (Remo, Colombia); GK b. 22 Jun
  1990 (Venezuela); CB b. 8 Jan 1984 (Colombia); DF b. 22 Mar 1949 (Real
  Madrid); RB b. 2 Mar 1988 (Spain). Candidate Q773975 is a ~2012 number and
  cannot be the 2006-born forward. QID identities not corroborated —
  ambiguous. Pending.
- Q141260783 José Parodi -> Q2392106: candidate Q2392106 IS the Wikidata page:
  José Parodi, Paraguayan footballer (1932-2006), DOB 30 Aug 1932, Luque,
  striker, Nîmes (https://www.wikidata.org/wiki/Q2392106). History QID not
  surfaced. Current notable José Parodi is Jose Antonio Parodi, DM b. 27 Sep
  1997, Peru, Comerciantes Unidos — but history identity not verified, so no
  rejection per rule. Pending.
- Q140533453 Beñat de Jesús -> Q115676637: candidate Q115676637 corroborated
  via ask-oracle page embedding the QID: Beñat de Jesús Domingo, b. 22 Jan
  2002, Larrabetzu, RB, Cádiz (https://www.ask-oracle.com/birth-chart/q115676637/;
  https://en.wikipedia.org/wiki/Be%C3%B1at_de_Jes%C3%BAs). History QID not
  surfaced — identity not verified, name match only. Pending.
- Q141306669 Víctor Sánchez -> Q545968: candidate Q545968 verified via
  crownarchives: "Víctor Sánchez (footballer, born 1976)", Víctor Sánchez
  del Amo, b. 23 Feb 1976, Spanish RM, now Kalba manager
  (https://crownarchives.com/article/Victor_Sanchez_del_Amo). History QID
  not surfaced. Other Víctor Sánchezes: b. 1987 (Mata, Espanyol), b. 2002
  (Morales, Córdoba FW — the likely history person, but QID identity not
  corroborated, same as in the nationality round). Pending.
- Q135012264 Mohamed Hamdi -> Q126938854: neither QID surfaced. Many
  namesakes: MF b. 26 Feb 2003 (ENPPI, Egypt Olympic 2024); ST b. 13 Dec
  1991 (Olympic El Qanah); MF b. 8 Mar 1993 (Olympique Dcheïra, Morocco);
  DF b. 1 Jun 2000 (Zamalek); LB Mohamed Hamdy b. 15 Mar 1995 (Pyramids);
  MF b. 4 Apr 2003 (Kahrbaa Ismailia). QID identities not corroborated —
  ambiguous. Pending.
- Q139022904 Edenilson -> Q1707749: candidate Q1707749 IS verified via
  Wikimedia Commons category "Edenílson Andrade dos Santos", authority file
  Q1707749, DOB 18 Dec 1989, Porto Alegre, Brazil, Botafogo
  (https://commons.wikimedia.org/wiki/Category:Eden%C3%ADlson_Andrade_dos_Santos).
  History QID not surfaced. Other Edenilson: b. 17 Jun 2005 (Vitória CB/DM).
  History identity not verified — name match only. Pending.
- Q140329624 Ángel Obando -> Q8076872: candidate Q8076872 IS the Wikidata
  page: Ángel Obando, Honduran footballer, Ángel Antonio Obando, b. 3 Jun
  1956, Honduras, FW, Motagua 1972-1986
  (https://www.wikidata.org/wiki/Q8076872). History QID not surfaced. Current
  notable Ángel Obando is the Peruvian DF b. 20 Jun 2006, FBC Melgar — but
  history identity not verified, so no rejection per rule. Pending.
- Q139736272 Aleksandr Morozov -> Q60694880: neither QID surfaced as a
  Wikidata page. Two footballers: CF b. 18 Apr 2006 (Akron Tolyatti) and MF
  b. 12 Oct 2006 (Torpedo-M); also a basketball player b. 15 Aug 1990
  (CSKA). QID identities not corroborated — ambiguous. Pending.
- Q141098098 Stefan Golubović -> Q24085020: neither QID surfaced as a
  Wikidata page. Two footballers: FW b. 1 Aug 1996 (Čačak, Southern HK) and
  FW b. 17 Jul 2006 (Belgrade, FC Andorra). QID identities not corroborated
  — ambiguous (candidate Q24085020 is a 2015-era number, suggestive of the
  1996 player, but not verified). Pending.
- Q140128208 Vladimir Fedotov -> Q938413: candidate Q938413 IS the Wikidata
  page: Vladimir Fedotov, Russian footballer (1943-2009), Vladimir
  Grigoryevich Fedotov, DOB 18 Jan 1943, Moscow, striker, CSKA 1960-1975,
  USSR 22 caps (https://www.wikidata.org/wiki/Q938413; Golden confirms
  Wikidata ID Q938413). History QID not surfaced. Other Fedotovs: b. 12 Aug
  1966 (coach, ex-CSKA manager) and a young U17 LW/CF at Taraz (Kazakhstan).
  History identity not verified — no rejection per rule. Pending.
- Q140278446 Răzvan Radu -> Q7386859: neither QID surfaced as a Wikidata
  page. Two Răzvan Radus: LB Andrei Răzvan Radu b. 6 Jun 2006 (Dinamo
  București) and FW Răzvan Radu b. 25 Nov 1984 (Gloria Bistrița/Botoșani).
  Also Denis Răzvan Radu b. 25 Mar 2003 (Kayserispor). QID identities not
  corroborated — ambiguous. Pending.
- Q138989518 Nazar Voloshyn -> Q113585017: neither QID surfaced as a
  Wikidata page. Two Nazar Voloshyns: RW Nazar Ihorovych Voloshyn b. 17 Jun
  2003 (Dynamo Kyiv, Ukraine NT) and AM Nazar Ruslanovych Voloshyn b. 4 Sep
  2000 (Livyi Bereh Kyiv). Note FotMob's About text says 16 Jun 2003 but its
  FAQ and Wikipedia/Sportradar say 17 Jun 2003. QID identities not
  corroborated — ambiguous. Pending.
- Q140160886 Štěpán Langer -> Q136400791: neither QID surfaced as a Wikidata
  page. Single notable player: Štěpán Langer, MF b. 16 Aug 2000, Přerov,
  Czechia, Sigma Olomouc -> Zbrojovka Brno
  (https://en.wikipedia.org/wiki/%C5%A0t%C4%9Bp%C3%A1n_Langer). QID
  identities not corroborated. Pending.
- Q141505233 Rokas Filipavičius -> Q65261184: neither QID surfaced as a
  Wikidata page. Single notable player: Rokas Filipavičius, MF b. 22 Dec
  1999, Lithuania, Banga (ex Sūduva/Trakai/Atlantas), Lithuania NT debut.
  QID identities not corroborated. Pending.
- Q141496136 Ignas Venckus -> Q97219846: history Q141496136 IS the Wikidata
  page: Ignas Venckus, Lithuanian association football player (born 2001),
  DOB 17 July 2001, 191 cm (https://www.wikidata.org/wiki/Q141496136).
  Candidate Q97219846 NOT surfaced. Single notable player: FW b. 17 Jul
  2001, Banga, Lithuania NT. Candidate identity not verified — pending per
  the symmetric precedent (one side verified is not enough). Pending.
- Q141496074 Matas Ramanauskas -> Q65259826: neither QID surfaced as a
  Wikidata page. Single notable player: Matas Ramanauskas, MF b. 28 Jun
  2000, Lithuania, Banga -> FK Panevėžys, Lithuania NT
  (https://www.uefa.com/uefaconferenceleague/clubs/players/250103784--matas-ramanauskas/).
  QID identities not corroborated. Pending.
- Q140753318 Wallace -> Q109282941: neither QID surfaced. Multiple
  Wallaces: CB b. 14 Oct 1994 (Botafogo SP, ex Lazio/Braga/Monaco/Cruzeiro,
  Brazil U21); CB b. 26 Dec 1987 (Londrina, ex Flamengo/Corinthians/Grêmio);
  CB b. 6 Dec 2004 (Grêmio); DM b. 26 Jul 2004 (Madureira). QID identities
  not corroborated — ambiguous. Pending.
- Q141496077 Martin Ruskov -> Q138574366: neither QID surfaced as a
  Wikidata page. Single notable player: Martin Hristov Ruskov, CB b. 29 Aug
  2001, Mosomishte, Bulgaria, Lokomotiv Plovdiv
  (https://en.wikipedia.org/wiki/Martin_Ruskov). QID identities not
  corroborated. Pending.
- Q139806692 Rodrigo Freitas -> Q66675862: neither QID surfaced as a
  Wikidata page. Multiple Rodrigo Freitases: CB b. 17 Jun 1998 (Mafra,
  Brazil, ex São Paulo/Sheriff); ST b. 28 Apr 2002 (Shelbourne, Portugal);
  defender Rodrigo Fagundes b. 10 Mar 1987 (Criciúma). QID identities not
  corroborated — ambiguous. Pending.
- Q141253360 Tyler Martin -> Q4001146: history Q141253360 IS verified via
  biography.guide: "Wikidata: Q141253360", Tyler Martin b. 25 Dec 2007,
  English FW, Stoke City (ex Liverpool)
  (https://biography.guide/tyler-martin-association-football-player/).
  Candidate Q4001146 NOT surfaced as a Wikidata page. Note: Q4001146 is a
  2013-era number, unlikely to be the 2007-born forward who debuted in 2026,
  but candidate identity not verified — pending, not rejected. Pending.
- Q140753334 Andrés Rodríguez -> Q28334932: history QID appears only as a
  label in a Wikidata constraint report ("Andrés Rodríguez (Q140753334)",
  https://www.wikidata.org/wiki/Wikidata:Database_reports/Constraint_violations/P7359)
  — no DOB/identity. Multiple namesakes: MF b. 19 Jan 2000 (Cartaginés,
  Costa Rica); MF b. 8 Nov 2003 (U. Católica, Ecuador); CB b. 31 May 2002
  (Las Palmas, Spain); GK b. 18 Aug 1941 (Levante/Barça); Venezuelan at CE
  Carroi (Andorra). Candidate Q28334932 not surfaced. QID identities not
  corroborated — ambiguous. Pending.
- Q141593061 Iván Medina -> Q16580303: neither QID surfaced as a Wikidata
  page. Single notable player: Iván Medina Ortega, AM b. 3 Mar 2004, Telde,
  Spain, Las Palmas (https://en.wikipedia.org/wiki/Iv%C3%A1n_Medina_Ortega).
  Other namesake: Cruz Ivan Medina b. 24 Sep 2006 (San Jose Earthquakes,
  USA). QID identities not corroborated. Pending.
- Q141775575 Luke Mitchell -> Q56284082: neither QID surfaced as a Wikidata
  page. Single notable footballer: Luke James Mitchell, MF b. 29 Aug 2006,
  New Zealand, Wellington Phoenix
  (https://en.wikipedia.org/wiki/Luke_Mitchell_(footballer,_born_2006)).
  Other namesakes: AFL player Luke Mitchell (Carlton) and Creighton
  defender Luke Mitchell (Denver). Note almaidan says DOB 28 Aug 2006 vs
  Wikipedia/Sportradar/FotMob 29 Aug 2006 — minor conflict, irrelevant
  without a link. QID identities not corroborated. Pending.
- Q139986016 Tarek Alaa -> Q114630417: neither QID surfaced as a Wikidata
  page. Single notable player: Tarek Alaa, RB b. 5 Jan 2002, Behira, Egypt,
  ZED FC (ex Pyramids/Smouha), Egypt NT
  (https://pyramidsfc.com/en/pyramids-fc-announces-the-signing-of-tarek-alaa/).
  A low-quality sports-file.com page invents a different Tarek Alaa (b. 28
  Sep 1999/1997, Zamalek, $50M net worth) — not trusted. QID identities not
  corroborated. Pending.
- Q19667913 Nicolás Gabriel Sánchez -> Q2303530: candidate Q2303530 IS
  verified via ile.lat: "Nicolás Gabriel Sánchez — Argentine footballer.
  Date of birth: 1986-02-04. Structured information comes from Wikidata."
  (https://ile.lat/how_old_is/nicol-as-s-anchez-q2303530). CB, Buenos
  Aires, ex Nueva Chicago/River Plate/Godoy Cruz/Racing/Monterrey, now
  Monterrey U21 manager. History Q19667913 NOT surfaced. Other Nicolás
  Sánchezes: CM b. 21 Feb 1992 (Tristán Suárez); MF b. 26/27 May 1997
  (Deportivo Armenio). History identity not verified — name match only.
  Pending.
- Q707158 Nathan Jones -> Q10387537: candidate Q10387537 IS the Wikidata
  page: Nathan Jones, Welsh association football player and manager (born
  1973), Nathan Jason Jones (https://www.wikidata.org/wiki/Q10387537).
  History Q707158 NOT surfaced. Other Nathan Joneses: AFL player b. 20 Jan
  1988 (Melbourne); American football TE (Abilene Christian); Nate Jones b.
  23 Aug 2001 (Las Vegas Lights). History identity not verified — name
  match only. Pending.
- Q19661418 Park Sang-Hyeon -> Q16081677 (candidate check): candidate
  Q16081677 NOT surfaced as a Wikidata page. Multiple namesakes: Park
  Sang-hyeok b. 13 Jun 2002 (Gangwon, striker); Park Sang-hyun b. 14 Oct
  2005 (Gimpo, CM/CB); Park Sang-hyeok b. 1998 (Seongnam, MF); Park
  Sang-hyeon b. 22 Feb 2009 (Gaesung HS, DF). History QID also not
  surfaced (Wikipedia "Park Sang-hyeon" = South Korean sledge hockey player
  b. 9 Sep 1973). QID identities not corroborated — ambiguous. Pending.
- Q1418572 Daniel Brückner -> Q339312: candidate Q339312 IS verified via
  celestialdb: "Daniel Brückner, association football player, February 14,
  1981 · Rostock"
  (https://www.celestialdb.com/match?p1=daniel-bruckner-q339312&pick=person).
  Defender/AM, Werder Bremen II / Rot-Weiß Erfurt / Greuther Fürth / SC
  Paderborn (401 games). History Q1418572 NOT surfaced. History identity
  not verified — name match only. Pending.
- DOB_UNKNOWN CASES (history DOB unknown in the DB; link only if the
  history QID can be identified and matches the candidate on DOB or strong
  corroboration — same club+position+nationality+DOB year):
  - Q6589174 Marcus Winqvist -> Q6758547: history Q6589174 appears only as
    an authority identifier in a crownarchives article "List of Malmö FF
    players (1–24 appearances)"
    (https://crownarchives.com/article/Sven_Winqvist) — no DOB/identity.
    Candidate Q6758547 NOT surfaced. FBref has a Marcus Winqvist page but
    no DOB in the snippet. No DOB match can be established. Pending.
  - Q114577684 Kamel Larbi -> Q3192375: neither QID surfaced as a Wikidata
    page. Single notable player: Kamel Larbi, MF/FW b. 20 Feb 1985,
    Antibes, France, Nice/Lorient/MC Oran, Algeria 1 cap
    (https://en.wikipedia.org/wiki/Kamel_Larbi_(footballer)). History
    person's DOB/club unknown from the input; QID identities not
    corroborated. Pending.
  - Q119167281 Ali Bilgin -> Q573135: neither QID surfaced as a Wikidata
    page. Single notable player: Ali Bilgin, MF b. 17 Dec 1981, Essen,
    Germany, Rot-Weiss Essen / Antalyaspor / Fenerbahçe / Kayserispor /
    Kasımpaşa (https://en.wikipedia.org/wiki/Ali_Bilgin). Note StatMuse
    says birthdate 17 Oct 1981 — DFB data center and Wikipedia say 17 Dec
    1981. Other namesake: Ali Yahya Bilgin b. 1 Apr 2005 (RB, Silifke).
    History person's DOB unknown; QID identities not corroborated. Pending.
  - Q3441140 Romaric -> Q159319: candidate Q159319 IS verified via
    Wikidata EntityData JSON
    (https://www.wikidata.org/wiki/Special:EntityData/Q159319.json) and
    papalocal: Koffi Ndri Romaric, Ivorian footballer, b. 4 June 1983,
    Abidjan; Le Mans / Sevilla / Zaragoza / Espanyol / Bastia
    (https://en.wikipedia.org/wiki/Romaric_(footballer)). History Q3441140
    NOT surfaced. Other Romaric: Romaric Yapi b. 13 Jul 2000 (FC Lahti,
    France). History identity not verified — name match only. Pending.
  - Q5993000 Harun Tekin -> Q1587824: candidate Q1587824 IS verified via
    Wikimedia Commons category: Harun Tekin, Turkish association football
    player (born 1989), DOB 17 June 1989, Menemen, authority file Q1587824
    (https://commons.wikimedia.org/wiki/Category:Harun_Tekin); papalocal
    confirms Wikidata item Q1587824. GK, Fenerbahçe/Bursaspor/Kocaelispor,
    Turkey NT. History Q5993000 NOT surfaced. History identity not
    verified — name match only. Pending.
  - Q4629550 Josh Janniere -> Q6289020: candidate Q6289020 IS the Wikidata
    page: "Josh Janniere — Canadian soccer player"
    (https://www.wikidata.org/wiki/Q6289020); constraint report lists
    "Josh Janniere (Q6289020)" with an MLS player ID; statements include
    4 November 1992 (presumed DOB). TFC academy, signed by Colorado Mar
    2011, never played an MLS game (bigsoccer). History Q4629550 NOT
    surfaced. History identity not verified — name match only. Pending.
  - Q96388176 Bilal Moumen -> Q4907527: candidate Q4907527 IS the Wikidata
    page: "Bilal Moumen — Algerian footballer", DOB 16 February 1990
    (https://www.wikidata.org/wiki/Q4907527); apwin confirms b. 16/02/1990,
    MF, Bourgoin-Jallieu, Algeria. History Q96388176 NOT surfaced.
    Namesakes: "Billel Moumen" (French DM, Chassieu Decines) and a Bilal
    Moumen esports player from Khouribga. History identity not verified —
    name match only. Pending.
  - Q122681814 Federico Santander -> Q2448058: candidate Q2448058 IS
    verified via biography.guide: "Wikidata: Q2448058", Federico Javier
    Santander Mereles, born 4 June 1991, San Lorenzo, Paraguay, striker,
    Guaraní/Bologna/København/Toulouse, Paraguay NT
    (https://en.wikipedia.org/wiki/Federico_Santander). History Q122681814
    NOT surfaced. Note NamuWiki says "born 1990 June 4" — conflicts with
    Wikipedia/Sportradar/StatMuse 4 June 1991 (1991 is the consensus).
    History identity not verified — name match only. Pending.
  - Q28375976 Henrique Miranda -> Q5716722: neither QID surfaced as a
    Wikidata page. Two notable Henrique Mirandas: LB Henrique Miranda
    Ribeiro b. 10 May 1993, São Bernardo do Campo, São Paulo/Figueirense/
    Lechia/Oeste, Brazil U20
    (https://en.wikipedia.org/wiki/Henrique_Miranda_(footballer)); and AM
    Henrique Miranda Quixabeira b. 16 Feb 2006, Santo André, Juventus-SP
    (https://en.wikipedia.org/wiki/Henrique_Miranda_(footballer,_born_2006)).
    Candidate Q5716722 is a 2013-era number (plausibly the 1993-born LB,
    but that is inference, not verification). QID identities not
    corroborated — ambiguous. Pending.
  - Q50824463 José Rojas -> Q3179533: candidate Q3179533 IS verified:
    Wikidata page "José Rojas — Chilean footballer", DOB 23 June 1983,
    Talagante, Chile (https://www.wikidata.org/wiki/Q3179533); Commons
    category authority file Q3179533; papalocal confirms "Wikidata item
    Q3179533". Defender, Universidad de Chile 2003–2015, Belgrano, Chile NT
    24 caps. History Q50824463 NOT surfaced. Other José Rojases: José
    Antonio Rojas b. 13 Jan 1987 (CB, Unión La Calera/Ñublense); José
    Manuel Rojas Olmedo b. 10 Apr 1987 (Spanish CB, SS Reyes). History
    identity not verified — name match only. Pending.
  - Q130660452 Will Bates -> Q16156902: candidate Q16156902 IS the Wikidata
    page: "Will Bates — American soccer player (born 1991)", DOB 1 April
    1991 (https://www.wikidata.org/wiki/Q16156902). Virginia Cavaliers FW,
    Seattle Sounders 2013, U.S. U-20. History Q130660452 NOT surfaced.
    History identity not verified — name match only. Pending.
  - Q16155073 Kingsley Bryce -> Q20090356: candidate Q20090356 confirmed
    via Wikidata constraint violations report: "Kingsley Bryce (Q20090356)"
    with an MLS player ID. Player: MF b. 16 April 1993, Plano, Texas, USA;
    Saint Louis University; Chicago Fire 2015 (2nd round #28), loan Saint
    Louis FC (https://en.wikipedia.org/wiki/Kingsley_Bryce). History
    Q16155073 NOT surfaced as a Wikidata page. History identity not
    verified — name match only. Pending.
  - Q97927737 Sebastián Salazar -> Q18697298: neither QID surfaced as a
    Wikidata page. Single notable player: Sebastián Enrique Salazar Beltrán,
    DM, b. 30 Sep 1995, Bogotá, Colombia; Santa Fe 2014–2019, Goiás,
    Jaguares, Bogotá FC, Boyacá Chicó
    (https://en.wikipedia.org/wiki/Sebasti%C3%A1n_Salazar). Note: a
    different Sebastián Salazar exists in FC 26 (CAM, b. 18 Feb 2002,
    Santiago Morning, Chile) — do not confuse. QID identities not
    corroborated. Pending.
  - Q135110608 Raúl Cáceres -> Q3930827: neither QID surfaced as a
    Wikidata page. Single notable player: Raúl Alejandro Cáceres Bogado,
    RB, b. 18 Sep 1991, Asunción, Paraguay; Olimpia/Carapeguá/Sol de
    América/Cerro Porteño/Cruzeiro/Vasco/América-MG/Guaraní/Vitória/Olimpia;
    Paraguay NT (https://en.wikipedia.org/wiki/Ra%C3%BAl_C%C3%A1ceres).
    QID identities not corroborated. Pending.
  - Q81989 Gabriel -> [Q124022716, Q17612305, Q961889]: multi-candidate
    mononym — hopelessly ambiguous. History Q81989 NOT surfaced.
    Q17612305 IS verified via biography.guide: "Wikidata: Q17612305",
    Gabriel Rodrigues de Moura (born 18 June 1988), RB, Guarani
    (http://biography.guide/gabriel-association-football-player-1988/).
    Q961889 IS verified via Commons category: Gabriel Vasconcelos Ferreira,
    GK, b. 27 Sep 1992, Unaí, Brazil; AC Milan/Cruzeiro/Carpi/Napoli,
    Brazil NT; authority file Q961889
    (https://commons.wikimedia.org/wiki/Category:Gabriel_Vasconcelos_Ferreira);
    papalocal confirms "Wikidata item Q961889". Q124022716 NOT surfaced as
    a Wikidata page (likely the DM b. 10 Jul 1992, RB Bragantino, ex
    Corinthians/Palmeiras/Botafogo — unverified). Many other Gabriels exist
    (CB b. 29 Aug 1999 Londrina/Ceará/Sydney; CB b. 19 Apr 1997 Juventude;
    RW b. 6 Jan 1990 Sporting Cristal; LB b. 19 Jun 2006 Botafogo; CB b.
    27 Feb 1997 Brasil de Pelotas; Gabriel Carioca b. 12 Jan 1998). No
    link possible — ambiguous. Pending.
  - Q1851470 Colin Bonner -> Q24007464: history Q1851470 IS identified via
    crownarchives: "All-time FC Dallas roster" article — "The linked
    authority identifier is Q1851470" — Colin Bonner appears on the FC
    Dallas all-time roster (https://crownarchives.com/article/Colin_Bonner).
    Player: FW b. 1 May 1994, Baltimore, MD, USA; UNC-Wilmington; FC
    Dallas 2016 (3rd round #45), loan OKC Energy; retired Jan 2017
    (https://en.wikipedia.org/wiki/Colin_Bonner). Candidate Q24007464 NOT
    surfaced as a Wikidata page (2015-era number, consistent with a player
    active 2015–2016, but that is inference, not verification). History
    side corroborated, candidate side not — pending per precedent (one side
    verified is not enough). Pending.
  - Q5225992 Darwin Jones -> Q19519167: candidate Q19519167 IS verified
    via papalocal: "Wikidata item Q19519167", Darwin L. Jones, American
    soccer player, born April 4, 1992, in Chicago; teams Seattle Sounders
    FC (2015–), Sound FC, Tacoma Defiance, Orange County SC (2020)
    (https://www.papalocal.com/people/darwin-jones/). FW, Univ. of
    Washington; Seattle Sounders homegrown 2015, Tampa Bay Rowdies, IFK
    Värnamo, Orange County SC. History Q5225992 NOT surfaced. Note: Darren
    Jones (Welsh defender, b. 26 Aug 1983) is a different person. History
    identity not verified — name match only. Pending.
  - Q117321337 Diego Rubio -> Q1440579: candidate Q1440579 IS verified via
    Commons category: "Diego Rubio — Chilean footballer", authority file
    Q1440579 (https://commons.wikimedia.org/wiki/Category:Diego_Rubio);
    biography.guide confirms "Wikidata: Q1440579", Diego Iván Rubio
    Köstner, born 15 May 1993, Santiago, striker, Deportes La Serena
    (https://en.wikipedia.org/wiki/Diego_Rubio_(footballer)). Note:
    Commons lists three conflicting DOBs (15 May 1993, 5 May 1993, 17 May
    1993); Wikipedia/Sportradar/FotMob/LeaguesCup all say 15 May 1993.
    History Q117321337 NOT surfaced. History identity not verified — name
    match only. Pending.
  - Q21042790 Jaílson -> [Q18978130, Q28145562, Q124881692, Q6168520]:
    multi-candidate mononym — ambiguous. History Q21042790 NOT surfaced.
    Q18978130 IS verified via Commons category: Jailson Marcelino dos
    Santos, GK, b. 20 July 1981, São José dos Campos; Palmeiras 2014–
    (https://commons.wikimedia.org/wiki/Category:Jailson_Marcelino_dos_Santos);
    biography.guide confirms "Wikidata: Q18978130". Q28145562, Q124881692
    and Q6168520 did NOT surface as Wikidata pages in their searches —
    unmapped. Other Jaílsons: DM Jailson Marques Siqueira b. 7 Sep 1995
    (Fortaleza, ex Palmeiras/Celta/LAFC); AM Edjailson Nascimento da Silva
    b. 9 Oct 1992 (ASA); RB Jaílson de Lima Araújo b. 21 Jan 1991
    (Al-Minaa); GK Jaílson Cardoso de Araújo b. 19 Jul 1987; AM Jaílson
    Alexandre Alves dos Santos b. 16 Jun 1981. No link possible —
    ambiguous. Pending.
  - Q398140 Luis Suárez -> [Q270367, Q28736721, Q26517]: multi-candidate
    — ambiguous. History Q398140 NOT surfaced. Q270367 IS verified via
    Commons category: Luis Suárez Miramontes, Spanish MF/manager
    (1935–2023), b. 2 May 1935, A Coruña; Barcelona/Inter/Sampdoria;
    Ballon d'Or 1960; authority file Q270367
    (https://commons.wikimedia.org/wiki/Category:Luis_Su%C3%A1rez_Miramontes);
    papalocal confirms "Wikidata item Q270367". Q28736721 IS verified via
    papalocal: "Wikidata item Q28736721", Luis Javier Suárez Charris,
    Colombian FW, b. 2 Dec 1997, Santa Marta; Leones/Granada/Watford/
    Valladolid/Gimnàstic/Zaragoza/Granada/Marseille/Almería/Sporting CP;
    Colombia NT
    (https://en.wikipedia.org/wiki/Luis_Su%C3%A1rez_(Colombian_footballer)).
    Q26517 IS verified via Commons category: Luis Alberto Suárez Díaz,
    Uruguayan FW, DOB 24 January 1987, Salto; Nacional/Groningen/Ajax/
    Liverpool/Barcelona/Atlético/Grêmio/Inter Miami; authority file
    Q26517 (https://commons.wikimedia.org/wiki/Category:Luis_Su%C3%A1rez).
    All three candidates mapped to three different people; history
    identity not verified. No link possible — ambiguous. Pending.
- Q124412381 Flávio Ramos -> Q10283118: candidate Q10283118 IS verified
  via biography.guide: "Wikidata: Q10283118", Flávio Ramos (14 April
  1889 – 14 September 1967), Brazilian footballer, forward, Botafogo
  founder/member #1/first president/first goal scorer, 58 goals in 58
  matches (https://www.wikidata.org/wiki/Q10283118). History Q124412381
  NOT surfaced. Other Flávio Ramos: CB Flávio da Silva Ramos, b. 12 May
  1994, Santa Maria da Boa Vista, Náutico/Feirense/Paços
  (https://en.wikipedia.org/wiki/Fl%C3%A1vio_Ramos_(footballer,_born_1994)).
  History identity not verified — name match only. Pending.
- Q5437800 Fatih Öztürk -> [Q13256507, Q5437805]: history Q5437800 NOT
  surfaced as a Wikidata page. Candidate Q13256507 NOT surfaced as a
  Wikidata page. Candidate Q5437805 IS verified via crownarchives: "The
  linked authority identifier is Q5437805" — Fatih Öztürk (footballer,
  born 1983), Turkish GK, b. 14 June 1983, Of/Trabzon; Ofspor/Karabükspor/
  Yomraspor
  (https://en.wikipedia.org/wiki/Fatih_%C3%96zt%C3%BCrk_(footballer,_born_1983)).
  Other Fatih Öztürks: GK b. 22 Dec 1986, Phalsbourg, France (Turkish +
  French citizenship; Trabzonspor/Akhisar/Kasımpaşa/Galatasaray) and MF
  b. 9 Mar 2005, VfL Sportfreunde Lotte, Germany; plus Barış Fatih
  Öztürk b. 11 Feb 2007 (Gültepe Spor). History identity not verified,
  ambiguous across candidates — pending.
- Q348946 Renato -> [Q1043195, Q122216814, reep_p8dc75048]:
  multi-candidate mononym — hopelessly ambiguous. History Q348946 NOT
  surfaced; candidates Q1043195 and Q122216814 NOT surfaced as Wikidata
  pages. Notable Renatos: FW/RB José Renato da Silva Júnior b. 19 Jan
  1990, Maceió, Santa Cruz (ex Sport/Fluminense/Ceará)
  (https://en.wikipedia.org/wiki/Renato_(footballer,_born_1990)); MF b.
  3 Dec 1991 (Aparecidense/Atlético-GO — note Chinese FotMob page says
  2 Dec 1991, minor conflict); DF b. 14 Oct 1991 (Novorizontino, ex
  Sepahan); DF b. 30 May 1998 (Goiatuba, ex Ventforet Kofu/SPAL/
  Vicenza); MF b. 10 May 2000 (FC Milsami Orhei). QID identities not
  corroborated. Pending.
- Q1301645 Victor Bezerra -> Q111932337: neither QID surfaced as a
  Wikidata page. Single notable player: Victor Bezerra, FW b. 5 Feb
  2000, Chicago, USA; Chicago Fire Academy, Indiana University, Chicago
  Fire (Homegrown, signed 22 Dec 2021), Chicago Fire FC II, Detroit
  City FC loan 2024; citizenship USA + Brazil
  (https://www.chicagofirefc.com/players/victor-bezerra/;
  https://en.wikipedia.org/wiki/Victor_Bezerra). History identity not
  verified — name match only (Q1301645 is a 2013-era number, unlikely
  to be this player; Q111932337 is a 2025-era number, plausible but
  unverified). Pending.
- Q138867052 Diego Plaza -> Q61855352: history Q138867052 NOT surfaced.
  Candidate Q61855352 not yet searched. Two notable Diego Plazas: CM
  b. 2 Jan 2003, Deportes Santa Cruz, ex Colo Colo
  (https://www.fotmob.com/players/1309247/diego-plaza); MF b. 22 Feb
  2001, Casablanca, Chile, Rangers de Talca (loan from Coquimbo Unido),
  ex San Marcos/Unión San Felipe/Santiago Wanderers
  (https://www.fotmob.com/players/1312287/diego-plaza). QID identities
  not corroborated — ambiguous. Pending.
- Q138867052 Diego Plaza -> Q61855352: history Q138867052 NOT surfaced;
  candidate Q61855352 NOT surfaced as a Wikidata page. Two notable
  Diego Plazas: CM b. 2 Jan 2003, Deportes Santa Cruz, ex Colo Colo
  (https://www.fotmob.com/players/1309247/diego-plaza); MF Diego Alonso
  Plaza Berrios b. 22 Feb 2001, Casablanca, Chile, Rangers de Talca
  (loan from Coquimbo Unido), ex San Marcos/Unión San Felipe/Santiago
  Wanderers
  (https://www.fotmob.com/players/1312287/diego-plaza). QID identities
  not corroborated — ambiguous. Pending.
- Q23620205 Matija Popović -> [reep_p449f35f6, reep_pd88cdeff,
  Q118984571]: history Q23620205 NOT surfaced; candidate Q118984571 NOT
  surfaced as a Wikidata page. Single notable 2006 player: Matija
  Popović, AM/W/FW b. 8 Jan 2006, Altötting, Germany; Partizan → Monza
  (loan) → Napoli → CSKA Moscow; Serbia U17/U19/U21
  (https://en.wikipedia.org/wiki/Matija_Popovi%C4%87_(footballer)).
  Note FotMob Chinese/Japanese pages say 7 Jan 2006 — conflicts with
  Wikipedia/Sportradar/English FotMob 8 Jan 2006 (8 Jan is consensus).
  BUT a second Matija Popovic exists: defender b. 8 Jan 2007, TSC
  Bačka Topola — same birth day/month, different year. QID identities
  not corroborated — ambiguous. Pending.
- Q16471351 Rodrigues -> Q96402438: neither QID surfaced as a Wikidata
  page. Notable mononym Rodrigues: Antônio Josenildo Rodrigues de
  Oliveira, CB, b. 10 Oct 1997, Arês, Brazil; ABC/Cruzeiro/Grêmio/San
  Jose Earthquakes/Mirassol/Kalamata
  (https://en.wikipedia.org/wiki/Rodrigues_(footballer,_born_1997)).
  Note FotMob says b. 9 Oct 1997 vs Wikipedia/Sportradar 10 Oct 1997 —
  minor conflict. "Rodrigues" is a surname shared by many players
  (Wesley, Bruno, Lucas, Kévin, Felipe, Dudu, Rúben, Rodrigo...). QID
  identities not corroborated — ambiguous. Pending.
- Q7029823 Nicolas Stefanelli -> Q25407676: history Q7029823 NOT
  surfaced as a Wikidata page. Candidate Q25407676 IS verified via the
  Wikidata constraint violations report: "Nicolás Stefanelli
  (Q25407676)" with an MLS player ID
  (https://www.wikidata.org/wiki/Wikidata:Database_reports/Constraint_violations/P2398).
  Player: Nicolás Marcelo Stefanelli, FW, b. 22 Nov 1994, Quilmes,
  Argentina; Defensa y Justicia/AIK/Inter Miami/Fehérvár/La Serena;
  also Italian nationality (BeSoccer). Note DOB conflicts: FotMob
  en-GB says 21 Nov 1994 and apwin says 22/01/1994 (likely typo for
  22/11) — consensus is 22 Nov 1994. History identity not verified —
  name match only. Pending.
- Q27792030 Mohamed Sadek -> Q46994570: neither QID surfaced as a
  Wikidata page. Notable Mohamed Sadek: Mohamed Abdulmeniem Sadek,
  AM/W, b. 6 Jul 1997, Ismailia, Egypt; El Qanah/Ismaily/Pyramids/
  Modern Sport/Ceramica Cleopatra/Olympic El Qanah (loan); Egypt NT +
  U23
  (https://en.wikipedia.org/wiki/Mohamed_Sadek_(footballer,_born_1997)).
  Other namesake: Mohamad Omar Sadek, winger, b. 25 Oct 2003, Tripoli,
  Lebanon; Tripoli/Nejmeh; Lebanon U23
  (https://en.wikipedia.org/wiki/Mohamad_Omar_Sadek). History identity
  not verified — name match only, ambiguous across the two Sadeks.
  Pending.
- Q116734408 Momodou Sarr -> Q55363946: neither QID surfaced as a
  Wikidata page. Single notable Momodou Sarr: W/ST b. 31 Mar 2000,
  Vaasa, Finland; VPS/Ilves/Gnistan/Inter Turku/Kolding/FC Lahti;
  Finland U21; Finnish + Gambian nationality
  (https://en.wikipedia.org/wiki/Momodou_Sarr). Note FotMob's Norwegian
  page mislabels him "Mamadou Sarr" — that is a different player: CB
  Mamadou Sarr b. 29 Aug 2005, Martigues, France; Chelsea/Strasbourg/
  Real Sociedad; Senegal NT. History identity not verified — name
  match only. Pending.
- Q1656005 Ibrahim Sissoko -> [Q56253589, Q641554]: history Q1656005
  NOT surfaced as a Wikidata page. Candidate Q56253589 IS verified via
  Wikidata EntityData: "Ibrahim Sissoko (Fußballspieler, 1995)",
  "French-Malian association football player", linking to en.wikipedia
  "Ibrahim Sissoko (footballer, born 1995)"
  (https://www.wikidata.org/wiki/Special:EntityData/Q56253589.php).
  Player: FW b. 27 Nov 1995, Créteil, France; Entente SSG/Épinal/
  Béziers/Lorient/Niort/Sochaux/Saint-Étienne/Bochum/Muğlaspor; Mali
  NT; French + Malian nationalities
  (https://en.wikipedia.org/wiki/Ibrahim_Sissoko_(footballer,_born_1995)).
  Note totalover says DOB 26 Nov 1995 in its profile box but 27 Nov
  1995 in its biography — 27 Nov is the consensus. Candidate Q641554
  NOT surfaced as a Wikidata page. Other Ibrahim Sissoko: winger b.
  29 Nov 1991, Abidjan, Ivory Coast; Académica/Wolfsburg/Saint-Étienne/
  Sreenidi Deccan
  (https://en.wikipedia.org/wiki/Ibrahim_Sissoko_(footballer,_born_1991))
  — plausibly Q641554 (2012-era number) but unverified. Plus Ibrahima
  Sissoko, DM b. 27 Oct 1997, Nantes/Mali. History identity not
  verified — name match only, ambiguous across candidates. Pending.
- DOB_UNKNOWN CASES REMAINING (as of 2026-12-09): none — all 31
  researched. All 118 name_match_but_not_corroborated also researched
  (6 rejected, 112 still pending). Research phase COMPLETE. Next step:
  write history_r16_resolutions.json with all 964 entries accounted
  for (linked 0, rejected 6, still_pending 958).
- REEP-CANDIDATE CASES (base candidate is a Reep ID, not verifiable via
  Wikidata/web): outcome is still_pending unless unequivocal evidence appears.
  Applies to: Adaílton Q352721, Greg McDermott Q5605986, Lewis Walters Q51458123,
  Tyree Wilson Q113459684, Eldin Lolić Q140705183, Andro Babić Q141321308,
  Eran Tuypens Q139769549, Amir Ismaïl Q141491627, Vladimir Perišić Q134396101,
  Dani Martínez Q139785191, Paul Mendy Q139254453, Toumani Diakité Q139889187,
  Luca Szimionaș Q141185116, Kevon Gray Q139742616, Gilles van der Wal Q141500664,
  Lluc Castell Q139906474, José Antonio Morante Q138993965, Cameron Bragg Q141494161,
  Emanuele Lulli Q141169429, Isa Prins Q139897262, James Lester Q139761288,
  Kadir Barría Q136496970, Hugo Solozábal Q131341707, Aleks Zeković Q140626969,
  Sven Šunta Q139588143, Ada Yüzgeç Q140069463, Tino Jukić Q139268857,
  Amit Ohana Q141640867, Samu Q142102450, Yoav Koren Q140793015,
  Matej Mamić Q141505238, Anes Mašić Q141436007, Dominik Drobnič Q140855718,
  Gergő Bodnár Q141505290, Shpëtim Idrizi Q1713423.

## TODO — remaining focus cases (not yet researched)
name_match_but_not_corroborated (118 total; 6 done above incl. Sean Maguire/Ben Parker
rejected, Adam Hardy/D'Aniello/Büchel/Baumann/Dettmann pending):
Paul Murphy Q616919->Q16186391; Christian Wiesner Q65621774->Q1082299;
Alex Morris Q4717521->Q111947205; Gary Tierney Q1960154->Q5526063;
Mark Jackson Q1342300->Q6768218; Murat Özkan Q6037541->Q134302972;
Adaílton Q352721->reep_p4361578a; Anderson Silva Q356871->Q66685948;
Luca Franchini Q3838134->Q3838141; İbrahim Öztürk Q5997541->Q343404;
Gabriel Ríos Q3093952->Q5873557; Thomas Rudolph Q473425->Q1621587;
Greg McDermott Q5605986->reep_p83f78db7; Park Sang-Hyeon Q19661418->Q16081677;
Denner Q21448995->Q132798667; Renê Q2624417->Q137427343;
Lewis Walters Q51458123->reep_p3a684fb8; Don Anding Q120726->Q16150358;
Dennis Schmitt Q5258931->Q39078948; Tyree Wilson Q113459684->reep_pdd83fd5b;
Stefano Bonomo Q1851455->Q20807010; Morato Q10332286->Q85786276;
Mohammed Hilal Q107521279->Q54862586; Welinton Q109479576->Q970674;
David Trivunic Q97188810->Q106957501; Dario Šarić Q2526170->Q43379383;
Serdar Yıldırım Q119173276->Q136592032; Odel Offiah Q139446026->Q108267783;
Cheikh Fall Q5413053->Q123553186; Eldin Lolić Q140705183->reep_pd1cb9621;
Gian Nardelli Q141470026->Q125288311; Andro Babić Q141321308->reep_pec0bb502;
Nicolas Oliveira Q782057->Q120987118; Aleksandar Bozhilov Q141385556->Q97139901;
Eran Tuypens Q139769549->reep_p3e7a66b0; Amir Ismaïl Q141491627->reep_p7337d8a9;
Breno Q125761309->Q118592235; João Mário Q26701442->Q6298271;
Ahmet Aslan Q131541941->Q123202448; Vladimir Perišić Q134396101->reep_p3e9e7cfa;
Ivan Miličević Q140727021->Q3804738; Dani Martínez Q139785191->reep_pec7248c8;
Jayder Asprilla Q141494386->Q136226300; Paul Mendy Q139254453->reep_p8e0f0b8d;
Juan Muñoz Q140318368->Q107489912; Tiago Silva Q139940162->Q2707729;
Filipe Almeida Q141494402->Q122227345; Toumani Diakité Q139889187->reep_p2f32969e;
Victor Hugo Q131516044->Q136412475; Luca Szimionaș Q141185116->reep_pb4427c26;
Kevon Gray Q139742616->reep_p424c9fd8; Alexander Robinson Q140658309->Q5666230;
Gilles van der Wal Q141500664->reep_p5f363911; Lluc Castell Q139906474->reep_pc670e1bc;
José Antonio Morante Q138993965->reep_pde077b45; Cameron Bragg Q141494161->reep_pe4ac7912;
Lee Jae-wook Q64515469->Q117133775; Emanuele Lulli Q141169429->reep_p16a11b17;
Sékou Gassama Q141496726->Q56223390; Mahmoud Salah Q141752225->Q29206737;
Franco Rossi Q141302693->Q133481064; Jorge Domínguez Q139892525->Q1703802;
Isa Prins Q139897262->reep_p3e6be691; James Lester Q139761288->reep_p30364085;
Kadir Barría Q136496970->reep_pd88cdeff? (no: reep_pd2ea3660);
Gabi Q142102052->Q97692970; Alejandro Cárdenas Q141305899->Q5486451;
Gilberto dos Santos Q139072797->Q5561416; Matías Espíndola Q141494194->Q10887903;
Mathías Tomás Q140460559->Q123396822; Luca Klimowicz Q138508791->Q132863140;
Andrés González Q141900624->Q773975; José Parodi Q141260783->Q2392106;
Beñat de Jesús Q140533453->Q115676637; Víctor Sánchez Q141306669->Q545968;
Mohamed Hamdi Q135012264->Q126938854; Edenilson Q139022904->Q1707749;
Ángel Obando Q140329624->Q8076872; Aleksandr Morozov Q139736272->Q60694880;
Hugo Solozábal Q131341707->reep_p6a15385d; Stefan Golubović Q141098098->Q24085020;
Vladimir Fedotov Q140128208->Q938413; Răzvan Radu Q140278446->Q7386859;
Nazar Voloshyn Q138989518->Q113585017; Štěpán Langer Q140160886->Q136400791;
Rokas Filipavičius Q141505233->Q65261184; Ignas Venckus Q141496136->Q97219846;
Matas Ramanauskas Q141496074->Q65259826; Aleks Zeković Q140626969->reep_p8b33ea0a;
Sven Šunta Q139588143->reep_p71b7c68d; Ada Yüzgeç Q140069463->reep_p3e600d69;
Tino Jukić Q139268857->reep_p28fe6974; Wallace Q140753318->Q109282941;
Amit Ohana Q141640867->reep_pc87e55ce; Samu Q142102450->reep_pf695ed9f;
Yoav Koren Q140793015->reep_p12547ac7; Matej Mamić Q141505238->reep_p762ec105;
Anes Mašić Q141436007->reep_p5db40a99; Martin Ruskov Q141496077->Q138574366;
Dominik Drobnič Q140855718->reep_p324b9726; Rodrigo Freitas Q139806692->Q66675862;
Tyler Martin Q141253360->Q4001146; Andrés Rodríguez Q140753334->Q28334932;
Iván Medina Q141593061->Q16580303; Luke Mitchell Q141775575->Q56284082;
Tarek Alaa Q139986016->Q114630417; Gergő Bodnár Q141505290->reep_p5b7d24b0;
Nicolás Gabriel Sánchez Q19667913->Q2303530; Shpëtim Idrizi Q1713423->reep_p95305d9f;
Nathan Jones Q707158->Q10387537.

dob_unknown (31, not yet researched):
Marcus Winqvist Q6589174->Q6758547; Renato Q348946->[Q1043195,Q122216814,reep_p8dc75048];
Kamel Larbi Q114577684->Q3192375; Ali Bilgin Q119167281->Q573135;
Romaric Q3441140->Q159319; Harun Tekin Q5993000->Q1587824;
Josh Janniere Q4629550->Q6289020; Bilal Moumen Q96388176->Q4907527;
Federico Santander Q122681814->Q2448058; Henrique Miranda Q28375976->Q5716722;
José Rojas Q50824463->Q3179533; Will Bates Q130660452->Q16156902;
Kingsley Bryce Q16155073->Q20090356; Sebastián Salazar Q97927737->Q18697298;
Raúl Cáceres Q135110608->Q3930827; Gabriel Q81989->[Q124022716,Q17612305,Q961889];
Colin Bonner Q1851470->Q24007464; Darwin Jones Q5225992->Q19519167;
Diego Rubio Q117321337->Q1440579; Jaílson Q21042790->[Q18978130,Q28145562,Q124881692,Q6168520];
Luis Suárez Q398140->[Q270367,Q28736721,Q26517]; Flávio Ramos Q124412381->Q10283118;
Fatih Öztürk Q5437800->[Q13256507,Q5437805]; Victor Bezerra Q1301645->Q111932337;
Diego Plaza Q138867052->Q61855352;
Matija Popović Q23620205->[reep_p449f35f6,reep_pd88cdeff,Q118984571];
Rodrigues Q16471351->Q96402438; Nicolas Stefanelli Q7029823->Q25407676;
Mohamed Sadek Q27792030->Q46994570; Momodou Sarr Q116734408->Q55363946;
Ibrahim Sissoko Q1656005->[Q56253589,Q641554].
