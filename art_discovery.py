"""Find candidate club graphics in batches without approving or importing them.

The output is a review queue. Commons metadata is a discovery aid, not a
license, trademark clearance, or proof that a kit matches the current season.
"""
import argparse
import csv
import hashlib
import html
import json
import re
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path


USER_AGENT = "FD-personal-art-discovery/1.0 (https://github.com/augustosergiobauru-lgtm/FD)"
WIKIDATA_API = "https://www.wikidata.org/w/api.php"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
SLUG_OVERRIDES = {
    "Q104770": "koeln", "Q15786": "nurnberg", "Q301431": "agf",
    "Q2410944": "viseu", "Q214992": "aalesund",
}


class _Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, value):
        self.parts.append(value)


def plain(value):
    parser = _Text()
    parser.feed(html.unescape(value or ""))
    return " ".join(" ".join(parser.parts).split())


def club_slug(name, club_id):
    if club_id in SLUG_OVERRIDES:
        return SLUG_OVERRIDES[club_id]
    value = unicodedata.normalize("NFKD", name).casefold()
    value = "".join(c for c in value if not unicodedata.combining(c))
    value = re.sub(r"^\s*(?:1\.?\s*fc|a\.?c\.?f?\.?|afc|ad)\s+", "", value)
    value = re.sub(r"\s+(?:f\.?c\.?|fc|fk|club|united)$", "", value)
    return re.sub(r"[^a-z0-9]", "", value)


def chunks(items, size=50):
    for i in range(0, len(items), size):
        yield items[i:i + size]


def fetch_json(base, parameters, cache_dir=None, pause=time.sleep):
    query = urllib.parse.urlencode(parameters)
    url = base + "?" + query
    cache = Path(cache_dir) / (hashlib.sha256(url.encode()).hexdigest() + ".json") if cache_dir else None
    if cache and cache.exists() and time.time() - cache.stat().st_mtime < 7 * 86400:
        return json.loads(cache.read_text(encoding="utf-8"))
    for attempt in range(4):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(request, timeout=35) as response:
                result = json.load(response)
            if result.get("error", {}).get("code") == "maxlag":
                pause(5 * (attempt + 1))
                continue
            if "error" in result:
                raise RuntimeError(result["error"])
            if cache:
                cache.parent.mkdir(parents=True, exist_ok=True)
                cache.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
            return result
        except urllib.error.HTTPError as error:
            if error.code not in (429, 503) or attempt == 3:
                raise
            retry_after = error.headers.get("Retry-After", "")
            seconds = int(retry_after) if retry_after.isdigit() else 5 * (attempt + 1)
            pause(min(max(seconds, 1), 60))
    raise RuntimeError("Commons API remained busy after retries")


def commons_key(title):
    return title.replace("_", " ").casefold()


def candidate(title, page):
    image = page["imageinfo"][0]
    meta = image.get("extmetadata", {})
    field = lambda name: plain(meta.get(name, {}).get("value", ""))
    return {
        "title": title, "source_page": "https://commons.wikimedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_"), safe=":()"),
        "source_url": image.get("url", ""), "preview_url": image.get("thumburl", image.get("url", "")),
        "sha1": image.get("sha1", ""),
        "license_claim": field("LicenseShortName"), "license_url": field("LicenseUrl"),
        "artist_claim": field("Artist"), "restrictions": field("Restrictions"),
        "review_status": "needs_file_page_and_design_review",
    }


def discover(rows, fetch):
    ids = [r["id"] for r in rows]
    entities = {}
    for batch in chunks(ids):
        entities.update(fetch(WIKIDATA_API, {
            "action": "wbgetentities", "ids": "|".join(batch), "props": "claims",
            "format": "json", "maxlag": 5,
        })["entities"])
    logos, titles = {}, []
    for row in rows:
        claims = [c for c in entities.get(row["id"], {}).get("claims", {}).get("P154", [])
                  if c.get("rank") != "deprecated"]
        logos[row["id"]] = ["File:" + value for c in claims
            if isinstance((value := c.get("mainsnak", {}).get("datavalue", {}).get("value")), str)]
        slug = club_slug(row["clube"], row["id"])
        titles.extend(logos[row["id"]])
        titles.extend("File:Kit_body_" + slug + "2627" + suffix + ".png" for suffix in ("h", "a"))
    pages = {}
    for batch in chunks(list(dict.fromkeys(titles))):
        response = fetch(COMMONS_API, {
            "action": "query", "titles": "|".join(batch), "prop": "imageinfo",
            "iiprop": "url|sha1|extmetadata", "iiurlwidth": 120,
            "format": "json", "maxlag": 5,
        })["query"]
        pages.update({commons_key(p["title"]): p for p in response["pages"].values()
                      if "imageinfo" in p})
    result = []
    for row in rows:
        slug = club_slug(row["clube"], row["id"])
        def found(title):
            page = pages.get(commons_key(title))
            return candidate(page["title"], page) if page else None
        result.append({
            "index": int(row["index"]), "id": row["id"], "name": row["clube"],
            "slug_checked": slug,
            "logo_candidates": [item for title in logos[row["id"]] if (item := found(title))],
            "kit_candidates": {variant: item for variant, suffix in (("home", "h"), ("away", "a"))
                if (item := found("File:Kit_body_" + slug + "2627" + suffix + ".png"))},
        })
    return {"schema": 1, "season": "2026/27", "status": "candidates_only", "clubs": result}


def review_html(result):
    def cell(item):
        if not item:
            return '<div class="asset missing">Sem candidato</div>'
        url = html.escape(item["source_page"], quote=True)
        preview = html.escape(item["preview_url"], quote=True)
        license_name = html.escape(item["license_claim"] or "Licença não informada")
        artist = html.escape(item["artist_claim"] or "Autoria não informada")
        restrictions = html.escape(item["restrictions"] or "nenhuma informada")
        return (f'<div class="asset"><a href="{url}"><img src="{preview}" loading="lazy" alt="Candidato"></a>'
                f'<small>{license_name}<br>{artist}<br>Restrições: {restrictions}<br>'
                f'<a href="{url}">Página e histórico</a></small></div>')
    cards = []
    for club in result["clubs"]:
        name = html.escape(club["name"])
        crest = cell(club["logo_candidates"][0] if club["logo_candidates"] else None)
        home = cell(club["kit_candidates"].get("home"))
        away = cell(club["kit_candidates"].get("away"))
        cards.append(f'<section><h2>{club["index"] + 1}. {name}</h2><div class="row">'
                     f'<div><h3>Escudo</h3>{crest}</div><div><h3>Casa</h3>{home}</div>'
                     f'<div><h3>Fora</h3>{away}</div></div></section>')
    return ('<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>FD · fila gráfica</title>'
            '<style>body{background:#141719;color:#eee;font:16px sans-serif;max-width:1100px;margin:2em auto}'
            'section{border-top:1px solid #886c29;padding:1em}h1,h2{color:#dfbe67}'
            '.row{display:grid;grid-template-columns:repeat(3,1fr);gap:1em}.asset{min-height:160px}'
            'img{width:120px;height:125px;object-fit:contain;image-rendering:pixelated;background:#262a2d}'
            'small{display:block;line-height:1.4}a{color:#e5c774}.missing{color:#999}'
            '@media(max-width:620px){.row{grid-template-columns:1fr 1fr}}</style>'
            '<h1>FD · candidatos para revisão em lote</h1><p>Imagens remotas do Commons. '
            'Licença informada pela API não é autorização final; conferir página, temporada, '
            'uniforme oficial e marca antes de integrar ao jogo.</p>' + ''.join(cards) + '</html>')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--queue", default="club_art_queue_2026-27.csv")
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--count", type=int, default=20)
    parser.add_argument("--out", required=True)
    parser.add_argument("--html-out", help="Optional visual review sheet (loads Commons previews)")
    parser.add_argument("--cache-dir", default="/tmp/fd-art-discovery-cache")
    options = parser.parse_args()
    with Path(options.queue).open(encoding="utf-8", newline="") as source:
        rows = list(csv.DictReader(source))
    if options.start < 0 or options.count < 1 or options.start + options.count > len(rows):
        parser.error("batch must fit within the alphabetical club roster")
    batch = rows[options.start:options.start + options.count]
    result = discover(batch, lambda base, params: fetch_json(base, params, options.cache_dir))
    target = Path(options.out)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if options.html_out:
        sheet = Path(options.html_out)
        sheet.parent.mkdir(parents=True, exist_ok=True)
        sheet.write_text(review_html(result), encoding="utf-8")
    print({"clubs": len(batch), "crest_candidates": sum(bool(c["logo_candidates"]) for c in result["clubs"]),
           "kit_candidates": sum(len(c["kit_candidates"]) for c in result["clubs"]),
           "review_queue": str(target)})


if __name__ == "__main__":
    main()
