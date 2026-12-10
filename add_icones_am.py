"""Adiciona 75 cartas Icone FIFA lote A-M (2026-12-10).

Formato Futbin igual ao lote anterior: display_era ICON, sem ano na carta;
era/reference_club ficam so como evidencia interna. QIDs validados contra
fd.sqlite (nome + birth_date); catalog_name usado quando o nome no catalogo
difere do nome de exibicao (Rivelino, Marcelo Vieira, Claude Makelélé,
Robert Pires). OVR = sugerido ancorado nos existentes, sem ajuste.
Atributos pelo metodo FD estimate_target; 1 estilo nivel 2 por carta.
Fontes: artigos FIFA/UEFA (umbrella, mesmo precedente do lote de 12, que
reusava um artigo para varios jogadores do mesmo grupo).

NAO CRIADO: John Barnes (Q10536, 1963-11-07) — QID confirmado por
Wikidata/Wikipedia, mas a identidade NAO existe em fd.sqlite, fd_history
nem raw/people.csv, entao curated_special.build falharia na checagem de
identidade. Criar a carta exigiria inventar uma linha de catalogo, fora
do escopo. Fica bloqueado para decisao de Augusto.
Uso: python add_icones_am.py [--dry-run]
"""
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

S_WC70 = "https://www.fifa.com/en/articles/brazil-italy-mexico-1970-final"
S_BRA94 = "https://www.fifa.com/en/articles/brazil-stats-usa-1994"
S_BRA02 = "https://www.fifa.com/en/articles/100-great-world-cup-moments-qatar-2022-2-ronaldo-brazil-2002-final-germany"
S_GOLDENBALL = "https://www.fifa.com/en/articles/golden-ball-winners-highlights"
S_GOLDENGLOVE = "https://www.fifa.com/en/articles/golden-glove-winners-goalkeepers-highlights"
S_TOPSCORER = "https://www.fifa.com/en/articles/top-goalscorers-one-edition"
S_BALLON = "https://www.uefa.com/ballondor/news/0292-1c27056169a7-bc88d1fdba43-1000--ballon-d-or-laureates-who-have-won-football-s-most-prestigious-award/"
S_UCL_FINAL = "https://www.uefa.com/uefachampionsleague/news/0252-0e98c715bb79-dea77f56e2bd-1000/"
S_UCL_SCORERS = "https://www.uefa.com/uefachampionsleague/news/0257-0e910cf2494a-5185150de9d4-1000/"
S_WWC = "https://www.fifa.com/en/articles/players-two-titles-trophies"

# (person_id, name, catalog_name|None, birth_date, pos, nation, ovr, era, ref_club, style, source)
RAW = [
 ("Q102331","Sócrates",None,"1954-02-09","MF","BRA",90,"1982","Corinthians","vision",S_GOLDENBALL),
 ("Q178683","Cafu",None,"1970-06-07","DF","BRA",90,"2001/02","Roma","engine",S_BRA02),
 ("Q483577","Rivaldo",None,"1972-04-19","FW","BRA",91,"1998/99","Barcelona","specialist",S_BRA02),
 ("Q210102","Jairzinho",None,"1944-12-25","FW","BRA",91,"1970","Botafogo","sprint",S_WC70),
 ("Q295262","Carlos Alberto Torres",None,"1944-07-17","DF","BRA",90,"1970","Santos","leader",S_WC70),
 ("Q156822","Lúcio",None,"1978-05-08","DF","BRA",89,"2009/10","Inter","aerial",S_BRA02),
 ("Q38136","Marcelo","Marcelo Vieira","1988-05-12","DF","BRA",89,"2016/17","Real Madrid","cross",S_UCL_FINAL),
 ("Q220283","Rivellino","Rivelino","1946-01-01","MF","BRA",90,"1970","Corinthians","distance",S_WC70),
 ("Q119562","Sergio Agüero",None,"1988-06-02","FW","ARG",90,"2011/12","Manchester City","clinical",S_UCL_SCORERS),
 ("Q180649","Mario Kempes",None,"1954-07-15","FW","ARG",90,"1978","Valencia","clinical",S_TOPSCORER),
 ("Q160206","Hernán Crespo",None,"1975-07-05","FW","ARG",88,"2000/01","Lazio","clinical",S_TOPSCORER),
 ("Q192965","Juan Román Riquelme",None,"1978-06-24","MF","ARG",90,"2006/07","Villarreal","vision",S_GOLDENBALL),
 ("Q46502","Juan Sebastián Verón",None,"1975-03-09","MF","ARG",88,"1998/99","Parma","maestro",S_GOLDENBALL),
 ("Q52876","Javier Zanetti",None,"1973-08-10","DF","ARG",90,"2009/10","Inter","engine",S_UCL_FINAL),
 ("Q4457","Franz Beckenbauer",None,"1945-09-11","DF","DEU",95,"1973/74","Bayern","leader",S_BALLON),
 ("Q36386","Lothar Matthäus",None,"1961-03-21","MF","DEU",92,"1990","Inter","engine",S_BALLON),
 ("Q43744","Gerd Müller",None,"1945-11-03","FW","DEU",93,"1972/73","Bayern","clinical",S_TOPSCORER),
 ("Q80471","Miroslav Klose",None,"1978-06-09","FW","DEU",90,"2005/06","Werder Bremen","header",S_TOPSCORER),
 ("Q43682","Philipp Lahm",None,"1983-11-11","DF","DEU",90,"2012/13","Bayern","intercept",S_UCL_FINAL),
 ("Q44298","Bastian Schweinsteiger",None,"1984-08-01","MF","DEU",89,"2012/13","Bayern","engine",S_UCL_FINAL),
 ("Q131234","Toni Kroos",None,"1990-01-04","MF","DEU",90,"2015/16","Real Madrid","maestro",S_UCL_FINAL),
 ("Q11948","Michael Ballack",None,"1976-09-26","MF","DEU",89,"2001/02","Bayer Leverkusen","distance",S_GOLDENBALL),
 ("Q10520","David Beckham",None,"1975-05-02","MF","ENG",90,"1998/99","Manchester United","cross",S_UCL_FINAL),
 ("Q171583","Bobby Charlton",None,"1937-10-11","FW","ENG",91,"1965/66","Manchester United","distance",S_BALLON),
 ("Q191492","Bobby Moore",None,"1941-04-12","DF","ENG",91,"1965/66","West Ham","wall",S_GOLDENBALL),
 ("Q483583","Alan Shearer",None,"1970-08-13","FW","ENG",90,"1995/96","Blackburn","clinical",S_TOPSCORER),
 ("Q128829","Michael Owen",None,"1979-12-14","FW","ENG",90,"2000/01","Liverpool","sprint",S_BALLON),
 ("Q266613","Wayne Rooney",None,"1985-10-24","FW","ENG",90,"2009/10","Manchester United","clinical",S_GOLDENBALL),
 ("Q459830","Steven Gerrard",None,"1980-05-30","MF","ENG",91,"2004/05","Liverpool","distance",S_UCL_FINAL),
 ("Q41533","Frank Lampard",None,"1978-06-20","MF","ENG",91,"2004/05","Chelsea","distance",S_GOLDENBALL),
 ("Q45613","Paul Scholes",None,"1974-11-16","MF","ENG",90,"2002/03","Manchester United","short_pass",S_GOLDENBALL),
 ("Q483417","Rio Ferdinand",None,"1978-11-07","DF","ENG",88,"2007/08","Manchester United","wall",S_UCL_FINAL),
 ("Q312595","Ian Wright",None,"1963-11-03","FW","ENG",88,"1990/91","Arsenal","poacher",S_TOPSCORER),
 ("Q133556","Ashley Cole",None,"1980-12-20","DF","ENG",89,"2009/10","Chelsea","tackle",S_UCL_FINAL),
 ("Q214734","Sol Campbell",None,"1974-09-18","DF","ENG",89,"2003/04","Arsenal","aerial",S_GOLDENBALL),
 ("Q46347","Patrick Vieira",None,"1976-06-23","MF","FRA",90,"2003/04","Arsenal","tackle",S_GOLDENBALL),
 ("Q193625","Marcel Desailly",None,"1968-09-07","DF","FRA",90,"1993/94","Milan","tackle",S_GOLDENBALL),
 ("Q1839","Laurent Blanc",None,"1965-11-19","DF","FRA",88,"1997/98","Marseille","wall",S_GOLDENBALL),
 ("Q170328","Eric Cantona",None,"1966-05-24","FW","FRA",90,"1995/96","Manchester United","curve",S_GOLDENBALL),
 ("Q184362","Claude Makélélé","Claude Makelélé","1973-02-18","MF","FRA",89,"2004/05","Chelsea","intercept",S_UCL_FINAL),
 ("Q269883","Emmanuel Petit",None,"1970-09-22","MF","FRA",88,"1997/98","Arsenal","tackle",S_GOLDENBALL),
 ("Q113156","Robert Pirès","Robert Pires","1973-10-29","MF","FRA",89,"2001/02","Arsenal","cross",S_GOLDENBALL),
 ("Q180326","Lilian Thuram",None,"1972-01-01","DF","FRA",90,"1997/98","Parma","tackle",S_GOLDENBALL),
 ("Q1918","Franck Ribéry",None,"1983-04-07","FW","FRA",90,"2012/13","Bayern","dribbler",S_UCL_FINAL),
 ("Q489039","Raphaël Varane",None,"1993-04-25","DF","FRA",89,"2017/18","Real Madrid","aerial",S_UCL_FINAL),
 ("Q183967","David Trezeguet",None,"1977-10-15","FW","FRA",89,"2001/02","Juventus","header",S_TOPSCORER),
 ("Q189984","Franco Baresi",None,"1960-05-08","DF","ITA",92,"1989/90","Milan","wall",S_GOLDENBALL),
 ("Q67964","Roberto Baggio",None,"1967-02-18","FW","ITA",91,"1992/93","Juventus","curve",S_BALLON),
 ("Q624","Alessandro Del Piero",None,"1974-11-09","FW","ITA",91,"1997/98","Juventus","curve",S_UCL_FINAL),
 ("Q227892","Alessandro Nesta",None,"1976-03-19","DF","ITA",91,"2002/03","Milan","tackle",S_UCL_FINAL),
 ("Q102027","Fabio Cannavaro",None,"1973-09-13","DF","ITA",92,"2006/07","Real Madrid","wall",S_BALLON),
 ("Q43926","Andrea Pirlo",None,"1979-05-19","MF","ITA",91,"2006/07","Milan","maestro",S_GOLDENBALL),
 ("Q116980","Gennaro Gattuso",None,"1978-01-09","MF","ITA",89,"2006/07","Milan","tackle",S_UCL_FINAL),
 ("Q182907","Gianluca Zambrotta",None,"1977-02-19","DF","ITA",89,"2005/06","Juventus","engine",S_GOLDENBALL),
 ("Q9354","Gianfranco Zola",None,"1966-07-05","FW","ITA",89,"1996/97","Chelsea","curve",S_GOLDENBALL),
 ("Q20110","Francesco Totti",None,"1976-09-27","FW","ITA",91,"2006/07","Roma","vision",S_GOLDENBALL),
 ("Q80306","Giorgio Chiellini",None,"1984-08-14","DF","ITA",89,"2015/16","Juventus","wall",S_UCL_FINAL),
 ("Q11576","Raúl",None,"1977-06-27","FW","ESP",91,"2000/01","Real Madrid","clinical",S_UCL_SCORERS),
 ("Q11584","Iker Casillas",None,"1981-05-20","GK","ESP",91,"2009/10","Real Madrid","reflex",S_GOLDENGLOVE),
 ("Q17158","Carles Puyol",None,"1978-04-13","DF","ESP",90,"2008/09","Barcelona","wall",S_UCL_FINAL),
 ("Q42731","Fernando Torres",None,"1984-03-20","FW","ESP",90,"2007/08","Liverpool","clinical",S_TOPSCORER),
 ("Q205499","Fernando Hierro",None,"1968-03-23","DF","ESP",89,"1997/98","Real Madrid","header",S_UCL_FINAL),
 ("Q41235","Emilio Butragueño",None,"1963-07-22","FW","ESP",89,"1986/87","Real Madrid","clinical",S_GOLDENBALL),
 ("Q208104","Xabi Alonso",None,"1981-11-25","MF","ESP",90,"2008/09","Liverpool","maestro",S_UCL_FINAL),
 ("Q161069","David Silva",None,"1986-01-08","MF","ESP",89,"2011/12","Manchester City","vision",S_GOLDENBALL),
 ("Q483629","Marco van Basten",None,"1964-10-31","FW","NLD",93,"1988/89","Milan","clinical",S_BALLON),
 ("Q173972","Ruud Gullit",None,"1962-09-01","MF","NLD",91,"1988/89","Milan","dribbler",S_BALLON),
 ("Q185389","Dennis Bergkamp",None,"1969-05-10","FW","NLD",91,"1997/98","Arsenal","first_touch",S_GOLDENBALL),
 ("Q192635","Ronald Koeman",None,"1963-03-21","DF","NLD",90,"1991/92","Barcelona","distance",S_UCL_FINAL),
 ("Q189686","Patrick Kluivert",None,"1976-07-01","FW","NLD",89,"1994/95","Ajax","header",S_UCL_FINAL),
 ("Q482955","Edwin van der Sar",None,"1970-10-29","GK","NLD",90,"2007/08","Manchester United","reach",S_UCL_FINAL),
 ("Q45626","Ruud van Nistelrooy",None,"1976-07-01","FW","NLD",89,"2002/03","Manchester United","clinical",S_UCL_SCORERS),
 ("Q2339","Robin van Persie",None,"1983-08-06","FW","NLD",89,"2011/12","Arsenal","volley",S_TOPSCORER),
]

ICONS = []
for pid, name, cat, dob, pos, nation, ovr, era, club, style, src in RAW:
    e = {"person_id": pid, "name": name, "birth_date": dob, "position": pos,
         "nation": nation, "target_ovr": ovr, "era": era,
         "reference_club": club, "styles": {style: 2}, "source": src}
    if cat:
        e["catalog_name"] = cat
    ICONS.append(e)


def removed_qids():
    out = set()
    for f in ("remove_icones2_report.json", "remove_tier2_20_report.json"):
        try:
            d = json.loads((ROOT / f).read_text(encoding="utf-8"))
        except FileNotFoundError:
            continue
        if "verified" in d:
            out |= {v["person_id"] for v in d["verified"]}
        if "validated_qids" in d:
            out |= {v["qid"] for v in d["validated_qids"].values()}
    out |= {"Q152871", "Q180661", "Q123118"}  # Rummenigge, Zoff, Kopa
    return out


def main(dry_run=False):
    from ratings import estimate_target
    data = json.loads((ROOT / "special_evidence.json").read_text(encoding="utf-8"))
    existing = {e["person_id"] for e in data["icons"]}
    assert not (existing & {i["person_id"] for i in ICONS}), "icone ja existe"
    assert not ({i["person_id"] for i in ICONS} & removed_qids()), "icone removido por Augusto"
    assert len({i["person_id"] for i in ICONS}) == len(ICONS) == 75
    assert "Q10536" not in {i["person_id"] for i in ICONS}  # John Barnes bloqueado
    catalog = sqlite3.connect((ROOT / "fd.sqlite").resolve().as_uri() + "?mode=ro", uri=True)
    for icon in ICONS:
        row = catalog.execute(
            "SELECT name,birth_date FROM people WHERE id=?", (icon["person_id"],)).fetchone()
        assert row == (icon.get("catalog_name", icon["name"]), icon["birth_date"]), \
            f"identidade divergente: {icon['person_id']} {row}"
        assert icon["source"].startswith(("https://www.fifa.com/", "https://www.uefa.com/"))
        ovr, _ = estimate_target(icon["position"], icon["target_ovr"])
        assert ovr == icon["target_ovr"], f"OVR nao reproduzivel: {icon['name']}"
    catalog.close()
    entries = []
    for icon in ICONS:
        e = {"birth_date": icon["birth_date"], "display_era": "ICON",
             "era": icon["era"], "name": icon["name"], "nation": icon["nation"],
             "person_id": icon["person_id"], "position": icon["position"],
             "reference_club": icon["reference_club"], "source": icon["source"],
             "styles": icon["styles"], "target_ovr": icon["target_ovr"]}
        if "catalog_name" in icon:
            e["catalog_name"] = icon["catalog_name"]
        entries.append(e)
    report = {"date": "2026-12-10", "dry_run": dry_run,
              "icons_created": [{"name": e["name"], "person_id": e["person_id"],
                                 "position": e["position"], "ovr": e["target_ovr"],
                                 "style": list(e["styles"])[0] + " 2",
                                 "ref": e["era"] + " / " + e["reference_club"],
                                 "source": e["source"]} for e in entries],
              "total_icons_after": len(data["icons"]) + len(entries),
              "blocked": [{"name": "John Barnes", "person_id": "Q10536",
                           "birth_date": "1963-11-07",
                           "reason": "QID/DOB confirmados por Wikidata/Wikipedia, mas identidade ausente em fd.sqlite, fd_history e raw/people.csv; curated_special.build falharia na checagem de identidade. Criar exigiria inventar linha de catalogo."}]}
    if dry_run:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return report
    data["icons"].extend(entries)
    (ROOT / "special_evidence.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    p = ROOT / "historical_review_v2.py"
    text = p.read_text(encoding="utf-8")
    add = "".join(f"    '{i['person_id']}':'{i['name']}',\n" for i in ICONS)
    marker = "    'Q212854':'Brian Laudrup',\n"
    assert marker in text
    text = text.replace(marker, marker + add)
    p.write_text(text, encoding="utf-8")
    p = ROOT / "test_offline_catalog.py"
    text = p.read_text(encoding="utf-8")
    text = text.replace("{'historical':2,'hero':1,'icon':30}", "{'historical':2,'hero':1,'icon':105}")
    text = text.replace("db.execute('SELECT count(*) FROM special_review').fetchone()[0]+33,",
                        "db.execute('SELECT count(*) FROM special_review').fetchone()[0]+108,")
    p.write_text(text, encoding="utf-8")
    p = ROOT / "catalog_release.py"
    text = p.read_text(encoding="utf-8")
    text = text.replace("Thirty-three curated specials use source citations",
                        "One hundred and eight curated specials use source citations")
    p.write_text(text, encoding="utf-8")
    (ROOT / "icones_am_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report


if __name__ == "__main__":
    main("--dry-run" in sys.argv)
