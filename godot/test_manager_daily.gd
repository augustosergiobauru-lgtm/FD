extends SceneTree
func _initialize():
	var args := OS.get_cmdline_user_args()
	var path := "user://fd-daily-"+str(Time.get_ticks_usec())+".json"
	var r = load("res://manager_runtime.gd").new()
	var ok: bool = args.size() == 1 and r.initialize(args[0],path)
	r.rng.seed = 42
	ok = ok and r.starter("test-coach")
	ok = ok and not r.play_match("league","Q101859",true).is_empty()
	var before: Dictionary = r.state.duplicate(true)
	var kinds: Dictionary = {}
	var player_available := false
	for card in r.cards.values():
		if not r.is_special_card(card) and card.ovr >= 75: player_available = true
	for i in range(90):
		var day := Time.get_date_string_from_unix_time(1796083200+i*86400)
		var d: Dictionary = r.daily_definition(day)
		kinds[d.reward.kind] = true
		ok = ok and d == r.daily_definition(day)
		if kinds.size() == (3 if player_available else 2): break
	ok = ok and kinds.has("coins") and kinds.has("pack")
	ok = ok and kinds.has("player") == player_available
	var result: Dictionary = {}
	for i in range(100):
		result = r._daily_attempt("2026-12-07","Q101859")
		if result.get("completed",false): break
	ok = ok and result.get("completed",false)
	ok = ok and r.state.conditions == before.conditions and r.state.matches == before.matches
	ok = ok and r.state.pair_games == before.pair_games and r.state.occupancy == before.occupancy
	ok = ok and r._daily_attempt("2026-12-07","Q101859").is_empty()
	var reopened = load("res://manager_runtime.gd").new()
	ok = ok and reopened.initialize(args[0],path)
	ok = ok and reopened._daily_attempt("2026-12-07","Q101859").is_empty()
	DirAccess.remove_absolute(path)
	print("Daily rewards, no wear, no duplicate claims: ",ok)
	quit(0 if ok else 1)
