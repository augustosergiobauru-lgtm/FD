extends SceneTree
func _initialize():
	var live = preload("res://live_controls.gd").new()
	live.starters=[{"id":"a","ovr":95},{"id":"c","ovr":75,"sent_off":true}]
	live.opponent=[{"id":"b","ovr":35}]
	live.spatial_positions={"0:a":Vector2(0.5,0.5),"1:b":Vector2(0.5,0.5),"0:c":Vector2(0.5,0.5)}
	live.separate_players()
	assert(live.spatial_positions["0:c"]==Vector2(0.5,0.5))
	assert(live.spatial_positions["0:a"].distance_to(Vector2(0.5,0.5))<live.spatial_positions["1:b"].distance_to(Vector2(0.5,0.5)))
	assert(live.spatial_positions["0:a"].distance_to(live.spatial_positions["1:b"])>=0.0179)
	live.spatial_positions={"0:a":Vector2(0.5,0.5),"1:b":Vector2(0.5,0.5),"1:d":Vector2(0.5,0.5)}
	live.separate_players()
	for a in live.spatial_positions:
		for b in live.spatial_positions:
			if a!=b: assert(live.spatial_positions[a].distance_to(live.spatial_positions[b])>0.016)
	print("Contact solver: strength, dismissed player and three-player cluster passed")
	quit(0)
