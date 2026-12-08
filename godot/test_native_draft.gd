extends SceneTree
func _initialize():
	var m = preload("res://manager_runtime.gd").new()
	m.save_path = "user://draft_test_save.json"
	m.state = {"coach":"test","coins":3000,"owned":[]}
	for role in ["GK","DF","MF","FW"]:
		for i in range(80):
			var id: String = str(role)+str(i)
			m.cards[id] = {"id":id,"person_id":id,"position":role,"ovr":85+i%15,"club":"club"+str(i%8),"league":"L","nation":"N"}
	if not m.start_draft() or m.state.coins != 1500 or m.state.draft.formation_options.size()!=5:
		quit(1)
		return
	if not m.draft_choose_formation(m.state.draft.formation_options[0]):
		quit(2)
		return
	for i in range(23):
		var offers: Array = m.draft_options()
		if offers.size()!=5 or not m.draft_pick(offers[0]):
			quit(3)
			return
	if m.state.draft.picked.size()!=23 or m.draft_chemistry_preview().total != 33:
		quit(4)
		return
	for i in range(5):
		var id: String = "coach"+str(i)
		m.asset_catalog[id] = {"id":id,"kind":"coach","approved":true,"formation":m.state.draft.formation,"tactics":{}}
	var coaches: Array = m.draft_coach_options()
	if coaches.size()!=5 or not m.draft_choose_coach(coaches[0]):
		quit(5)
		return
	var live = m.begin_draft_match()
	if live == null:
		quit(6)
		return
	live.set_paused(false)
	for i in range(90): live.simulate_minute()
	if m.finish_draft_match().is_empty() or m.state.coins!=1500 or not m.state.owned.is_empty():
		quit(7)
		return
	# Separate deterministic settlement test for the champion reward.
	m.state.draft.wins = 0
	m.state.draft.finished = false
	for round_no in range(1,5):
		if not m.settle_draft_round(round_no,true):
			quit(8)
			return
	var prize: Dictionary = m.claim_draft_rewards()
	if prize.get("coins",0)!=4000 or m.state.coins!=5500 or m.earned_pack_inventory().get("special",0)!=1:
		quit(9)
		return
	if not m.claim_draft_rewards().is_empty():
		quit(10)
		return
	if m.open_earned_special().size()!=1 or m.state.coins!=5500 or not m.open_earned_special().is_empty():
		quit(11)
		return
	DirAccess.remove_absolute(m.save_path)
	print("Native Draft integration passed")
	quit(0)
