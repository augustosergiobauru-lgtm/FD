extends SceneTree

func _initialize():
	call_deferred("run")

func click(home, prefix: String) -> bool:
	for child in home.content.get_children():
		if child is Button and child.text.begins_with(prefix) and not child.disabled:
			child.pressed.emit()
			return true
	return false

func run():
	var path := "user://draft_sbc_ui_test.json"
	var source := "user://draft_sbc_ui_catalog.json"
	DirAccess.remove_absolute(path)
	var m = preload("res://manager_runtime.gd").new()
	var cards: Array = []
	var owned: Array = []
	for role in ["GK","DF","MF","FW"]:
		for i in range(80):
			var id: String = role+str(i)
			cards.append({"id":id,"person_id":id,"name":id,"position":role,"ovr":85+i%15,"club":"club"+str(i%8),"league":"L","nation":"N"})
			owned.append(id)
	var f := FileAccess.open(source,FileAccess.WRITE)
	f.store_string(JSON.stringify({"schema":1,"season":"test","cards":cards}))
	f.close()
	assert(m.initialize(source,path))
	m.state.coach = "test"
	m.state.coins = 3000
	m.state.owned = owned.slice(0,45)
	m.state.favorites = [11]
	m.state.locked_cards = [12]
	assert(m.persist(m.state))
	var home = load("res://manager_home.tscn").instantiate()
	home.catalog_path = source
	home.save_path = path
	root.add_child(home)
	home.show_page("Draft")
	assert(not click(home,"Entrar"))
	assert(home.runtime.state.coins==3000)
	for formation in m.FORMATION_ROLES:
		for i in range(5):
			var id: String = formation+"coach"+str(i)
			home.runtime.asset_catalog[id] = {"id":id,"kind":"coach","approved":true,"formation":formation,"tactics":{}}
	home.show_page("Draft")
	assert(click(home,"Entrar"))
	assert(home.runtime.state.coins==1500)
	assert(click(home,home.runtime.state.draft.formation_options[0]))
	for i in range(23):
		var offers: Array = home.runtime.state.draft.offers
		assert(offers.size()==5)
		assert(click(home,home.card_label(offers[0])))
	assert(home.runtime.state.draft.picked.size()==23)
	assert(click(home,home.runtime.state.draft.coach_options[0]))
	assert(click(home,"Assistir"))
	assert(home.live_mode=="Draft")
	assert(home.live_pitch.players.size()==22)
	assert(home.live_pitch.players.filter(func(p): return p.side==0).size()==11)
	assert(not home.live_tactical.disabled)
	assert(home.live_finish.disabled)
	home.open_live_tactics()
	var dialog = home.get_child(home.get_child_count()-1)
	assert(dialog is AcceptDialog)
	var rows = dialog.get_child(0)
	var slider = rows.get_child(0).get_child(1)
	slider.value = 80
	assert(home.current_live().tactics.pressing==80)
	var reserve: Dictionary = home.current_live().bench[0]
	var slot := 0 if reserve.position=="GK" else 1
	assert(home.apply_live_substitution(slot,int(reserve.owned_index)))
	assert(not home.apply_live_substitution(slot,int(reserve.owned_index)))
	assert(home.live_pitch.players.any(func(p): return p.side==0 and p.id==reserve.id))
	dialog.hide()
	dialog.queue_free()
	home.set_live_speed(8)
	home.toggle_live()
	assert(home.live_tactical.disabled)
	assert(not home.apply_live_tactic("tempo",90))
	for i in range(12): home._process(0.5)
	assert(home.current_live().finished)
	home.finish_live_ui()
	assert(home.live_mode=="")
	assert(home.runtime.state.draft.finished or home.runtime.state.draft.wins==1)
	for i in range(3):
		if home.runtime.state.draft.finished: break
		assert(click(home,"Simular"))
	assert(home.runtime.state.draft.finished)
	assert(click(home,"Receber"))
	assert(not home.runtime.state.has("draft"))
	assert(not home.runtime.earned_pack_inventory().is_empty())
	assert(home.runtime.inventory().size()==45)
	home.show_page("SBC")
	var before: Dictionary = home.runtime.state.duplicate(true)
	assert(click(home,"Troca silver"))
	assert(home.sbc_preview.indices.size()==11)
	assert(home.runtime.state==before)
	assert(click(home,"Cancelar"))
	assert(home.runtime.state==before)
	assert(click(home,"Troca silver"))
	assert(click(home,"Confirmar"))
	assert(home.runtime.inventory().size()==35)
	assert(not click(home,"Troca silver"))
	var reopened = preload("res://manager_runtime.gd").new()
	assert(reopened.initialize(source,path))
	assert(reopened.inventory().size()==35)
	assert(reopened.state.sbc_claims.has("silver_exchange"))
	assert(not reopened.earned_pack_inventory().is_empty())
	DirAccess.remove_absolute(path)
	DirAccess.remove_absolute(source)
	print("Draft and SBC UI buttons, rewards, protection and persistence passed")
	quit(0)
