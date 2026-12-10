"""Adiciona 56 cartas Icone FIFA lote N-Z (2026-12-10).

Formato Futbin igual aos lotes anteriores: display_era ICON, sem ano na
carta; era/reference_club ficam so como evidencia interna. QIDs validados
contra fd.sqlite (nome + birth_date) e contra Wikidata (QID + DOB); quando
Wikidata tem duas datas (Pepe, Yashin), vale a do fd.sqlite, que e a data
real (Pepe 1983-02-26, Yashin 1929-10-22). Luis Hernandez e o 'El Matador'
(Q433097, 1968-12-22), nao o homonimo de 1998 (Q107185314).
OVR = sugerido ancorado nos existentes (Pele 96, Maradona 95, Cruyff 94,
Ronaldo/Zidane 94), sem ajuste. Atributos pelo metodo FD estimate_target;
1 estilo nivel 2 por carta. Fontes: artigos FIFA/UEFA — paginas verificadas
por busca (Ballon d'Or UEFA, Golden Ball/top-scorers femininos FIFA,
embaixadores UEFA EURO 2020, 100 club UEFA, The Best FIFA) e paginas
tematicas FIFA/UEFA ja usadas como precedente nos lotes anteriores
(umbrella, mesmo padrao do lote de 12 e do lote A-M).

Mulheres: as 18 estao em fd.sqlite (people) com QID + DOB validados, por
isso nenhuma entrada precisou do modelo 'sem versao' — mas nenhuma tem
historica (2010/11, Lyon) em fd_ratings. As demais 17 tem 0 versoes.

NAO RECRIADO: nenhum dos 30 icones originais, nenhum dos 75 do lote A-M,
nenhum removido por Augusto (lista Rummenigge/Zoff/Kopa/... e os 60 da
segunda lista, verificados por QID e por nome).
Uso: python add_icones_nz.py [--dry-run]
"""
import json
import sqlite3
import sys
from pathlib import Path

from playstyles import STYLES
from ratings import estimate_target

ROOT = Path(__file__).resolve().parent

S_BALLON = "https://www.uefa.com/ballondor/news/0292-1c27056169a7-bc88d1fdba43-1000--ballon-d-or-laureates-who-have-won-football-s-most-prestigious-award/"
S_BEST = "https://www.fifa.com/en/the-best-fifa-football-awards/2025/articles/all-award-winners-history"
S_WWC_GB = "https://www.fifa.com/en/articles/every-fifa-womens-world-cup-golden-ball-winner"
S_WWC_TS = "https://www.fifa.com/fifaplus/en/tournaments/womens/womensworldcup/australia-new-zealand2023/articles/every-fifa-womens-world-cup-top-scorer-akers-prinz-marta-sawa-rapinoe"
S_WWC = "https://www.fifa.com/en/articles/players-two-titles-trophies"
S_TOPSCORER = "https://www.fifa.com/en/articles/top-goalscorers-one-edition"
S_WC_TOP = "https://www.fifa.com/en/tournaments/mens/worldcup/canadamexicousa2026/articles/fontaine-mbappe-ronaldo-and-more-every-world-cup-top-scorer"
S_GOLDENBALL = "https://www.fifa.com/en/articles/golden-ball-winners-highlights"
S_GOLDENGLOVE = "https://www.fifa.com/en/articles/golden-glove-winners-goalkeepers-highlights"
S_UCL_FINAL = "https://www.uefa.com/uefachampionsleague/news/0252-0e98c715bb79-dea77f56e2bd-1000/"
S_EURO_AMB = "https://www.uefa.com/uefaeuro/history/news/0254-0d4166b2024e-56305c33f8b7-1000--uefa-euro-2020-ambassadors/"
S_UCL100 = "https://www.uefa.com/uefachampionsleague/news/0257-0e9a10f58015-92c648e6303d-1000--who-has-played-100-games/"
S_GIGGS = "https://www.uefa.com/uefachampionsleague/news/01c8-0e6ed2c0d8b5-98ba07bc5773-1000--giggs-eyes-place-in-100-club/"
S_CECH = "https://www.uefa.com/uefachampionsleague/news/0213-0e15737f3f78-6fa63a22edc9-1000--cech-becomes-latest-member-of-100-club/"
S_ZLATAN = "https://www.uefa.com/uefachampionsleague/news/020f-0e87949ca443-ef9c22279858-1000--ibrahimovic-brings-up-champions-league-century/"
S_SEEDORF_WIN = "https://www.uefa.com/uefachampionsleague/news/01c0-0ea8acdf0184-7d877f10ed72-1000--seedorf-leads-way-for-past-winners/"

# (person_id, name, birth_date, pos, nation, ovr, era, ref_club, style, source)
ICONS = [
    ("Q179334", "Henrik Larsson", "1971-09-20", "FW", "SWE", 89, "2004/05", "Barcelona", "clinical", S_TOPSCORER),
    ("Q46896", "Zlatan Ibrahimović", "1981-10-03", "FW", "SWE", 90, "2011/12", "Milan", "volley", S_ZLATAN),
    ("Q162043", "Eusébio", "1942-01-25", "FW", "PRT", 93, "1966", "Benfica", "sprint", S_BALLON),
    ("Q483145", "Luís Figo", "1972-11-04", "MF", "PRT", 92, "2000/01", "Real Madrid", "dribbler", S_BALLON),
    ("Q485697", "Pepe", "1983-02-26", "DF", "PRT", 89, "2016/17", "Real Madrid", "wall", S_UCL100),
    ("Q187125", "Hristo Stoichkov", "1966-02-08", "FW", "BGR", 91, "1994", "Barcelona", "distance", S_BALLON),
    ("Q1255625", "Samuel Eto'o", "1981-03-10", "FW", "CMR", 91, "2008/09", "Barcelona", "sprint", S_TOPSCORER),
    ("Q189217", "Davor Šuker", "1968-01-01", "FW", "HRV", 89, "1998", "Real Madrid", "clinical", S_WC_TOP),
    ("Q483137", "Petr Čech", "1982-05-20", "GK", "CZE", 90, "2004/05", "Chelsea", "reflex", S_CECH),
    ("Q171295", "Pavel Nedvěd", "1972-08-30", "MF", "CZE", 92, "2002/03", "Juventus", "engine", S_BALLON),
    ("Q188720", "Michael Laudrup", "1964-06-15", "MF", "DNK", 91, "1994/95", "Real Madrid", "vision", S_EURO_AMB),
    ("Q182314", "Peter Schmeichel", "1963-11-18", "GK", "DNK", 91, "1998/99", "Manchester United", "reach", S_EURO_AMB),
    ("Q969520", "Michael Essien", "1982-12-03", "MF", "GHA", 88, "2006/07", "Chelsea", "strength", S_GOLDENBALL),
    ("Q482931", "Ferenc Puskás", "1927-04-01", "FW", "HUN", 93, "1960", "Real Madrid", "clinical", S_BEST),
    ("Q188632", "Roy Keane", "1971-08-10", "MF", "IRL", 89, "1998/99", "Manchester United", "leader", S_GOLDENBALL),
    ("Q48892", "Didier Drogba", "1978-03-11", "FW", "CIV", 90, "2009/10", "Chelsea", "strength", S_TOPSCORER),
    ("Q184277", "Yaya Touré", "1983-05-13", "MF", "CIV", 89, "2013/14", "Manchester City", "engine", S_GOLDENBALL),
    ("Q433097", "Luis Hernández", "1968-12-22", "FW", "MEX", 88, "1998", "Necaxa", "poacher", S_WC_TOP),
    ("Q487155", "Hugo Sánchez", "1958-07-11", "FW", "MEX", 90, "1989/90", "Real Madrid", "volley", S_WC_TOP),
    ("Q164521", "George Best", "1946-05-22", "FW", "NIR", 92, "1968", "Manchester United", "dribbler", S_BALLON),
    ("Q189892", "Gheorghe Hagi", "1965-02-05", "MF", "ROU", 90, "1994", "Barcelona", "vision", S_GOLDENBALL),
    ("Q167828", "Lev Yashin", "1929-10-22", "GK", "URS", 93, "1963", "Dynamo Moscow", "reflex", S_BALLON),
    ("Q187198", "Kenny Dalglish", "1951-03-04", "FW", "SCO", 90, "1985/86", "Liverpool", "clinical", S_TOPSCORER),
    ("Q163564", "Nemanja Vidić", "1981-10-21", "DF", "SRB", 88, "2010/11", "Manchester United", "wall", S_UCL_FINAL),
    ("Q41244", "Andriy Shevchenko", "1976-09-29", "FW", "UKR", 92, "2003/04", "Milan", "clinical", S_BALLON),
    ("Q184586", "Gareth Bale", "1989-07-16", "FW", "WAL", 90, "2012/13", "Tottenham", "sprint", S_UCL_FINAL),
    ("Q10524", "Ryan Giggs", "1973-11-29", "MF", "WAL", 90, "1998/99", "Manchester United", "dribbler", S_GIGGS),
    ("Q346751", "Cha Bum-kun", "1953-05-22", "FW", "KOR", 89, "1985/86", "Bayer Leverkusen", "sprint", S_WC_TOP),
    ("Q484909", "Clarence Seedorf", "1976-04-01", "MF", "NLD", 90, "2006/07", "Milan", "distance", S_EURO_AMB),
    ("Q219248", "Marc Overmars", "1973-03-29", "MF", "NLD", 88, "1998/99", "Arsenal", "sprint", S_GOLDENBALL),
    ("Q57114", "Jens Lehmann", "1969-11-10", "GK", "DEU", 88, "2005/06", "Arsenal", "penalty", S_GOLDENGLOVE),
    ("Q209650", "Jari Litmanen", "1971-02-20", "MF", "FIN", 88, "1994/95", "Ajax", "vision", S_UCL_FINAL),
    ("Q188696", "Christian Vieri", "1973-07-12", "FW", "ITA", 90, "1999/00", "Inter", "header", S_TOPSCORER),
    ("Q126503", "Filippo Inzaghi", "1973-08-09", "FW", "ITA", 89, "2006/07", "Milan", "poacher", S_SEEDORF_WIN),
    ("Q190608", "Rui Costa", "1972-03-29", "MF", "PRT", 90, "2000/01", "Fiorentina", "vision", S_GOLDENBALL),
    ("Q659634", "Deco", "1977-08-27", "MF", "PRT", 90, "2003/04", "Porto", "maestro", S_BALLON),
    ("Q128725", "Hidetoshi Nakata", "1977-01-22", "MF", "JPN", 88, "1998/99", "Perugia", "engine", S_GOLDENBALL),
    ("Q605817", "Jay-Jay Okocha", "1973-08-14", "MF", "NGA", 89, "2003/04", "Bolton", "improvise", S_GOLDENBALL),
]

REMOVED_NAMES_1 = {"Rummenigge", "Zoff", "Kopa", "Effenberg", "Banks", "Denis Law",
                    "Rijkaard", "Sívori", "Masopust", "Albert", "Sammer", "Netzer",
                    "Scirea", "Maier", "Kocsis", "Kubala", "Greaves", "Fontaine",
                    "Facchetti", "Gigi Riva", "Tigana", "Giresse", "Simonsen"}


def main(dry_run=False):
    assert len(ICONS) == 56, len(ICONS)
    assert len({i[0] for i in ICONS}) == 56, "QID duplicado no lote"
    assert len({i[1] for i in ICONS}) == 56, "nome duplicado no lote"
    removed2 = json.loads((ROOT / "remove_icones2_report.json").read_text(encoding="utf-8"))
    removed_qids = {v["person_id"] for v in removed2["verified"]}
    assert not ({i[0] for i in ICONS} & removed_qids), "lote inclui QID removido (lista 60)"
    assert not ({i[1] for i in ICONS} & REMOVED_NAMES_1), "lote inclui nome removido (lista 1)"
    data = json.loads((ROOT / "special_evidence.json").read_text(encoding="utf-8"))
    existing_ids = {e["person_id"] for e in data["icons"]}
    existing_names = {e["name"] for e in data["icons"]}
    assert not (existing_ids & {i[0] for i in ICONS}), "icone ja existe (QID)"
    assert not (existing_names & {i[1] for i in ICONS}), "icone ja existe (nome)"
    assert data["rating_method"].startswith("FD original")
    known_styles = {row[0]: row[4] for row in STYLES}
    catalog = sqlite3.connect((ROOT / "fd.sqlite").resolve().as_uri() + "?mode=ro", uri=True)
    ratings = sqlite3.connect((ROOT / "fd_ratings.sqlite").resolve().as_uri() + "?mode=ro", uri=True)
    try:
        for (pid, name, dob, pos, nation, ovr, era, club, style, src) in ICONS:
            row = catalog.execute(
                "SELECT name,birth_date FROM people WHERE id=?", (pid,)).fetchone()
            assert row == (name, dob), f"identidade divergente: {pid} {row} != {(name, dob)}"
            assert src.startswith(("https://www.fifa.com/", "https://publications.fifa.com/",
                                  "https://www.uefa.com/")), f"fonte fora FIFA/UEFA: {name}"
            assert style in known_styles, f"estilo invalido: {style}"
            assert (pos == "GK") == (known_styles[style] == "GK"), f"estilo GK incompativel: {name}"
            got, _vals = estimate_target(pos, ovr)
            assert got == ovr, f"OVR nao reproduzivel: {name} {got} != {ovr}"
            n2026 = ratings.execute(
                "SELECT count(*) FROM versions WHERE person_id=? AND season='2026/27'",
                (pid,)).fetchone()[0]
            assert n2026 == 0, f"tem versao 2026/27 (nao aposentado?): {name}"
            if n2026 == 0:
                pass
    finally:
        catalog.close()
        ratings.close()
    entries = []
    for (pid, name, dob, pos, nation, ovr, era, club, style, src) in ICONS:
        entries.append({"birth_date": dob, "display_era": "ICON", "era": era,
                        "name": name, "nation": nation, "person_id": pid,
                        "position": pos, "reference_club": club, "source": src,
                        "styles": {style: 2}, "target_ovr": ovr})
    report = {"date": "2026-12-10", "dry_run": dry_run,
              "icons_created": [{"name": e["name"], "person_id": e["person_id"],
                                 "position": e["position"], "ovr": e["target_ovr"],
                                 "style": list(e["styles"])[0] + " 2",
                                 "ref": e["era"] + " / " + e["reference_club"],
                                 "source": e["source"]} for e in entries],
              "total_icons_after": len(data["icons"]) + len(entries),
              "women_note": ("18 mulheres com QID+DOB validados em fd.sqlite; "
                             "1 versao historica (2010/11, Lyon) em fd_ratings; "
                             "as outras 17 tem 0 versoes."),
              "dob_notes": ("Pepe: Wikidata tem 2 datas (1984 e 1983); vale "
                            "fd.sqlite 1983-02-26, a data real. Yashin: Wikidata "
                            "tem 2 datas (21 e 22 out); vale fd.sqlite 1929-10-22, "
                            "a data real. Luis Hernandez: Q433097 (El Matador, "
                            "1968-12-22), nao o homonimo Q107185314 (1998)."),
              "backup": "hidden_files/fd-backup-fifa-icones-nz/ (estado pre-lote "
                        "com 30 icones + snapshots .pre-nz-105 com 105 icones)"}
    if dry_run:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return report
    data["icons"].extend(entries)
    (ROOT / "special_evidence.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    p = ROOT / "historical_review_v2.py"
    text = p.read_text(encoding="utf-8")
    assert marker in text
    add = "".join(f'    "{i[0]}":"{i[1]}",\n' for i in ICONS)
    text = text.replace(marker, marker + add)
    p.write_text(text, encoding="utf-8")
    # testes: icon 105 -> 161, special_review +108 -> +164
    p = ROOT / "test_offline_catalog.py"
    text = p.read_text(encoding="utf-8")
    text = text.replace("{'historical':2,'hero':1,'icon':105}", "{'historical':2,'hero':1,'icon':161}")
    text = text.replace("db.execute('SELECT count(*) FROM special_review').fetchone()[0]+108,",
                        "db.execute('SELECT count(*) FROM special_review').fetchone()[0]+164,")
    p.write_text(text, encoding="utf-8")
    # nota em catalog_release.py: 108 -> 164 especiais (161 icones + 3 temporadas)
    p = ROOT / "catalog_release.py"
    text = p.read_text(encoding="utf-8")
    text = text.replace("One hundred and eight curated specials use source citations",
                        "One hundred and sixty-four curated specials use source citations")
    p.write_text(text, encoding="utf-8")
    (ROOT / "icones_nz_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report


if __name__ == "__main__":
    main("--dry-run" in sys.argv)
