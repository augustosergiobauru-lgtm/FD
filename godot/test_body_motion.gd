extends SceneTree
func _initialize():
	var live = preload("res://live_controls.gd").new()
	var fresh := {"ovr":80,"energy":100}
	var tired := {"ovr":80,"energy":20}
	assert(live.skill(fresh,"pace")>live.skill(tired,"pace"))
	assert(live.protection_bonus({"ovr":95},{"ovr":50},0.01)>0)
	assert(live.protection_bonus({"ovr":95},{"ovr":50},0.2)==0)
	live.spatial_positions={"0:a":Vector2(0.5,0.5),"1:b":Vector2(0.5,0.5)}
	live.separate_players()
	assert(live.spatial_positions["0:a"].distance_to(live.spatial_positions["1:b"])>0.017)
	var pitch = preload("res://live_pitch.gd").new()
	pitch.animation={"kind":"header","actor_id":"a","actor_side":0}
	pitch.progress=0.325
	assert(pitch.player_lift("a",0)==6)
	assert(pitch.player_lift("a",1)==0)
	pitch.last_goal={"side":0,"player_id":"a"}
	pitch.progress=0.9
	assert(pitch.player_lift("b",0)>0)
	pitch.free()
	print("Body movement, fatigue, shielding and visual poses passed")
	quit(0)
