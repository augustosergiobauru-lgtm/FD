extends SceneTree
func _initialize():
	var args := OS.get_cmdline_user_args()
	if args.size() != 1:
		quit(1)
		return
	var path := "user://fd-test-" + str(Time.get_ticks_usec()) + ".json"
	var runtime = load("res://manager_runtime.gd").new()
	var ok: bool = runtime.initialize(args[0], path) and runtime.starter("technical-test")
	ok = ok and runtime.inventory().size() == 11 and runtime.state.coins == 1000
	ok = ok and not runtime.starter("technical-test")
	var reopened = load("res://manager_runtime.gd").new()
	ok = ok and reopened.initialize(args[0], path)
	ok = ok and reopened.state == runtime.state
	DirAccess.remove_absolute(path)
	print("Native Manager starter and restart: ", ok)
	quit(0 if ok else 1)
