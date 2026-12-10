extends RefCounted
## Reviewed offline art, keyed by the catalog's stable club QID.
var clubs: Dictionary = {}

func load_manifest(path: String = "res://art/clubs/index.json") -> bool:
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null: return false
	var data = JSON.parse_string(file.get_as_text())
	if not data is Dictionary or data.get("schema") != 1 or not data.get("clubs") is Array:
		return false
	var next: Dictionary = {}
	for club in data.clubs:
		if not club is Dictionary: return false
		var id := str(club.get("id", ""))
		if id.is_empty() or next.has(id): return false
		for art in [club.get("crest", "")]:
			if art != "" and not _valid_art(str(art)): return false
		for category in ["kits", "player_shirts"]:
			if not club.get(category) is Dictionary: return false
			for variant in club[category]:
				if not _valid_art(str(club[category][variant])): return false
		var reference = club.get("visual_reference", {})
		if not reference is Dictionary: return false
		if not reference.is_empty():
			if not _valid_art(str(reference.get("sheet", ""))): return false
			if not reference.get("regions") is Dictionary: return false
			for rect in reference.regions.values():
				if not rect is Array or rect.size() != 4: return false
		next[id] = club
	clubs = next
	return true

func _valid_art(path: String) -> bool:
	return path.begins_with("res://art/clubs/") and path.ends_with(".png") and ResourceLoader.exists(path)

func crest(id: String) -> Texture2D:
	var reference := _reference_texture(clubs.get(id, {}), "crest")
	if reference != null: return reference
	var path := str(clubs.get(id, {}).get("crest", ""))
	return load(path) as Texture2D if _valid_art(path) else null

func kit(id: String, variant: String) -> Texture2D:
	var reference := _reference_texture(clubs.get(id, {}), variant)
	if reference != null: return reference
	var path := str(clubs.get(id, {}).get("kits", {}).get(variant, ""))
	return load(path) as Texture2D if _valid_art(path) else null

func _reference_texture(club: Dictionary, part: String) -> Texture2D:
	var reference: Dictionary = club.get("visual_reference", {})
	var sheet := str(reference.get("sheet", ""))
	var rect: Array = reference.get("regions", {}).get(part, [])
	if not _valid_art(sheet) or rect.size() != 4: return null
	var atlas := AtlasTexture.new()
	atlas.atlas = load(sheet) as Texture2D
	atlas.region = Rect2(float(rect[0]), float(rect[1]), float(rect[2]), float(rect[3]))
	return atlas

func player(id: String, variant: String) -> Dictionary:
	var club: Dictionary = clubs.get(id, {})
	var path := str(club.get("player_shirts", {}).get(variant, ""))
	if not _valid_art(path): return {}
	return {"shirt": load(path) as Texture2D,
		"shorts": Color(str(club.get("shorts", {}).get(variant, "#151a22"))),
		"socks": Color(str(club.get("socks", {}).get(variant, "#151a22")))}
