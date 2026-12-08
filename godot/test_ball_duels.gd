extends SceneTree

func _initialize():
	var live = preload("res://live_controls.gd").new()
	var weak := {"id":"a","ovr":65,"position":"DF"}
	var strong := {"id":"b","ovr":85,"position":"DF","styles":{"header":3}}
	assert(live.aerial_strength(strong)>live.aerial_strength(weak))
	live.spatial_positions={"1:a":Vector2(0.1,0.7),"1:b":Vector2(0.5,0.5)}
	assert(live.lane_defender(Vector2(0.1,0.5),Vector2(0.9,0.5),[weak,strong],1).id=="b")
	var totals := {"save":0,"rebound":0,"aerial_duel":0,"block":0}
	for seed_value in range(40):
		live = preload("res://live_controls.gd").new()
		var team: Array = []
		for i in range(11):
			team.append({"id":str(i),"person_id":str(i),"owned_index":i,"position":["GK","DF","DF","DF","DF","MF","MF","MF","MF","FW","FW"][i],"ovr":75})
		assert(live.setup({"starters":team}))
		assert(live.configure_opponent(team,seed_value,true,false))
		live.set_paused(false)
		for i in range(90):
			assert(live.simulate_minute())
		for event in live.events:
			if totals.has(event.event): totals[event.event]+=1
			if event.event=="shot":
				assert(event.target.y>=0.42 and event.target.y<=0.58)
		assert(live.finished)
	for key in totals: assert(totals[key]>0)
	print("Ball duels: ",totals)
	quit(0)
