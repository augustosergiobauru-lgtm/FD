extends SceneTree
func _initialize():
	call_deferred("run")
func run():
	var path := "user://boot_test.json"
	DirAccess.remove_absolute(path)
	var home = load("res://manager_home.tscn").instantiate()
	home.save_path = path
	root.add_child(home)
	if not home.loaded or not home.runtime.state.owned.is_empty():
		quit(1)
		return
	home.start_manager()
	if home.runtime.inventory().size() != 11 or home.runtime.state.coins != 1000:
		quit(2)
		return
	var owned: Array = home.runtime.state.owned.duplicate()
	home.start_manager()
	var second = load("res://manager_home.tscn").instantiate()
	second.save_path = path
	root.add_child(second)
	if not second.loaded or second.runtime.state.owned != owned or second.runtime.state.coins != 1000:
		quit(3)
		return
	DirAccess.remove_absolute(path)
	print("Manager fresh boot and resume passed")
	quit(0)
