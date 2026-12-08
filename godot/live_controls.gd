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
var chemistry_points: int = 0

func setup(sheet: Dictionary) -> bool:
	if initialized or sheet.get("starters",[]).size() != 11: return false
	starters = sheet.starters.duplicate(true)
	bench = sheet.get("bench",[]).duplicate(true)
	tactics = sheet.get("tactics",{}).duplicate(true)
	roles = sheet.get("roles",{}).duplicate(true)
	chemistry_points = clampi(int(sheet.get("chemistry",0)),0,33)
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
	if starters[slot].get("sent_off",false) or candidate.get("injured",false): return false
	var outgoing: int = int(starters[slot].owned_index)
	departed.append(starters[slot].duplicate(true))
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
		if p.get("sent_off",false): continue
		var a: Dictionary = p.get("attributes",{})
		var rating := float(p.get("ovr",50))
		var key: String = {"GK":"goalkeeping","DF":"defending","MF":"passing","FW":"finishing"}.get(p.position,"mentality")
		total += (0.65 if p.get("injured",false) else 1.0)*(rating*0.5+float(a.get(key,rating))*0.5)*(0.65+0.35*clampf(float(p.get("energy",100)),0,100)/100.0)
	return maxf(total,1.0)

func simulate_minute() -> bool:
	if opponent.size() != 11 or not advance_minute(): return false
	for p in starters:
		if not p.get("sent_off",false): p["minutes"] = int(p.get("minutes",0))+1
	discipline_step(starters,0)
	discipline_step(opponent,1)
	var h := team_strength(starters)
	var a := team_strength(opponent)
	h *= captain_factor()
	h *= 1.0 + 0.06 * float(chemistry_points)/33.0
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
			var team: Array = starters if side == 0 else opponent
			var scorer := select_attacker(team)
			var helper := select_assist(team,scorer)
			events.append({"minute":minute,"event":"goal","side":side,"score":score.duplicate(),"player_id":scorer.get("id",""),"owned_index":scorer.get("owned_index",-1),"assist_index":helper.get("owned_index",-1),"assist_id":helper.get("id","")})
	set_piece_step()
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
	return {"goals_for":score[0],"goals_against":score[1],"events":events.duplicate(true),"players":starters.duplicate(true)+departed.duplicate(true),"performance":performance()}

func discipline_step(team: Array, side: int) -> void:
	for p in team:
		if p.get("sent_off",false): continue
		var id := str(p.get("id",""))
		if random.randf() < 0.0015:
			p["yellow"] = int(p.get("yellow",0))+1
			var red: bool = p.yellow >= 2
			p["sent_off"] = red
			events.append({"minute":minute,"side":side,"event":"red" if red else "yellow","player_id":id,"owned_index":p.get("owned_index",-1)})
		if not p.get("injured",false) and random.randf() < 0.00025*(2.0-float(p.get("energy",100))/100.0):
			p["injured"] = true
			events.append({"minute":minute,"side":side,"event":"injury","player_id":id,"owned_index":p.get("owned_index",-1)})

func captain_factor() -> float:
	for p in starters:
		if int(p.get("owned_index",-1)) == int(roles.get("captain",-2)) and not p.get("sent_off",false):
			return 1.0+0.02*clampf(float(p.get("attributes",{}).get("mentality",50))/100.0,0,1)
	return 1.0

func set_piece_step() -> void:
	for side in range(2):
		if random.randf() >= 0.055: continue
		var roll := random.randf()
		var kind := "penalty" if roll < 0.035 else ("free_kick" if roll < 0.35 else "corner")
		var team: Array = starters if side == 0 else opponent
		var taker: Dictionary = {}
		var best := -1.0
		var key := "passing" if kind == "corner" else "finishing"
		for p in team:
			if p.get("sent_off",false) or p.get("injured",false) or p.position == "GK": continue
			var skill := float(p.get("attributes",{}).get(key,p.get("ovr",50)))
			if side == 0 and int(p.get("owned_index",-1)) == int(roles.get(kind,-2)):
				taker = p
				break
			if skill > best:
				best = skill
				taker = p
		if taker.is_empty(): continue
		var quality := clampf(float(taker.get("attributes",{}).get(key,taker.get("ovr",50)))/100.0,0,1)
		var chance := 0.45+0.4*quality if kind == "penalty" else (0.025+0.09*quality)
		var goal := random.randf() < chance
		events.append({"minute":minute,"side":side,"event":kind,"player_id":str(taker.get("id","")),"goal":goal})
		if goal:
			score[side] += 1
			events.append({"minute":minute,"side":side,"event":"goal","score":score.duplicate(),"player_id":taker.get("id",""),"owned_index":taker.get("owned_index",-1)})

var departed: Array = []

func select_attacker(team: Array) -> Dictionary:
	var pool: Array = []
	var weights: Array = []
	var total := 0.0
	for p in team:
		if p.get("sent_off",false) or p.get("injured",false) or p.position == "GK": continue
		total += maxf(1.0,float(p.get("attributes",{}).get("finishing",p.get("ovr",50))))*float({"DF":0.15,"MF":0.55,"FW":1.0}.get(p.position,0.2))
		pool.append(p)
		weights.append(total)
	if pool.is_empty(): return {}
	var roll := random.randf()*total
	for i in range(pool.size()):
		if roll <= weights[i]: return pool[i]
	return pool.back()

func select_assist(team: Array, scorer: Dictionary) -> Dictionary:
	if scorer.is_empty() or random.randf() > 0.72: return {}
	var pool: Array = team.filter(func(p): return p.id != scorer.id and not p.get("sent_off",false) and not p.get("injured",false) and p.position != "GK")
	if pool.is_empty(): return {}
	var total := 0.0
	for p in pool: total += maxf(1,float(p.get("attributes",{}).get("passing",50)))
	var roll := random.randf()*total
	for p in pool:
		roll -= maxf(1,float(p.get("attributes",{}).get("passing",50)))
		if roll <= 0: return p
	return pool.back()

func performance() -> Dictionary:
	var rows: Array = []
	for p in starters+departed:
		var index := int(p.owned_index)
		var mins := int(p.get("minutes",0))
		var goals := 0
		var assists := 0
		var rating := 6.0
		for e in events:
			if int(e.get("side",-1)) != 0: continue
			if e.event == "goal":
				if int(e.get("owned_index",-1)) == index: goals += 1
				if int(e.get("assist_index",-1)) == index: assists += 1
			if int(e.get("owned_index",-1)) == index:
				if e.event == "yellow": rating -= 0.3
				if e.event == "red": rating -= 1.5
		rating += goals*0.85+assists*0.55
		if score[0]>score[1]: rating += 0.3*mins/90.0
		if score[1]==0 and p.position in ["GK","DF"]: rating += 0.6*mins/90.0
		rows.append({"owned_index":index,"minutes":mins,"goals":goals,"assists":assists,"rating":snappedf(clampf(rating,1,10),0.1)})
	rows.sort_custom(func(a,b): return a.rating>b.rating if a.rating!=b.rating else a.minutes>b.minutes)
	var best := -1
	for row in rows:
		if row.minutes>=15:
			best = row.owned_index
			break
	return {"players":rows,"man_of_match":best}

