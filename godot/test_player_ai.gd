extends SceneTree
func _initialize():
	var live = preload("res://live_controls.gd").new()
	var ordinary := {"ovr":75,"styles":{}}
	var dribbler := {"ovr":75,"attributes":{"dribbling":95},"styles":{"dribbler":3}}
	var finisher := {"ovr":75,"attributes":{"finishing":95},"styles":{"clinical":3,"distance":3}}
	var point := Vector2(0.7,0.5)
	var counts := []
	for p in [ordinary,dribbler,finisher]:
		live.random.seed=42
		var actions := {"shoot":0,"pass":0,"dribble":0}
		for i in range(10000):
			actions[live.choose_action(p,point,0,0.2)]+=1
		counts.append(actions)
	assert(counts[1].dribble>counts[0].dribble)
	assert(counts[2].shoot>counts[0].shoot)
	assert(live.action_weights(finisher,Vector2(0.55,0.5),0,0.2).shoot>0)
	assert(live.action_weights(ordinary,Vector2(0.55,0.5),0,0.2).shoot==0)
	print("AI action counts: ",counts)
	quit(0)
