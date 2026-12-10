"""Review queue only: separate identity, seasonal evidence and category approval."""
import argparse
import json
import sqlite3
from pathlib import Path
from historical_candidates import candidates

# Explicit editorial nominations, identity checked against the CC0 catalog.
NOMINATIONS = {
    'Q12897':'Pelé','Q17515':'Diego Maradona','Q180642':'Garrincha',
    'Q178649':'Romário','Q47526':'Zico','Q17163':'Johan Cruyff',
    'Q529207':'Ronaldo','Q1835':'Zinedine Zidane','Q39444':'Ronaldinho',
    'Q531814':'Kaká','Q45901':'Thierry Henry','Q483027':'Paolo Maldini',
    'Q17500':'Xavi','Q43729':'Andrés Iniesta','Q429039':'Roberto Carlos',
    'Q68060':'Gianluigi Buffon','Q131261':'Oliver Kahn',
    'Q280306':'Gérson',
    'Q47778':'Gary Lineker',
    'Q219354':'Ian Rush',
    'Q299693':'Djalma Santos',
    'Q204089':'Carlos Valderrama',
    'Q332012':'Ademir de Menezes',
    'Q311445':'Vavá',
    'Q311407':'Tostão',
    'Q464419':'Clodoaldo',
    'Q717927':'Domingos da Guia',
    'Q311739':'Leônidas',
    'Q215890':'Dunga',
    'Q212854':'Brian Laudrup',
    'Q102331':'Sócrates',
    'Q178683':'Cafu',
    'Q483577':'Rivaldo',
    'Q210102':'Jairzinho',
    'Q295262':'Carlos Alberto Torres',
    'Q156822':'Lúcio',
    'Q38136':'Marcelo',
    'Q220283':'Rivellino',
    'Q119562':'Sergio Agüero',
    'Q180649':'Mario Kempes',
    'Q160206':'Hernán Crespo',
    'Q192965':'Juan Román Riquelme',
    'Q46502':'Juan Sebastián Verón',
    'Q52876':'Javier Zanetti',
    'Q4457':'Franz Beckenbauer',
    'Q36386':'Lothar Matthäus',
    'Q43744':'Gerd Müller',
    'Q80471':'Miroslav Klose',
    'Q43682':'Philipp Lahm',
    'Q44298':'Bastian Schweinsteiger',
    'Q131234':'Toni Kroos',
    'Q11948':'Michael Ballack',
    'Q10520':'David Beckham',
    'Q171583':'Bobby Charlton',
    'Q191492':'Bobby Moore',
    'Q483583':'Alan Shearer',
    'Q128829':'Michael Owen',
    'Q266613':'Wayne Rooney',
    'Q459830':'Steven Gerrard',
    'Q41533':'Frank Lampard',
    'Q45613':'Paul Scholes',
    'Q483417':'Rio Ferdinand',
    'Q312595':'Ian Wright',
    'Q133556':'Ashley Cole',
    'Q214734':'Sol Campbell',
    'Q46347':'Patrick Vieira',
    'Q193625':'Marcel Desailly',
    'Q1839':'Laurent Blanc',
    'Q170328':'Eric Cantona',
    'Q184362':'Claude Makélélé',
    'Q269883':'Emmanuel Petit',
    'Q113156':'Robert Pirès',
    'Q180326':'Lilian Thuram',
    'Q1918':'Franck Ribéry',
    'Q489039':'Raphaël Varane',
    'Q183967':'David Trezeguet',
    'Q189984':'Franco Baresi',
    'Q67964':'Roberto Baggio',
    'Q624':'Alessandro Del Piero',
    'Q227892':'Alessandro Nesta',
    'Q102027':'Fabio Cannavaro',
    'Q43926':'Andrea Pirlo',
    'Q116980':'Gennaro Gattuso',
    'Q182907':'Gianluca Zambrotta',
    'Q9354':'Gianfranco Zola',
    'Q20110':'Francesco Totti',
    'Q80306':'Giorgio Chiellini',
    'Q11576':'Raúl',
    'Q11584':'Iker Casillas',
    'Q17158':'Carles Puyol',
    'Q42731':'Fernando Torres',
    'Q205499':'Fernando Hierro',
    'Q41235':'Emilio Butragueño',
    'Q208104':'Xabi Alonso',
    'Q161069':'David Silva',
    'Q483629':'Marco van Basten',
    'Q173972':'Ruud Gullit',
    'Q185389':'Dennis Bergkamp',
    'Q192635':'Ronald Koeman',
    'Q189686':'Patrick Kluivert',
    'Q482955':'Edwin van der Sar',
    'Q45626':'Ruud van Nistelrooy',
    'Q2339':'Robin van Persie',
    'Q179334':'Henrik Larsson',
    'Q46896':'Zlatan Ibrahimović',
    'Q162043':'Eusébio',
    'Q483145':'Luís Figo',
    'Q485697':'Pepe',
    'Q187125':'Hristo Stoichkov',
    "Q1255625":"Samuel Eto'o",
    'Q189217':'Davor Šuker',
    'Q483137':'Petr Čech',
    'Q171295':'Pavel Nedvěd',
    'Q188720':'Michael Laudrup',
    'Q182314':'Peter Schmeichel',
    'Q969520':'Michael Essien',
    'Q482931':'Ferenc Puskás',
    'Q188632':'Roy Keane',
    'Q48892':'Didier Drogba',
    'Q184277':'Yaya Touré',
    'Q433097':'Luis Hernández',
    'Q487155':'Hugo Sánchez',
    'Q164521':'George Best',
    'Q189892':'Gheorghe Hagi',
    'Q167828':'Lev Yashin',
    'Q187198':'Kenny Dalglish',
    'Q163564':'Nemanja Vidić',
    'Q41244':'Andriy Shevchenko',
    'Q184586':'Gareth Bale',
    'Q10524':'Ryan Giggs',
    'Q346751':'Cha Bum-kun',
    'Q484909':'Clarence Seedorf',
    'Q219248':'Marc Overmars',
    'Q57114':'Jens Lehmann',
    'Q209650':'Jari Litmanen',
    'Q188696':'Christian Vieri',
    'Q126503':'Filippo Inzaghi',
    'Q190608':'Rui Costa',
    'Q659634':'Deco',
    'Q128725':'Hidetoshi Nakata',
    'Q605817':'Jay-Jay Okocha',
}

def build(ratings, history, catalog):
    cards = candidates(ratings, history)
    with sqlite3.connect(Path(history).resolve().as_uri()+'?mode=ro',uri=True) as db:
        recent = {p for p, in db.execute("SELECT DISTINCT person_id FROM squads WHERE season IN ('2026/27','2026')")}
    with sqlite3.connect(Path(catalog).resolve().as_uri()+'?mode=ro',uri=True) as db:
        people = {p:(n,b) for p,n,b in db.execute(
            'SELECT id,name,birth_date FROM people WHERE id IN ('+','.join('?' for _ in NOMINATIONS)+')',tuple(NOMINATIONS))}
    result = []
    for c in cards:
        c['activity_evidence'] = 'recent_squad_record' if c['person_id'] in recent else 'unknown'
        c['retirement_verified'] = False
        c['category_candidates'] = ['historical','epic']
        c['review_required'] = ['season_achievement','individual_performance','identity','rating','facecard']
        result.append(c)
    nominations = []
    for pid, name in NOMINATIONS.items():
        if pid not in people:
            continue
        nominations.append({'person_id':pid,'name':name,'catalog_name':people[pid][0],
            'birth_date':people[pid][1],'kind_candidate':'icon','approved':False,
            'retirement_verified':False,'season':None,'ovr':None,'facecard':None,
            'review_required':['career_achievement','retirement_or_career_ended','season','rating','facecard']})
    return {'schema':2,'review_only':True,'cards':result,'nominations':nominations}

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('ratings','history','catalog','output'):p.add_argument(name)
    a=p.parse_args()
    data=build(a.ratings,a.history,a.catalog)
    Path(a.output).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    print(len(data['cards']),len(data['nominations']))
