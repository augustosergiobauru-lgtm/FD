extends Control

const GOLD = Color("#d5b36b")
const BG = Color("#14191f")
const PAGES = ["Elenco", "Packs", "Meu clube", "Competições", "Desafio diário", "Draft", "SBC", "Partidas"]
var heading: Label
var content: VBoxContainer
var balance: Label
var runtime = preload("res://manager_runtime.gd").new()
@export var catalog_path := "res://catalog.json"
@export var save_path := "user://manager.json"
var loaded := false
var notice := ""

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
	show_page("Início")

func show_page(page: String):
	balance.text = "Moedas: %d" % int(runtime.state.get("coins",0)) if loaded else "Moedas: —"
	for child in content.get_children():
		content.remove_child(child)
		child.queue_free()
	heading = Label.new()
	heading.text = page
	heading.add_theme_font_size_override("font_size", 26)
	heading.add_theme_color_override("font_color", GOLD)
	content.add_child(heading)
	if page == "Início" or page == "Meu clube":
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
	elif page in ["Elenco","Coleção","Packs","Competições","Desafio diário"]:
		show_manager_data(page)
	else:
		var status = Label.new()
		status.text = "Tela em desenvolvimento — integração offline pendente."
		content.add_child(status)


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
	if page == "Competições" or page == "Desafio diário":
		show_competition(page)
		return
	if page == "Packs":
		if not notice.is_empty(): add_text(notice)
		for kind in ["bronze","silver","gold"]:
			var button := Button.new()
			button.text = "Pack %s · %d moedas" % [kind,int(runtime.PACKS[kind][0])]
			button.disabled = int(runtime.state.coins) < int(runtime.PACKS[kind][0])
			button.pressed.connect(buy_pack.bind(kind))
			content.add_child(button)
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

func buy_pack(kind: String) -> void:
	var drawn: Array = runtime.open_pack(kind)
	notice = "Pack indisponível; nenhuma moeda descontada." if drawn.is_empty() else "%d cartas adicionadas à coleção." % drawn.size()
	show_page("Packs")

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
	action("Disputar próxima rodada",play_round,false)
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
