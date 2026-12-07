extends Control

const GOLD = Color("#d5b36b")
const BG = Color("#14191f")
const PAGES = ["Elenco", "Packs", "Meu clube", "Competições", "Desafio diário", "Draft", "SBC", "Partidas"]
var heading: Label
var content: VBoxContainer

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
	var balance = Label.new()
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
	show_page("Início")

func show_page(page: String):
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
	else:
		var status = Label.new()
		status.text = "Tela em desenvolvimento — integração offline pendente."
		content.add_child(status)
