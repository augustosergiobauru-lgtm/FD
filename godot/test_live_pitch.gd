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
	var key := "0:1"
	var original: Vector2 = pitch.displayed_players[key]
	live.minute += 1
	live.spatial_positions[key] = original+Vector2(0.1,0)
	live.spatial_ball = Vector2(0.8,0.5)
	live.events.append({"event":"pass","kind":"cross","side":0})
	pitch.update_match(live)
	assert(pitch.flight_height > 0)
	pitch._process(0.2)
	assert(pitch.displayed_players[key].distance_to(original+Vector2(0.05,0))<0.001)
	assert(pitch.motion_progress > 0 and pitch.motion_progress < 1)
	assert(absf(pitch.ball_height()-pitch.flight_height)<0.001)
	pitch._process(0.2)
	assert(pitch.displayed_players[key].distance_to(live.spatial_positions[key])<0.001)
	assert(pitch.ball_point()==live.spatial_ball)
	assert(pitch.ball_height()==0.0)
	pitch.rolling_pass = true
	assert(pitch.ball_travel_fraction(0.5)>0.5)
	assert(is_equal_approx(pitch.ball_travel_fraction(1.0),1.0))
	print("Goal visualization queue, assist, pause and deduplication passed")
	quit(0)
