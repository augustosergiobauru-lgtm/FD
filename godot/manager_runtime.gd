extends RefCounted
## Native offline starter and inventory, independent of the visual layout.
const ROLES = ["GK","DF","DF","DF","DF","MF","MF","MF","MF","FW","FW"]
var cards: Dictionary = {}
var state: Dictionary = {}
var save_path: String
var season: String
var rng := RandomNumberGenerator.new()

func initialize(catalog_path: String, path: String) -> bool:
	var file := FileAccess.open(catalog_path, FileAccess.READ)
	if file == null:
		return false
	var data = JSON.parse_string(file.get_as_text())
	if not data is Dictionary or data.get("schema") != 1 or not data.get("cards") is Array:
		return false
	cards.clear()
	for card in data.cards:
		if not card is Dictionary or not card.has("id") or cards.has(card.id):
			return false
		cards[card.id] = card
	season = data.season
	save_path = path
	state = {"schema": 1, "season": season, "coins": 0, "coach": "", "owned": []}
	if FileAccess.file_exists(path):
		var saved := FileAccess.open(path, FileAccess.READ)
		if saved == null:
			return false
		var previous = JSON.parse_string(saved.get_as_text())
		if not previous is Dictionary or previous.get("schema") != 1 or previous.get("season") != season:
			return false
		if not previous.get("owned") is Array or not previous.get("coins") is float or previous.coins < 0:
			return false
		for id in previous.owned:
			if not cards.has(id):
				return false
		previous.coins = int(previous.coins)
		previous.schema = int(previous.schema)
		state = previous
	return true

func persist(next: Dictionary) -> bool:
	var temp := save_path + ".tmp"
	var file := FileAccess.open(temp, FileAccess.WRITE)
	if file == null:
		return false
	file.store_string(JSON.stringify(next))
	file.flush()
	var error := file.get_error()
	file.close()
	if error != OK:
		return false
	if DirAccess.rename_absolute(temp, save_path) != OK:
		return false
	state = next
	return true

func starter(coach: String) -> bool:
	if coach.is_empty() or state.get("coach","") != "":
		return false
	var chosen: Array = []
	var people: Dictionary = {}
	for role in ROLES:
		var bronze: Array = []
		var silver: Array = []
		for card in cards.values():
			if card.position != role or people.has(card.person_id):
				continue
			if card.ovr <= 64:
				bronze.append(card)
			elif card.ovr <= 74:
				silver.append(card)
		var pool := bronze if not bronze.is_empty() else silver
		if pool.is_empty():
			return false
		var card = pool[rng.randi_range(0,pool.size()-1)]
		chosen.append(card.id)
		people[card.person_id] = true
	var next := state.duplicate(true)
	next.coach = coach
	next.coins = 1000
	next.owned = chosen
	return persist(next)

func inventory() -> Array:
	var result: Array = []
	for id in state.get("owned",[]):
		result.append(cards[id].duplicate(true))
	return result
