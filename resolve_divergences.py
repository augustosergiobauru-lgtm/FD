"""Resolve the FC26-vs-eFootball/pesdb divergences listed in
calibration_report.json (round 8, 2026-12-08).

Rule (see CALIBRATION.md, "Resolução das divergências"):
- Every FC value in the divergence list comes from the FC26 FALLBACK
  (another club, DOB-verified identity) — none is a direct club match.
  The eFootball/pesdb value is at the player's CURRENT FD club.
- The round-4 conversion is unbiased on same-club pairs (n=56, MAE
  1.50); the -3.19 "bias" seen in round 5 on these very pairs is the
  players' real improvement after moving to a bigger/current club, not
  a conversion error. So a gap >= 4 means the current-club value wins;
  a gap <= 3 is within the bias/noise and the FC value (primary source)
  stays. Asano is the exception: eFootball base 67 is below the fit
  range (71-85), and FC26 75 is a direct EA rating — FC stays.
- Román Gómez: FC27 Rare has him AT Bahia (current club), OVR 70,
  age-verified, same EA id 71400 as the FC26 fallback row — the newest
  direct EA rating wins over both FC26 64 and eFootball-converted 74.
- Alan Lescano: FC27 Rare 77 agrees with eFootball-converted 77 —
  both newer sources beat FC26 fallback 73.
- Hayato Inamura (pesdb): gap +3 only — FC26 fallback 66 (Celtic)
  stays; pesdb 69 is within noise.

Idempotent: a resolution is applied only when the version is still
FC26-calibrated at the expected FC OVR. The version_calibration row is
replaced (source, fc_overall, fd_overall; old_overall = the previous
calibrated OVR, so the change is traceable). The report gains a
'divergence_resolutions' entry per case (decision + justification).
"""
import json, pathlib, sqlite3, sys
ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import ratings

# (name, club, position, fc_ovr, new_ovr, new_source, new_fc_id,
#  new_fc_overall, justification)
SWITCHES = [
    ("Anthony Valencia", "CR Flamengo", "FW", 67, 71, "eFootball",
     "efootballdb-team-1248", 71,
     "FC26 fallback 67 at Royal Antwerp (2024-25); eFootball base 70 at "
     "Flamengo (current club) converts to 71, gap +4 above the ~3 bias."),
    ("Rodrigo Castillo", "Fluminense FC", "FW", 72, 77, "eFootball",
     "efootballdb-team-1249", 77,
     "FC26 fallback 72 at Lanús; eFootball base 74 at Fluminense (current "
     "club) converts to 77, gap +5, base inside the fit range 71-85."),
    ("Alan Lescano", "CR Vasco da Gama", "MF", 73, 77, "eFootball",
     "efootballdb-team-136", 77,
     "FC26 fallback 73 at Argentinos Jrs; eFootball base 74 at Vasco "
     "converts to 77 — and FC27 Rare independently rates him 77 at "
     "Argentinos Jrs (eaId 272350, age-verified). Two newer sources agree."),
    ("João Pedro", "SC Corinthians Paulista", "DF", 64, 69, "eFootball",
     "efootballdb-team-1247", 69,
     "FC26 fallback 64 at Radomiak Radom; eFootball base 68 at Corinthians "
     "(current club) converts to 69, gap +5. Base 68 is just below the fit "
     "range, but rounds 4-5 already apply the conversion there."),
    ("Román Gómez", "Esporte Clube Bahia", "DF", 64, 70, "FC27",
     "71400", 70,
     "FC26 fallback 64 at Estudiantes; eFootball converts to 74 — but FC27 "
     "Rare has him AT Bahia (current club), OVR 70, age-verified, same EA "
     "id 71400. Newest direct EA rating at the current club wins over both."),
    ("Franco Rossi", "Associação Chapecoense de Futebol", "FW", 62, 71, "eFootball",
     "efootballdb-team-4108", 71,
     "FC26 fallback 62 at Cerro Largo (small club, 2024); eFootball base 70 "
     "at Chapecoense (current club) converts to 71, gap +9."),
    ("Miki Yamane", "Urawa Red Diamonds", "DF", 72, 77, "eFootball",
     "efootballdb-team-147", 77,
     "FC26 fallback 72 at LA Galaxy; eFootball base 74 at Urawa (current "
     "club) converts to 77, gap +5, base inside the fit range."),
    ("Dylan Borrero", "Associação Chapecoense de Futebol", "FW", 64, 73, "eFootball",
     "efootballdb-team-4108", 73,
     "FC26 fallback 64 at América de Cali; eFootball base 71 at Chapecoense "
     "(current club) converts to 73, gap +9, base inside the fit range."),
]

# (name, club, kept_ovr, other_ovr, reason) — recorded, not applied.
KEEPS = [
    ("Marino Hinestroza", "CR Vasco da Gama", 72, 73,
     "Gap +1: within noise; FC (primary source) stays."),
    ("Alejandro García", "Club Athletico Paranaense", 68, 71,
     "Gap +3: exactly the ~3 cross-context bias; FC stays."),
    ("Takuma Asano", "Sanfrecce Hiroshima", 75, 67,
     "eFootball base 67 is below the conversion fit range (71-85) and FC26 "
     "75 is a direct EA rating at Mallorca; FC stays."),
    ("Kaio César", "SC Corinthians Paulista", 73, 74,
     "Gap +1: within noise; FC stays."),
    ("Gabriel Pereira", "CR Vasco da Gama", 74, 77,
     "Gap +3: exactly the ~3 cross-context bias; FC (Copenhagen) stays."),
    ("Alan Saldivia", "CR Vasco da Gama", 72, 74,
     "Gap +2: within noise; FC stays."),
    ("Julián Millán", "Fluminense FC", 73, 75,
     "Gap +2: within noise; FC stays."),
    ("Zakaria Labyad", "SC Corinthians Paulista", 71, 73,
     "Gap +2: within noise; FC stays."),
    ("Claudio Spinelli", "CR Vasco da Gama", 70, 73,
     "Gap +3: exactly the ~3 cross-context bias; FC stays."),
    ("Lucas Paquetá", "CR Flamengo", 80, 81,
     "Gap +1: within noise; FC (West Ham) stays."),
    ("André Luis", "Mirassol Futebol Clube", 73, 75,
     "Gap +2: within noise; FC stays."),
    ("Facundo Colidio", "CR Vasco da Gama", 76, 77,
     "Gap +1: within noise; FC stays."),
    ("Christian Oliva", "Santos FC", 72, 70,
     "eFootball is LOWER (-2); FC stays."),
    ("Jesse Lingard", "SC Corinthians Paulista", 74, 75,
     "Gap +1: within noise; FC stays."),
    ("Pedro Milans", "SC Corinthians Paulista", 70, 71,
     "Gap +1: within noise; FC stays."),
    ("Hayato Inamura", "FC Tokyo", 66, 69,
     "pesdb gap +3: within noise; FC26 fallback 66 (Celtic) stays."),
]

METHOD = {"eFootball": "eFootball-calibrated", "FC27": "FC27-calibrated"}


def main():
    db = sqlite3.connect(ROOT / "fd_ratings.sqlite")
    db.execute("ATTACH DATABASE ? AS history", (str(ROOT / "fd_history.sqlite"),))
    report = json.loads((ROOT / "calibration_report.json").read_text(encoding="utf-8"))
    applied, skipped = [], []
    for name, club, pos, fc_ovr, new_ovr, source, fc_id, fc_overall, why in SWITCHES:
        row = db.execute("""SELECT v.id, v.overall, v.method, vc.source, vc.fd_overall
            FROM versions v
            JOIN history.people p ON p.id=v.person_id
            JOIN history.clubs c ON c.id=v.club_id
            LEFT JOIN version_calibration vc ON vc.version_id=v.id
            WHERE v.season='2026/27' AND p.name=? AND c.title=? AND v.position=?""",
            (name, club, pos)).fetchone()
        if not row:
            skipped.append((name, club, "version not found"))
            continue
        vid, cur_ovr, method, vc_source, vc_fd = row
        # FC rows whose OVR equalled the old FD value kept method FD-v0.2
        # (ovr_changed=0); the FC26 calibration row is still the evidence.
        if not (vc_source == "FC26" and vc_fd == fc_ovr and cur_ovr == fc_ovr):
            skipped.append((name, club, f"already resolved or changed: {method} {cur_ovr} (vc {vc_source} {vc_fd})"))
            continue
        new_fd, values = ratings.estimate_target(pos, new_ovr)
        db.execute("UPDATE versions SET overall=?,method=? WHERE id=?",
                   (new_fd, METHOD[source], vid))
        for a, v in zip(ratings.ATTR, values):
            db.execute("UPDATE attributes SET value=? WHERE version_id=? AND attribute=?",
                       (v, vid, a))
        db.execute("INSERT OR REPLACE INTO version_calibration VALUES (?,?,?,?,?,?,?,?,?,?)",
                   (vid, source, fc_id, fc_overall, new_fd, cur_ovr, None,
                    __import__("calibrate_ratings").norm_name(club),
                    "divergence resolution round 8 (FC %d -> %s %d)" % (fc_ovr, source, fc_overall), 1))
        applied.append({"name": name, "club": club, "position": pos,
                        "from_ovr": fc_ovr, "to_ovr": new_fd,
                        "source": source, "justification": why})
    resolutions_by_key = {(r["name"], r["club"]): r
                          for r in report.get("divergence_resolutions", [])}
    for r in applied:
        resolutions_by_key[(r["name"], r["club"])] = {**r, "decision": "switched"}
    for name, club, kept, other, why in KEEPS:
        resolutions_by_key.setdefault((name, club), {
            "name": name, "club": club, "from_ovr": kept, "to_ovr": kept,
            "source": "FC26", "decision": "kept FC26",
            "justification": why})
    resolutions = [resolutions_by_key[k] for k in sorted(resolutions_by_key)]
    report["divergence_resolutions"] = resolutions
    report["divergence_resolutions_applied"] = sum(
        1 for r in resolutions if r.get("decision") == "switched")
    (ROOT / "calibration_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    db.commit()
    db.close()
    print(f"applied={len(applied)} skipped={skipped}")
    for r in applied:
        print(" ", r["name"], r["club"], r["from_ovr"], "->", r["to_ovr"], r["source"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
