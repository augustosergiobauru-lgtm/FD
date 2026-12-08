extends SceneTree
func _initialize():
	var pitch = preload("res://live_pitch.gd").new()
	var a := Vector2(0.3,0.5)
	var b := Vector2(0.5,0.5)
	pitch.dribble_actor="0:1"
	assert(pitch.movement_point("0:1",a,b,0)==a)
	assert(pitch.movement_point("0:1",a,b,1).distance_to(b)<0.0001)
	assert(pitch.movement_point("0:1",a,b,0.5).y>0.5)
	assert(pitch.movement_point("1:1",a,b,0.5)==a.lerp(b,0.5))
	pitch.start_players={"0:1":a}
	pitch.motion_progress=0.125
	assert(pitch.stride_offset("0:1",b)==2)
	pitch.motion_progress=1
	assert(pitch.stride_offset("0:1",b)==0)
	pitch.free()
	print("Running stride and curved dribble passed")
	quit(0)
