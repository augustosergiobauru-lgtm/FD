extends SceneTree
func _initialize():
	var reader = load("res://manager_result.gd")
	var payload: Dictionary = reader.load_result("res://integration_fixture.json")
	if payload.is_empty() or payload["result"]["minute"] != 90 or payload["coins"] < 1000:
		push_error("Manager integration fixture invalid")
		quit(1)
		return
	print("Manager result loaded: ", payload["opponent"], " ", payload["result"]["score"])
	quit(0)
