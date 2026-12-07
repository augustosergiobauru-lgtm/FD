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
		if previous.has("lineup"):
			if not previous.lineup is Array or previous.lineup.size() != 11:
				return false
			var people: Dictionary = {}
			for i in range(11):
				var index = previous.lineup[i]
				if not index is float or index != floor(index) or index < 0 or index >= previous.owned.size():
					return false
				var card: Dictionary = cards[previous.owned[int(index)]]
				if people.has(card.person_id) or (i == 0) != (card.position == "GK"):
					return false
				people[card.person_id] = true
				previous.lineup[i] = int(index)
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

const PACKS = {"bronze":[400,{"bronze":90,"silver":10}], "silver":[900,{"bronze":15,"silver":75,"gold":10}], "gold":[2000,{"silver":25,"gold":70,"elite":5}]}

func rarity(ovr: int) -> String:
	if ovr <= 64: return "bronze"
	if ovr <= 74: return "silver"
	if ovr <= 84: return "gold"
	return "elite"

func open_pack(name: String) -> Array:
	if not PACKS.has(name) or state.get("coach","") == "":
		return []
	var pack: Array = PACKS[name]
	if state.coins < pack[0]:
		return []
	var pools: Dictionary = {}
	for tier in pack[1]:
		pools[tier] = []
	for card in cards.values():
		var tier := rarity(int(card.ovr))
		if pools.has(tier):
			pools[tier].append(card.id)
	for tier in pools:
		if pools[tier].is_empty():
			return []
	var drawn: Array = []
	for i in range(3):
		var roll := rng.randi_range(1,100)
		for tier in pack[1]:
			roll -= pack[1][tier]
			if roll <= 0:
				var pool: Array = pools[tier]
				drawn.append(pool[rng.randi_range(0,pool.size()-1)])
				break
	var next := state.duplicate(true)
	next.coins -= pack[0]
	next.owned.append_array(drawn)
	return drawn if persist(next) else []

# Owned instances use stable append-only inventory indices, not player IDs.
func lineup() -> Array:
	var indices: Array = state.get("lineup", range(11) if state.get("owned",[]).size() >= 11 else [])
	var result: Array = []
	for index in indices:
		var card: Dictionary = cards[state.owned[int(index)]].duplicate(true)
		card.owned_index = int(index)
		result.append(card)
	return result

func set_lineup(indices: Array) -> bool:
	if indices.size() != 11 or state.get("coach","") == "":
		return false
	var people: Dictionary = {}
	for i in range(11):
		if not indices[i] is int or indices[i] < 0 or indices[i] >= state.owned.size():
			return false
		var card: Dictionary = cards[state.owned[indices[i]]]
		if people.has(card.person_id) or (i == 0 and card.position != "GK") or (i != 0 and card.position == "GK"):
			return false
		people[card.person_id] = true
	var next := state.duplicate(true)
	next.lineup = indices.duplicate()
	return persist(next)

func chemistry() -> int:
	var players := lineup()
	if players.size() != 11:
		return 0
	var thresholds := {"club":[2,4,7],"league":[3,5,8],"nation":[2,5,8]}
	var counts := {"club":{},"league":{},"nation":{}}
	for i in range(11):
		if players[i].position != ROLES[i]:
			continue
		for key in counts:
			var value = players[i].get(key)
			if value != null and value != "":
				counts[key][value] = counts[key].get(value,0)+1
	var total := 0
	for i in range(11):
		if players[i].position != ROLES[i]:
			continue
		var points := 0
		for key in counts:
			for threshold in thresholds[key]:
				if counts[key].get(players[i].get(key),0) >= threshold:
					points += 1
		total += mini(3,points)
	return total

func pair_key(a: int, b: int) -> String:
	return "%d:%d" % [mini(a,b),maxi(a,b)]

func bonding() -> float:
	var players := lineup()
	if players.size() != 11:
		return 0.0
	var pairs: Dictionary = state.get("pair_games",{})
	var total := 0.0
	for i in range(11):
		for j in range(i+1,11):
			total += minf(1.0,float(pairs.get(pair_key(players[i].owned_index,players[j].owned_index),0))/30.0)
	return total/55.0

# Internal settlement for completed matches. Do not expose as a user action.
func settle_match(match_id: String, goals_for: int, goals_against: int, home: bool) -> Dictionary:
	var players := lineup()
	if match_id.is_empty() or goals_for < 0 or goals_against < 0 or players.size() != 11:
		return {}
	var existing: Dictionary = state.get("matches",{})
	if existing.has(match_id):
		return {}
	var next := state.duplicate(true)
	var occupancy: float = float(next.get("occupancy",0.5))
	var outcome := "win" if goals_for > goals_against else ("draw" if goals_for == goals_against else "loss")
	var base: int = {"win":300,"draw":180,"loss":100}[outcome]
	var reward := roundi(base * (1.0 + 0.5 * occupancy if home else 1.0))
	var result := {"outcome":outcome,"goals_for":goals_for,"goals_against":goals_against,"coins":reward,"home":home}
	next.coins += reward
	next["matches"] = existing.duplicate(true)
	next.matches[match_id] = result
	next["pair_games"] = next.get("pair_games",{})
	for i in range(11):
		for j in range(i+1,11):
			var key := pair_key(players[i].owned_index,players[j].owned_index)
			next.pair_games[key] = mini(30,int(next.pair_games.get(key,0))+1)
	next["occupancy"] = clampf(occupancy + float({"win":0.06,"draw":0.01,"loss":-0.05}[outcome]),0.15,1.0)
	return result if persist(next) else {}
