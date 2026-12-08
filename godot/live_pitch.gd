extends Control
## Event visualization: illustrative trajectories for recorded goals, not tracking data.
var players: Array = []
var last_goal: Dictionary = {}
var seen_events := 0
var goal_queue: Array = []
var animation: Dictionary = {}
var progress := 0.0
var frozen := true
var field_ball := Vector2(-1,-1)
var displayed_ball := Vector2(-1,-1)
var ball_start := Vector2(-1,-1)
var motion_progress := 1.0
var motion_duration := 0.4
var flight_height := 0.0
var rolling_pass := false
var displayed_players: Dictionary = {}
var start_players: Dictionary = {}
var motion_minute := -1

func _ready():
	custom_minimum_size = Vector2(300,170)
	size_flags_vertical = Control.SIZE_EXPAND_FILL
	mouse_filter = Control.MOUSE_FILTER_IGNORE

func update_match(live) -> void:
	var new_motion: bool = live.minute != motion_minute
	if new_motion:
		start_players = displayed_players.duplicate()
		ball_start = displayed_ball
		motion_progress = 0.0
		motion_duration = 0.4 / maxf(1.0,float(live.speed))
		flight_height = 0.0
		rolling_pass = false
		motion_minute = live.minute
	players.clear()
	field_ball = live.spatial_ball if not live.spatial_positions.is_empty() else Vector2(-1,-1)
	for side in range(2):
		var team: Array = live.starters if side == 0 else live.opponent
		for role in ["GK","DF","MF","FW"]:
			var group := team.filter(func(p): return p.position == role)
			for i in range(group.size()):
				var p: Dictionary = group[i]
				var x: float = {"GK":0.07,"DF":0.19,"MF":0.32,"FW":0.44}[role]
				players.append({"point":live.spatial_positions.get(str(side)+":"+str(p.id),Vector2(x if side==0 else 1.0-x,float(i+1)/float(group.size()+1))),"side":side,"out":p.get("sent_off",false),"injured":p.get("injured",false),"id":p.get("id","")})
	frozen = live.paused and not live.finished
	for e in live.events.slice(seen_events):
		if e.event == "goal": goal_queue.append(e.duplicate())
		if new_motion and e.event == "pass":
			rolling_pass = e.get("kind","short") == "short"
			flight_height = {"short":0.0,"long":0.09,"cross":0.14}.get(e.get("kind","short"),0.0)
	for p in players:
		var key := str(p.side)+":"+str(p.id)
		if not start_players.has(key): start_players[key] = p.point
		if not displayed_players.has(key): displayed_players[key] = p.point
	if ball_start.x < 0: ball_start = field_ball
	if displayed_ball.x < 0: displayed_ball = field_ball
	seen_events = live.events.size()
	if animation.is_empty(): next_goal()
	queue_redraw()

func actor_point(id: String, side: int) -> Vector2:
	for p in players:
		if p.id == id and p.side == side: return p.point
	return Vector2(-1,-1)

func next_goal() -> void:
	animation.clear()
	last_goal.clear()
	while not goal_queue.is_empty():
		var e: Dictionary = goal_queue.pop_front()
		var from := actor_point(str(e.get("player_id","")),int(e.side))
		if from.x < 0: continue
		var helper := actor_point(str(e.get("assist_id","")),int(e.side))
		animation = {"start":from,"assist":helper,"end":Vector2(0.99 if int(e.side)==0 else 0.01,0.5)}
		last_goal = e
		progress = 0.0
		break

func _process(delta: float) -> void:
	if frozen: return
	motion_progress = minf(1.0,motion_progress+delta/motion_duration)
	for p in players:
		var key := str(p.side)+":"+str(p.id)
		var from: Vector2 = start_players.get(key,p.point)
		displayed_players[key] = from.lerp(p.point,motion_progress)
	displayed_ball = ball_start.lerp(field_ball,ball_travel_fraction(motion_progress))
	if not animation.is_empty():
		progress += delta / 0.8
		if progress >= 1.0: next_goal()
	queue_redraw()

# Normalized rolling friction; aerial passes use constant horizontal velocity.
func ball_travel_fraction(t: float) -> float:
	t = clampf(t,0,1)
	return t*(1.6-0.6*t) if rolling_pass else t

func ball_height() -> float:
	return 4.0*motion_progress*(1.0-motion_progress)*flight_height if animation.is_empty() else 0.0

func ball_point() -> Vector2:
	if animation.is_empty(): return displayed_ball
	if animation.assist.x >= 0 and progress < 0.4:
		return animation.assist.lerp(animation.start,progress/0.4)
	var t := (progress-0.4)/0.6 if animation.assist.x >= 0 else progress
	return animation.start.lerp(animation.end,clampf(t,0,1))

func _draw():
	var pitch := Rect2(Vector2(8,8),size-Vector2(16,16))
	if pitch.size.x <= 0 or pitch.size.y <= 0: return
	for i in range(10):
		draw_rect(Rect2(pitch.position+Vector2(pitch.size.x*i/10.0,0),Vector2(pitch.size.x/10.0,pitch.size.y)),Color("#285b39") if i%2==0 else Color("#306741"))
	draw_rect(pitch,Color.WHITE,false,1)
	draw_line(pitch.get_center()-Vector2(0,pitch.size.y/2),pitch.get_center()+Vector2(0,pitch.size.y/2),Color.WHITE)
	draw_arc(pitch.get_center(),pitch.size.y*0.14,0,TAU,32,Color.WHITE)
	for side in range(2):
		var x := pitch.position.x if side==0 else pitch.end.x-pitch.size.x*0.15
		draw_rect(Rect2(x,pitch.position.y+pitch.size.y*0.25,pitch.size.x*0.15,pitch.size.y*0.5),Color.WHITE,false,1)
	for p in players:
		if p.out: continue
		var at: Vector2 = (pitch.position+displayed_players.get(str(p.side)+":"+str(p.id),p.point)*pitch.size).round()
		var color := Color("#68aaff") if p.side==0 else Color("#f2c45c")
		draw_rect(Rect2(at+Vector2(-4,-5),Vector2(8,9)),color)
		draw_rect(Rect2(at+Vector2(-2,-8),Vector2(4,3)),Color("#d3a17b"))
		draw_rect(Rect2(at+Vector2(-4,4),Vector2(3,4)),Color("#151a22"))
		draw_rect(Rect2(at+Vector2(1,4),Vector2(3,4)),Color("#151a22"))
		if p.injured: draw_rect(Rect2(at+Vector2(5,-7),Vector2(3,3)),Color.RED)
		if not last_goal.is_empty() and p.id==last_goal.get("player_id") and p.side==int(last_goal.side):
			draw_rect(Rect2(at-Vector2(7,11),Vector2(14,22)),Color.WHITE,false,1)

	var ball := ball_point()
	if ball.x >= 0:
		var ground := (pitch.position+ball*pitch.size).round()
		var height := ball_height()*pitch.size.y
		if height > 0: draw_circle(ground,2,Color("#183523"))
		draw_circle(ground-Vector2(0,height),3,Color.WHITE)
