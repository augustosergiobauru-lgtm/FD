extends SceneTree

func _initialize():
	call_deferred("run")

func run():
	var live = preload("res://live_controls.gd").new()
	var team: Array = []
	for i in range(11):
		team.append({"id":str(i),"person_id":str(i),"owned_index":i,"position":"GK" if i==0 else "FW","ovr":80})
	assert(live.setup({"starters":team}))
	assert(live.configure_opponent(team,42,true,false))
	var pitch = preload("res://live_pitch.gd").new()
	root.add_child(pitch)
	pitch.update_match(live)
	assert(pitch.animation.is_empty())
	live.events.append({"event":"goal","minute":1,"side":0,"player_id":"1","assist_id":"2"})
	live.events.append({"event":"goal","minute":2,"side":1,"player_id":"3"})
	live.minute = 8
	live.set_paused(false)
	pitch.update_match(live)
	assert(pitch.goal_queue.size()==1)
	assert(pitch.ball_point()==pitch.actor_point("2",0))
	pitch._process(0.32)
	assert(pitch.ball_point().distance_to(pitch.actor_point("1",0))<0.001)
	live.set_paused(true)
	pitch.update_match(live)
	var before: Vector2 = pitch.ball_point()
	pitch._process(1.0)
	assert(pitch.ball_point()==before)
	live.set_paused(false)
	pitch.update_match(live)
	pitch._process(0.8)
	assert(pitch.last_goal.side==1)
	assert(pitch.goal_queue.is_empty())
	pitch._process(0.8)
	assert(pitch.animation.is_empty())
	pitch.update_match(live)
	assert(pitch.animation.is_empty())
	print("Goal visualization queue, assist, pause and deduplication passed")
	quit(0)
