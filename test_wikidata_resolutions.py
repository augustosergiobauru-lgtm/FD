"""Wikidata resolutions (rounds 9-11): nationalities resolved via P27
(and P19 birthplace for the 5 United Kingdom cases) and history people
linked via day-precision P569 == Reep birth_date. See
resolve_nationality.py, resolve_history_links.py,
resolve_nationality_r11.py and resolve_history_links_r11.py."""
import json, os, sqlite3, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
NATIONALITIES = [
    # Q113313571 (Bastián Ubal, CHL) foi resolvido na rodada 9, mas sua
    # única linha de elenco 2026/27 era CHL-L1 (Chile) — liga cortada
    # em 08/12/2026 (ver CALIBRATION.md, "Corte das 53 ligas").
    # Q123308334 (Henry Fieldson, ENG) foi resolvido na rodada 9, mas
    # sua única versão 2026/27 (St Mirren, DF, OVR 73) não tinha
    # evidência de OVR em nenhuma base e foi removida no corte final
    # das 457 (opção 4, 09/12/2026) — ver CALIBRATION.md, "Corte das
    # 457 versões sem evidência". Mesmo precedente do Bastián Ubal
    # abaixo: a resolução Wikidata continua válida, só não há mais
    # linha de elenco 2026/27 para verificá-la.
    ("Q64176629", "Chris Mochrie", "SCO"),     # P19 Dundee -> Scotland
    ("Q6276860", "Jordan Obita", "ENG"),       # P19 Oxford -> England
]
LINKED = [
    ("Q140596534", "reep_pf16b693b"),
    ("Q137593748", "reep_p62f061a5"),
    ("Q141329787", "reep_pd8eece07"),
]


class TestWikidataResolutions(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(os.path.join(HERE, "fd_history.sqlite"))

    def tearDown(self):
        self.db.close()

    def test_nationalities_resolved(self):
        for qid, _name, code in NATIONALITIES:
            row = self.db.execute(
                "SELECT nationality, nationality_source FROM squads "
                "WHERE person_id=? AND season='2026/27'", (qid,)).fetchone()
            self.assertIsNotNone(row, qid)
            self.assertEqual(row[0], code, qid)
            self.assertTrue(row[1].startswith("wikidata"), qid)

    def test_nationality_pending_count(self):
        pending = json.load(open(os.path.join(HERE, "nationality_pending.json"),
                                 encoding="utf-8"))
        # 62 na rodada 9; 26 saíram do catálogo 2026/27 no corte das
        # 53 ligas (08/12/2026) — ver CALIBRATION.md. Rodada 16
        # (09/12/2026): 34 resolvidas com evidência Wikipedia (13
        # únicas + 21 duais com nacionalidade esportiva) — ver
        # nationality_r16_applied.json. Rodada 11 (10/12/2026):
        # Víctor Sánchez resolvido -> ESP (Wikidata P19 Sevilla +
        # P569 2002-05-21 + Wikipedia + site oficial do Córdoba CF)
        # — ver resolve_nationality_r11.py. Resta 1: Brooklyn Ezeh
        # (DEU/NGA, sem seleção).
        self.assertEqual(pending["total"], 1)
        self.assertEqual(pending["by_reason"], {"wikidata_dual": 1})

    def test_history_links(self):
        for qid, catalog_id in LINKED:
            row = self.db.execute(
                "SELECT catalog_id, link_source FROM people WHERE id=?",
                (qid,)).fetchone()
            self.assertEqual(row, (catalog_id, "dob_verified"), qid)
        evidence = json.load(open(os.path.join(HERE, "history_link_evidence.json"),
                                  encoding="utf-8"))
        # 283 na rodada 10; rodada 11 (10/12/2026): +35 links
        # (31 por busca por DOB + 4 desempates de linhas duplicadas
        # na base) — ver history_r11_final_report.json.
        self.assertEqual(len(evidence["links"]), 318)

    def test_history_pending_count_and_chatzigiovanis(self):
        pending = json.load(open(os.path.join(HERE, "history_unlinked_pending.json"),
                                 encoding="utf-8"))
        # 964 na rodada 10; rodada 16 (09/12/2026) removeu 6 casos
        # rejeitados — o QID do histórico não é jogador de futebol
        # (ictiólogo, jogador de basquete, personagem Marvel, ator) —
        # ver history_r16_resolutions.json. Nenhum link novo na rodada 16.
        # Rodada 11 (10/12/2026): +35 links (31 por busca por DOB
        # com nomes normalizados/aliases/subconjunto + 4 desempates
        # de linhas duplicadas na base) — ver
        # history_r11_final_report.json. 958 - 35 = 923 na lista
        # curada, + 6 pessoas fora da lista curada = 929 no total.
        self.assertEqual(pending["total"], 929)
        self.assertEqual(pending["by_reason"]["no_base_name_match"], 700)
        # Duplicate-QID review case must stay unlinked.
        row = self.db.execute(
            "SELECT catalog_id FROM people WHERE id='Q140224155'").fetchone()
        self.assertIsNone(row[0])


if __name__ == "__main__":
    unittest.main()
