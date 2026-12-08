extends SceneTree
func _initialize():
	var m = preload("res://manager_runtime.gd").new()
	var owned: Array = []
	for i in range(36):
		var id: String = str(i)
		m.cards[id] = {"id":id,"person_id":id,"position":"GK" if i==0 else "FW","ovr":80,"name":id}
		owned.append(id)
	m.save_path = "user://sbc_test_save.json"
	m.state = {"coach":"test","coins":1000,"owned":owned,"favorites":[11],"locked_cards":[12]}
	var before: Dictionary = m.state.duplicate(true)
	var preview: Dictionary = m.quick_sbc("silver_exchange")
	if preview.is_empty() or m.state != before:
		quit(1)
		return
	for index in preview.indices:
		if index <= 12:
			quit(2)
			return
	var invalid: Array = preview.indices.duplicate()
	invalid[0] = 11
	if not m.submit_sbc("silver_exchange",invalid).is_empty() or m.state != before:
		quit(3)
		return
	var reward: Dictionary = m.submit_sbc("silver_exchange",preview.indices)
	if reward.is_empty() or m.inventory().size()!=26 or not m.submit_sbc("silver_exchange",preview.indices).is_empty():
		quit(4)
		return
	DirAccess.remove_absolute(m.save_path)
	print("Native SBC test passed")
	quit(0)
