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
	var carrier := {"id":"c","ovr":75}
	var marked := {"id":"m","ovr":75}
	var free := {"id":"f","ovr":75}
	var defender := {"id":"d","ovr":75}
	live.spatial_positions={"0:c":Vector2(0.3,0.5),"0:m":Vector2(0.6,0.5),"0:f":Vector2(0.6,0.8),"1:d":Vector2(0.59,0.5)}
	assert(live.choose_receiver(carrier,[marked,free],[defender],0).id=="f")
	live.spatial_positions["1:d"]=Vector2(0.59,0.8)
	assert(live.choose_receiver(carrier,[marked,free],[defender],0).id=="m")
	var before: float = live.receiver_score(carrier,marked,[],0)
	live.recover_possession(defender)
	assert(live.possession_side==1 and live.transition_left==3)
	assert(live.receiver_score(carrier,marked,[],0)>before)
	print("AI action counts, open passing lane and transition: ",counts)
	quit(0)
