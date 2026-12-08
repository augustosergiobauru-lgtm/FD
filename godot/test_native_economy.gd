extends SceneTree
func _initialize():
	var catalog: Array = []
	for role in ["GK","DF","MF","FW"]:
		for tier in [60,70,80,90]:
			for i in range(12):
				var id: String = str(role)+str(tier)+":"+str(i)
				catalog.append({"id":id,"person_id":id,"name":id,"position":role,"ovr":tier,"club":"test","league":"test","nation":"test"})
	var source := "user://economy_test_catalog.json"
	var path := "user://economy_test_save.json"
	DirAccess.remove_absolute(path)
	var file := FileAccess.open(source,FileAccess.WRITE)
	file.store_string(JSON.stringify({"schema":1,"season":"test","cards":catalog}))
	file.close()
	var m = preload("res://manager_runtime.gd").new()
	if not m.initialize(source,path) or not m.starter("test") or m.state.coins!=1000 or m.inventory().size()!=11:
		quit(1)
		return
	if m.starter("test") or m.open_pack("gold").size()!=0 or m.open_pack("bronze").size()!=3 or m.state.coins!=600:
		quit(2)
		return
	var next: Dictionary = m.state.duplicate(true)
	next["consumed_cards"] = {"11":true}
	if not m.persist(next) or m.inventory().size()!=13:
		quit(3)
		return
	var reopened = preload("res://manager_runtime.gd").new()
	if not reopened.initialize(source,path) or reopened.state.coins!=600 or reopened.inventory().size()!=13:
		quit(4)
		return
	DirAccess.remove_absolute(path)
	DirAccess.remove_absolute(source)
	print("Native economy test passed")
	quit(0)
