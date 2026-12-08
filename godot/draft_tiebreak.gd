extends RefCounted

func strength(team: Array) -> float:
	var total: float = 0.0
	for p in team:
		if p.get("sent_off",false): continue
		total += float(p.get("ovr",75)) * (0.65+0.35*clampf(float(p.get("energy",100))/100.0,0,1))
	return maxf(1.0,total)

func penalty_probability(p: Dictionary, keeper: Dictionary) -> float:
	var a: Dictionary = p.get("attributes",{})
	var k: Dictionary = keeper.get("attributes",{})
	return clampf(0.75+(float(a.get("finishing",p.get("ovr",75)))-float(k.get("goalkeeping",keeper.get("ovr",75))))*0.004+(float(a.get("mentality",75))-75)*0.002,0.45,0.93)

func resolve(home: Array, away: Array, hg: int, ag: int, seed_value: int) -> Dictionary:
	if home.is_empty() or away.is_empty() or hg < 0 or ag < 0: return {}
	var events: Array = []
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	if hg == ag:
		for minute in range(91,121):
			if rng.randf() < clampf(0.018*strength(home)/strength(away),0.002,0.10):
				hg += 1
				events.append({"minute":minute,"side":0,"type":"goal"})
			if rng.randf() < clampf(0.018*strength(away)/strength(home),0.002,0.10):
				ag += 1
				events.append({"minute":minute,"side":1,"type":"goal"})
	var kicks: Array = []
	var score: Array = [0,0]
	if hg == ag:
		var teams: Array = [[],[]]
		for p in home:
			if not p.get("sent_off",false): teams[0].append(p)
		for p in away:
			if not p.get("sent_off",false): teams[1].append(p)
		if teams[0].is_empty() or teams[1].is_empty(): return {}
		var count: int = mini(teams[0].size(),teams[1].size())
		for side in range(2):
			teams[side].resize(count)
		var keepers: Array = [home[0],away[0]]
		for side in range(2):
			for p in teams[side]:
				if p.get("position","") == "GK": keepers[side] = p
		for round_no in range(1000):
			for side in range(2):
				var p: Dictionary = teams[side][round_no % count]
				var goal: bool = rng.randf() < penalty_probability(p,keepers[1-side])
				if goal: score[side] += 1
				kicks.append({"side":side,"player":p.get("id",""),"goal":goal})
				if round_no < 5:
					var remaining: int = 4-round_no
					var other_remaining: int = remaining+(1 if side==0 else 0)
					if score[side]>score[1-side]+other_remaining or score[1-side]>score[side]+remaining: break
			if round_no >= 4 and score[0]!=score[1]: break
			if round_no < 4 and absi(score[0]-score[1])>4-round_no: break
		if score[0]==score[1]: return {}
	return {"goals_for":hg,"goals_against":ag,"penalties":score,"events":events,"kicks":kicks,"winner":0 if hg>ag or (hg==ag and score[0]>score[1]) else 1}
