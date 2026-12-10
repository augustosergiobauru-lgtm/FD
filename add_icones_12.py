"""Adiciona 12 cartas Icone aprovadas por Augusto (2026-12-10).

Gerson, Lineker, Rush, Djalma Santos, Valderrama, Ademir, Vava, Tostao,
Clodoaldo, Domingos, Leonidas, Dunga. Formato Futbin: display_era ICON,
sem ano na carta; era/reference_club ficam so como evidencia interna.
QIDs validados contra fd.sqlite (nome + birth_date) e fontes FIFA/UEFA
verificadas por busca. Uso: python add_icones_12.py [--dry-run]
"""
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

ICONS = [
    {"person_id": "Q280306", "name": "Gérson", "birth_date": "1941-01-11",
     "position": "MF", "nation": "BRA", "target_ovr": 89, "era": "1970",
     "reference_club": "São Paulo", "styles": {"maestro": 2},
     "source": "https://www.fifa.com/en/articles/brazil-italy-mexico-1970-final"},
    {"person_id": "Q47778", "name": "Gary Lineker", "birth_date": "1960-11-30",
     "position": "FW", "nation": "ENG", "target_ovr": 89, "era": "1986",
     "reference_club": "Barcelona", "styles": {"clinical": 2},
     "source": "https://www.uefa.com/uefachampionsleague/news/01e8-0e752d41467d-2fb342e6fc16-1000--the-ambassador-gary-lineker/"},
    {"person_id": "Q219354", "name": "Ian Rush", "birth_date": "1961-10-20",
     "position": "FW", "nation": "WAL", "target_ovr": 89, "era": "1984",
     "reference_club": "Liverpool", "styles": {"poacher": 2},
     "source": "https://www.uefa.com/uefachampionsleague/news/0230-0e94c11a43cb-36600d97e322-1000--ambassador-ian-rush/"},
    {"person_id": "Q299693", "name": "Djalma Santos", "birth_date": "1929-02-27",
     "position": "DF", "nation": "BRA", "target_ovr": 89, "era": "1958",
     "reference_club": "Palmeiras", "styles": {"tackle": 2},
     "source": "https://www.fifa.com/en/articles/brazil-sweden-1958"},
    {"person_id": "Q204089", "name": "Carlos Valderrama", "birth_date": "1961-09-02",
     "position": "MF", "nation": "COL", "target_ovr": 89, "era": "1990",
     "reference_club": "Montpellier", "styles": {"vision": 2},
     "source": "https://www.fifa.com/en/tournaments/mens/worldcup/articles/colombia-possession-1994"},
    {"person_id": "Q332012", "name": "Ademir de Menezes", "birth_date": "1922-11-08",
     "position": "FW", "nation": "BRA", "target_ovr": 88, "era": "1950",
     "reference_club": "Vasco", "styles": {"clinical": 2},
     "source": "https://www.fifa.com/en/articles/top-goalscorers-one-edition"},
    {"person_id": "Q311445", "name": "Vavá", "birth_date": "1934-11-12",
     "position": "FW", "nation": "BRA", "target_ovr": 88, "era": "1958",
     "reference_club": "Vasco", "styles": {"header": 2},
     "source": "https://www.fifa.com/en/articles/highest-scoring-south-americans-history"},
    {"person_id": "Q311407", "name": "Tostão", "birth_date": "1947-01-25",
     "position": "FW", "nation": "BRA", "target_ovr": 89, "era": "1970",
     "reference_club": "Cruzeiro", "styles": {"vision": 2},
     "source": "https://www.fifa.com/en/tournaments/mens/worldcup/articles/brazil-selecao-pele-mexico-1970-statistics-stats"},
    {"person_id": "Q464419", "name": "Clodoaldo", "birth_date": "1949-09-25",
     "position": "MF", "nation": "BRA", "target_ovr": 87, "era": "1970",
     "reference_club": "Santos", "styles": {"intercept": 2},
     "source": "https://www.fifa.com/en/tournaments/mens/worldcup/articles/brazil-selecao-pele-mexico-1970-statistics-stats"},
    {"person_id": "Q717927", "name": "Domingos da Guia", "birth_date": "1912-11-19",
     "position": "DF", "nation": "BRA", "target_ovr": 88, "era": "1938",
     "reference_club": "Boca Juniors", "styles": {"wall": 2},
     "source": "https://www.fifa.com/en/articles/fathers-sons"},
    {"person_id": "Q311739", "name": "Leônidas", "birth_date": "1913-09-06",
     "position": "FW", "nation": "BRA", "target_ovr": 89, "era": "1938",
     "reference_club": "Flamengo", "styles": {"volley": 2},
     "source": "https://www.fifa.com/en/tournaments/mens/worldcup/canadamexicousa2026/articles/fontaine-mbappe-ronaldo-and-more-every-world-cup-top-scorer"},
    {"person_id": "Q215890", "name": "Dunga", "birth_date": "1963-10-31",
     "position": "MF", "nation": "BRA", "target_ovr": 88, "era": "1994",
     "reference_club": "Stuttgart", "styles": {"tackle": 2},
     "source": "https://www.fifa.com/en/articles/brazil-stats-usa-1994"},
]


def main(dry_run=False):
    data = json.loads((ROOT / "special_evidence.json").read_text(encoding="utf-8"))
    existing = {e["person_id"] for e in data["icons"]}
    assert not (existing & {i["person_id"] for i in ICONS}), "icone ja existe"
    # valida identidade contra fd.sqlite
    catalog = sqlite3.connect((ROOT / "fd.sqlite").resolve().as_uri() + "?mode=ro", uri=True)
    for icon in ICONS:
        row = catalog.execute(
            "SELECT name,birth_date FROM people WHERE id=?", (icon["person_id"],)).fetchone()
        assert row == (icon["name"], icon["birth_date"]), f"identidade divergente: {icon['person_id']} {row}"
        assert icon["source"].startswith(("https://www.fifa.com/", "https://www.uefa.com/"))
    catalog.close()
    entries = []
    for icon in ICONS:
        entries.append({"birth_date": icon["birth_date"], "display_era": "ICON",
                        "era": icon["era"], "name": icon["name"], "nation": icon["nation"],
                        "person_id": icon["person_id"], "position": icon["position"],
                        "reference_club": icon["reference_club"], "source": icon["source"],
                        "styles": icon["styles"], "target_ovr": icon["target_ovr"]})
    report = {"date": "2026-12-10", "dry_run": dry_run,
              "icons_created": [{"name": e["name"], "person_id": e["person_id"],
                                 "position": e["position"], "ovr": e["target_ovr"],
                                 "style": list(e["styles"])[0] + " 2",
                                 "ref": e["era"] + " / " + e["reference_club"],
                                 "source": e["source"]} for e in entries],
              "total_icons_after": len(data["icons"]) + len(entries)}
    if dry_run:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return report
    data["icons"].extend(entries)
    (ROOT / "special_evidence.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    # NOMINATIONS em historical_review_v2.py
    p = ROOT / "historical_review_v2.py"
    text = p.read_text(encoding="utf-8")
    add = "".join(f"    '{i['person_id']}':'{i['name']}',\n" for i in ICONS)
    marker = "    'Q68060':'Gianluigi Buffon','Q131261':'Oliver Kahn',\n"
    assert marker in text
    text = text.replace(marker, marker + add)
    p.write_text(text, encoding="utf-8")
    # testes: icon 17 -> 29, special_review +20 -> +32
    p = ROOT / "test_offline_catalog.py"
    text = p.read_text(encoding="utf-8")
    text = text.replace("{'historical':2,'hero':1,'icon':17}", "{'historical':2,'hero':1,'icon':29}")
    text = text.replace("db.execute('SELECT count(*) FROM special_review').fetchone()[0]+20,",
                        "db.execute('SELECT count(*) FROM special_review').fetchone()[0]+32,")
    p.write_text(text, encoding="utf-8")
    # nota em catalog_release.py
    p = ROOT / "catalog_release.py"
    text = p.read_text(encoding="utf-8")
    text = text.replace("Twenty curated specials use source citations",
                        "Thirty-two curated specials use source citations")
    p.write_text(text, encoding="utf-8")
    (ROOT / "icones_12_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report


if __name__ == "__main__":
    main("--dry-run" in sys.argv)
