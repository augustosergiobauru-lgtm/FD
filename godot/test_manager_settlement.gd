extends SceneTree
func _initialize():
	var args := OS.get_cmdline_user_args()
	if args.size() != 1:
		quit(1)
		return
	var path := "user://fd-settlement-" + str(Time.get_ticks_usec()) + ".json"
	var r = load("res://manager_runtime.gd").new()
	var ok: bool = r.initialize(args[0],path)
	r.rng.seed = 42
	ok = ok and r.starter("technical-test")
	ok = ok and r.bonding() == 0.0
	ok = ok and r.settle_match("m1",3,0,true).get("coins") == 375
	ok = ok and r.state.coins == 1375 and is_equal_approx(r.bonding(),1.0/30.0)
	ok = ok and r.settle_match("m1",3,0,true).is_empty()
	ok = ok and r.state.coins == 1375
	ok = ok and r.settle_match("m2",0,1,false).get("coins") == 100
	ok = ok and r.state.coins == 1475 and is_equal_approx(r.bonding(),2.0/30.0)
	var reopened = load("res://manager_runtime.gd").new()
	ok = ok and reopened.initialize(args[0],path)
	ok = ok and reopened.state.coins == 1475 and is_equal_approx(reopened.bonding(),2.0/30.0)
	ok = ok and reopened.settle_match("m2",0,1,false).is_empty()
	for i in range(28):
		ok = ok and not reopened.settle_match("extra"+str(i),1,1,false).is_empty()
	ok = ok and is_equal_approx(reopened.bonding(),1.0)
	DirAccess.remove_absolute(path)
	print("Settlement, bonding, duplicate rewards, restart: ",ok)
	quit(0 if ok else 1)
