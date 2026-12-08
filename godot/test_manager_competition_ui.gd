extends SceneTree
func _initialize():
	call_deferred("run")
func run():
	var path := "user://competition_ui_test.json"
	var source := "user://competition_ui_catalog.json"
	DirAccess.remove_absolute(path)
	var m = preload("res://manager_runtime.gd").new()
	var cards: Array = []
	for c in range(19):
		for i in range(11):
			var id := "%d:%d" % [c,i]
			cards.append({"id":id,"person_id":id,"name":id,"position":m.ROLES[i],"ovr":60,"club":"club"+str(c),"league":"L","nation":"N"})
	var f := FileAccess.open(source,FileAccess.WRITE)
	f.store_string(JSON.stringify({"schema":1,"season":"test","cards":cards}))
	f.close()
	if not m.initialize(source,path) or not m.starter("test"):
		quit(1)
		return
	var home = load("res://manager_home.tscn").instantiate()
	home.catalog_path = source
	home.save_path = path
	root.add_child(home)
	home.show_page("Competições")
	home.start_competition(home.eligible_clubs())
	home.play_round()
	if home.runtime.next_league_fixture().round!=2 or home.runtime.league_table().size()!=20:
		quit(2)
		return
	for row in home.runtime.league_table():
		if row.played!=1:
			quit(3)
			return
	var before: Dictionary = home.runtime.state.duplicate(true)
	home.show_page("Desafio diário")
	home.play_daily("club0")
	if home.runtime.state.conditions!=before.conditions or home.runtime.state.league!=before.league:
		quit(4)
		return
	var reopened = preload("res://manager_runtime.gd").new()
	if not reopened.initialize(source,path) or reopened.next_league_fixture().round!=2:
		quit(5)
		return
	DirAccess.remove_absolute(path)
	DirAccess.remove_absolute(source)
	print("Manager competition and daily UI passed")
	quit(0)
