extends SceneTree
func _initialize():
	var m = preload("res://manager_runtime.gd").new()
	var source := "user://regression_catalog.json"
	var path := "user://regression_save.json"
	DirAccess.remove_absolute(path)
	var catalog: Array = []
	var clubs: Array = []
	for c in range(19):
		var club := "club"+str(c)
		clubs.append(club)
		for i in range(11):
			var id := club+":"+str(i)
			catalog.append({"id":id,"person_id":id,"position":m.ROLES[i],"ovr":60,"club":club,"league":"L","nation":"N"})
	var file := FileAccess.open(source,FileAccess.WRITE)
	file.store_string(JSON.stringify({"schema":1,"season":"test","cards":catalog}))
	file.close()
	if not m.initialize(source,path) or not m.starter("test") or m.chemistry()!=33 or not m.start_season(clubs):
		quit(1)
		return
	if m.state.league.fixtures.size()!=380 or m.league_table().size()!=20 or m.simulate_league_round(1):
		quit(2)
		return
	for r in range(1,39):
		if m.next_league_fixture().round!=r or m.play_league_fixture().is_empty() or not m.simulate_league_round(r):
			quit(3)
			return
		var next: Dictionary = m.state.duplicate(true)
		next["conditions"] = {}
		if not m.persist(next):
			quit(4)
			return
	for row in m.league_table():
		if row.played!=38 or row.points!=3*row.wins+row.draws:
			quit(5)
			return
	var reopened = preload("res://manager_runtime.gd").new()
	if not reopened.initialize(source,path) or reopened.league_table()!=m.league_table() or reopened.finish_season().is_empty() or not reopened.finish_season().is_empty():
		quit(6)
		return
	var tie = preload("res://draft_tiebreak.gd").new()
	var team: Array = catalog.slice(0,11)
	for seed_value in range(500):
		var result: Dictionary = tie.resolve(team,team,0,0,seed_value)
		if result.is_empty():
			quit(7)
			return
		var score := [0,0]
		var taken := [0,0]
		var kicks: Array = result.kicks
		for i in range(kicks.size()):
			var kick: Dictionary = kicks[i]
			var side: int = kick.side
			taken[side]+=1
			if kick.goal: score[side]+=1
			var decided: bool = score[0]>score[1]+maxi(0,5-taken[1]) or score[1]>score[0]+maxi(0,5-taken[0])
			if taken[0]>=5 and taken[1]>=5: decided = taken[0]==taken[1] and score[0]!=score[1]
			if decided and i != kicks.size()-1:
				quit(8)
				return
	DirAccess.remove_absolute(path)
	DirAccess.remove_absolute(source)
	print("Native season, persistence, chemistry and penalties passed")
	quit(0)
