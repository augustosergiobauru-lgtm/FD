extends SceneTree
func _initialize():
	var args := OS.get_cmdline_user_args()
	if args.size()!=1:
		quit(2)
		return
	var path := "user://real_catalog_audit.json"
	DirAccess.remove_absolute(path)
	var m = preload("res://manager_runtime.gd").new()
	if not m.initialize(args[0],path) or not m.starter("audit"):
		quit(3)
		return
	if m.inventory().size()!=11 or m.open_pack("bronze").size()!=3 or m.state.coins!=600:
		quit(4)
		return
	var next: Dictionary = m.state.duplicate(true)
	next.coins = 5000
	next["draft_tokens"] = 1
	if not m.persist(next):
		quit(5)
		return
	if m.open_pack("gold").size()!=3 or m.state.coins!=3000 or m.state.draft_tokens!=1:
		quit(6)
		return
	var special: Array = m.open_special_pack("historical")
	if special.size()!=1 or not m.cards[special[0]].approved or m.state.coins!=0:
		quit(8)
		return
	var reopened = preload("res://manager_runtime.gd").new()
	if not reopened.initialize(args[0],path) or reopened.inventory().size()!=18 or reopened.state.coins!=0:
		quit(7)
		return
	print("Real catalog audit passed: ",m.cards.size()," cards; Gold and Época packs opened offline")
	DirAccess.remove_absolute(path)
	quit(0)
