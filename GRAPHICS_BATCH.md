# FD club graphics, 2026/27

`club_art_queue_2026-27.csv` is the 580-club season roster. The reviewed prefix
in `club_art_sources.json` contains the first three clubs in alphabetical order:
1. FC Heidenheim, 1. FC Kaiserslautern, 1. FC Köln. The generator refuses a
missing or out-of-order club; the next candidate is 1. FC Magdeburg.

## Faster candidate discovery

Before reviewing the next group, run one batch query from the repository root:

```sh
python art_discovery.py --start 3 --count 20 \
  --out /tmp/fd-art-review-3-22.json \
  --html-out /tmp/fd-art-review-3-22.html
python -m unittest -v test_art_discovery
```

The Wikidata API supplies P154 logo filenames for the selected QIDs; the
Commons API checks those files and guessed `Kit_body_*2627h/a.png` titles in
groups of at most 50. The output contains source pages, hashes, the Commons
license and artist claims, and trademark restrictions. The HTML sheet shows
the candidate crest and home/away patterns together. Both files are **review
queues**, not approved art or evidence of a club's permission. A human must
check each file page, its current season, the real club/manufacturer design,
attribution and any trademark use before adding it to the checked source
ledger. Missing or ambiguous candidates stay in the queue for research.

The tool uses public APIs without a paid service, caches responses for seven
days under `/tmp/fd-art-discovery-cache`, and honors API busy/rate responses
with backoff. The gallery previews are hosted by Commons and need a network
connection. The checked source ledger and Godot build remain offline.

Run from the repository root with Python 3.12 and Pillow 13.0.0:

```sh
python club_art.py --limit 20
python -m unittest -v test_club_art test_crest_assets test_crest_catalog
godot --headless --path godot --editor --quit
godot --headless --path godot --script res://test_club_visuals.gd
godot --headless --path godot --script res://test_manager_home.gd
godot --headless --path godot --script res://test_live_pitch.gd
```

The batch is built wholly from local, SHA-256 checked reference files. It
currently makes three 96×120 crests, six 64×96 kit previews and six 8×9
in-match shirt sprites. The Godot art index and the six-item kit catalog are
generated together. Godot loads these resources in the Uniformes page and
uses equipped shirts, shorts and socks in the live pitch drawing. The small
sprites simplify fine embroidery, advertising and trim details. They are
recognizable pixel representations of the documented 2026/27 designs, not
full-resolution copies of the garments. Image filtering remains nearest.

### Visual quality correction

The 64×96 generated kit previews are **draft placeholders**, not the detailed
16-bit visual standard approved by the owner. The owner-provided 2172×724
Heidenheim mockup is now bundled unchanged and displayed through Godot atlas
regions for the crest and home, away, third and goalkeeper concepts. The
Uniformes page uses its detailed home/away regions, while the in-match 8×9
shirt remains a tiny gameplay sprite. The Heidenheim visual reference is a
concept, not independent evidence that every sponsor glyph, emblem or garment
detail matches the official 2026/27 products. Verify those against the club
and PUMA pages before treating it as a final faithful kit. Kaiserslautern and
Köln currently retain the small draft previews and need detailed masters at
the same standard before graphical completion is claimed.

For each next club, inspect its current crest and season kit source pages,
manufacturer or club reference, author, license, and trademark note. Store
the reference bytes under `art_sources/`, enter SHA-256 and the evidence in
`club_art_sources.json`, then regenerate and commit the entire prefix. A
source page URL alone does not authorize use; the generator rejects missing
rights records, changed bytes and unknown licenses. Its `--limit` controls
the number of reviewed clubs from the start of the roster and never skips
ahead. The source files are vendored for offline, zero-service rendering.

## Attribution and scope

- Heidenheim and Kaiserslautern crests: Commons files tagged `PD-textlogo`;
  see exact file pages and authors in `club_art_sources.json`.
- 2026/27 shirt templates: credited to WikipedyjniAK on their Commons pages
  and marked `CC0-1.0`. Club/manufacturer links in the ledger were used to
  corroborate the designs. The shirt templates, rather than copyrighted
  product photographs, are in the repository.
- 1. FC Köln crest: © 1. FC Köln, [original file and VRT permission](https://commons.wikimedia.org/wiki/File:1._FC_Koeln_Logo_2014%E2%80%93.svg),
  licensed [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
  Its bundled raster source and `godot/art/clubs/Q104770_crest.png` are
  converted and pixelated adaptations, licensed CC BY-SA 4.0 with this
  attribution and a record of the changes. The original SVG is also bundled.
- Club crests may be trademarks. The Commons copyright status and the Köln
  VRT copyright permission do not establish separate trademark clearance or
  club endorsement. This work is scoped to the personal, offline game;
  wider distribution needs separate review of the applicable trademark use.

## CI status

`.github/workflows/fd-asset-network-check.yml` now runs the deterministic
render, tests and Godot import on relevant pushes to this branch. An optional
manual input probes reference URLs once the workflow exists on the default
branch. GitHub rejected the observed prior job before any step with an
account payments/spending-limit message. Workflow changes cannot clear that
account-level restriction; local tests are the verified gate until the
account can run Actions again.
