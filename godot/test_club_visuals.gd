extends SceneTree
func _initialize():
	call_deferred("run")

func run():
	var art = preload("res://club_visuals.gd").new()
	assert(art.load_manifest())
	assert(art.clubs.size() == 3)
	assert(art.crest("Q162251") != null and art.crest("Q8466") != null and art.crest("Q104770") != null)
	assert(art.kit("Q162251","home") != null)
	assert(art.kit("Q162251","away") != null)
	assert(art.kit("Q8466","home") != null and art.kit("Q104770","away") != null)
	var visual: Dictionary = art.player("Q162251","home")
	assert(visual.shirt.get_width() == 8 and visual.shirt.get_height() == 9)
	var runtime = preload("res://manager_runtime.gd").new()
	assert(runtime.load_asset_catalog("res://art/clubs/kits_catalog.json"))
	assert(runtime.asset_catalog.size() == 6)
	var pitch = preload("res://live_pitch.gd").new()
	root.add_child(pitch)
	pitch.set_team_visual(1,visual)
	assert(pitch.team_visuals[1].shirt == visual.shirt)
	print("Offline club visuals: 3 crests, 6 kit previews, 1 opponent shirt wired")
	quit(0)
