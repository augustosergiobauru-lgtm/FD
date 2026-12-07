extends SceneTree
func _initialize():
	var args := OS.get_cmdline_user_args()
	if args.size() != 1:
		quit(1)
		return
	var path := "user://fd-packs-" + str(Time.get_ticks_usec()) + ".json"
	var runtime = load("res://manager_runtime.gd").new()
	var ok: bool = runtime.initialize(args[0],path)
	runtime.rng.seed = 42
	ok = ok and runtime.starter("technical-test")
	ok = ok and runtime.open_pack("gold").is_empty()
	ok = ok and runtime.open_pack("bronze").size() == 3
	ok = ok and runtime.state.coins == 600 and runtime.inventory().size() == 14
	ok = ok and runtime.open_pack("bronze").size() == 3
	ok = ok and runtime.state.coins == 200 and runtime.inventory().size() == 17
	ok = ok and runtime.open_pack("bronze").is_empty()
	ok = ok and runtime.set_lineup(range(11))
	ok = ok and not runtime.set_lineup([0,0,2,3,4,5,6,7,8,9,10])
	ok = ok and runtime.chemistry() >= 0 and runtime.chemistry() <= 33
	var reopened = load("res://manager_runtime.gd").new()
	ok = ok and reopened.initialize(args[0],path)
	ok = ok and reopened.state == runtime.state
	ok = ok and reopened.chemistry() == runtime.chemistry()
	DirAccess.remove_absolute(path)
	print("Packs, lineup, chemistry, persistence: ",ok)
	quit(0 if ok else 1)
