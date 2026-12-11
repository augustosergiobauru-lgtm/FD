extends Control

const GOLD = Color("#d5b36b")
const BG = Color("#14191f")
const PAGES = ["Elenco", "Packs", "Meu clube", "Competições", "Desafio diário", "Draft", "SBC", "Partidas"]
var heading: Label
var content: VBoxContainer
var balance: Label
var runtime = preload("res://manager_runtime.gd").new()
var visuals = preload("res://club_visuals.gd").new()
@export var catalog_path := "res://catalog.json"
@export var save_path := "user://manager.json"
var loaded := false
var notice := ""
var live_mode := ""
var live_clock := 0.0
var live_score: Label
var live_feed: Label
var live_pitch: Control
var live_tactical: Button
var live_finish: Button
var sbc_challenge := ""
var sbc_preview: Dictionary = {}

func _ready():
	var background = ColorRect.new()
	background.color = BG
	background.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(background)
	var margin = MarginContainer.new()
	margin.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	for side in ["left","right","top","bottom"]:
		margin.add_theme_constant_override("margin_" + side, 20)
	add_child(margin)
	var root = VBoxContainer.new()
	root.add_theme_constant_override("separation", 12)
	margin.add_child(root)
	var header = HBoxContainer.new()
	root.add_child(header)
	var brand = Label.new()
	brand.text = "FD  |  MANAGER"
	brand.add_theme_color_override("font_color", GOLD)
	brand.add_theme_font_size_override("font_size", 28)
	brand.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	header.add_child(brand)
	balance = Label.new()
	balance.text = "Moedas: —"
	header.add_child(balance)
	var body = HBoxContainer.new()
	body.size_flags_vertical = Control.SIZE_EXPAND_FILL
	root.add_child(body)
	var nav = VBoxContainer.new()
	nav.custom_minimum_size.x = 180
	body.add_child(nav)
	for page in ["Início"] + PAGES:
		var button = Button.new()
		button.text = page
		button.custom_minimum_size.y = 38
		button.pressed.connect(show_page.bind(page))
		nav.add_child(button)
	content = VBoxContainer.new()
	content.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	body.add_child(content)
	loaded = runtime.initialize(catalog_path,save_path)
	# Art is optional for old saves; only reviewed files enter the offline catalog.
	if visuals.load_manifest():
		runtime.load_asset_catalog("res://art/clubs/kits_catalog.json")
	show_page("Início")

func show_page(page: String):
	if not live_mode.is_empty() and page != "Partida ao vivo": return
	if page != "SBC": sbc_preview.clear()
	balance.text = "Moedas: %d" % int(runtime.state.get("coins",0)) if loaded else "Moedas: —"
	for child in content.get_children():
		content.remove_child(child)
		child.queue_free()
	heading = Label.new()
	heading.text = page
	heading.add_theme_font_size_override("font_size", 26)
	heading.add_theme_color_override("font_color", GOLD)
	content.add_child(heading)
	if not loaded:
		add_text("Catálogo offline ou perfil indisponível. Nenhum progresso foi alterado.")
		return
	if str(runtime.state.get("coach","")).is_empty():
		add_text("Crie seu elenco inicial com um treinador provisório.")
		if not notice.is_empty(): add_text(notice)
		action("Iniciar Manager",start_manager)
		return
	if page == "Partida ao vivo":
		show_live_panel()
	elif page == "Início" or page == "Meu clube":
		var grid = GridContainer.new()
		grid.columns = 2
		content.add_child(grid)
		var items = PAGES if page == "Início" else ["Treinadores","Estádios","Uniformes","Coleção"]
		for item in items:
			var tile = Button.new()
			tile.text = item
			tile.custom_minimum_size = Vector2(220, 76)
			tile.pressed.connect(show_page.bind(item))
			grid.add_child(tile)
	elif page in ["Draft","SBC"]:
		show_manager_data(page)
	elif page in ["Elenco","Coleção","Packs","Competições","Desafio diário"]:
		show_manager_data(page)
	elif page == "Uniformes":
		show_uniforms()
	else:
		var status = Label.new()
		status.text = "Tela em desenvolvimento — integração offline pendente."
		content.add_child(status)


func start_manager() -> void:
	if not loaded or not str(runtime.state.get("coach","")).is_empty(): return
	if runtime.starter("Treinador provisório"):
		notice = ""
	else:
		notice = "Não foi possível criar ou salvar o elenco inicial."
	show_page("Início")

func add_text(value: String) -> void:
	var label := Label.new()
	label.text = value
	content.add_child(label)

func show_manager_data(page: String) -> void:
	if not loaded:
		add_text("Catálogo offline indisponível.")
		return
	if str(runtime.state.get("coach","")).is_empty():
		add_text("Aguardando treinador inicial aprovado.")
		return
	if page == "Draft":
		show_draft()
		return
	if page == "SBC":
		show_sbc()
		return
	if page == "Competições" or page == "Desafio diário":
		show_competition(page)
		return
	if page == "Packs":
		if not notice.is_empty(): add_text(notice)
		for kind in runtime.earned_pack_inventory():
			var count: int = int(runtime.earned_pack_inventory()[kind])
			if count > 0: action("Abrir prêmio %s (%d)" % [kind,count],open_earned.bind(kind))
		show_pack_art_gallery()
		return
	var entries: Array = runtime.lineup() if page == "Elenco" else runtime.inventory()
	add_text("Jogadores: %d" % entries.size())
	if page == "Elenco": add_text("Química: %d/33" % runtime.chemistry())
	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	content.add_child(scroll)
	var rows := VBoxContainer.new()
	rows.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(rows)
	for card in entries:
		var label := Label.new()
		label.text = "%s  |  %s  |  OVR %d" % [str(card.get("name",card.id)),str(card.position),int(card.ovr)]
		rows.add_child(label)

# Approved original art; purchasing rules and save data remain unchanged.
func show_pack_art_gallery() -> void:
	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	content.add_child(scroll)
	var grid := GridContainer.new()
	grid.columns = 3
	grid.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(grid)
	for entry in [
		["bronze", "Bronze", "bronze"], ["prata", "Prata", "silver"],
		["ouro", "Ouro", "gold"], ["heroi", "Herói", ""],
		["heroi_br", "Herói BR", ""], ["lendas", "Lendas", ""],
		["treinadores", "Treinadores", ""],
		["uniformes_escudos", "Uniformes e Escudos", ""],
		["consumiveis", "Consumíveis", ""]
	]:
		var tile := VBoxContainer.new()
		grid.add_child(tile)
		var art := TextureRect.new()
		art.texture = load("res://art/packs/%s.png" % entry[0])
		art.custom_minimum_size = Vector2(210, 180)
		art.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		art.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		tile.add_child(art)
		var button := Button.new()
		var kind: String = entry[2]
		if kind.is_empty():
			button.text = "%s · integração pendente" % entry[1]
			button.disabled = true
		else:
			button.text = "Pack %s · %d moedas" % [entry[1], int(runtime.PACKS[kind][0])]
			button.disabled = int(runtime.state.coins) < int(runtime.PACKS[kind][0])
			button.pressed.connect(buy_pack.bind(kind))
		tile.add_child(button)

func buy_pack(kind: String) -> void:
	var drawn: Array = runtime.open_pack(kind)
	notice = "Pack indisponível; nenhuma moeda descontada." if drawn.is_empty() else "%d cartas adicionadas à coleção." % drawn.size()
	show_page("Packs")

func show_uniforms() -> void:
	if not notice.is_empty(): add_text(notice)
	if runtime.asset_catalog.is_empty():
		add_text("Nenhum uniforme com origem e direitos revisados disponível.")
		return
	action("Pack de uniforme · 600 moedas", buy_kit,
		int(runtime.state.get("coins",0)) < 600)
	var gallery := ScrollContainer.new()
	gallery.size_flags_vertical = Control.SIZE_EXPAND_FILL
	content.add_child(gallery)
	var gallery_rows := VBoxContainer.new()
	gallery_rows.add_theme_constant_override("separation", 12)
	gallery.add_child(gallery_rows)
	var owned: Array = runtime.state.get("owned_assets",[])
	var ids: Array = runtime.asset_catalog.keys()
	ids.sort()
	for id in ids:
		var item: Dictionary = runtime.asset_catalog[id]
		if item.kind != "kit": continue
		var detailed: bool = visuals.clubs.get(str(item.club), {}).has("visual_reference")
		var row := HBoxContainer.new()
		gallery_rows.add_child(row)
		var badge := TextureRect.new()
		badge.texture = visuals.crest(str(item.club))
		badge.custom_minimum_size = Vector2(108,180) if detailed else Vector2(48,64)
		badge.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		badge.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		row.add_child(badge)
		var uniform := TextureRect.new()
		uniform.texture = visuals.kit(str(item.club),str(item.variant))
		uniform.custom_minimum_size = Vector2(108,180) if detailed else Vector2(48,72)
		uniform.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		uniform.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		row.add_child(uniform)
		var title := Label.new()
		title.text = "%s · %s · %s%s" % [str(item.name),str(item.season),str(item.variant),
			"" if detailed else " · arte provisória"]
		row.add_child(title)
		if owned.has(id) and item.variant in ["home","away"]:
			var button := Button.new()
			button.text = "Equipado" if runtime.state.get("equipped_assets",{}).get(item.variant,"") == id else "Equipar"
			button.disabled = button.text == "Equipado"
			button.pressed.connect(equip_kit.bind(id,str(item.variant)))
			row.add_child(button)
	for variant in ["third", "gk"]:
		var concept: Texture2D = visuals.kit("Q162251",variant)
		if concept == null: continue
		var row := HBoxContainer.new()
		gallery_rows.add_child(row)
		var uniform := TextureRect.new()
		uniform.texture = concept
		uniform.custom_minimum_size = Vector2(108,180)
		uniform.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		uniform.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		row.add_child(uniform)
		var title := Label.new()
		title.text = "1. FC Heidenheim · %s · prévia visual" % ("Terceiro" if variant == "third" else "Goleiro")
		row.add_child(title)

func buy_kit() -> void:
	var chosen: Dictionary = runtime.open_asset_pack("kit")
	notice = "Pack indisponível; moedas preservadas." if chosen.is_empty() else "Uniforme adicionado: %s · %s" % [str(chosen.name),str(chosen.variant)]
	show_page("Uniformes")

func equip_kit(id: String, slot: String) -> void:
	notice = "Uniforme equipado." if runtime.equip_asset(id,slot) else "Não foi possível equipar."
	show_page("Uniformes")

# A deterministic list of clubs with eleven distinct positional players.
func eligible_clubs() -> Array:
	var clubs: Dictionary = {}
	for card in runtime.cards.values():
		if runtime.is_special_card(card): continue
		var club = card.get("club")
		if not club is String or club.is_empty() or club == "FD_USER": continue
		if not clubs.has(club): clubs[club] = {}
		var roles: Dictionary = clubs[club]
		if not roles.has(card.position): roles[card.position] = {}
		roles[card.position][card.person_id] = true
	var result: Array = []
	for club in clubs:
		var valid := true
		for role in ["GK","DF","MF","FW"]:
			if clubs[club].get(role,{}).size() < runtime.ROLES.count(role): valid = false
		if valid: result.append(club)
	result.sort()
	return result

func action(label: String, callback: Callable, disabled: bool = false) -> void:
	var button := Button.new()
	button.text = label
	button.disabled = disabled
	button.pressed.connect(callback)
	content.add_child(button)

func show_competition(page: String) -> void:
	if not notice.is_empty(): add_text(notice)
	if page == "Desafio diário":
		var day := Time.get_date_string_from_system()
		var d: Dictionary = runtime.daily_definition(day)
		var objectives := {"win":"Vencer","score_two":"Marcar dois gols","clean_sheet":"Não sofrer gols","win_by_two":"Vencer por dois gols"}
		add_text(day + " · " + objectives.get(d.objective,"Desafio"))
		add_text("Prêmio: " + str(d.reward))
		var clubs := eligible_clubs()
		var claimed: bool = runtime.state.get("daily_claims",{}).has(day)
		if not clubs.is_empty():
			action("Jogar desafio" if not claimed else "Prêmio recebido",play_daily.bind(clubs[day.hash() % clubs.size()]),claimed)
		else: add_text("Nenhum adversário disponível.")
		return
	if not runtime.state.has("league"):
		var clubs := eligible_clubs()
		action("Iniciar campeonato",start_competition.bind(clubs.slice(0,19)),clubs.size()<19)
		return
	var f: Dictionary = runtime.next_league_fixture()
	if not f.is_empty(): add_text("Rodada %d · %s x %s" % [int(f.round),f.home,f.away])
	action("Assistir próxima rodada",start_live_league,f.is_empty())
	action("Disputar próxima rodada",play_round,f.is_empty())
	action("Concluir temporada",finish_competition,not f.is_empty())
	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	content.add_child(scroll)
	var rows := VBoxContainer.new()
	scroll.add_child(rows)
	for t in runtime.league_table():
		var label := Label.new()
		label.text = "%s | J %d | P %d | SG %d" % [t.club,int(t.played),int(t.points),int(t.gd)]
		rows.add_child(label)

func start_competition(clubs: Array) -> void:
	notice = "Campeonato iniciado." if runtime.start_season(clubs) else "Não foi possível iniciar."
	show_page("Competições")

func play_round() -> void:
	# Recover AI fixtures after interruption, before advancing to the next user fixture.
	for r in range(1,39):
		var pending := false
		var user_done := false
		for f in runtime.state.league.fixtures:
			if int(f.round)!=r: continue
			if f.home=="FD_USER" or f.away=="FD_USER": user_done = f.hg>=0
			elif f.hg<0: pending = true
		if pending and user_done and not runtime.simulate_league_round(r):
			notice = "Rodada pendente; tente novamente."
			show_page("Competições")
			return
	var f: Dictionary = runtime.next_league_fixture()
	var result: Dictionary = runtime.play_league_fixture()
	notice = "Partida indisponível; confira o elenco." if result.is_empty() else "%d x %d" % [int(result.goals_for),int(result.goals_against)]
	if not result.is_empty() and not runtime.simulate_league_round(int(f.round)): notice += " · Rodada pendente."
	show_page("Competições")

func finish_competition() -> void:
	var result: Dictionary = runtime.finish_season()
	notice = "Temporada incompleta." if result.is_empty() else "Temporada concluída: %dº lugar" % int(result.rank)
	show_page("Competições")

func play_daily(club: String) -> void:
	var result: Dictionary = runtime.daily_today(club)
	notice = "Desafio indisponível." if result.is_empty() else "%d x %d · %s" % [int(result.goals_for),int(result.goals_against),"Concluído" if result.get("completed",false) else "Tente novamente"]
	show_page("Desafio diário")

func open_earned(kind: String) -> void:
	var drawn: Array = runtime.open_earned_special() if kind == "special" else runtime.open_pack(kind,true)
	notice = "Prêmio indisponível; pack preservado." if drawn.is_empty() else "%d cartas adicionadas." % drawn.size()
	show_page("Packs")

func draft_ready() -> bool:
	if not runtime.draft_catalog_ready(): return false
	for formation in runtime.FORMATION_ROLES:
		var count := 0
		for item in runtime.asset_catalog.values():
			if item.get("kind") == "coach" and item.get("approved",false) and item.get("formation") == formation: count += 1
		if count < 5: return false
	return true

func card_label(id: String) -> String:
	var card: Dictionary = runtime.cards[id]
	return "%s | %s | OVR %d" % [card.get("name",id),card.position,int(card.ovr)]

func show_draft() -> void:
	if not notice.is_empty(): add_text(notice)
	var entry: Dictionary = runtime.draft_entry_options()
	if not entry.active:
		var ready := draft_ready()
		if not ready: add_text("Aguardando catálogo forte e treinadores aprovados.")
		action("Entrar · %d moedas" % int(entry.price),enter_draft.bind(false),not ready or entry.coins < entry.price)
		action("Usar ficha (%d)" % int(entry.tokens),enter_draft.bind(true),not ready or entry.tokens < 1)
		return
	var d: Dictionary = runtime.state.draft
	if d.finished:
		add_text("Vitórias: %d/4" % int(d.wins))
		action("Receber recompensas",claim_draft_ui)
	elif d.formation == "":
		for formation in d.formation_options: action(formation,draft_formation.bind(formation))
	elif d.picked.size() < 23:
		add_text("Formação %s · %d/23 · Química %d/33" % [d.formation,d.picked.size()+int(d.has("captain")),int(runtime.draft_chemistry_preview().get("total",0))])
		if not d.has("captain"): add_text("Escolha o capitão")
		var offers: Array = runtime.draft_options()
		if offers.is_empty(): add_text("Sem opções disponíveis.")
		for id in offers:
			action(card_label(id)+" · Q %d" % int(runtime.draft_chemistry_preview(id).get("total",0)),draft_player.bind(id))
	elif not d.has("coach"):
		add_text("Selecione o treinador")
		var coaches: Array = runtime.draft_coach_options()
		if coaches.is_empty(): add_text("Aguardando treinadores aprovados.")
		for id in coaches: action(str(runtime.asset_catalog[id].get("name",id)),draft_coach.bind(id))
	else:
		add_text("Vitórias: %d/4 · Química %d/33" % [int(d.wins),int(runtime.draft_chemistry_preview().get("total",0))])
		action("Assistir próxima partida",start_live_draft)
		action("Simular próxima partida",draft_play)

func enter_draft(token: bool) -> void:
	notice = "Draft iniciado." if draft_ready() and runtime.start_draft(token) else "Entrada indisponível; saldo preservado."
	show_page("Draft")

func draft_formation(formation: String) -> void:
	notice = "" if runtime.draft_choose_formation(formation) else "Formação indisponível."
	show_page("Draft")

func draft_player(id: String) -> void:
	notice = "" if runtime.draft_pick(id) else "Escolha indisponível."
	show_page("Draft")

func draft_coach(id: String) -> void:
	notice = "" if runtime.draft_choose_coach(id) else "Treinador indisponível."
	show_page("Draft")

func draft_play() -> void:
	var live = runtime.draft_live
	if live == null:
		live = runtime.begin_draft_match()
		if live != null:
			live.set_paused(false)
			for i in range(90): live.simulate_minute()
	var result: Dictionary = runtime.finish_draft_match()
	notice = "Partida indisponível." if result.is_empty() else "%d x %d · %s" % [int(result.goals_for),int(result.goals_against),"Vitória" if int(result.decision.winner)==0 else "Derrota"]
	show_page("Draft")

func claim_draft_ui() -> void:
	var reward: Dictionary = runtime.claim_draft_rewards()
	notice = "Prêmio indisponível." if reward.is_empty() else "%d moedas · Packs: %s" % [int(reward.coins),str(reward.packs)]
	show_page("Draft")

func show_sbc() -> void:
	if not notice.is_empty(): add_text(notice)
	if sbc_preview.is_empty():
		for kind in runtime.SBC_RULES:
			var rule: Dictionary = runtime.SBC_RULES[kind]
			var claimed: bool = runtime.state.get("sbc_claims",{}).has(kind)
			action("Troca %s · média %d · prêmio %d+" % [kind,int(rule.minimum),int(rule.reward)],preview_sbc.bind(kind),claimed)
		return
	add_text("Média %.1f · Prêmio %d+" % [sbc_preview.average,int(sbc_preview.reward_minimum)])
	add_text("Confirme a troca definitiva das 11 cartas:")
	action("Confirmar troca",confirm_sbc)
	action("Cancelar",cancel_sbc)
	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	content.add_child(scroll)
	var rows := VBoxContainer.new()
	scroll.add_child(rows)
	for index in sbc_preview.indices:
		var label := Label.new()
		label.text = card_label(runtime.state.owned[index])
		rows.add_child(label)

func preview_sbc(kind: String) -> void:
	sbc_challenge = kind
	sbc_preview = runtime.quick_sbc(kind)
	var available := false
	if not sbc_preview.is_empty():
		for card in runtime.cards.values():
			if not runtime.is_special_card(card) and card.ovr >= sbc_preview.reward_minimum:
				available = true
				break
	if not available: sbc_preview.clear()
	notice = "Troca indisponível; nenhuma carta consumida." if sbc_preview.is_empty() else ""
	show_page("SBC")

func cancel_sbc() -> void:
	sbc_preview.clear()
	notice = "Troca cancelada."
	show_page("SBC")

func confirm_sbc() -> void:
	if sbc_preview.is_empty(): return
	var reward: Dictionary = runtime.submit_sbc(sbc_challenge,sbc_preview.indices)
	sbc_preview.clear()
	notice = "Troca recusada; cartas preservadas." if reward.is_empty() else "Recompensa: "+card_label(reward.card)
	show_page("SBC")

func current_live():
	return runtime.draft_live if live_mode == "Draft" else runtime.live_session

func start_live_draft() -> void:
	if runtime.begin_draft_match() == null:
		notice = "Partida indisponível."
		show_page("Draft")
		return
	live_mode = "Draft"
	show_page("Partida ao vivo")

func start_live_league() -> void:
	if not runtime.resume_pending_rounds():
		notice = "Rodada pendente."
		show_page("Competições")
		return
	var f: Dictionary = runtime.next_league_fixture()
	if not f.is_empty() and runtime.state.get("matches",{}).has(runtime.league_match_id(f)):
		var recovered: Dictionary = runtime.finish_live_league()
		notice = "Rodada recuperada." if not recovered.is_empty() else "Rodada pendente."
		show_page("Competições")
		return
	if not runtime.begin_live_league(runtime.rng.randi()):
		notice = "Partida indisponível; confira o elenco."
		show_page("Competições")
		return
	live_mode = "Competições"
	show_page("Partida ao vivo")

func show_live_panel() -> void:
	live_score = Label.new()
	live_score.add_theme_font_size_override("font_size",32)
	content.add_child(live_score)
	var controls := HBoxContainer.new()
	content.add_child(controls)
	var toggle := Button.new()
	toggle.text = "Play / Pausa"
	toggle.pressed.connect(toggle_live)
	controls.add_child(toggle)
	for speed in [1,2,4,8]:
		var button := Button.new()
		button.text = "%dx" % speed
		button.pressed.connect(set_live_speed.bind(speed))
		controls.add_child(button)
	live_pitch = preload("res://live_pitch.gd").new()
	content.add_child(live_pitch)
	configure_team_visuals()
	live_feed = Label.new()
	content.add_child(live_feed)
	action("Tática / Substituições",open_live_tactics)
	live_tactical = content.get_child(content.get_child_count()-1)
	action("Concluir partida",finish_live_ui)
	live_finish = content.get_child(content.get_child_count()-1)
	refresh_live()

func configure_team_visuals() -> void:
	var live = current_live()
	if live == null: return
	var slot := "home" if live.home else "away"
	var own_id := str(runtime.state.get("equipped_assets",{}).get(slot,""))
	var own: Dictionary = runtime.asset_catalog.get(own_id,{})
	if own.get("kind") == "kit":
		live_pitch.set_team_visual(0,visuals.player(str(own.club),str(own.variant)))
	if live.opponent.size() > 0:
		var opponent := str(live.opponent[0].get("club",""))
		var variant := "away" if live.home else "home"
		var opponent_art := visuals.player(opponent,variant)
		if opponent_art.is_empty():
			opponent_art = visuals.player(opponent,"home")
		live_pitch.set_team_visual(1,opponent_art)

func toggle_live() -> void:
	var live = current_live()
	if live != null: live.set_paused(not live.paused)
	refresh_live()

func set_live_speed(speed: int) -> void:
	var live = current_live()
	if live != null: live.set_speed(speed)
	refresh_live()

func _process(delta: float) -> void:
	if live_mode.is_empty(): return
	var live = current_live()
	if live == null or live.paused: return
	live_clock += delta
	if live_clock >= 0.5:
		live_clock = 0.0
		live.tick()
		refresh_live()

func refresh_live() -> void:
	var live = current_live()
	if live == null: return
	live_pitch.update_match(live)
	live_tactical.disabled = not live.paused or live.finished
	live_finish.disabled = not live.finished
	live_score.text = "%d'  |  %d x %d  |  %s" % [live.minute,live.score[0],live.score[1],"Fim" if live.finished else ("Pausa" if live.paused else "%dx" % live.speed)]
	var lines: Array[String] = []
	for e in live.events.slice(maxi(0,live.events.size()-2)):
		var card: Dictionary = runtime.cards.get(e.get("player_id",""),{})
		lines.append("%d' · %s · %s" % [int(e.minute),str(e.event),card.get("name",e.get("player_id",""))])
	live_feed.text = "\n".join(lines)

func finish_live_ui() -> void:
	var live = current_live()
	if live == null or not live.finished: return
	var destination := live_mode
	var result: Dictionary = runtime.finish_draft_match() if destination == "Draft" else runtime.finish_live_league()
	if result.is_empty():
		live_feed.text = "Falha ao salvar; tente novamente."
		return
	var score: Dictionary = result if destination == "Draft" else result.match
	notice = "%d x %d" % [int(score.goals_for),int(score.goals_against)]
	live_mode = ""
	live_clock = 0.0
	show_page(destination)

func open_live_tactics() -> void:
	var live = current_live()
	if live == null or not live.paused or live.finished: return
	var dialog := AcceptDialog.new()
	dialog.title = "Tática e substituições"
	dialog.ok_button_text = "Voltar"
	add_child(dialog)
	var rows := VBoxContainer.new()
	dialog.add_child(rows)
	for key in ["pressing","tempo","mentality"]:
		var row := HBoxContainer.new()
		rows.add_child(row)
		var label := Label.new()
		label.text = {"pressing":"Pressão","tempo":"Ritmo","mentality":"Mentalidade"}[key]
		label.custom_minimum_size.x = 100
		row.add_child(label)
		var slider := HSlider.new()
		slider.min_value = 0
		slider.max_value = 100
		slider.step = 5
		slider.custom_minimum_size.x = 190
		slider.value = live.tactics.get(key,50)
		slider.value_changed.connect(func(value): apply_live_tactic(key,int(value)))
		row.add_child(slider)
	var starter := OptionButton.new()
	var reserve := OptionButton.new()
	rows.add_child(starter)
	rows.add_child(reserve)
	var status := Label.new()
	rows.add_child(status)
	var swap := Button.new()
	swap.text = "Substituir"
	rows.add_child(swap)
	var refill := func():
		starter.clear()
		reserve.clear()
		for i in range(live.starters.size()):
			var p: Dictionary = live.starters[i]
			starter.add_item("%s · %s" % [p.position,p.get("name",p.id)],i)
		for p in live.bench:
			if not live.used.has(int(p.owned_index)) and not p.get("injured",false):
				reserve.add_item("%s · %s" % [p.position,p.get("name",p.id)],int(p.owned_index))
		swap.disabled = reserve.item_count == 0 or live.substitutions >= 5
		status.text = "Substituições: %d/5" % live.substitutions
	refill.call()
	swap.pressed.connect(func():
		if starter.selected < 0 or reserve.selected < 0: return
		if apply_live_substitution(starter.get_selected_id(),reserve.get_selected_id()): refill.call()
		else: status.text = "Substituição inválida."
	)
	dialog.confirmed.connect(dialog.queue_free)
	dialog.canceled.connect(dialog.queue_free)
	dialog.popup_centered()

func apply_live_tactic(key: String, value: int) -> bool:
	var live = current_live()
	if live == null: return false
	var changes := {}
	changes[key] = value
	var ok: bool = live.change_tactics(changes)
	refresh_live()
	return ok

func apply_live_substitution(slot: int, index: int) -> bool:
	var live = current_live()
	if live == null: return false
	var ok: bool = live.substitute(slot,index)
	refresh_live()
	return ok

