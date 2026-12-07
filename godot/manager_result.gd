extends RefCounted
# Read-only build-time integration fixture; no Python process on Android.
static func load_result(path: String) -> Dictionary:
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		return {}
	var data = JSON.parse_string(file.get_as_text())
	if not data is Dictionary or data.get("schema") != 1:
		return {}
	var result = data.get("result")
	if not result is Dictionary or not result.get("score") is Array or result["score"].size() != 2:
		return {}
	return data
