"""Build reproducible, offline club art from reviewed local PNG references.

The input ledger is deliberately explicit: a URL alone is never a license.
This renderer makes small sprites, not a claim of club endorsement.
"""
import argparse
import csv
import hashlib
import json
import shutil
import unicodedata
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps


LICENSES = {"CC0-1.0", "PD-textlogo", "CC-BY-SA-4.0"}
MAX_SOURCE_BYTES = 4_000_000
Image.MAX_IMAGE_PIXELS = 10_000_000


def alphabetic(name):
    return "".join(c for c in unicodedata.normalize("NFKD", name).casefold()
                   if not unicodedata.combining(c))


def checked_image(root, record):
    required = ("file", "sha256", "source_page", "author", "license", "rights_evidence")
    if any(not isinstance(record.get(k), str) or not record[k].strip() for k in required):
        raise ValueError("incomplete source and rights record")
    if record["license"] not in LICENSES or not record["source_page"].startswith("https://commons.wikimedia.org/wiki/File:"):
        raise ValueError("unverified source policy")
    if record["license"] == "CC-BY-SA-4.0":
        if record.get("derivative_license") != "CC-BY-SA-4.0" or not record.get("attribution"):
            raise ValueError("share alike source requires derivative license and attribution")
    if record.get("original_file"):
        original_path = (root / record["original_file"]).resolve()
        if not original_path.is_relative_to(root) or original_path.suffix.lower() != ".svg":
            raise ValueError("original source path must be a local SVG")
        if hashlib.sha256(original_path.read_bytes()).hexdigest() != record.get("original_sha256"):
            raise ValueError("original source hash mismatch")
    relative = Path(record["file"])
    path = (root / relative).resolve()
    if relative.is_absolute() or path.suffix.lower() != ".png" or not path.is_relative_to(root.resolve()):
        raise ValueError("source must be a local PNG inside the repository")
    data = path.read_bytes()
    if len(data) > MAX_SOURCE_BYTES or hashlib.sha256(data).hexdigest() != record["sha256"]:
        raise ValueError("source hash or size mismatch: " + record["file"])
    with Image.open(path) as original:
        if original.format != "PNG" or min(original.size) < 8 or max(original.size) > 3000:
            raise ValueError("invalid reference PNG")
        original.load()
        return original.convert("RGBA")


def checked_owner_reference(root, record):
    if record.get("kind") != "owner-approved-visual-reference" or not record.get("sha256"):
        raise ValueError("unreviewed owner reference")
    relative = Path(record.get("file", ""))
    path = (root / relative).resolve()
    if relative.is_absolute() or path.suffix.lower() != ".png" or not path.is_relative_to(root):
        raise ValueError("invalid owner reference path")
    if hashlib.sha256(path.read_bytes()).hexdigest() != record["sha256"]:
        raise ValueError("owner reference hash mismatch")
    with Image.open(path) as im:
        if im.format != "PNG" or im.size != (2172, 724) or im.mode != "RGBA":
            raise ValueError("unexpected approved reference format")
        for rect in record.get("regions", {}).values():
            if not isinstance(rect, list) or len(rect) != 4 or any(not isinstance(v, int) for v in rect):
                raise ValueError("invalid owner reference region")
            x, y, width, height = rect
            if x < 0 or y < 0 or width < 1 or height < 1 or x + width > im.width or y + height > im.height:
                raise ValueError("owner reference region out of bounds")
            if not im.getchannel("A").crop((x, y, x + width, y + height)).getbbox():
                raise ValueError("empty owner reference region")
    return path


def crest_sprite(original):
    # Larger pixel grid keeps small lettering readable; Godot uses nearest filtering.
    frame = Image.new("RGBA", (96, 120))
    image = ImageOps.contain(original, (94, 118), Image.Resampling.LANCZOS)
    frame.alpha_composite(image, ((96-image.width)//2, (120-image.height)//2))
    return frame.quantize(colors=32, method=Image.Quantize.FASTOCTREE,
                          dither=Image.Dither.NONE).convert("RGBA")


def kit_sprite(body, shorts, socks, trim):
    # Draw the garment silhouette at native pixel resolution, using the real
    # licensed shirt pattern for the front. Do not synthesize sponsors or marks.
    canvas = Image.new("RGBA", (64, 96))
    ink = ImageDraw.Draw(canvas)
    base = body.getpixel((body.width // 2, min(25, body.height - 1)))
    # Use the source garment as the shirt body; sleeves and lower pieces follow
    # colors corroborated by the club/manufacturer reference in the ledger.
    ink.polygon([(13, 12), (4, 18), (2, 34), (11, 38), (17, 29),
                 (17, 53), (47, 53), (47, 29), (53, 38), (62, 34),
                 (60, 18), (51, 12)], fill=base)
    shirt = body.resize((34, 44), Image.Resampling.NEAREST)
    canvas.alpha_composite(shirt, (15, 10))
    ink = ImageDraw.Draw(canvas)
    ink.rectangle((3, 34, 11, 37), fill=trim)
    ink.rectangle((53, 34, 61, 37), fill=trim)
    ink.rectangle((18, 54, 46, 68), fill=shorts)
    ink.line([(32, 58), (32, 68)], fill="#121820", width=2)
    ink.rectangle((19, 69, 28, 86), fill=socks)
    ink.rectangle((36, 69, 45, 86), fill=socks)
    ink.rectangle((18, 87, 29, 90), fill="#20222a")
    ink.rectangle((35, 87, 46, 90), fill="#20222a")
    return canvas


def build(ledger_path, output_dir, limit=20):
    ledger_path, output_dir = Path(ledger_path), Path(output_dir)
    root = ledger_path.parent.resolve()
    ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
    if ledger.get("schema") != 1 or ledger.get("season") != "2026/27" or not isinstance(ledger.get("clubs"), list):
        raise ValueError("unsupported art ledger")
    clubs = ledger["clubs"]
    if limit < 1 or not clubs:
        raise ValueError("invalid batch size")
    if clubs != sorted(clubs, key=lambda c: alphabetic(c["name"])) or len({c["id"] for c in clubs}) != len(clubs):
        raise ValueError("club queue must be unique and alphabetical")
    # The exported season roster is the authority for which club comes next.
    # Refuse to quietly cherry-pick an easier club further down the alphabet.
    with (root / "club_art_queue_2026-27.csv").open(encoding="utf-8", newline="") as source:
        season_queue = list(csv.DictReader(source))
    if len(season_queue) < len(clubs) or any(
        int(row["index"]) != i or row["id"] != clubs[i]["id"] or
        row["clube"] != clubs[i]["name"] for i, row in enumerate(season_queue[:len(clubs)])
    ):
        raise ValueError("source ledger must be the alphabetical roster prefix")
    output_dir.mkdir(parents=True, exist_ok=True)
    index, kit_catalog = [], []
    for club in clubs[:limit]:
        if not club["id"].startswith("Q") or not club["id"][1:].isdigit():
            raise ValueError("club identity must be a Wikidata QID")
        crest_record = club.get("crest")
        kits = club.get("kits", [])
        item = {"id": club["id"], "name": club["name"], "crest": "",
                "crest_license": "", "crest_attribution": "",
                "kits": {}, "player_shirts": {}, "shorts": {}, "socks": {}}
        if club.get("visual_reference"):
            reference = club["visual_reference"]
            source = checked_owner_reference(root, reference)
            target = output_dir / (club["id"] + "_reference_sheet.png")
            shutil.copyfile(source, target)
            item["visual_reference"] = {"sheet": "res://art/clubs/" + target.name,
                                        "regions": reference["regions"]}
        if crest_record:
            crest = checked_image(root, crest_record)
            target = output_dir / (club["id"] + "_crest.png")
            crest_sprite(crest).save(target, optimize=True)
            item["crest"] = "res://art/clubs/" + target.name
            item["crest_license"] = crest_record["license"]
            item["crest_attribution"] = crest_record.get("attribution", crest_record["author"])
        if len({k["variant"] for k in kits}) != len(kits):
            raise ValueError("duplicate kit variant")
        for kit in sorted(kits, key=lambda k: ("home", "away", "third", "gk").index(k["variant"])):
            variant = kit["variant"]
            if variant not in ("home", "away", "third", "gk") or not kit.get("official_reference", "").startswith("https://"):
                raise ValueError("invalid kit review")
            body = checked_image(root, kit)
            if body.size != (38, 59):
                raise ValueError("expected a 38x59 Commons shirt template")
            colors = [kit.get(key, "") for key in ("shorts", "socks", "trim")]
            if any(not isinstance(v, str) or len(v) != 7 or not v.startswith("#") for v in colors):
                raise ValueError("missing verified kit colors")
            stem = club["id"] + "_" + variant
            garment = output_dir / (stem + "_kit.png")
            kit_sprite(body, *colors).save(garment, optimize=True)
            shirt = output_dir / (stem + "_player.png")
            body.crop((5, 5, 33, 49)).resize((8, 9), Image.Resampling.NEAREST).save(shirt)
            item["kits"][variant] = "res://art/clubs/" + garment.name
            item["player_shirts"][variant] = "res://art/clubs/" + shirt.name
            item["shorts"][variant], item["socks"][variant] = colors[:2]
            kit_catalog.append({"kind": "kit", "id": stem + ":2026/27",
                                "club": club["id"], "name": club["name"], "season": "2026/27",
                                "variant": variant, "rarity": "gold", "approved": True,
                                "visual_status": "detailed_reference" if club.get("visual_reference") else "draft_small_sprite",
                                "art": item["kits"][variant], "player_shirt": item["player_shirts"][variant],
                                "reference": kit["source_page"], "official_reference": kit["official_reference"],
                                "license": kit["license"], "author": kit["author"],
                                "rights_evidence": kit["rights_evidence"]})
        index.append(item)
    (output_dir / "index.json").write_text(json.dumps({"schema": 1, "season": "2026/27",
        "clubs": index}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output_dir / "kits_catalog.json").write_text(json.dumps(kit_catalog,
        ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"clubs": len(index), "crests": sum(bool(c["crest"]) for c in index), "kits": len(kit_catalog)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--ledger", default="club_art_sources.json")
    parser.add_argument("--output", default="godot/art/clubs")
    parser.add_argument("--limit", type=int, default=20)
    options = parser.parse_args()
    print(build(options.ledger, options.output, options.limit))
