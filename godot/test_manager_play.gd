extends SceneTree
func _initialize():
	var args := OS.get_cmdline_user_args()
	var path := "user://fd-play-"+str(Time.get_ticks_usec())+".json"
	var r = load("res://manager_runtime.gd").new()
	var ok: bool = args.size() == 1 and r.initialize(args[0],path)
	r.rng.seed = 7
	ok = ok and r.starter("test-coach")
	ok = ok and r.play_match("invalid","missing",true).is_empty()
	var result: Dictionary = r.play_match("league-1","Q101859",true)
	ok = ok and not result.is_empty()
	if not result.is_empty():
		ok = ok and r.state.coins == 1000+result.coins
		ok = ok and r.state.conditions.size() == 11
		var energy: float = r.state.conditions["0"].energy
		ok = ok and energy < 100
		ok = ok and r.play_match("league-1","Q101859",true).is_empty()
		ok = ok and r.recover_energy()
		ok = ok and r.state.conditions["0"].energy > energy
	var reopened = load("res://manager_runtime.gd").new()
	ok = ok and reopened.initialize(args[0],path)
	ok = ok and reopened.state.matches.has("league-1")
	DirAccess.remove_absolute(path)
	print("Native match, conditions, recovery and restart: ",ok)
	quit(0 if ok else 1)
