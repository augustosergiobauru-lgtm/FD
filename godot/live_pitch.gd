extends Control
## Tactical diagram only: the minute simulator does not produce ball coordinates.
var players: Array = []
var last_goal: Dictionary = {}

func _ready():
	custom_minimum_size = Vector2(300,170)
	size_flags_vertical = Control.SIZE_EXPAND_FILL
	mouse_filter = Control.MOUSE_FILTER_IGNORE

func update_match(live) -> void:
	players.clear()
	for side in range(2):
		var team: Array = live.starters if side == 0 else live.opponent
		for role in ["GK","DF","MF","FW"]:
			var group := team.filter(func(p): return p.position == role)
			for i in range(group.size()):
				var p: Dictionary = group[i]
				var x: float = {"GK":0.07,"DF":0.19,"MF":0.32,"FW":0.44}[role]
				players.append({"point":Vector2(x if side==0 else 1.0-x,float(i+1)/float(group.size()+1)),"side":side,"out":p.get("sent_off",false),"injured":p.get("injured",false),"id":p.get("id","")})
	last_goal.clear()
	for e in live.events:
		if e.event == "goal" and int(e.minute)==live.minute:
			last_goal = e.duplicate()
	queue_redraw()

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
		var at: Vector2 = (pitch.position+p.point*pitch.size).round()
		var color := Color("#68aaff") if p.side==0 else Color("#f2c45c")
		draw_rect(Rect2(at+Vector2(-4,-5),Vector2(8,9)),color)
		draw_rect(Rect2(at+Vector2(-2,-8),Vector2(4,3)),Color("#d3a17b"))
		draw_rect(Rect2(at+Vector2(-4,4),Vector2(3,4)),Color("#151a22"))
		draw_rect(Rect2(at+Vector2(1,4),Vector2(3,4)),Color("#151a22"))
		if p.injured: draw_rect(Rect2(at+Vector2(5,-7),Vector2(3,3)),Color.RED)
		if not last_goal.is_empty() and p.id==last_goal.get("player_id") and p.side==int(last_goal.side):
			draw_rect(Rect2(at-Vector2(7,11),Vector2(14,22)),Color.WHITE,false,1)
