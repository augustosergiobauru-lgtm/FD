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
				if previous.get("consumed_cards",{}).has(str(int(index))): return false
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
	for role in active_roles():
		var bronze: Array = []
		var silver: Array = []
		for card in cards.values():
			if is_special_card(card): continue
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
	for i in range(state.get("owned",[]).size()):
		if state.get("consumed_cards",{}).has(str(i)): continue
		var card: Dictionary = cards[state.owned[i]].duplicate(true)
		card["owned_index"] = i
		result.append(card)
	return result

const PACKS = {"bronze":[400,{"bronze":90,"silver":10}], "silver":[900,{"bronze":15,"silver":75,"gold":10}], "gold":[2000,{"silver":25,"gold":70,"elite":5}]}

func is_special_card(card: Dictionary) -> bool:
	return str(card.get("kind","")).to_lower() in ["historical","hero","icon","idol","epic"]

func special_card_ready(card: Dictionary) -> bool:
	return not is_special_card(card) or (card.get("approved",false) == true and not str(card.get("facecard","")).is_empty() and card.get("facecard") != null and not str(card.get("evidence","")).is_empty() and card.get("evidence") != null)

func rarity(ovr: int) -> String:
	if ovr <= 64: return "bronze"
	if ovr <= 74: return "silver"
	if ovr <= 84: return "gold"
	return "elite"

func open_pack(name: String, earned: bool = false) -> Array:
	if not PACKS.has(name) or state.get("coach","") == "":
		return []
	var pack: Array = PACKS[name]
	if earned:
		if int(state.get("unopened_packs",{}).get(name,0)) < 1: return []
	elif state.coins < pack[0]:
		return []
	var pools: Dictionary = {}
	for tier in pack[1]:
		pools[tier] = []
	for card in cards.values():
		if is_special_card(card): continue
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
	if earned:
		next.unopened_packs[name] = int(next.unopened_packs[name])-1
	else:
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
		if state.get("consumed_cards",{}).has(str(indices[i])): return false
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
		if players[i].position != active_roles()[i]:
			continue
		for key in counts:
			var value = players[i].get(key)
			if value != null and value != "":
				counts[key][value] = counts[key].get(value,0)+1
	var total := 0
	for i in range(11):
		if players[i].position != active_roles()[i]:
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
func settle_match(match_id: String, goals_for: int, goals_against: int, home: bool, conditions: Dictionary = {}, events: Array = [], participants: Array = []) -> Dictionary:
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
	if not conditions.is_empty():
		next["conditions"] = conditions.duplicate(true)
	result["events"] = events.duplicate(true)
	next.coins += reward
	next["matches"] = existing.duplicate(true)
	next.matches[match_id] = result
	next["pair_games"] = next.get("pair_games",{})
	var played: Array = participants if not participants.is_empty() else players.map(func(p): return int(p.owned_index))
	result["participants"] = played.duplicate()
	for i in range(played.size()):
		for j in range(i+1,played.size()):
			var key := pair_key(int(played[i]),int(played[j]))
			next.pair_games[key] = mini(30,int(next.pair_games.get(key,0))+1)
	next["occupancy"] = clampf(occupancy + float({"win":0.06,"draw":0.01,"loss":-0.05}[outcome]),0.15,1.0)
	return result if persist(next) else {}

# Prototype event simulation; ratings are provisional, not an exact Python engine port.
func play_match(match_id: String, opponent_club: String, home: bool, rain: bool = false, daily: bool = false) -> Dictionary:
	if match_id.is_empty() or state.get("matches",{}).has(match_id):
		return {}
	var players := lineup()
	if players.size() != 11:
		return {}
	var conditions: Dictionary = {} if daily else state.get("conditions",{}).duplicate(true)
	var rival: Array = []
	var seen: Dictionary = {}
	for role in ROLES:
		var best: Dictionary = {}
		for card in cards.values():
			if is_special_card(card): continue
			if card.club == opponent_club and card.position == role and not seen.has(card.person_id):
				if best.is_empty() or card.ovr > best.ovr:
					best = card
		if best.is_empty():
			return {}
		seen[best.person_id] = true
		rival.append(best)
	var strengths := [0.0,0.0]
	for i in range(11):
		var p: Dictionary = players[i]
		var condition: Dictionary = conditions.get(str(p.owned_index),{"energy":100,"injured":false})
		if condition.injured:
			return {}
		var fit := 1.0 if p.position == active_roles()[i] else 0.82
		strengths[0] += match_quality(p)*fit*(0.65+0.35*float(condition.energy)/100.0)
		strengths[1] += match_quality(rival[i])
	strengths[0] *= 0.94+0.06*chemistry()/33.0+0.05*bonding()
	if home: strengths[0] *= 1.0+0.03*float(state.get("occupancy",0.5))
	else: strengths[1] *= 1.03
	var tactics: Dictionary = state.get("tactical_instructions",{})
	var tempo := clampf(float(tactics.get("tempo",50)),0,100)
	var pressing := clampf(float(tactics.get("pressing",50)),0,100)
	var mentality := clampf(float(tactics.get("mentality",50)),0,100)
	var goals := [0,0]
	var events: Array = []
	for minute in range(1,91):
		for side in range(2):
			var chance: float = 0.018*pow(strengths[side]/maxf(1.0,strengths[1-side]),2.0)
			if side == 0:
				chance *= 0.9+0.002*tempo+0.002*(mentality-50)
			else:
				chance *= 1.0+0.002*(mentality-50)-0.001*(pressing-50)
			if rain: chance *= 0.9
			if rng.randf() < clampf(chance,0.002,0.12):
				goals[side] += 1
				var scorer := choose_scorer(players if side == 0 else rival)
				events.append({"minute":minute,"side":side,"event":"goal","player_id":scorer})
	if daily:
		return {"goals_for":goals[0],"goals_against":goals[1],"events":events}
	for p in players:
		var key := str(p.owned_index)
		var old: Dictionary = conditions.get(key,{"energy":100,"injured":false})
		var energy := maxf(0.0,float(old.energy)-rng.randf_range(12.0,22.0)*(0.75+0.005*pressing+0.002*tempo))
		var injured := rng.randf() < (0.015+0.05*(1.0-energy/100.0))
		conditions[key] = {"energy":energy,"injured":injured}
		if injured:
			events.append({"minute":90,"side":0,"event":"injury","owned_index":p.owned_index})
	return settle_match(match_id,goals[0],goals[1],home,conditions,events)

func recover_energy() -> bool:
	if state.get("coach","") == "":
		return false
	var next := state.duplicate(true)
	var conditions: Dictionary = next.get("conditions",{})
	for key in conditions:
		conditions[key].energy = minf(100.0,float(conditions[key].energy)+20.0)
	next["conditions"] = conditions
	return persist(next)

func daily_definition(day: String) -> Dictionary:
	var random := RandomNumberGenerator.new()
	random.seed = ("FD-daily-v1:"+day).hash()
	var objective: String = ["win","score_two","clean_sheet","win_by_two"][random.randi_range(0,3)]
	var options: Array = []
	for amount in [500,1000,1500,2500]:
		options.append({"kind":"coins","coins":amount})
	for minimum in [75,80,83,85]:
		for card in cards.values():
			if is_special_card(card): continue
			if card.ovr >= minimum:
				options.append({"kind":"player","min_ovr":minimum})
				break
	var available: Dictionary = {}
	for card in cards.values():
		if is_special_card(card): continue
		available[rarity(int(card.ovr))] = true
	for name in PACKS:
		var valid := true
		for tier in PACKS[name][1]:
			if not available.has(tier): valid = false
		if valid: options.append({"kind":"pack","pack":name})
	return {"day":day,"objective":objective,"reward":options[random.randi_range(0,options.size()-1)]}

func daily_today(opponent: String) -> Dictionary:
	return _daily_attempt(Time.get_date_string_from_system(),opponent)

func _daily_attempt(day: String, opponent: String) -> Dictionary:
	if state.get("daily_claims",{}).has(day):
		return {}
	var challenge := daily_definition(day)
	var score := play_match("daily:"+day,opponent,false,false,true)
	if score.is_empty(): return {}
	var a: int = score.goals_for
	var b: int = score.goals_against
	var success: bool = {"win":a>b,"score_two":a>=2,"clean_sheet":b==0,"win_by_two":a-b>=2}[challenge.objective]
	score["completed"] = success
	if not success: return score
	var next := state.duplicate(true)
	var reward: Dictionary = challenge.reward
	var drawn: Array = []
	match reward.kind:
		"coins": next.coins += reward.coins
		"player":
			var pool: Array = []
			for card in cards.values():
				if is_special_card(card): continue
				if card.ovr >= reward.min_ovr: pool.append(card.id)
			if pool.is_empty(): return {}
			drawn.append(pool[rng.randi_range(0,pool.size()-1)])
		"pack":
			var odds: Dictionary = PACKS[reward.pack][1]
			var pools: Dictionary = {}
			for tier in odds: pools[tier] = []
			for card in cards.values():
				if is_special_card(card): continue
				var tier := rarity(int(card.ovr))
				if pools.has(tier): pools[tier].append(card.id)
			for tier in pools:
				if pools[tier].is_empty(): return {}
			for i in range(3):
				var roll := rng.randi_range(1,100)
				for tier in odds:
					roll -= odds[tier]
					if roll <= 0:
						var pool: Array = pools[tier]
						drawn.append(pool[rng.randi_range(0,pool.size()-1)])
						break
	next.owned.append_array(drawn)
	next["daily_claims"] = next.get("daily_claims",{})
	next.daily_claims[day] = reward
	score["reward"] = reward
	score["cards"] = drawn
	return score if persist(next) else {}

const CONSUMABLE_PACK_PRICE = 300

func buy_consumables() -> bool:
	if state.get("coach","") == "" or state.coins < CONSUMABLE_PACK_PRICE:
		return false
	var next := state.duplicate(true)
	next["consumables"] = next.get("consumables",{})
	next.consumables["fitness"] = int(next.consumables.get("fitness",0))+2
	next.consumables["medical"] = int(next.consumables.get("medical",0))+1
	next.coins -= CONSUMABLE_PACK_PRICE
	return persist(next)

func use_consumable(kind: String, owned_index: int) -> bool:
	if kind not in ["fitness","medical"] or owned_index < 0 or owned_index >= state.get("owned",[]).size():
		return false
	var next := state.duplicate(true)
	var stock: Dictionary = next.get("consumables",{})
	if int(stock.get(kind,0)) < 1:
		return false
	var conditions: Dictionary = next.get("conditions",{})
	var key := str(owned_index)
	var condition: Dictionary = conditions.get(key,{"energy":100,"injured":false})
	if kind == "fitness":
		if float(condition.energy) >= 100.0: return false
		condition.energy = minf(100.0,float(condition.energy)+40.0)
	else:
		if not condition.injured: return false
		condition.injured = false
	stock[kind] = int(stock[kind])-1
	conditions[key] = condition
	next["conditions"] = conditions
	next["consumables"] = stock
	return persist(next)

# Season schedule. Opponents must have a playable positional roster.
func start_season(clubs: Array) -> bool:
	if state.get("coach","") == "" or state.has("league"):
		return false
	if clubs.size() != 19:
		return false
	var ring: Array = ["FD_USER"]
	var seen: Dictionary = {"FD_USER":true}
	var counts: Dictionary = {}
	for card in cards.values():
		if is_special_card(card): continue
		var club = card.get("club")
		if club == null: continue
		if not counts.has(club): counts[club] = {}
		var positions: Dictionary = counts[club]
		if not positions.has(card.position): positions[card.position] = {}
		positions[card.position][card.person_id] = true
	for club in clubs:
		if not club is String or seen.has(club) or not counts.has(club): return false
		for role in ["GK","DF","MF","FW"]:
			if counts[club].get(role,{}).size() < ROLES.count(role): return false
		seen[club] = true
		ring.append(club)
	var fixtures: Array = []
	for r in range(19):
		for i in range(10):
			var a = ring[i]
			var b = ring[19-i]
			if (r+i)%2 == 1:
				var temp = a
				a = b
				b = temp
			fixtures.append({"round":r+1,"home":a,"away":b,"hg":-1,"ag":-1})
			fixtures.append({"round":r+20,"home":b,"away":a,"hg":-1,"ag":-1})
		ring.insert(1,ring.pop_back())
	var next := state.duplicate(true)
	next["league"] = {"fixtures":fixtures,"division":int(state.get("division",5)),"number":int(state.get("season_number",1))}
	return persist(next)

func next_league_fixture() -> Dictionary:
	var best: Dictionary = {}
	for f in state.get("league",{}).get("fixtures",[]):
		if f.hg < 0 and (f.home == "FD_USER" or f.away == "FD_USER"):
			if best.is_empty() or f.round < best.round: best = f
	return best.duplicate(true)

func league_table() -> Array:
	var table: Dictionary = {}
	for f in state.get("league",{}).get("fixtures",[]):
		for club in [f.home,f.away]:
			if not table.has(club): table[club] = {"club":club,"played":0,"wins":0,"draws":0,"losses":0,"gf":0,"ga":0,"points":0,"gd":0}
		if f.hg < 0: continue
		for side in range(2):
			var t: Dictionary = table[f.home if side == 0 else f.away]
			var g: int = int(f.hg if side == 0 else f.ag)
			var a: int = int(f.ag if side == 0 else f.hg)
			t.played += 1
			t.gf += g
			t.ga += a
			t.gd = t.gf-t.ga
			if g > a:
				t.wins += 1
				t.points += 3
			elif g == a:
				t.draws += 1
				t.points += 1
			else: t.losses += 1
	var rows: Array = table.values()
	rows.sort_custom(func(a,b):
		for key in ["points","gd","gf"]:
			if a[key] != b[key]: return a[key] > b[key]
		return a.club < b.club)
	return rows

# Recover an already settled match after an interruption before recording the fixture.
func play_league_fixture() -> Dictionary:
	var f := next_league_fixture()
	if f.is_empty(): return {}
	var id := "season"+str(int(state.league.get("number",1)))+":round:"+str(int(f.round))
	var home: bool = f.home == "FD_USER"
	var result: Dictionary = state.get("matches",{}).get(id,{})
	if result.is_empty():
		result = play_match(id,f.away if home else f.home,home)
	if result.is_empty(): return {}
	var next := state.duplicate(true)
	for fixture in next.league.fixtures:
		if fixture.round == f.round and fixture.home == f.home and fixture.away == f.away:
			fixture.hg = result.goals_for if home else result.goals_against
			fixture.ag = result.goals_against if home else result.goals_for
			break
	return result if persist(next) else {}

# Simulate AI fixtures only after the user's result has been recorded.
func simulate_league_round(round_no: int) -> bool:
	if not state.has("league") or round_no < 1 or round_no > 38: return false
	var next := state.duplicate(true)
	var strengths: Dictionary = {}
	for card in cards.values():
		if is_special_card(card): continue
		var club = card.get("club")
		if club == null: continue
		if not strengths.has(club): strengths[club] = []
		strengths[club].append(float(card.ovr))
	for club in strengths:
		var values: Array = strengths[club]
		values.sort()
		var total := 0.0
		for i in range(maxi(0,values.size()-11),values.size()): total += values[i]
		strengths[club] = total / minf(11.0,values.size())
	for f in next.league.fixtures:
		if int(f.round) == round_no and (f.home == "FD_USER" or f.away == "FD_USER") and f.hg < 0: return false
	for f in next.league.fixtures:
		if int(f.round) != round_no or f.hg >= 0: continue
		if not strengths.has(f.home) or not strengths.has(f.away): return false
		var h: float = strengths[f.home]*1.03
		var a: float = strengths[f.away]
		f.hg = 0
		f.ag = 0
		for minute in range(90):
			if rng.randf() < clampf(0.018*pow(h/maxf(a,1.0),2),0.002,0.12): f.hg += 1
			if rng.randf() < clampf(0.018*pow(a/maxf(h,1.0),2),0.002,0.12): f.ag += 1
	return persist(next)

func finish_season() -> Dictionary:
	if not state.has("league"): return {}
	for f in state.league.fixtures:
		if f.hg < 0 or f.ag < 0: return {}
	var rows := league_table()
	var rank := 0
	for i in range(rows.size()):
		if rows[i].club == "FD_USER": rank = i+1
	if rank == 0 or rows.size() != 20: return {}
	var division := int(state.league.division)
	var target := division
	if rank <= 3: target = maxi(1,division-1)
	elif rank >= 18: target = mini(5,division+1)
	var base: int = {1:10000,2:7500,3:5000,4:3500,5:2000}[division]
	var reward := base if rank == 1 else (int(base/2.0) if rank <= 3 else int(base/5.0))
	var next := state.duplicate(true)
	var result := {"rank":rank,"division":division,"next_division":target,"coins":reward,"number":int(state.league.get("number",1))}
	next["season_history"] = next.get("season_history",[])
	next.season_history.append(result)
	next["division"] = target
	next["season_number"] = result.number+1
	next.coins += reward
	next.erase("league")
	return result if persist(next) else {}

# Draft cards are loans, never appended to the permanent collection.
const DRAFT_ENTRY_PRICE = 1500

# Check capacity before spending coins or a token. Do not invent ratings.
func draft_catalog_ready() -> bool:
	var role_people: Dictionary = {"GK":{},"DF":{},"MF":{},"FW":{}}
	var captain_people: Dictionary = {}
	for card in cards.values():
		if not special_card_ready(card): continue
		if int(card.ovr) < 75 or not role_people.has(card.position): continue
		role_people[card.position][card.person_id] = true
		if int(card.ovr) >= 85: captain_people[card.person_id] = true
	if captain_people.size() < 5: return false
	for formation in FORMATION_ROLES:
		var roles: Array = FORMATION_ROLES[formation].duplicate()
		roles.append_array(["GK","DF","DF","MF","MF","FW","FW","DF","MF","FW","MF","FW"])
		for role in role_people:
			if role_people[role].size() < roles.count(role)+4: return false
	return true

func start_draft(use_token: bool = false) -> bool:
	if not draft_catalog_ready(): return false
	if state.get("coach","") == "" or state.has("draft"): return false
	var next := state.duplicate(true)
	if use_token:
		if int(next.get("draft_tokens",0)) < 1: return false
		next["draft_tokens"] = int(next.draft_tokens)-1
	else:
		if int(next.coins) < DRAFT_ENTRY_PRICE: return false
		next.coins -= DRAFT_ENTRY_PRICE
	var formations: Array = FORMATION_ROLES.keys()
	var options: Array = []
	while options.size() < 5:
		options.append(formations.pop_at(rng.randi_range(0,formations.size()-1)))
	next["draft"] = {"picked":[],"offers":[],"wins":0,"finished":false,"formation_options":options,"formation":""}
	return persist(next)

func draft_choose_formation(formation: String) -> bool:
	if not state.has("draft"): return false
	var d: Dictionary = state.draft
	if d.get("formation","") != "" or not d.get("formation_options",[]).has(formation) or not d.picked.is_empty(): return false
	var next := state.duplicate(true)
	next.draft.formation = formation
	return persist(next)

func draft_options() -> Array:
	if not state.has("draft"): return []
	var d: Dictionary = state.draft
	if d.finished or d.picked.size() >= 23: return []
	var formation: String = d.get("formation","4-4-2")
	if not FORMATION_ROLES.has(formation): return []
	var roles: Array = FORMATION_ROLES[formation].duplicate()
	roles.append_array(["GK","DF","DF","MF","MF","FW","FW","DF","MF","FW","MF","FW"])
	if not d.offers.is_empty(): return d.offers.duplicate()
	var people: Dictionary = {}
	for id in d.picked: people[cards[id].person_id] = true
	if d.has("captain"): people[cards[d.captain].person_id] = true
	var captain_pending: bool = d.picked.is_empty() and not d.has("captain")
	var slot: int = d.picked.size()
	if d.has("captain") and slot >= int(d.captain_slot): slot += 1
	var pool: Array = []
	for card in cards.values():
		if (card.position in roles.slice(0,11) and int(card.ovr) >= 85 if captain_pending else card.position == roles[slot]) and not people.has(card.person_id):
			pool.append(card.id)
	var offers: Array = []
	while not pool.is_empty() and offers.size() < 5:
		var bands: Array = [[],[],[],[],[]]
		for id in pool:
			var card: Dictionary = cards[id]
			if people.has(card.person_id): continue
			if not special_card_ready(card): continue
			var ovr := int(card.ovr)
			if ovr >= 95: bands[0].append(id)
			elif ovr >= 90: bands[1].append(id)
			elif ovr >= 85: bands[2].append(id)
			elif ovr >= 80: bands[3].append(id)
			elif ovr >= 75: bands[4].append(id)
		var weights: Array = [5,20,40,30,5]
		var total := 0
		for i in range(5):
			if not bands[i].is_empty(): total += int(weights[i])
		if total == 0: break
		var roll := rng.randi_range(1,total)
		for i in range(5):
			if bands[i].is_empty(): continue
			roll -= int(weights[i])
			if roll <= 0:
				var id = bands[i][rng.randi_range(0,bands[i].size()-1)]
				people[cards[id].person_id] = true
				offers.append(id)
				break
	if offers.size() != 5: return []
	var next := state.duplicate(true)
	next.draft.offers = offers
	return offers if persist(next) else []

func draft_pick(id: String) -> bool:
	if not state.has("draft") or not state.draft.offers.has(id): return false
	var next := state.duplicate(true)
	if next.draft.picked.is_empty() and not next.draft.has("captain"):
		next.draft["captain"] = id
		next.draft["captain_slot"] = FORMATION_ROLES[next.draft.formation].find(cards[id].position)
	else:
		next.draft.picked.append(id)
		if next.draft.picked.size() == 22 and next.draft.has("captain"):
			next.draft.picked.insert(int(next.draft.captain_slot),next.draft.captain)
	next.draft.offers = []
	return persist(next)

# Internal result settlement, called only by the future draft match controller.
func settle_draft_round(round_no: int, won: bool) -> bool:
	if not state.has("draft"): return false
	var d: Dictionary = state.draft
	if d.finished or d.picked.size() != 23 or not d.has("coach") or round_no != int(d.wins)+1: return false
	var next := state.duplicate(true)
	if won: next.draft.wins = int(d.wins)+1
	next.draft.finished = not won or next.draft.wins == 4
	return persist(next)

func claim_draft() -> int:
	return int(claim_draft_rewards().get("coins",0))

func claim_draft_rewards() -> Dictionary:
	if not state.has("draft") or not state.draft.finished: return {}
	var wins: int = int(state.draft.wins)
	if wins < 0 or wins > 4: return {}
	var reward: int = [200,500,1000,2000,4000][wins]
	var prizes: Array = [["bronze"],["silver"],["gold"],["gold","gold"],["gold","special"]][wins]
	var next := state.duplicate(true)
	next.coins += reward
	next["unopened_packs"] = next.get("unopened_packs",{})
	for prize in prizes:
		next.unopened_packs[prize] = int(next.unopened_packs.get(prize,0))+1
	next.erase("draft")
	return {"coins":reward,"packs":prizes} if persist(next) else {}

# Consumed inventory slots remain reserved so existing indices never shift.
const SBC_RULES = {"silver_exchange":{"minimum":65,"reward":75},"gold_exchange":{"minimum":75,"reward":80},"elite_exchange":{"minimum":80,"reward":85}}

func submit_sbc(challenge: String, indices: Array) -> Dictionary:
	if not SBC_RULES.has(challenge) or indices.size() != 11 or state.get("coach","") == "": return {}
	if state.get("sbc_claims",{}).has(challenge): return {}
	var used: Dictionary = {}
	var people: Dictionary = {}
	var protected: Dictionary = {}
	for p in lineup(): protected[p.owned_index] = true
	var consumed: Dictionary = state.get("consumed_cards",{})
	var total := 0.0
	for index in indices:
		if not index is int or index < 0 or index >= state.owned.size(): return {}
		if used.has(index) or protected.has(index) or consumed.has(str(index)) or sbc_protected(index): return {}
		var card: Dictionary = cards[state.owned[index]]
		if people.has(card.person_id): return {}
		people[card.person_id] = true
		used[index] = true
		total += float(card.ovr)
	var rule: Dictionary = SBC_RULES[challenge]
	if total/11.0 < rule.minimum: return {}
	var pool: Array = []
	for card in cards.values():
		if is_special_card(card): continue
		if card.ovr >= rule.reward: pool.append(card.id)
	if pool.is_empty(): return {}
	var reward = pool[rng.randi_range(0,pool.size()-1)]
	var next := state.duplicate(true)
	next["consumed_cards"] = next.get("consumed_cards",{})
	for index in indices: next.consumed_cards[str(index)] = true
	next.owned.append(reward)
	next["sbc_claims"] = next.get("sbc_claims",{})
	next.sbc_claims[challenge] = reward
	return {"card":reward,"min_ovr":rule.reward} if persist(next) else {}

# Preview only: never consumes cards or claims a reward.
func quick_sbc(challenge: String, protected_indices: Array = []) -> Dictionary:
	if not SBC_RULES.has(challenge) or state.get("sbc_claims",{}).has(challenge): return {}
	var blocked: Dictionary = {}
	for p in lineup(): blocked[p.owned_index] = true
	for index in protected_indices: blocked[int(index)] = true
	for index in state.get("favorites",[]): blocked[int(index)] = true
	var consumed: Dictionary = state.get("consumed_cards",{})
	var counts: Dictionary = {}
	for i in range(state.owned.size()):
		if consumed.has(str(i)): continue
		var person = cards[state.owned[i]].person_id
		counts[person] = int(counts.get(person,0))+1
	var pool: Array = []
	for i in range(state.owned.size()):
		if blocked.has(i) or consumed.has(str(i)) or sbc_protected(i): continue
		var card: Dictionary = cards[state.owned[i]]
		pool.append({"index":i,"person":card.person_id,"ovr":int(card.ovr),"duplicate":counts[card.person_id]>1})
	pool.sort_custom(func(a,b):
		if a.duplicate != b.duplicate: return a.duplicate
		if a.ovr != b.ovr: return a.ovr < b.ovr
		return a.index < b.index)
	var picked: Array = []
	var people: Dictionary = {}
	var total := 0
	for p in pool:
		if people.has(p.person): continue
		picked.append(p)
		people[p.person] = true
		total += p.ovr
		if picked.size() == 11: break
	if picked.size() != 11: return {}
	var target: int = SBC_RULES[challenge].minimum*11
	while total < target:
		var best_gain := 0
		var slot := -1
		var replacement: Dictionary = {}
		for i in range(11):
			for p in pool:
				if people.has(p.person) and p.person != picked[i].person: continue
				var gain: int = p.ovr-picked[i].ovr
				if gain > best_gain:
					best_gain = gain
					slot = i
					replacement = p
		if slot < 0: return {}
		people.erase(picked[slot].person)
		picked[slot] = replacement
		people[replacement.person] = true
		total += best_gain
	var indices: Array = []
	for p in picked: indices.append(p.index)
	return {"indices":indices,"average":total/11.0,"reward_minimum":SBC_RULES[challenge].reward}

func sbc_protected(index: int) -> bool:
	if index < 0 or index >= state.get("owned",[]).size(): return true
	for favorite in state.get("favorites",[]):
		if int(favorite) == index: return true
	for locked in state.get("locked_cards",[]):
		if int(locked) == index: return true
	var card: Dictionary = cards[state.owned[index]]
	return str(card.get("kind",card.get("rarity",""))).to_lower() in ["historical","hero","icon","idol","epic"]

func set_card_lock(index: int, locked: bool) -> bool:
	if index < 0 or index >= state.get("owned",[]).size() or state.get("consumed_cards",{}).has(str(index)): return false
	var next := state.duplicate(true)
	var locks: Array = []
	for old in next.get("locked_cards",[]):
		if int(old) != index: locks.append(int(old))
	if locked: locks.append(index)
	next["locked_cards"] = locks
	return persist(next)

# Preview manual replacement without spending any cards.
func replace_sbc_card(challenge: String, indices: Array, slot: int, replacement: int) -> Dictionary:
	if not SBC_RULES.has(challenge) or indices.size() != 11 or slot < 0 or slot >= 11: return {}
	var proposed := indices.duplicate()
	proposed[slot] = replacement
	var people: Dictionary = {}
	var starters: Dictionary = {}
	for p in lineup(): starters[p.owned_index] = true
	var total := 0
	for index in proposed:
		if not index is int or sbc_protected(index) or starters.has(index) or state.get("consumed_cards",{}).has(str(index)): return {}
		var card: Dictionary = cards[state.owned[index]]
		if people.has(card.person_id): return {}
		people[card.person_id] = true
		total += int(card.ovr)
	var average := total/11.0
	return {"indices":proposed,"average":average,"valid":average >= SBC_RULES[challenge].minimum}

const SPECIAL_PACKS = {"historical":[3000,{"historical":100}],"hero":[5000,{"historical":70,"hero":30}],"icon":[8000,{"historical":55,"hero":35,"icon":10}],"epic":[12000,{"historical":35,"hero":35,"icon":25,"epic":5}]}

func open_special_pack(name: String) -> Array:
	if not SPECIAL_PACKS.has(name) or state.get("coach","") == "": return []
	var pack: Array = SPECIAL_PACKS[name]
	if state.coins < pack[0]: return []
	var odds: Dictionary = pack[1]
	var pools: Dictionary = {}
	for kind in odds: pools[kind] = []
	for card in cards.values():
		var kind := str(card.get("kind",""))
		if pools.has(kind) and special_card_ready(card):
			pools[kind].append(card.id)
	for kind in pools:
		if pools[kind].is_empty(): return []
	var roll := rng.randi_range(1,100)
	var drawn: Array = []
	for kind in odds:
		roll -= int(odds[kind])
		if roll <= 0:
			var pool: Array = pools[kind]
			drawn.append(pool[rng.randi_range(0,pool.size()-1)])
			break
	if drawn.is_empty(): return []
	var next := state.duplicate(true)
	next.coins -= int(pack[0])
	next.owned.append_array(drawn)
	return drawn if persist(next) else []

func collection_rarity(card: Dictionary) -> String:
	var kind := str(card.get("kind","")).to_lower()
	if kind in ["historical","hero","icon","epic"]: return kind
	var rating := int(card.ovr)
	if rating < 65: return "bronze"
	if rating < 75: return "silver"
	if rating < 85: return "gold"
	return "elite"

func collection_cards(rarity: String = "", search: String = "", duplicates_only: bool = false, favorites_only: bool = false) -> Array:
	var consumed: Dictionary = state.get("consumed_cards",{})
	var counts: Dictionary = {}
	var favorites: Array = state.get("favorites",[])
	for i in range(state.get("owned",[]).size()):
		if consumed.has(str(i)): continue
		var id = state.owned[i]
		counts[id] = int(counts.get(id,0))+1
	var result: Array = []
	for i in range(state.get("owned",[]).size()):
		if consumed.has(str(i)): continue
		var id = state.owned[i]
		var card: Dictionary = cards[id].duplicate(true)
		var tier := collection_rarity(card)
		var favorite := false
		for saved in favorites:
			if int(saved) == i: favorite = true
		if rarity != "" and tier != rarity: continue
		if search != "" and not str(card.get("name","")).to_lower().contains(search.to_lower()): continue
		if duplicates_only and counts[id] < 2: continue
		if favorites_only and not favorite: continue
		card["owned_index"] = i
		card["rarity"] = tier
		card["first_owner"] = true
		card["favorite"] = favorite
		card["copies"] = counts[id]
		card["protected"] = sbc_protected(i)
		result.append(card)
	result.sort_custom(func(a,b):
		if a.ovr != b.ovr: return a.ovr > b.ovr
		return a.owned_index < b.owned_index)
	return result

func set_favorite(index: int, enabled: bool) -> bool:
	if index < 0 or index >= state.get("owned",[]).size() or state.get("consumed_cards",{}).has(str(index)): return false
	var next := state.duplicate(true)
	var favorites: Array = []
	for old in next.get("favorites",[]):
		if int(old) != index: favorites.append(int(old))
	if enabled: favorites.append(index)
	next["favorites"] = favorites
	return persist(next)

const ASSET_PRICES = {"coach":1200,"stadium":1500,"kit":600}
var asset_catalog: Dictionary = {}

func load_asset_catalog(path: String) -> bool:
	var file := FileAccess.open(path,FileAccess.READ)
	if file == null: return false
	var data = JSON.parse_string(file.get_as_text())
	if not data is Array: return false
	var validated: Dictionary = {}
	for item in data:
		if not item is Dictionary: return false
		var kind := str(item.get("kind",""))
		var id := str(item.get("id",""))
		if not ASSET_PRICES.has(kind) or id.is_empty() or validated.has(id): return false
		if item.get("approved",false) != true: continue
		if str(item.get("reference","")).is_empty() or str(item.get("art","")).is_empty() or str(item.get("license","")).is_empty(): return false
		if kind == "coach" and (str(item.get("formation","")).is_empty() or not item.get("tactics") is Dictionary): return false
		if kind == "stadium" and int(item.get("capacity",0)) <= 0: return false
		if kind == "kit" and str(item.get("variant","")) not in ["home","away","third","gk"]: return false
		validated[id] = item
	asset_catalog = validated
	return true

func open_asset_pack(kind: String) -> Dictionary:
	if not ASSET_PRICES.has(kind) or state.get("coach","") == "" or state.coins < ASSET_PRICES[kind]: return {}
	var owned: Array = state.get("owned_assets",[])
	var pool: Array = []
	for item in asset_catalog.values():
		if item.kind == kind and not owned.has(item.id): pool.append(item)
	if pool.is_empty(): return {}
	var item: Dictionary = pool[rng.randi_range(0,pool.size()-1)]
	var next := state.duplicate(true)
	next["owned_assets"] = owned.duplicate()
	next.owned_assets.append(item.id)
	next.coins -= ASSET_PRICES[kind]
	return item.duplicate(true) if persist(next) else {}

func equip_asset(id: String, slot: String) -> bool:
	if not asset_catalog.has(id) or not state.get("owned_assets",[]).has(id): return false
	var item: Dictionary = asset_catalog[id]
	if item.kind == "coach":
		# Other formations require the dynamic lineup engine.
		if slot != "coach" or not FORMATION_ROLES.has(item.formation): return false
	elif item.kind == "stadium":
		if slot != "stadium": return false
	elif item.kind == "kit":
		if slot not in ["home","away","gk"]: return false
		if (slot == "gk") != (item.variant == "gk"): return false
	else: return false
	var next := state.duplicate(true)
	next["equipped_assets"] = next.get("equipped_assets",{})
	for other in next.equipped_assets:
		if other != slot and next.equipped_assets[other] == id: return false
	next.equipped_assets[slot] = id
	if slot == "coach":
		next.coach = id
		next["formation"] = item.formation
		next["tactical_instructions"] = item.tactics.duplicate(true)
	return persist(next)

func venue_info() -> Dictionary:
	var id: String = state.get("equipped_assets",{}).get("stadium","")
	if not asset_catalog.has(id): return {}
	var item: Dictionary = asset_catalog[id].duplicate(true)
	item["occupancy"] = float(state.get("occupancy",0.5))
	item["fans"] = int(round(item.capacity*item.occupancy))
	return item

const FORMATION_ROLES = {
	"4-4-2":["GK","DF","DF","DF","DF","MF","MF","MF","MF","FW","FW"],
	"4-3-3":["GK","DF","DF","DF","DF","MF","MF","MF","FW","FW","FW"],
	"4-2-3-1":["GK","DF","DF","DF","DF","MF","MF","MF","MF","MF","FW"],
	"3-5-2":["GK","DF","DF","DF","MF","MF","MF","MF","MF","FW","FW"],
	"5-3-2":["GK","DF","DF","DF","DF","DF","MF","MF","MF","FW","FW"],
	"4-1-4-1":["GK","DF","DF","DF","DF","MF","MF","MF","MF","MF","FW"],
	"3-4-3":["GK","DF","DF","DF","MF","MF","MF","MF","FW","FW","FW"]
}

func active_roles() -> Array:
	return FORMATION_ROLES.get(str(state.get("formation","4-4-2")),ROLES).duplicate()

func set_tactical_instructions(changes: Dictionary) -> bool:
	if state.get("coach","") == "": return false
	var next := state.duplicate(true)
	var instructions: Dictionary = next.get("tactical_instructions",{})
	for key in changes:
		if key not in ["pressing","tempo","width","line","passing","mentality"]: return false
		var value = changes[key]
		if not (value is int or value is float) or value < 0 or value > 100: return false
		instructions[key] = int(value)
	next["tactical_instructions"] = instructions
	return persist(next)

func match_quality(card: Dictionary) -> float:
	var a: Dictionary = card.get("attributes",{})
	var fallback := float(card.ovr)
	var weights: Dictionary = {"GK":{"goalkeeping":0.8,"mentality":0.2},"DF":{"defending":0.45,"physical":0.25,"pace":0.15,"passing":0.15},"MF":{"passing":0.35,"dribbling":0.25,"mentality":0.2,"physical":0.2},"FW":{"finishing":0.45,"pace":0.2,"dribbling":0.2,"mentality":0.15}}
	var w: Dictionary = weights.get(card.position,weights.MF)
	var value := 0.0
	for key in w: value += clampf(float(a.get(key,fallback)),1,99)*float(w[key])
	return value

func choose_scorer(team: Array) -> String:
	var pool: Array = []
	var weights: Array = []
	var total := 0.0
	for p in team:
		if p.position == "GK": continue
		var a: Dictionary = p.get("attributes",{})
		var weight: float = float(a.get("finishing",p.ovr))*({"DF":0.15,"MF":0.55,"FW":1.0}.get(p.position,0.2))
		var styles = p.get("styles",{})
		if styles is Dictionary:
			weight *= 1.0+0.04*clampf(float(styles.get("clinical",0)),0,3)
		total += weight
		pool.append(p)
		weights.append(total)
	if pool.is_empty(): return ""
	var roll := rng.randf()*total
	for i in range(pool.size()):
		if roll <= weights[i]: return str(pool[i].id)
	return str(pool.back().id)

const MATCH_ROLES = ["captain","penalty","free_kick","corner"]

func set_bench(indices: Array) -> bool:
	if indices.size() > 7 or state.get("coach","") == "": return false
	var people: Dictionary = {}
	for p in lineup(): people[p.person_id] = true
	var consumed: Dictionary = state.get("consumed_cards",{})
	for index in indices:
		if not index is int or index < 0 or index >= state.owned.size() or consumed.has(str(index)): return false
		var card: Dictionary = cards[state.owned[index]]
		if people.has(card.person_id): return false
		people[card.person_id] = true
	var next := state.duplicate(true)
	next["bench"] = indices.duplicate()
	return persist(next)

func set_match_role(role: String, index: int) -> bool:
	if role not in MATCH_ROLES: return false
	var eligible := false
	for p in lineup():
		if int(p.owned_index) == index and not state.get("consumed_cards",{}).has(str(index)):
			eligible = true
	if not eligible: return false
	var next := state.duplicate(true)
	next["match_roles"] = next.get("match_roles",{})
	next.match_roles[role] = index
	return persist(next)

func match_team_sheet() -> Dictionary:
	var starters := lineup()
	if starters.size() != 11: return {}
	var people: Dictionary = {}
	var active: Dictionary = {}
	for p in starters:
		if state.get("consumed_cards",{}).has(str(p.owned_index)): return {}
		people[p.person_id] = true
		active[int(p.owned_index)] = true
	var substitutes: Array = []
	for raw in state.get("bench",[]):
		var index := int(raw)
		if index < 0 or index >= state.owned.size() or state.get("consumed_cards",{}).has(str(index)): continue
		var card: Dictionary = cards[state.owned[index]].duplicate(true)
		if people.has(card.person_id): continue
		people[card.person_id] = true
		card["owned_index"] = index
		substitutes.append(card)
	var roles: Dictionary = {}
	for role in state.get("match_roles",{}):
		var index := int(state.match_roles[role])
		if role in MATCH_ROLES and active.has(index): roles[role] = index
	return {"starters":starters,"bench":substitutes,"roles":roles,"formation":state.get("formation","4-4-2"),"tactics":state.get("tactical_instructions",{}).duplicate(true)}

var live_session = null
var live_id: String = ""
var live_home: bool = true
var live_initial: Array = []

func begin_live_match(match_id: String, club: String, home: bool, seed_value: int, rain: bool = false) -> bool:
	if live_session != null or match_id.is_empty() or state.get("matches",{}).has(match_id): return false
	var sheet := match_team_sheet()
	if sheet.is_empty(): return false
	var conditions: Dictionary = state.get("conditions",{})
	for p in sheet.starters + sheet.bench:
		var condition: Dictionary = conditions.get(str(p.owned_index),{"energy":100,"injured":false})
		p["energy"] = condition.energy
		p["injured"] = condition.injured
	for p in sheet.starters:
		if p.injured or int(state.get("suspensions",{}).get(str(p.owned_index),0)) > 0: return false
	var rival: Array = []
	var seen: Dictionary = {}
	for role in ROLES:
		var best: Dictionary = {}
		for card in cards.values():
			if is_special_card(card): continue
			if card.club == club and card.position == role and not seen.has(card.person_id):
				if best.is_empty() or card.ovr > best.ovr: best = card
		if best.is_empty(): return false
		seen[best.person_id] = true
		rival.append(best)
	sheet.bench = sheet.bench.filter(func(p): return int(state.get("suspensions",{}).get(str(p.owned_index),0)) == 0)
	var controller = preload("res://live_controls.gd").new()
	if not controller.setup(sheet) or not controller.configure_opponent(rival,seed_value,home,rain): return false
	live_session = controller
	live_id = match_id
	live_home = home
	live_initial = sheet.starters.map(func(p): return int(p.owned_index))
	return true

func finish_live_match() -> Dictionary:
	if live_session == null: return {}
	var result: Dictionary = live_session.result()
	if result.is_empty(): return {}
	var conditions: Dictionary = state.get("conditions",{}).duplicate(true)
	var participants := live_initial.duplicate()
	for p in result.players:
		var index := int(p.owned_index)
		if not participants.has(index): participants.append(index)
		conditions[str(index)] = {"energy":float(p.get("energy",100)),"injured":bool(p.get("injured",false))}
	for event in result.events:
		if event.event == "substitution":
			var index := int(event["in"])
			if not participants.has(index): participants.append(index)
	var saved := settle_match(live_id,int(result.goals_for),int(result.goals_against),live_home,conditions,result.events,participants)
	if not saved.is_empty():
		live_session = null
		live_id = ""
		live_initial = []
	return saved

func league_match_id(f: Dictionary) -> String:
	return "season"+str(int(state.league.get("number",1)))+":round:"+str(int(f.round))

func begin_live_league(seed_value: int, rain: bool = false) -> bool:
	var f := next_league_fixture()
	if f.is_empty(): return false
	var home: bool = f.home == "FD_USER"
	return begin_live_match(league_match_id(f),f.away if home else f.home,home,seed_value,rain)

func finish_live_league() -> Dictionary:
	var f := next_league_fixture()
	if f.is_empty(): return {}
	var id := league_match_id(f)
	var saved: Dictionary = state.get("matches",{}).get(id,{})
	if saved.is_empty():
		if live_id != id: return {}
		saved = finish_live_match()
	if saved.is_empty(): return {}
	var next := state.duplicate(true)
	var home: bool = f.home == "FD_USER"
	for fixture in next.league.fixtures:
		if fixture.round == f.round and fixture.home == f.home and fixture.away == f.away:
			fixture.hg = saved.goals_for if home else saved.goals_against
			fixture.ag = saved.goals_against if home else saved.goals_for
			break
	if not persist(next): return {}
	var completed := simulate_league_round(int(f.round))
	if completed: completed = update_round_conditions(id)
	return {"match":saved,"round":int(f.round),"opponents_completed":completed,"table":league_table()}

func resume_pending_rounds() -> bool:
	if not state.has("league"): return false
	for f in state.league.fixtures.duplicate(true):
		if f.hg >= 0 and (f.home == "FD_USER" or f.away == "FD_USER"):
			if not simulate_league_round(int(f.round)): return false
			if not update_round_conditions(league_match_id(f)): return false
	return true

# Apply once per completed league fixture, including recovery after a restart.
func update_round_conditions(id: String) -> bool:
	if state.get("round_condition_claims",{}).has(id): return true
	var match_result: Dictionary = state.get("matches",{}).get(id,{})
	if match_result.is_empty(): return false
	var next := state.duplicate(true)
	var suspensions: Dictionary = next.get("suspensions",{})
	for key in suspensions.keys():
		suspensions[key] = maxi(0,int(suspensions[key])-1)
	var played: Dictionary = {}
	for p in lineup(): played[int(p.owned_index)] = true
	for event in match_result.get("events",[]):
		if event.event == "substitution":
			played[int(event["in"])] = true
			played[int(event["out"])] = true
		if event.event == "red" and int(event.get("side",-1)) == 0:
			for index in played:
				if str(cards[next.owned[index]].id) == str(event.get("player_id","")):
					suspensions[str(index)] = 1
	var conditions: Dictionary = next.get("conditions",{})
	for i in range(next.owned.size()):
		if played.has(i) or next.get("consumed_cards",{}).has(str(i)): continue
		var key := str(i)
		if conditions.has(key): conditions[key].energy = minf(100.0,float(conditions[key].energy)+25.0)
	next["conditions"] = conditions
	next["suspensions"] = suspensions
	next["round_condition_claims"] = next.get("round_condition_claims",{})
	next.round_condition_claims[id] = true
	return persist(next)

func season_player_stats(number: int) -> Array:
	var stats: Dictionary = {}
	var prefix := "season"+str(number)+":round:"
	for id in state.get("matches",{}):
		if not str(id).begins_with(prefix): continue
		var m: Dictionary = state.matches[id]
		for raw in m.get("participants",[]):
			var index := int(raw)
			if index < 0 or index >= state.owned.size(): continue
			if not stats.has(index):
				var card: Dictionary = cards[state.owned[index]]
				stats[index] = {"owned_index":index,"name":card.get("name",""),"card_id":card.id,"games":0,"goals":0,"yellow":0,"red":0}
			stats[index].games += 1
		for e in m.get("events",[]):
			if int(e.get("side",-1)) != 0: continue
			var index := int(e.get("owned_index",-1))
			if not stats.has(index): continue
			if e.event == "goal": stats[index].goals += 1
			elif e.event == "yellow": stats[index].yellow += 1
			elif e.event == "red": stats[index].red += 1
	var rows: Array = stats.values()
	rows.sort_custom(func(a,b):
		if a.goals != b.goals: return a.goals > b.goals
		return a.owned_index < b.owned_index)
	return rows

func draft_coach_options() -> Array:
	if not state.has("draft"): return []
	var d: Dictionary = state.draft
	if d.picked.size() != 23 or d.has("coach") or d.finished: return []
	if d.has("coach_options"): return d.coach_options.duplicate()
	var pool: Array = []
	for item in asset_catalog.values():
		if item.kind == "coach" and item.get("approved",false) and item.formation == d.formation:
			pool.append(item.id)
	if pool.size() < 5: return []
	var offers: Array = []
	while offers.size() < 5:
		offers.append(pool.pop_at(rng.randi_range(0,pool.size()-1)))
	var next := state.duplicate(true)
	next.draft["coach_options"] = offers
	return offers if persist(next) else []

func draft_choose_coach(id: String) -> bool:
	if not state.has("draft") or not asset_catalog.has(id): return false
	var d: Dictionary = state.draft
	if d.picked.size() != 23 or d.has("coach") or d.finished or not d.get("coach_options",[]).has(id): return false
	var item: Dictionary = asset_catalog[id]
	if item.kind != "coach" or not item.get("approved",false) or item.formation != d.formation: return false
	var next := state.duplicate(true)
	next.draft["coach"] = id
	next.draft["tactics"] = item.tactics.duplicate(true)
	return persist(next)

# Read-only preview, including the reserved captain slot.
func draft_chemistry_preview(candidate: String = "") -> Dictionary:
	if not state.has("draft"): return {}
	var d: Dictionary = state.draft
	var formation: String = d.get("formation","")
	if not FORMATION_ROLES.has(formation): return {}
	var roles: Array = FORMATION_ROLES[formation]
	var ids: Array = d.picked.duplicate()
	if candidate != "":
		if not d.offers.has(candidate) or not cards.has(candidate): return {}
		ids.append(candidate)
	if d.has("captain") and d.picked.size() < 23:
		ids.insert(mini(int(d.captain_slot),ids.size()),d.captain)
	elif not d.has("captain") and candidate != "":
		ids = []
		ids.resize(11)
		ids[roles.find(cards[candidate].position)] = candidate
	# Map incomplete picks around the captain's actual slot.
	if d.has("captain") and d.picked.size() < 23:
		ids = d.picked.duplicate()
		if candidate != "": ids.append(candidate)
		while ids.size() < int(d.captain_slot): ids.append(null)
		ids.insert(int(d.captain_slot),d.captain)
	var counts: Dictionary = {"club":{},"league":{},"nation":{}}
	var thresholds: Dictionary = {"club":[2,4,7],"league":[3,5,8],"nation":[2,5,8]}
	var eligible: Dictionary = {}
	for i in range(mini(11,ids.size())):
		if ids[i] == null or not cards.has(ids[i]): continue
		var card: Dictionary = cards[ids[i]]
		if card.position != roles[i]: continue
		eligible[i] = card
		for key in counts:
			var value = card.get(key)
			if value != null and value != "": counts[key][value] = int(counts[key].get(value,0))+1
	var coach: Dictionary = asset_catalog.get(d.get("coach",""),{})
	for key in ["league","nation"]:
		var value = coach.get(key)
		if value != null and value != "": counts[key][value] = int(counts[key].get(value,0))+1
	var total: int = 0
	var slots: Array = []
	for i in range(11):
		var points: int = 0
		if eligible.has(i):
			for key in counts:
				for threshold in thresholds[key]:
					if int(counts[key].get(eligible[i].get(key),0)) >= threshold: points += 1
		points = mini(3,points)
		total += points
		slots.append(points)
	return {"total":total,"maximum":33,"slots":slots}

# Select a real club with a complete positional roster, without changing the main squad.
func draft_opponent() -> Dictionary:
	if not state.has("draft"): return {}
	var d: Dictionary = state.draft
	if d.finished or d.picked.size() != 23 or not d.has("coach"): return {}
	var round_no: int = int(d.wins)+1
	if round_no < 1 or round_no > 4: return {}
	var previous: Dictionary = d.get("opponents",{})
	if previous.has(str(round_no)): return previous[str(round_no)].duplicate(true)
	var clubs: Dictionary = {}
	for card in cards.values():
		if is_special_card(card): continue
		var club: String = str(card.get("club",""))
		if club == "" or club == "<null>": continue
		if not clubs.has(club): clubs[club] = []
		clubs[club].append(card)
	var ranked: Array = []
	for club in clubs:
		var pool: Array = clubs[club]
		pool.sort_custom(func(a,b): return float(a.ovr)>float(b.ovr))
		var used: Dictionary = {}
		var roster: Array = []
		var total: float = 0.0
		for role in ROLES:
			for card in pool:
				if card.position == role and not used.has(card.person_id):
					used[card.person_id] = true
					roster.append(card.id)
					total += float(card.ovr)
					break
		if roster.size() == 11:
			ranked.append({"club":club,"roster":roster,"ovr":total/11.0})
	ranked.sort_custom(func(a,b): return a.ovr < b.ovr if a.ovr != b.ovr else a.club < b.club)
	var eligible: Array = []
	for item in ranked:
		var already_used: bool = false
		for old in previous.values():
			if old.club == item.club or float(item.ovr) < float(old.ovr): already_used = true
		if not already_used: eligible.append(item)
	if eligible.size() < 5-round_no: return {}
	var percentile: float = [0.45,0.65,0.82,1.0][round_no-1]
	var index: int = clampi(roundi((eligible.size()-1)*percentile),0,eligible.size()-(5-round_no))
	var selected: Dictionary = eligible[index].duplicate(true)
	selected["round"] = round_no
	var next := state.duplicate(true)
	next.draft["opponents"] = previous.duplicate(true)
	next.draft.opponents[str(round_no)] = selected
	return selected if persist(next) else {}

func draft_entry_options() -> Dictionary:
	return {"price":DRAFT_ENTRY_PRICE,"tokens":int(state.get("draft_tokens",0)),"coins":int(state.get("coins",0)),"active":state.has("draft")}

func earned_pack_inventory() -> Dictionary:
	return state.get("unopened_packs",{}).duplicate(true)

func open_earned_special() -> Array:
	if int(state.get("unopened_packs",{}).get("special",0)) < 1: return []
	var pool: Array = []
	for card in cards.values():
		if int(card.ovr) >= 85 and special_card_ready(card):
			pool.append(card.id)
	if pool.is_empty(): return []
	var id = pool[rng.randi_range(0,pool.size()-1)]
	var next := state.duplicate(true)
	next.unopened_packs["special"] = int(next.unopened_packs["special"])-1
	next.owned.append(id)
	return [id] if persist(next) else []

var draft_live: RefCounted
var draft_live_round: int = 0
var draft_live_seed: int = 0

func begin_draft_match() -> RefCounted:
	if draft_live != null: return null
	var rival: Dictionary = draft_opponent()
	if rival.is_empty(): return null
	var d: Dictionary = state.draft
	var starters: Array = []
	var bench: Array = []
	var opponents: Array = []
	for i in range(18):
		var card: Dictionary = cards[d.picked[i]].duplicate(true)
		card["owned_index"] = i
		card["energy"] = 100
		if i < 11: starters.append(card)
		else: bench.append(card)
	for id in rival.roster:
		var card: Dictionary = cards[id].duplicate(true)
		card["energy"] = 100
		opponents.append(card)
	var controller = preload("res://live_controls.gd").new()
	if not controller.setup({"starters":starters,"bench":bench,"tactics":d.get("tactics",{}),"chemistry":int(draft_chemistry_preview().get("total",0)),"roles":{"captain":int(d.get("captain_slot",0))}}): return null
	draft_live_seed = rng.randi()
	if not controller.configure_opponent(opponents,draft_live_seed,true,false): return null
	draft_live_round = int(rival.round)
	draft_live = controller
	return controller

func finish_draft_match() -> Dictionary:
	if draft_live == null or not state.has("draft"): return {}
	var result: Dictionary = draft_live.result()
	if result.is_empty(): return {}
	var decision: Dictionary = preload("res://draft_tiebreak.gd").new().resolve(draft_live.starters,draft_live.opponent,int(result.goals_for),int(result.goals_against),draft_live_seed)
	if decision.is_empty(): return {}
	if not settle_draft_round(draft_live_round,int(decision.winner)==0): return {}
	result["decision"] = decision
	draft_live = null
	draft_live_round = 0
	return result

