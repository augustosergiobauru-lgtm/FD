extends Node2D
var frames: Array = []
var cursor := 0.0
var speed := 1
var paused := false
var pitch := Rect2(36,92,888,380)
var font := ThemeDB.fallback_font

func _ready():
	var file = FileAccess.open("res://replay.json", FileAccess.READ)
	if file:
		var data = JSON.parse_string(file.get_as_text())
		if data is Array:
			frames = data
	queue_redraw()

func _process(delta):
	if not paused and not frames.is_empty():
		cursor = minf(cursor + delta * 12 * speed, frames.size()-1)
	queue_redraw()

func _input(event):
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_SPACE:
			paused = not paused
		if event.keycode == KEY_1: speed = 1
		if event.keycode == KEY_2: speed = 2
		if event.keycode == KEY_4: speed = 4
		if event.keycode == KEY_8: speed = 8
	if event is InputEventScreenTouch and event.pressed:
		var p = get_global_transform_with_canvas().affine_inverse() * event.position
		if p.y > 480:
			if p.x < 240: paused = not paused
			else: speed = [1,2,4,8][clampi(int((p.x-240)/180),0,3)]

func point(v):
	return pitch.position + Vector2(float(v[0])/105,float(v[1])/68)*pitch.size

func _draw():
	draw_rect(Rect2(0,0,960,540),Color("#101419"))
	for i in range(12):
		draw_rect(Rect2(pitch.position+Vector2(i*74,0),Vector2(74,380)),Color("#285b39") if i%2==0 else Color("#306741"))
	draw_rect(pitch,Color.WHITE,false,2)
	draw_line(Vector2(480,92),Vector2(480,472),Color.WHITE,2)
	draw_arc(Vector2(480,282),48,0,TAU,64,Color.WHITE,2)
	for x in [36,784]:
		draw_rect(Rect2(x,174,140,216),Color.WHITE,false,2)
	for x in [36,876]:
		draw_rect(Rect2(x,231,48,102),Color.WHITE,false,2)
	draw_string(font,Vector2(36,44),"FD  |  PARTIDA",HORIZONTAL_ALIGNMENT_LEFT,-1,24,Color("#d5b36b"))
	if frames.is_empty():
		draw_string(font,Vector2(320,282),"Replay ainda não exportado",HORIZONTAL_ALIGNMENT_LEFT,-1,20)
	else:
		var f = frames[int(cursor)]
		draw_string(font,Vector2(400,44),"%s - %s   %s min" % [f.score[0],f.score[1],f.minute],HORIZONTAL_ALIGNMENT_LEFT,-1,24)
		for id in f.players:
			var p = point(f.players[id]).round()
			var c = Color("#68aaff") if str(id).begins_with("Azul-") else Color("#f2c45c")
			draw_rect(Rect2(p+Vector2(-5,-7),Vector2(10,12)),c)
			draw_rect(Rect2(p+Vector2(-3,-11),Vector2(6,5)),Color("#d3a17b"))
			draw_rect(Rect2(p+Vector2(-5,5),Vector2(4,5)),Color("#151a22"))
			draw_rect(Rect2(p+Vector2(1,5),Vector2(4,5)),Color("#151a22"))
		draw_circle(point(f.ball),4,Color.WHITE)
	draw_string(font,Vector2(36,515),"PAUSAR / PLAY",HORIZONTAL_ALIGNMENT_LEFT,-1,18)
	for i in range(4):
		var s = [1,2,4,8][i]
		draw_string(font,Vector2(270+i*180,515),str(s)+"x",HORIZONTAL_ALIGNMENT_LEFT,-1,20,Color("#d5b36b") if speed==s else Color.WHITE)
