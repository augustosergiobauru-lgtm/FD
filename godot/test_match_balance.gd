extends SceneTree

func team(rating: int) -> Array:
	var rows: Array = []
	for i in range(11):
		rows.append({"id":str(i),"person_id":str(i),"owned_index":i,"position":["GK","DF","DF","DF","DF","MF","MF","MF","MF","FW","FW"][i],"ovr":rating})
	return rows

func batch(a: int,b: int,n: int) -> Dictionary:
	var totals := {"goals_a":0,"goals_b":0,"wins_a":0,"wins_b":0,"draws":0,"shots":0,"passes":0,"turnovers":0}
	for seed_value in range(n):
		var live = preload("res://live_controls.gd").new()
		assert(live.setup({"starters":team(a)}))
		assert(live.configure_opponent(team(b),seed_value,seed_value%2==0,false))
		live.set_paused(false)
		for minute in range(90):
			assert(live.simulate_minute())
		totals.goals_a+=live.score[0]
		totals.goals_b+=live.score[1]
		if live.score[0]>live.score[1]: totals.wins_a+=1
		elif live.score[1]>live.score[0]: totals.wins_b+=1
		else: totals.draws+=1
		var goals := [0,0]
		for e in live.events:
			if e.event=="goal": goals[int(e.side)]+=1
			if e.event=="shot": totals.shots+=1
			if e.event=="pass": totals.passes+=1
			if e.event in ["intercept","tackle"]: totals.turnovers+=1
		assert(goals==live.score)
	return totals

func _initialize():
	var equal := batch(75,75,200)
	var unequal := batch(85,65,200)
	print("EQUAL ",equal)
	print("UNEQUAL ",unequal)
	assert(abs(equal.wins_a-equal.wins_b)<50)
	assert(unequal.wins_a>unequal.wins_b and unequal.wins_b>0)
	assert(equal.goals_a+equal.goals_b>=400 and equal.goals_a+equal.goals_b<=700)
	assert(equal.shots>=1500 and equal.shots<=3000)
	assert(equal.turnovers<4000 and unequal.turnovers<4000)
	assert(equal.passes>11000 and unequal.passes>11000)
	quit(0)
