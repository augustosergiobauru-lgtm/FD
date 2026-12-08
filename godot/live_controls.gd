extends RefCounted
var minute: int = 0
var paused: bool = true
var speed: int = 1
var starters: Array = []
var bench: Array = []
var used: Array = []
var substitutions: int = 0
var tactics: Dictionary = {}
var roles: Dictionary = {}
var events: Array = []
var finished: bool = false
var initialized: bool = false

func setup(sheet: Dictionary) -> bool:
	if initialized or sheet.get("starters",[]).size() != 11: return false
	starters = sheet.starters.duplicate(true)
	bench = sheet.get("bench",[]).duplicate(true)
	tactics = sheet.get("tactics",{}).duplicate(true)
	roles = sheet.get("roles",{}).duplicate(true)
	initialized = true
	return true

func set_speed(value: int) -> bool:
	if value not in [1,2,4,8]: return false
	speed = value
	return true

func set_paused(value: bool) -> void:
	paused = value or finished

# The match engine must call this once for each simulated minute.
func advance_minute() -> bool:
	if not initialized or paused or finished: return false
	minute += 1
	if minute >= 90:
		finished = true
		paused = true
	return true

func substitute(slot: int, owned_index: int) -> bool:
	if not initialized or not paused or finished or substitutions >= 5 or slot < 0 or slot >= 11: return false
	var candidate: Dictionary = {}
	for p in bench:
		if int(p.owned_index) == owned_index: candidate = p
	if candidate.is_empty() or used.has(owned_index): return false
	if (slot == 0) != (candidate.position == "GK"): return false
	for p in starters:
		if p.person_id == candidate.person_id: return false
	var outgoing: int = int(starters[slot].owned_index)
	starters[slot] = candidate.duplicate(true)
	used.append(owned_index)
	substitutions += 1
	for role in roles.keys():
		if int(roles[role]) == outgoing: roles.erase(role)
	events.append({"minute":minute,"event":"substitution","out":outgoing,"in":owned_index})
	return true

func change_tactics(changes: Dictionary) -> bool:
	if not initialized or not paused or finished: return false
	for key in changes:
		if key not in ["pressing","tempo","width","line","passing","mentality"]: return false
		var value = changes[key]
		if not (value is int or value is float) or value < 0 or value > 100: return false
	for key in changes: tactics[key] = int(changes[key])
	events.append({"minute":minute,"event":"tactics","values":tactics.duplicate(true)})
	return true

func snapshot() -> Dictionary:
	return {"minute":minute,"paused":paused,"speed":speed,"finished":finished,"starters":starters.duplicate(true),"bench":bench.duplicate(true),"substitutions":substitutions,"tactics":tactics.duplicate(true),"roles":roles.duplicate(true),"events":events.duplicate(true)}

var opponent: Array = []
var score: Array = [0,0]
var random := RandomNumberGenerator.new()
var home: bool = true
var weather_rain: bool = false

func configure_opponent(team: Array, seed_value: int, is_home: bool, rain: bool) -> bool:
	if minute != 0 or team.size() != 11 or not opponent.is_empty(): return false
	opponent = team.duplicate(true)
	random.seed = seed_value
	home = is_home
	weather_rain = rain
	return true

func team_strength(team: Array) -> float:
	var total := 0.0
	for p in team:
		var a: Dictionary = p.get("attributes",{})
		var rating := float(p.get("ovr",50))
		var key: String = {"GK":"goalkeeping","DF":"defending","MF":"passing","FW":"finishing"}.get(p.position,"mentality")
		total += (rating*0.5+float(a.get(key,rating))*0.5)*(0.65+0.35*clampf(float(p.get("energy",100)),0,100)/100.0)
	return maxf(total,1.0)

func simulate_minute() -> bool:
	if opponent.size() != 11 or not advance_minute(): return false
	var h := team_strength(starters)
	var a := team_strength(opponent)
	if home: h *= 1.03
	else: a *= 1.03
	var pressing := clampf(float(tactics.get("pressing",50)),0,100)
	var tempo := clampf(float(tactics.get("tempo",50)),0,100)
	var mentality := clampf(float(tactics.get("mentality",50)),0,100)
	var chances := [0.018*pow(h/a,2)*(0.9+0.002*tempo+0.002*(mentality-50)),0.018*pow(a/h,2)*(1.0+0.002*(mentality-50)-0.001*(pressing-50))]
	for side in range(2):
		var chance: float = chances[side]
		if weather_rain: chance *= 0.9
		if random.randf() < clampf(chance,0.002,0.12):
			score[side] += 1
			events.append({"minute":minute,"event":"goal","side":side,"score":score.duplicate()})
	for p in starters:
		p["energy"] = maxf(0.0,float(p.get("energy",100))-(0.12+0.0015*pressing+0.0008*tempo))
	for p in opponent:
		p["energy"] = maxf(0.0,float(p.get("energy",100))-0.2)
	return true

func tick() -> int:
	var count := 0
	for i in range(speed):
		if not simulate_minute(): break
		count += 1
	return count

func result() -> Dictionary:
	if not finished or opponent.size() != 11: return {}
	return {"goals_for":score[0],"goals_against":score[1],"events":events.duplicate(true),"players":starters.duplicate(true)}
