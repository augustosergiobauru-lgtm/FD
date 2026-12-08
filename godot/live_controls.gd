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
	update_spatial_positions()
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
	var chances := [0.018*pow(h/a,1.4)*(0.9+0.002*tempo+0.002*(mentality-50)),0.018*pow(a/h,1.4)*(1.0+0.002*(mentality-50)-0.001*(pressing-50))]
	spatial_step(chances)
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
		var scorer := taker
		if kind=="corner":
			var candidates := team.filter(func(p): return p.position!="GK" and p.id!=taker.id and not p.get("sent_off",false) and not p.get("injured",false))
			if not candidates.is_empty():
				scorer = candidates[0]
				for p in candidates:
					if aerial_strength(p)>aerial_strength(scorer): scorer = p
				chance *= clampf(0.65+aerial_strength(scorer)/200.0,0.65,1.15)
		var goal := random.randf() < trait_odds(chance,taker,"specialist")
		events.append({"minute":minute,"side":side,"event":kind,"player_id":str(taker.get("id","")),"receiver_id":str(scorer.id),"goal":goal})
		if goal:
			score[side] += 1
			events.append({"minute":minute,"side":side,"event":"goal","score":score.duplicate(),"player_id":scorer.get("id",""),"set_piece":kind,"owned_index":scorer.get("owned_index",-1),"assist_id":taker.id if scorer.id!=taker.id else "","assist_index":taker.get("owned_index",-1) if scorer.id!=taker.id else -1})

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


var possession_side := 0
var carrier_id := ""
var spatial_ball := Vector2(0.5,0.5)
var spatial_positions: Dictionary = {}

func skill(p: Dictionary, key: String) -> float:
	return clampf(float(p.get("attributes",{}).get(key,p.get("ovr",50))),0,100)*fitness_factor(p)

func fitness_factor(p: Dictionary) -> float:
	return 0.80+0.20*clampf(float(p.get("energy",100))/100.0,0,1)

func protection_bonus(carrier: Dictionary, defender: Dictionary, distance: float) -> float:
	return clampf((skill(carrier,"physical")-skill(defender,"physical"))/250.0,-0.15,0.15)*clampf(1.0-distance/0.12,0,1)

func trait_odds(probability: float, p: Dictionary, style_id: String) -> float:
	var level := clampi(int(p.get("styles",{}).get(style_id,0)),0,3)
	var mult: float = 1.0+0.06*[0.0,1.0,1.65,2.2][level]
	return probability*mult/(1.0-probability+probability*mult)

func spatial_step(chances: Array) -> void:
	transition_left = maxi(0,transition_left-1)
	var team: Array = starters if possession_side==0 else opponent
	var rival: Array = opponent if possession_side==0 else starters
	var available := team.filter(func(p): return not p.get("sent_off",false) and not p.get("injured",false) and p.position!="GK")
	var defenders := rival.filter(func(p): return not p.get("sent_off",false) and not p.get("injured",false) and p.position!="GK")
	if available.is_empty() or defenders.is_empty():
		possession_side = 1-possession_side
		carrier_id = ""
		return
	var carrier: Dictionary = available[0]
	for p in available:
		if str(p.id)==carrier_id: carrier = p
	var targets := available.filter(func(p): return p.id!=carrier.id)
	var receiver: Dictionary = choose_receiver(carrier,targets,defenders,possession_side)
	var origin: Vector2 = spatial_positions.get(str(possession_side)+":"+str(carrier.id),Vector2(0.5,0.5))
	var destination: Vector2 = spatial_positions.get(str(possession_side)+":"+str(receiver.id),origin)
	var pass_kind := classify_pass(origin,destination)
	var style_id: String = {"short":"short_pass","long":"switch","cross":"cross"}[pass_kind]
	var defender: Dictionary = defenders[0]
	var nearest := 2.0
	for candidate in defenders:
		var point: Vector2 = spatial_positions.get(str(1-possession_side)+":"+str(candidate.id),Vector2(0.5,0.5))
		var distance := origin.distance_to(point)
		if distance < nearest:
			nearest = distance
			defender = candidate
	var action := choose_action(carrier,origin,possession_side,nearest)
	if action=="dribble":
		var probability := trait_odds(clampf(0.67+0.18*clampf(nearest/0.25,0,1)+(skill(carrier,"dribbling")+skill(carrier,"pace")+skill(carrier,"physical")-3*skill(defender,"defending"))/300.0+protection_bonus(carrier,defender,nearest),0.15,0.9),carrier,"dribbler")
		var successful := random.randf()<probability
		events.append({"minute":minute,"event":"dribble","side":possession_side,"player_id":carrier.id,"success":successful})
		if successful:
			carrier_id = str(carrier.id)
			advance_run = minf(0.22,advance_run+0.035+skill(carrier,"pace")/3000.0+style_level(carrier,"burst")*0.005)
		else:
			recover_possession(defender)
			carrier_id = str(defender.id)
			advance_run = 0.0
			events.append({"minute":minute,"event":"tackle","side":possession_side,"player_id":defender.id})
		update_spatial_positions()
		return
	if action=="shoot":
		resolve_open_shot(carrier,rival,shot_kind(carrier,origin,possession_side),"",-1)
		update_spatial_positions()
		return
	var pass_prob := trait_odds(clampf(0.78+0.12*clampf(nearest/0.25,0,1)-0.20*origin.distance_to(destination)+(skill(carrier,"passing")-skill(defender,"defending"))/250.0,0.2,0.95),carrier,style_id)
	# A defender near the passing segment, rather than the passer, contests the ball.
	defender = lane_defender(origin,destination,defenders,1-possession_side)
	if pass_kind=="cross":
		pass_prob = clampf(pass_prob+(aerial_strength(receiver)-aerial_strength(defender))/300.0,0.15,0.96)
		events.append({"minute":minute,"event":"aerial_duel","side":possession_side,"player_id":receiver.id,"defender_id":defender.id})
	var duel_kind := "tackle" if pass_kind=="short" else "intercept"
	var tackle_prob := trait_odds(1.0-pass_prob,defender,duel_kind)
	if random.randf()<tackle_prob:
		recover_possession(defender)
		carrier_id = str(defender.id)
		advance_run = 0.0
		events.append({"minute":minute,"event":duel_kind,"side":possession_side,"player_id":carrier_id})
	else:
		carrier_id = str(receiver.id)
		advance_run = clampf(advance_run*0.65 + maxf(0.0,(destination.x-origin.x)*(1.0 if possession_side==0 else -1.0))*0.25,0,0.16)
		if receiver.id!=carrier.id:
			events.append({"minute":minute,"event":"pass","side":possession_side,"player_id":carrier.id,"receiver_id":receiver.id,"kind":pass_kind})
		var chance := clampf(float(chances[possession_side])*6.7*shot_appetite(receiver),0.01,0.40)
		if weather_rain: chance *= 0.9
		if random.randf()<chance:
			var kind := "header" if pass_kind=="cross" and skill(receiver,"physical")>=65 else shot_kind(receiver,destination,possession_side)
			resolve_open_shot(receiver,rival,kind,str(carrier.id) if carrier.id!=receiver.id else "",int(carrier.get("owned_index",-1)) if carrier.id!=receiver.id else -1)
	update_spatial_positions()

func update_spatial_positions() -> void:
	var previous := spatial_positions.duplicate()
	var reference_ball := spatial_ball
	spatial_positions.clear()
	for side in range(2):
		var team: Array = starters if side==0 else opponent
		for role in ["GK","DF","MF","FW"]:
			var group := team.filter(func(p): return p.position==role)
			for i in range(group.size()):
				var p: Dictionary = group[i]
				var x: float = {"GK":0.07,"DF":0.19,"MF":0.32,"FW":0.44}[role]
				if role!="GK":
					x += (0.10 if possession_side==side else -0.025)
					if possession_side==side and str(p.id)==carrier_id: x += advance_run
					if possession_side==side and transition_left>0 and role in ["MF","FW"]:
						x += 0.07*skill(p,"pace")/100.0+0.01*style_level(p,"burst")
					if possession_side!=side and role=="DF":
						x += clampf((float(tactics.get("line",50))-50)/500.0,-0.1,0.1) if side==0 else 0.0
					if side==0: x += (float(tactics.get("mentality",50))-50)/500.0
				var y := float(i+1)/float(group.size()+1)
				if role!="GK" and possession_side==side and str(p.id)!=carrier_id and carrier_id!="":
					x += (skill(p,"pace")/100.0*0.035+style_level(p,"teamwork")*0.012)*(1.0 if role in ["FW","MF"] else 0.35)
					y = clampf(y+(reference_ball.y-y)*0.12+(y-0.5)*0.10,0.06,0.94)
				elif role!="GK" and possession_side!=side:
					var press := float(tactics.get("pressing",50)) if side==0 else 50.0
					y = clampf(lerpf(lerpf(y,0.5,0.18),reference_ball.y,0.12+press/500.0+style_level(p,"mark")*0.02),0.06,0.94)
				if role=="GK": y = clampf(lerpf(0.5,reference_ball.y,0.35+skill(p,"goalkeeping")/500.0),0.32,0.68)
				var pt := Vector2(clampf(x if side==0 else 1.0-x,0.04,0.96),y)
				var key := str(side)+":"+str(p.id)
				if previous.has(key):
					var old: Vector2 = previous[key]
					pt = old.move_toward(pt,0.045+0.0012*skill(p,"pace")+0.008*style_level(p,"burst"))
				spatial_positions[key] = pt
				if side==possession_side and str(p.id)==carrier_id: spatial_ball=pt
	separate_players()
	if carrier_id.is_empty(): spatial_ball=Vector2(0.5,0.5)
	else: spatial_ball=spatial_positions.get(str(possession_side)+":"+carrier_id,spatial_ball)

func separate_players() -> void:
	var weights := {}
	var excluded := {}
	for side in range(2):
		var team: Array = starters if side==0 else opponent
		for p in team:
			var key := str(side)+":"+str(p.id)
			if p.get("sent_off",false):
				excluded[key] = true
			else:
				weights[key] = 0.75+skill(p,"physical")/100.0
	var keys := spatial_positions.keys().filter(func(key): return not excluded.has(key))
	# Bounded iterative contact solver, with stronger players displaced less.
	for iteration in range(4):
		var touched := false
		for i in range(keys.size()):
			for j in range(i+1,keys.size()):
				var a: Vector2 = spatial_positions[keys[i]]
				var b: Vector2 = spatial_positions[keys[j]]
				var d := b-a
				if d.length()>=0.018: continue
				touched = true
				var normal := d.normalized() if d.length()>0.00001 else Vector2(0,1)
				var correction := normal*(0.018-d.length())
				var wa: float = weights.get(keys[i],1.0)
				var wb: float = weights.get(keys[j],1.0)
				spatial_positions[keys[i]] = (a-correction*wb/(wa+wb)).clamp(Vector2(0.04,0.06),Vector2(0.96,0.94))
				spatial_positions[keys[j]] = (b+correction*wa/(wa+wb)).clamp(Vector2(0.04,0.06),Vector2(0.96,0.94))
		if not touched: break


func classify_pass(origin: Vector2,destination: Vector2) -> String:
	if absf(origin.y-destination.y)>0.4 and absf(origin.x-destination.x)>0.08: return "cross"
	if origin.distance_to(destination)>0.28: return "long"
	return "short"


var advance_run := 0.0

func style_level(p: Dictionary, id: String) -> float:
	return float(clampi(int(p.get("styles",{}).get(id,0)),0,3))

func shot_appetite(p: Dictionary) -> float:
	return clampf(0.45+skill(p,"finishing")/100.0+0.16*style_level(p,"clinical")+0.10*style_level(p,"distance"),0.5,1.9)

func action_weights(p: Dictionary, origin: Vector2, side: int, pressure: float) -> Dictionary:
	var progress_x := origin.x if side==0 else 1.0-origin.x
	var shot := 0.0
	if progress_x>=0.64:
		shot = 0.12*shot_appetite(p)*(0.6+skill(p,"mentality")/100.0)
	elif progress_x>=0.50 and style_level(p,"distance")>0:
		shot = 0.07*shot_appetite(p)
	var dribble := clampf((skill(p,"dribbling")-35)/180.0+0.10*style_level(p,"dribbler"),0.03,0.65)
	dribble *= 0.75 if pressure<0.1 else 1.0
	var pass_weight := 0.35+skill(p,"passing")/125.0+0.08*style_level(p,"maestro")
	return {"shoot":shot,"dribble":dribble,"pass":pass_weight}

func choose_action(p: Dictionary, origin: Vector2, side: int, pressure: float) -> String:
	var weights := action_weights(p,origin,side,pressure)
	var roll: float = random.randf()*(weights.shoot+weights.dribble+weights.pass)
	if roll<weights.shoot: return "shoot"
	if roll<weights.shoot+weights.dribble: return "dribble"
	return "pass"

func shot_kind(p: Dictionary, origin: Vector2, side: int) -> String:
	var progress_x := origin.x if side==0 else 1.0-origin.x
	return "long" if progress_x<0.78 else "close"

func resolve_open_shot(shooter: Dictionary, rival: Array, kind: String, assist_id: String, assist_index: int) -> void:
	var keeper: Dictionary = rival[0]
	var base := 0.32 if kind=="close" else (0.16 if kind=="long" else 0.24)
	var style_id: String = {"close":"clinical","long":"distance","header":"header"}[kind]
	var ability := skill(shooter,"finishing")
	if kind=="header": ability = (ability+aerial_strength(shooter))/2.0
	var conversion := trait_odds(clampf(base+(ability-skill(keeper,"goalkeeping"))/300.0,0.03,0.65),shooter,style_id)
	conversion = 1.0-trait_odds(1.0-conversion,keeper,"reach" if kind=="long" else "reflex")
	var from: Vector2 = spatial_positions.get(str(possession_side)+":"+str(shooter.id),Vector2(0.5,0.5))
	var keeper_point: Vector2 = spatial_positions.get(str(1-possession_side)+":"+str(keeper.id),Vector2(0.5,0.5))
	var goal_point := Vector2(0.99 if possession_side==0 else 0.01,0.5+random.randf_range(-0.08,0.08))
	conversion = clampf(conversion+(absf(goal_point.y-keeper_point.y)-0.07)*0.30,0.02,0.70)
	var goal := random.randf()<conversion
	var outcome := "goal" if goal else ("save" if random.randf()<clampf(0.4+skill(keeper,"goalkeeping")/200.0,0.4,0.9) else "miss")
	var blockers := rival.filter(func(p): return p.position!="GK" and not p.get("sent_off",false) and not p.get("injured",false))
	var blocker: Dictionary = {}
	if not goal and not blockers.is_empty():
		blocker = lane_defender(from,goal_point,blockers,1-possession_side)
		var point: Vector2 = spatial_positions.get(str(1-possession_side)+":"+str(blocker.id),Vector2(0.5,0.5))
		if random.randf()<block_probability(blocker,point,from,goal_point):
			outcome = "blocked"
	events.append({"minute":minute,"event":"shot","side":possession_side,"player_id":shooter.id,"kind":kind,"outcome":outcome,"from":from,"target":goal_point})
	if goal:
		score[possession_side]+=1
		events.append({"minute":minute,"event":"goal","side":possession_side,"score":score.duplicate(),"player_id":shooter.id,"owned_index":shooter.get("owned_index",-1),"assist_id":assist_id,"assist_index":assist_index,"kind":kind})
	if outcome=="blocked":
		events.append({"minute":minute,"event":"block","side":1-possession_side,"player_id":blocker.id})
		recover_possession(blocker)
		return
	if outcome=="save":
		events.append({"minute":minute,"event":"save","side":1-possession_side,"player_id":keeper.id})
		if random.randf()<clampf(0.30-skill(keeper,"goalkeeping")/500.0,0.05,0.30):
			var rebound_team: Array = starters if possession_side==0 else opponent
			var rebound_candidates := rebound_team.filter(func(p): return p.position!="GK" and not p.get("sent_off",false) and not p.get("injured",false))
			if not rebound_candidates.is_empty():
				var loose_point := keeper_point.lerp(from,0.35)
				var winner := rebound_winner(loose_point,rebound_candidates,possession_side)
				if not blockers.is_empty():
					var defender := rebound_winner(loose_point,blockers,1-possession_side)
					if rebound_cost(defender,loose_point,1-possession_side)<rebound_cost(winner,loose_point,possession_side):
						winner = defender
						possession_side = 1-possession_side
				carrier_id = str(winner.id)
				events.append({"minute":minute,"event":"rebound","side":possession_side,"player_id":winner.id})
				advance_run = 0.0
				return
	possession_side = 1-possession_side
	carrier_id = ""
	advance_run = 0.0
	transition_left = 0

func block_probability(p: Dictionary, point: Vector2, origin: Vector2, target: Vector2) -> float:
	var closest := Geometry2D.get_closest_point_to_segment(point,origin,target)
	if point.distance_to(closest)>0.07 or closest.distance_to(origin)<0.025: return 0.0
	return trait_odds(clampf(0.16+skill(p,"defending")/350.0-point.distance_to(closest)*3.0,0.0,0.55),p,"intercept")

func rebound_cost(p: Dictionary, point: Vector2, side: int) -> float:
	var at: Vector2 = spatial_positions.get(str(side)+":"+str(p.id),Vector2(0.5,0.5))
	return at.distance_to(point)/(0.65+skill(p,"pace")/100.0+skill(p,"mentality")/200.0)

func rebound_winner(point: Vector2, candidates: Array, side: int) -> Dictionary:
	var best: Dictionary = candidates[0]
	for p in candidates:
		if rebound_cost(p,point,side)<rebound_cost(best,point,side): best = p
	return best

func aerial_strength(p: Dictionary) -> float:
	return clampf(skill(p,"physical")*0.65+skill(p,"mentality")*0.35+4.0*style_level(p,"header"),0,100)

func lane_defender(origin: Vector2,destination: Vector2, candidates: Array,side: int) -> Dictionary:
	var best: Dictionary = candidates[0]
	var best_distance := INF
	for p in candidates:
		var pt: Vector2 = spatial_positions.get(str(side)+":"+str(p.id),Vector2(0.5,0.5))
		var distance := pt.distance_to(Geometry2D.get_closest_point_to_segment(pt,origin,destination))
		if distance < best_distance:
			best_distance = distance
			best = p
	return best

func receiver_score(carrier: Dictionary, candidate: Dictionary, defenders: Array, side: int) -> float:
	var origin: Vector2 = spatial_positions.get(str(side)+":"+str(carrier.id),Vector2(0.5,0.5))
	var target: Vector2 = spatial_positions.get(str(side)+":"+str(candidate.id),origin)
	var space := 1.0
	var lane := 1.0
	for defender in defenders:
		var point: Vector2 = spatial_positions.get(str(1-side)+":"+str(defender.id),Vector2(0.5,0.5))
		space = minf(space,target.distance_to(point))
		lane = minf(lane,point.distance_to(Geometry2D.get_closest_point_to_segment(point,origin,target)))
	var forward := (target.x-origin.x)*(1.0 if side==0 else -1.0)
	var vision := skill(carrier,"passing")/100.0+0.05*style_level(carrier,"vision")
	return 3.0*space+2.0*lane+forward*vision*(2.5 if transition_left>0 else 1.0)-0.6*origin.distance_to(target)+0.10*skill(candidate,"mentality")/100.0+0.025*style_level(candidate,"teamwork")

func choose_receiver(carrier: Dictionary, targets: Array, defenders: Array, side: int) -> Dictionary:
	if targets.is_empty(): return carrier
	var best: Dictionary = targets[0]
	var best_score := -INF
	for candidate in targets:
		var value := receiver_score(carrier,candidate,defenders,side)
		if value>best_score:
			best_score=value
			best=candidate
	return best


var transition_left := 0

func recover_possession(defender: Dictionary) -> void:
	possession_side = 1-possession_side
	carrier_id = str(defender.id)
	advance_run = 0.0
	transition_left = 3
