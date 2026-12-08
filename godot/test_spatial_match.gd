extends SceneTree
func _initialize():
	var live = preload("res://live_controls.gd").new()
	var team: Array = []
	for i in range(11):
		team.append({"id":str(i),"person_id":str(i),"owned_index":i,"position":["GK","DF","DF","DF","DF","MF","MF","MF","MF","FW","FW"][i],"ovr":75,"styles":{"short_pass":3}})
	assert(live.setup({"starters":team}))
	assert(live.configure_opponent(team,42,true,false))
	assert(live.trait_odds(0.5,team[0],"short_pass")>0.5)
	assert(live.trait_odds(0.5,team[0],"clinical")==0.5)
	live.set_paused(false)
	var kinds := {}
	for i in range(90):
		assert(live.simulate_minute())
		assert(live.spatial_positions.size()==22)
		for pt in live.spatial_positions.values():
			assert(pt.x>=0 and pt.x<=1 and pt.y>=0 and pt.y<=1)
	var goals := [0,0]
	for event in live.events:
		kinds[event.event]=true
		if event.event=="goal": goals[int(event.side)]+=1
	assert(goals==live.score)
	assert(kinds.has("pass") and kinds.has("intercept") and kinds.has("shot"))
	assert(live.finished)
	print("Spatial match positions, events, score and style odds passed")
	quit(0)
