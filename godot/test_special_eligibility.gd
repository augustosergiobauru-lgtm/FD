extends SceneTree
func _initialize():
	var m = preload("res://manager_runtime.gd").new()
	m.save_path = "user://special_eligibility_test.json"
	m.state = {"coach":"test","coins":10000,"owned":[]}
	for i in range(20):
		var id := str(i)
		m.cards[id] = {"id":id,"person_id":id,"position":"FW","ovr":95,"kind":"historical","approved":true,"facecard":null,"evidence":"test"}
	if m.special_card_ready(m.cards["0"]) or m.draft_catalog_ready() or not m.open_special_pack("historical").is_empty() or not m.open_pack("gold").is_empty():
		quit(1)
		return
	for i in range(1,29):
		var d: Dictionary = m.daily_definition("2026-12-%02d"%i)
		if d.reward.kind != "coins":
			quit(2)
			return
	m.cards["0"].facecard = "approved-test-art"
	if not m.special_card_ready(m.cards["0"]) or m.open_special_pack("historical") != ["0"] or m.state.coins != 7000:
		quit(3)
		return
	DirAccess.remove_absolute(m.save_path)
	print("Special card eligibility passed")
	quit(0)
