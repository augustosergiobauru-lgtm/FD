extends SceneTree
func _initialize():
	call_deferred("run")
func run():
	var path := "user://home_test.json"
	DirAccess.remove_absolute(path)
	var m = preload("res://manager_runtime.gd").new()
	var source := "user://home_catalog.json"
	var cards: Array = []
	for role in ["GK","DF","MF","FW"]:
		for tier in [60,70]:
			for i in range(12):
				var id := "%s%d:%d" % [role,tier,i]
				cards.append({"id":id,"person_id":id,"name":id,"position":role,"ovr":tier})
	var f := FileAccess.open(source,FileAccess.WRITE)
	f.store_string(JSON.stringify({"schema":1,"season":"test","cards":cards}))
	f.close()
	if not m.initialize(source,path) or not m.starter("test"):
		quit(1)
		return
	var home = load("res://manager_home.tscn").instantiate()
	home.catalog_path = source
	home.save_path = path
	root.add_child(home)
	home.show_page("Packs")
	home.buy_pack("bronze")
	if home.balance.text != "Moedas: 600" or home.runtime.inventory().size()!=14:
		quit(2)
		return
	home.show_page("Elenco")
	home.show_page("Coleção")
	home.buy_pack("gold")
	if home.runtime.state.coins!=600:
		quit(3)
		return
	home.show_page("Uniformes")
	if home.runtime.asset_catalog.size()!=6:
		quit(4)
		return
	var galleries: Array = home.content.get_children().filter(func(node): return node is ScrollContainer)
	if galleries.size() != 1 or galleries[0].get_child(0).get_child_count() != 8:
		quit(7)
		return
	home.buy_kit()
	if home.runtime.state.coins!=0 or home.runtime.state.get("owned_assets",[]).size()!=1:
		quit(5)
		return
	var kit_id: String = home.runtime.state.owned_assets[0]
	var kit: Dictionary = home.runtime.asset_catalog[kit_id]
	home.equip_kit(kit_id,str(kit.variant))
	if home.runtime.state.get("equipped_assets",{}).get(str(kit.variant),"") != kit_id:
		quit(6)
		return
	DirAccess.remove_absolute(path)
	DirAccess.remove_absolute(source)
	print("Manager home economy UI passed")
	quit(0)

