extends Control
## Replay of simulated shot outcomes; no external tracking data.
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
var dribble_actor := ""
var displayed_players: Dictionary = {}
var start_players: Dictionary = {}
var motion_minute := -1
var team_visuals: Dictionary = {}

func set_team_visual(side: int, visual: Dictionary) -> void:
	if side in [0, 1]:
		team_visuals[side] = visual
		queue_redraw()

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
		dribble_actor = ""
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
				players.append({"point":live.spatial_positions.get(str(side)+":"+str(p.id),Vector2(x if side==0 else 1.0-x,float(i+1)/float(group.size()+1))),"side":side,"role":role,"out":p.get("sent_off",false),"injured":p.get("injured",false),"id":p.get("id","")})
	frozen = live.paused and not live.finished
	for e in live.events.slice(seen_events):
		if e.event == "goal" and not e.has("set_piece"): goal_queue.append(e.duplicate())
		if e.event in ["corner","free_kick","penalty"] and (e.get("goal",false) or goal_queue.size()<8):
			goal_queue.append(e.duplicate())
		if e.event=="shot" and e.get("outcome","") in ["save","blocked","miss"] and goal_queue.size()<8:
			var replay: Dictionary = e.duplicate()
			replay["contact"] = e.get("target",Vector2(0.99 if int(e.side)==0 else 0.01,0.5))
			goal_queue.append(replay)
		if e.event in ["save","block"] and not goal_queue.is_empty():
			var pending: Dictionary = goal_queue.back()
			if pending.event=="shot" and pending.minute==e.minute and int(pending.side)!=int(e.side) and not pending.has("defender_id"):
				pending["defender_id"] = str(e.player_id)
				pending["contact"] = actor_point(str(e.player_id),int(e.side))
		if new_motion and e.event=="dribble" and e.get("success",false) and e.minute==live.minute:
			dribble_actor = str(e.side)+":"+str(e.player_id)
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
		var from: Vector2 = e.get("from",actor_point(str(e.get("player_id","")),int(e.side)))
		if from.x < 0: continue
		var helper := actor_point(str(e.get("assist_id","")),int(e.side))
		animation = {"start":from,"assist":helper,"end":Vector2(0.99 if int(e.side)==0 else 0.01,0.5)}
		if e.event in ["corner","free_kick","penalty"]:
			animation = set_piece_animation(e)
			if e.get("goal",false):
				last_goal = {"side":e.side,"player_id":e.get("receiver_id",e.player_id)}
		elif e.event=="shot":
			var contact: Vector2 = e.get("contact",animation.end)
			if contact.x<0: contact = animation.end
			animation["end"] = contact
			animation["outcome"] = e.outcome
			animation["kind"] = e.get("kind","")
			animation["actor_id"] = str(e.player_id)
			animation["actor_side"] = int(e.side)
			animation["defender_id"] = e.get("defender_id","")
			animation["defender_side"] = 1-int(e.side)
			animation["exit"] = contact.lerp(from,0.4) if e.outcome in ["save","blocked"] else Vector2(contact.x,0.05 if from.y<0.5 else 0.95)
		else:
			last_goal = e
			animation["kind"] = e.get("kind","")
			animation["actor_id"] = str(e.player_id)
			animation["actor_side"] = int(e.side)
		progress = 0.0
		break

func set_piece_animation(e: Dictionary) -> Dictionary:
	var side := int(e.side)
	var direction := 1.0 if side==0 else -1.0
	var goal_x := 0.99 if side==0 else 0.01
	var start := Vector2(goal_x-direction*0.22,0.5)
	if e.event=="corner": start = Vector2(goal_x,0.03)
	elif e.event=="penalty": start = Vector2(goal_x-direction*0.11,0.5)
	var receiver := Vector2(goal_x-direction*0.09,0.5)
	var positions := {}
	for p in players:
		if p.out: continue
		var key := str(p.side)+":"+str(p.id)
		if p.side==side and str(p.id)==str(e.player_id):
			positions[key] = start
		elif e.event=="corner" and p.side==side and str(p.id)==str(e.get("receiver_id","")):
			positions[key] = receiver
		elif p.role=="GK" and p.side!=side:
			positions[key] = Vector2(goal_x-direction*0.025,0.5)
		elif e.event=="free_kick" and p.side!=side and p.role=="DF":
			positions[key] = Vector2(start.x+direction*0.09,0.38+0.24*p.point.y)
		elif e.event=="corner" and p.role!="GK":
			positions[key] = Vector2(goal_x-direction*(0.07+0.12*p.point.x),0.25+0.5*p.point.y)
		elif e.event=="penalty" and p.role!="GK":
			positions[key] = Vector2(goal_x-direction*0.20,0.15+0.70*p.point.y)
	var end := Vector2(goal_x,0.5 if e.get("goal",false) else 0.72)
	return {"piece":e.event,"start":start,"assist":Vector2(-1,-1),"receiver":receiver,"end":end,"positions":positions}

func _process(delta: float) -> void:
	if frozen: return
	motion_progress = minf(1.0,motion_progress+delta/motion_duration)
	for p in players:
		var key := str(p.side)+":"+str(p.id)
		var from: Vector2 = start_players.get(key,p.point)
		displayed_players[key] = movement_point(key,from,p.point,motion_progress)
	displayed_ball = ball_start.lerp(field_ball,ball_travel_fraction(motion_progress))
	if not dribble_actor.is_empty() and displayed_players.has(dribble_actor):
		displayed_ball = displayed_players[dribble_actor]
	if not animation.is_empty():
		progress += delta / (1.2 if animation.has("piece") else 0.8)
		if progress >= 1.0: next_goal()
	queue_redraw()

# Normalized rolling friction; aerial passes use constant horizontal velocity.
func movement_point(key: String, origin: Vector2, target: Vector2, t: float) -> Vector2:
	var point := origin.lerp(target,t)
	if key==dribble_actor and origin.distance_to(target)>0.001:
		var direction := (target-origin).normalized()
		point += Vector2(-direction.y,direction.x)*sin(PI*t)*minf(0.025,origin.distance_to(target)*0.25)
	return point.clamp(Vector2(0,0),Vector2(1,1))

func stride_offset(key: String, target: Vector2) -> float:
	var origin: Vector2 = start_players.get(key,target)
	if origin.distance_to(target)<0.005 or motion_progress>=1.0: return 0.0
	return roundf(2.0*sin(TAU*motion_progress*2.0))

func ball_travel_fraction(t: float) -> float:
	t = clampf(t,0,1)
	return t*(1.6-0.6*t) if rolling_pass else t

func ball_height() -> float:
	if animation.get("piece","")=="corner" and progress>=0.25 and progress<0.7375:
		var t := (progress-0.25)/0.4875
		return 0.14*4.0*t*(1.0-t)
	return 4.0*motion_progress*(1.0-motion_progress)*flight_height if animation.is_empty() else 0.0

func ball_point() -> Vector2:
	if animation.is_empty(): return displayed_ball
	if animation.has("piece"):
		if progress<0.25: return animation.start
		var t := clampf((progress-0.25)/0.75,0,1)
		if animation.piece=="corner":
			if t<0.65: return animation.start.lerp(animation.receiver,t/0.65)
			return animation.receiver.lerp(animation.end,(t-0.65)/0.35)
		return animation.start.lerp(animation.end,t)
	if animation.has("outcome"):
		if progress<0.65: return animation.start.lerp(animation.end,progress/0.65)
		return animation.end.lerp(animation.exit,(progress-0.65)/0.35)
	if animation.assist.x >= 0 and progress < 0.4:
		return animation.assist.lerp(animation.start,progress/0.4)
	var t := (progress-0.4)/0.6 if animation.assist.x >= 0 else progress
	return animation.start.lerp(animation.end,clampf(t,0,1))

func player_lift(id: String, side: int) -> float:
	if animation.is_empty(): return 0.0
	if animation.get("kind","")=="header" and animation.get("actor_id","")==id and animation.get("actor_side",-1)==side:
		return roundf(6.0*sin(PI*clampf(progress/0.65,0,1)))
	if not last_goal.is_empty() and int(last_goal.side)==side and progress>0.8:
		return roundf(4.0*sin(PI*(progress-0.8)/0.2))
	return 0.0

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
		var key := str(p.side)+":"+str(p.id)
		var point: Vector2 = displayed_players.get(key,p.point)
		if animation.has("positions") and animation.positions.has(key):
			point = point.lerp(animation.positions[key],clampf(progress/0.25,0,1))
		var at: Vector2 = (pitch.position+point*pitch.size).round()
		var lift := player_lift(str(p.id),int(p.side))
		at.y -= lift
		var color := Color("#68aaff") if p.side==0 else Color("#f2c45c")
		var visual: Dictionary = team_visuals.get(p.side,{})
		if animation.get("defender_id","")==str(p.id) and animation.get("defender_side",-1)==p.side and progress>=0.45:
			var reach := Vector2(0,signf(animation.start.y-p.point.y)*5)
			draw_rect(Rect2(at+reach+Vector2(-7,-3),Vector2(14,6)),color)
			draw_rect(Rect2(at+reach+Vector2(-9,-2),Vector2(3,4)),Color("#d3a17b"))
		else:
			if visual.get("shirt") is Texture2D:
				draw_texture_rect(visual.shirt,Rect2(at+Vector2(-4,-5),Vector2(8,9)),false)
			else:
				draw_rect(Rect2(at+Vector2(-4,-5),Vector2(8,9)),color)
		draw_rect(Rect2(at+Vector2(-2,-8),Vector2(4,3)),Color("#d3a17b"))
		var stride := stride_offset(key,p.point)
		var shorts_color: Color = visual.get("shorts",Color("#151a22"))
		draw_rect(Rect2(at+Vector2(-4,4+stride),Vector2(3,4)),shorts_color)
		draw_rect(Rect2(at+Vector2(1,4-stride),Vector2(3,4)),shorts_color)
		if not visual.is_empty():
			var socks_color: Color = visual.get("socks",shorts_color)
			draw_rect(Rect2(at+Vector2(-4,8+stride),Vector2(3,2)),socks_color)
			draw_rect(Rect2(at+Vector2(1,8-stride),Vector2(3,2)),socks_color)
		if p.injured: draw_rect(Rect2(at+Vector2(5,-7),Vector2(3,3)),Color.RED)
		if not last_goal.is_empty() and p.id==last_goal.get("player_id") and p.side==int(last_goal.side):
			draw_rect(Rect2(at-Vector2(7,11),Vector2(14,22)),Color.WHITE,false,1)

	var ball := ball_point()
	if ball.x >= 0:
		var ground := (pitch.position+ball*pitch.size).round()
		var height := ball_height()*pitch.size.y
		if height > 0: draw_circle(ground,2,Color("#183523"))
		draw_circle(ground-Vector2(0,height),3,Color.WHITE)

