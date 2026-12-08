extends SceneTree
func _initialize():
	var team: Array = []
	for i in range(12):
		team.append({"id":str(i),"person_id":str(i),"owned_index":i,"position":"GK" if i==0 else "FW","ovr":75,"attributes":{"finishing":75,"passing":75}})
	var rival: Array = team.slice(0,11).duplicate(true)
	var live = preload("res://live_controls.gd").new()
	if not live.setup({"starters":team.slice(0,11),"bench":[team[11]]}) or not live.configure_opponent(rival,42,true,false):
		quit(1)
		return
	if live.tick()!=0 or not live.set_speed(8) or live.set_speed(3):
		quit(2)
		return
	live.set_paused(false)
	live.tick()
	live.set_paused(true)
	if live.minute!=8 or not live.substitute(1,11) or live.substitute(2,11):
		quit(3)
		return
	live.set_paused(false)
	while not live.finished:
		if live.tick()==0:
			quit(4)
			return
	var result: Dictionary = live.result()
	if live.minute!=90 or result.players.size()!=12 or result.performance.players.size()!=12:
		quit(5)
		return
	var minutes := 0
	for p in result.performance.players: minutes += int(p.minutes)
	if minutes>990 or minutes<90:
		quit(6)
		return
	print("Live controls test passed")
	quit(0)
