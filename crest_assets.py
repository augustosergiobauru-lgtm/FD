"""Validate reviewed crest files and generate an offline, content-addressed manifest."""
import hashlib
import json
import re
from pathlib import Path
from PIL import Image

def package(entries, identities, input_dir, output_dir):
    """Never treat a source page or an unreviewed download as an approved crest."""
    source=Path(input_dir).resolve()
    destination=Path(output_dir)
    destination.mkdir(parents=True,exist_ok=True)
    validated=[]
    seen=set()
    for entry in entries:
        key=(entry["kind"],entry["id"])
        if key not in identities or entry.get("status")!="approved":
            continue
        if not all(isinstance(entry.get(k),str) and entry[k].strip() for k in
                   ("source","license","author","rights_evidence","file","sha256")):
            raise ValueError("missing provenance")
        if not entry["source"].startswith("https://") or not re.fullmatch("[0-9a-f]{64}",entry["sha256"]):
            raise ValueError("invalid provenance")
        start,end=entry.get("from_year"),entry.get("to_year")
        if type(start) is not int or (end is not None and (type(end) is not int or end<start)):
            raise ValueError("invalid crest era")
        if any(k==key and (e is None or start<=e) and (end is None or s<=end) for k,s,e in seen):
            raise ValueError("overlapping crest eras")
        seen.add((key,start,end))
        file=(source/entry["file"]).resolve()
        if not file.is_relative_to(source) or file.suffix.lower()!=".png":
            raise ValueError("invalid local PNG path")
        blob=file.read_bytes()
        if len(blob)>4_000_000 or hashlib.sha256(blob).hexdigest()!=entry["sha256"]:
            raise ValueError("invalid asset digest or size")
        with Image.open(file) as image:
            if image.format!="PNG" or not all(1<=n<=2048 for n in image.size):
                raise ValueError("invalid image")
            image.verify()
        name=entry["sha256"]+".png"
        (destination/name).write_bytes(blob)
        validated.append({k:entry[k] for k in ("kind","id","source","license","author","rights_evidence","sha256","from_year","to_year")} | {"asset":name})
    (destination/"crests.json").write_text(json.dumps(validated,ensure_ascii=False,indent=2),encoding="utf-8")
    return validated
