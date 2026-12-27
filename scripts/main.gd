extends Node2D

# ---------------------------------------------------------------
#  NINJA GUARD - gioco a livelli infiniti
#  Schermo 720x1280 (verticale). I ninja sbucano dai nascondigli,
#  tu tocchi lo schermo per lanciare uno shuriken in quel punto.
#  Ogni livello e' piu' veloce del precedente, senza fine.
# ---------------------------------------------------------------

const W := 720.0
const H := 1280.0
const LAUNCH_POINT := Vector2(360, 1190)
const GUARD_SCALE := 4.1                # grandezza del protagonista (sprite di tools: sprite_valutazione/protagonista)
const SHURIKEN_SPEED := 1500.0
const THROW_COOLDOWN := 0.15
# Lancio (guard_throw, 22 fotogrammi): la stella parte subito al tocco, quindi l'animazione
# parte dal braccio gia' caricato (fotogramma 10: rilascio al 13) e finisce col ritorno in posa.
const THROW_ANIM := 0.42
const THROW_FIRST := 10
const THROW_FRAMES := 22
const MAX_LIVES := 5
const BOSS_EVERY := 5          # ogni 5 livelli, finito il livello, arriva il boss (scripts/boss_duello.gd)
const BOSS_BONUS := 500
const ROW_YS := [500.0, 770.0, 1045.0]   # file di nascondigli: alberi, cespugli, muretto
const SPAWN_Y := 300.0                  # i ninja sbucano dal bosco, al bordo del prato
# Specie dei nascondigli di ogni fila (da sinistra)
const HIDEOUT_TREES := ["tree_oak", "tree", "tree_maple"]
const HIDEOUT_BUSHES := ["bush_ajisai", "bush", "bush_karikomi"]
const HIDEOUT_WALLS := ["wall", "wall_breach", "wall"]
# Scenario decorativo (i ninja NON ci si nascondono): [sprite, x, y a terra, scala, z].
# z 4 = bordo del bosco (piccoli e scuri), 10 = fila degli alberi, 20 = fila dei cespugli.
const DECOR := [
	["tree_pine", 40, 330, 1.9, 4], ["tree_cedar", 160, 318, 1.8, 4], ["tree_maple", 290, 334, 1.6, 4],
	["tree_cedar", 625, 318, 1.8, 4], ["tree_pine", 705, 332, 1.9, 4],
	["tree_cedar", 250, 478, 2.6, 10], ["tree_cedar", 470, 482, 2.6, 10],
	["tree_pine", 8, 486, 2.7, 10], ["tree_cedar", 712, 476, 2.6, 10],
	["bush_karikomi", 250, 756, 1.9, 20], ["bush", 470, 754, 1.9, 20],
	["bush_ajisai", 18, 762, 2.1, 20], ["bush", 704, 760, 2.1, 20],]

# --- EFFETTI ---
const ZOOM_PLAY := 1.03          # leggero zoom in gioco: lascia margine per il tremolio
const MOON_POS := Vector2(607, 155)
const POST_SHADER := preload("res://shaders/post.gdshader")

# --- STORIA ---
const INTRO_PAGES := [
	"Nel tempio di montagna riposa l'Amuleto del Sovrano: chi lo possiede puo' governare il mondo.",
	"Da generazioni un solo ninja lo custodisce, nell'ombra. Stanotte tocca a te.",
	"Il clan dell'Ombra Rossa scende dal bosco: alberi, cespugli, muretto, poi l'attacco. Colpiscili mentre corrono da un nascondiglio all'altro: quando sono nascosti non puoi toccarli.",
]
# Frasi mostrate tra un livello e l'altro (si ripetono in ciclo)
const NIGHT_LINES := [
	"L'amuleto brilla ancora sull'altare. L'Ombra Rossa manda altri ninja.",
	"Il capo del clan urla ordini: i suoi ninja si muovono piu' in fretta.",
	"Senti il potere dell'amuleto pulsare dietro di te. Non puoi mollare.",
	"Il vento porta il rumore di nuovi passi nel buio.",
	"Il clan e' sempre piu' disperato e sempre piu' rapido.",
	"Resisti ancora una notte, guardiano.",
]

enum State { MENU, STORY, BANNER, PLAYING, CLEAR, GAME_OVER, BOSS }

var state: State = State.MENU
var state_timer := 0.0

var level := 1
var score := 0
var lives := 3
var combo := 0
var high_score := 0
var defeated_in_level := 0
var ninjas_to_defeat := 10
var spawn_timer := 0.0
var throw_cd := 0.0
var flash := 0.0
var story_page := 0
var cloud_x := 0.0
var anim_time := 0.0
var throw_anim := 0.0
var bg: Dictionary = {}
var hero_tex: Texture2D = preload("res://assets/comuni/hero_title.png")

var hideouts: Array = []
var decor: Array = []
var ninjas: Array = []
var demo := false          # --demo: gioca da solo (per registrare il video di prova)
var demo_t := 0.0
var shurikens: Array = []
var popups: Array = []
var boss: BossDuello = null

var camera: ShakeCamera
var ambient: Node2D
var overlay: Node2D              # punti e cuori, disegnati sopra a tutto
# Merli del muro (z 35): davanti ai muretti-nascondiglio (z 30) e ai ninja nascosti li' (z 29),
# dietro ai ninja che corrono all'attacco (z 39)
var battlement: Sprite2D
var front: Node2D                # guardiano sul camminamento (z 36), davanti ai merli
var post: ColorRect              # vignettatura, nebbia, bordi rossi
var fade_rect: ColorRect
var msg_panel: Panel
var heart_anim := {}             # indice cuore -> tempo dall'ultimo cambio

var hud: CanvasLayer
var score_label: Label
var level_label: Label
var combo_label: Label
var msg_label: Label
var action_button: Button
var skip_button: Button
var chapter_button: Button
var chapter3_button: Button
var shake_button: Button
var flash_button: Button


func _ready() -> void:
	randomize()
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS  # sprite lontani senza sfarfallio
	for n in ["sky", "clouds", "mountains", "treeline", "ground"]:
		bg[n] = load("res://assets/capitolo1_castello/%s.png" % n)
	load_high_score()
	build_decor()      # prima dei nascondigli: a parita' di profondita' stanno dietro
	build_hideouts()
	build_fx()
	build_ui()
	show_menu()
	demo = "--demo" in OS.get_cmdline_user_args()
	if "--boss" in OS.get_cmdline_user_args():   # prova: si parte dritti dal boss
		new_game()
		level = BOSS_EVERY
		start_boss.call_deferred()
	elif demo:
		new_game.call_deferred()


func _exit_tree() -> void:
	Juice.cancel()   # per sicurezza se si cambia scena durante un fermo-immagine


# ------------------------- DIFFICOLTA' -------------------------

func speed_mult() -> float:
	return 1.0 + (level - 1) * 0.15

# Velocita' di corsa dei ninja tra un nascondiglio e l'altro (pixel al secondo)
func run_speed() -> float:
	return minf(250.0 * speed_mult(), 560.0)

# Tempo che un ninja resta nascosto prima di ripartire
func hide_time() -> float:
	return maxf(1.3 / speed_mult(), 0.35)

func spawn_interval() -> float:
	return maxf(1.3 / speed_mult(), 0.3)

func max_concurrent() -> int:
	return mini(2 + floori(level / 3.0), 6)

func target_for_level() -> int:
	return mini(8 + level * 2, 30)


# ------------------------- COSTRUZIONE -------------------------

func build_hideouts() -> void:
	# Tre file, dall'alto: alberi, cespugli, muretto. I ninja le attraversano in quest'ordine.
	var xs := [140.0, 360.0, 580.0]
	var kinds := [Hideout.Kind.TREE, Hideout.Kind.BUSH, Hideout.Kind.WALL]
	for row in 3:
		for col in 3:
			var h := Hideout.new()
			h.kind = kinds[row]
			if h.kind == Hideout.Kind.TREE:
				h.sprite = HIDEOUT_TREES[col]
			elif h.kind == Hideout.Kind.BUSH:
				h.sprite = HIDEOUT_BUSHES[col]
			else:
				h.sprite = HIDEOUT_WALLS[col]
			h.position = Vector2(xs[col], ROW_YS[row])
			h.z_index = 10 + row * 10   # le file piu' in basso stanno davanti
			h.modulate = night_tint(h.position)
			add_child(h)
			hideouts.append(h)


func build_decor() -> void:
	battlement = Sprite2D.new()
	battlement.texture = load("res://assets/capitolo1_castello/battlement.png")
	battlement.centered = false
	battlement.z_index = 35
	add_child(battlement)
	front = Node2D.new()
	front.z_index = 36
	front.draw.connect(_draw_front)
	add_child(front)
	for d in DECOR:
		var t := Decor.new()
		t.sprite = d[0]
		t.position = Vector2(d[1], d[2])
		t.sprite_scale = d[3]
		t.z_index = d[4]
		# al bordo del bosco: dietro ai ninja che ne escono e piu' scuri (nebbia notturna)
		var far_row: bool = t.z_index < 5
		var c := night_tint(t.position)
		if far_row:
			c = Color(c.r * 0.78, c.g * 0.8, c.b * 0.86)
		t.modulate = c
		add_child(t)
		decor.append(t)


# Luce notturna: fredda e piu' scura lontano (in alto).
# I ninja NON sono tinti: restano i piu' chiari e leggibili della scena.
func night_tint(p: Vector2) -> Color:
	var far := clampf((1000.0 - p.y) / 520.0, 0.0, 1.0)
	return Color(0.84, 0.88, 1.0).lerp(Color(0.64, 0.71, 0.93), far)


func build_fx() -> void:
	camera = ShakeCamera.new()
	camera.position = Vector2(W, H) * 0.5
	add_child(camera)
	camera.make_current()

	ambient = Fx.ambient_ch1(self)

	overlay = Node2D.new()
	overlay.z_index = 120
	overlay.draw.connect(_draw_overlay)
	add_child(overlay)

	var layer := CanvasLayer.new()
	layer.layer = 1
	add_child(layer)
	post = ColorRect.new()
	post.size = Vector2(W, H)
	post.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var m := ShaderMaterial.new()
	m.shader = POST_SHADER
	post.material = m
	layer.add_child(post)


# Scossa dello schermo (trauma 0..1, si somma fino al massimo; vedi shake_camera.gd)
func add_shake(amount: float) -> void:
	camera.add_trauma(amount)


# Fermo-immagine di un istante: da' peso ai colpi (vedi juice.gd)
func hit_stop(duration: float) -> void:
	Juice.hit_stop(duration)


# Dissolvenza dal nero
func fade_in(duration: float = 0.45) -> void:
	fade_rect.color.a = 1.0
	create_tween().tween_property(fade_rect, "color:a", 0.0, duration)


func heart_pos(i: int) -> Vector2:
	return Vector2(48 + i * 52, 134)


func make_style(bg: Color, border: Color, radius: int, border_w: int) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg
	sb.border_color = border
	sb.set_border_width_all(border_w)
	sb.set_corner_radius_all(radius)
	sb.shadow_color = Color(0, 0, 0, 0.45)
	sb.shadow_size = 8
	sb.shadow_offset = Vector2(0, 5)
	sb.set_content_margin_all(12)
	sb.anti_aliasing = true
	return sb


# Pulsanti in stile: rosso scuro con bordo dorato, "rimbalzano" quando li premi
func style_button(b: Button) -> void:
	var gold := Color("#f0c04a")
	b.add_theme_stylebox_override("normal", make_style(Color("#7a1420"), gold, 20, 4))
	b.add_theme_stylebox_override("hover", make_style(Color("#9c1d2c"), Color("#ffe08a"), 20, 4))
	b.add_theme_stylebox_override("pressed", make_style(Color("#550c16"), gold, 20, 4))
	b.add_theme_stylebox_override("focus", StyleBoxEmpty.new())
	b.add_theme_color_override("font_color", Color("#fff4dc"))
	b.add_theme_color_override("font_hover_color", Color.WHITE)
	b.add_theme_color_override("font_pressed_color", Color("#f0c04a"))
	b.add_theme_color_override("font_outline_color", Color("#2a0408"))
	b.add_theme_constant_override("outline_size", 6)
	b.pivot_offset = b.size * 0.5
	b.button_down.connect(func():
		b.scale = Vector2(0.92, 0.92)
		create_tween().tween_property(b, "scale", Vector2.ONE, 0.25).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT))


func pop_in(c: CanvasItem, from_scale: float = 0.85, duration: float = 0.3) -> void:
	if c is Control:
		(c as Control).pivot_offset = (c as Control).size * 0.5
		(c as Control).scale = Vector2.ONE * from_scale
	c.modulate.a = 0.0
	var tw := create_tween().set_parallel()
	tw.tween_property(c, "modulate:a", 1.0, duration * 0.7)
	tw.tween_property(c, "scale", Vector2.ONE, duration).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


func make_label(font_size: int, pos: Vector2, width: float, align: int) -> Label:
	var l := Label.new()
	l.position = pos
	l.size = Vector2(width, 60)
	l.horizontal_alignment = align as HorizontalAlignment
	l.add_theme_font_size_override("font_size", font_size)
	l.add_theme_color_override("font_color", Color.WHITE)
	l.add_theme_color_override("font_outline_color", Color.BLACK)
	l.add_theme_constant_override("outline_size", 8)
	hud.add_child(l)
	return l


func build_ui() -> void:
	hud = CanvasLayer.new()
	hud.layer = 2
	add_child(hud)

	# dissolvenza (sotto ai testi) e riquadro dietro ai messaggi
	fade_rect = ColorRect.new()
	fade_rect.size = Vector2(W, H)
	fade_rect.color = Color(0.02, 0.02, 0.06, 0.0)
	fade_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud.add_child(fade_rect)
	msg_panel = Panel.new()
	msg_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	msg_panel.add_theme_stylebox_override("panel", make_style(Color(0.04, 0.03, 0.09, 0.72), Color(0.94, 0.75, 0.29, 0.55), 26, 3))
	msg_panel.visible = false
	hud.add_child(msg_panel)
	score_label = make_label(34, Vector2(24, 18), 330, HORIZONTAL_ALIGNMENT_LEFT)
	level_label = make_label(34, Vector2(W - 354, 18), 330, HORIZONTAL_ALIGNMENT_RIGHT)
	combo_label = make_label(30, Vector2(24, 140), 330, HORIZONTAL_ALIGNMENT_LEFT)
	combo_label.add_theme_color_override("font_color", Color("#ffd24a"))
	combo_label.pivot_offset = Vector2(80, 22)

	msg_label = make_label(48, Vector2(40, 230), W - 80, HORIZONTAL_ALIGNMENT_CENTER)
	msg_label.size = Vector2(W - 80, 500)
	msg_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	msg_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART

	action_button = Button.new()
	action_button.size = Vector2(340, 110)
	action_button.position = Vector2((W - 340) / 2.0, 760)
	action_button.add_theme_font_size_override("font_size", 44)
	action_button.pressed.connect(_on_action_pressed)
	style_button(action_button)
	hud.add_child(action_button)

	skip_button = Button.new()
	skip_button.text = "SALTA"
	skip_button.size = Vector2(220, 80)
	skip_button.position = Vector2((W - 220) / 2.0, 900)
	skip_button.add_theme_font_size_override("font_size", 32)
	skip_button.pressed.connect(new_game)
	skip_button.visible = false
	style_button(skip_button)
	hud.add_child(skip_button)

	chapter_button = Button.new()
	chapter_button.text = "CAPITOLO 2: IL SAMURAI"
	chapter_button.size = Vector2(520, 90)
	chapter_button.position = Vector2((W - 520) / 2.0, 910)
	chapter_button.add_theme_font_size_override("font_size", 34)
	chapter_button.pressed.connect(func(): get_tree().change_scene_to_file("res://samurai.tscn"))
	chapter_button.visible = false
	style_button(chapter_button)
	hud.add_child(chapter_button)

	chapter3_button = Button.new()
	chapter3_button.text = "CAPITOLO 3: IL VILLAGGIO"
	chapter3_button.size = Vector2(520, 90)
	chapter3_button.position = Vector2((W - 520) / 2.0, 1170)
	chapter3_button.add_theme_font_size_override("font_size", 34)
	chapter3_button.pressed.connect(func(): get_tree().change_scene_to_file("res://villaggio.tscn"))
	chapter3_button.visible = false
	style_button(chapter3_button)
	hud.add_child(chapter3_button)

	# accessibilita' (solo nel menu): forza del tremolio 100/50/0 % e lampi ridotti
	shake_button = make_option_button(Vector2(W / 2.0 - 260, 480))
	shake_button.pressed.connect(func():
		if Juice.shake_strength > 0.75:
			Juice.shake_strength = 0.5
		elif Juice.shake_strength > 0.25:
			Juice.shake_strength = 0.0
		else:
			Juice.shake_strength = 1.0
		Juice.save_settings()
		update_option_buttons())
	flash_button = make_option_button(Vector2(W / 2.0 + 10, 480))
	flash_button.pressed.connect(func():
		Juice.reduce_flash = not Juice.reduce_flash
		Juice.save_settings()
		update_option_buttons())
	update_option_buttons()


func make_option_button(pos: Vector2) -> Button:
	var b := Button.new()
	b.size = Vector2(250, 70)
	b.position = pos
	b.add_theme_font_size_override("font_size", 26)
	b.visible = false
	style_button(b)
	hud.add_child(b)
	return b


func update_option_buttons() -> void:
	shake_button.text = "Tremolio: %d%%" % int(round(Juice.shake_strength * 100.0))
	flash_button.text = "Lampi: ridotti" if Juice.reduce_flash else "Lampi: normali"


# ------------------------- STATI -------------------------

func show_menu() -> void:
	state = State.MENU
	clear_field()
	fade_in(0.6)
	show_msg("NINJA GUARD\nProteggi l'Amuleto del Sovrano!\nRecord: %d" % high_score, 42)
	action_button.text = "GIOCA"
	action_button.visible = true
	skip_button.visible = false
	chapter_button.visible = true
	chapter3_button.visible = true
	update_hud()


func set_layout(menu: bool) -> void:
	if menu:
		msg_label.position = Vector2(40, 70)
		msg_label.size = Vector2(W - 80, 260)
		action_button.position = Vector2((W - 340) / 2.0, 350)
		chapter_button.position = Vector2((W - 520) / 2.0, 1070)
	else:
		msg_label.position = Vector2(40, 230)
		msg_label.size = Vector2(W - 80, 500)
		action_button.position = Vector2((W - 340) / 2.0, 760)
		chapter_button.position = Vector2((W - 520) / 2.0, 910)


func show_msg(text: String, font_size: int = 48) -> void:
	set_layout(state == State.MENU)
	msg_label.text = text
	msg_label.add_theme_font_size_override("font_size", font_size)
	msg_label.visible = true
	# il titolo del livello entra grande, gli altri testi con un piccolo rimbalzo
	pop_in(msg_label, 1.6 if state == State.BANNER else 0.9, 0.45 if state == State.BANNER else 0.3)
	# riquadro scuro dietro ai testi lunghi (storia, fine livello, fine partita)
	msg_panel.visible = state in [State.STORY, State.CLEAR, State.GAME_OVER]
	if msg_panel.visible:
		var lines := msg_label.get_line_count()
		var hgt := minf(lines * msg_label.get_line_height() + 70.0, msg_label.size.y + 40.0)
		msg_panel.size = Vector2(W - 40, hgt)
		msg_panel.position = Vector2(20, msg_label.position.y + (msg_label.size.y - hgt) * 0.5)
		pop_in(msg_panel, 0.95, 0.3)


func _on_action_pressed() -> void:
	match state:
		State.MENU:
			start_story()      # da "GIOCA": prima l'introduzione
		State.STORY:
			story_page += 1
			if story_page >= INTRO_PAGES.size():
				new_game()
			else:
				show_story_page()
		_:
			new_game()         # da "RIPROVA": si ricomincia subito


func start_story() -> void:
	state = State.STORY
	story_page = 0
	fade_in(0.5)
	show_story_page()


func show_story_page() -> void:
	show_msg(INTRO_PAGES[story_page], 40)
	var last := story_page == INTRO_PAGES.size() - 1
	action_button.text = "COMINCIA" if last else "AVANTI"
	action_button.visible = true
	skip_button.visible = true
	chapter_button.visible = false
	chapter3_button.visible = false
	pop_in(action_button)


func new_game() -> void:
	level = 1
	score = 0
	lives = 3
	combo = 0
	start_level()


func start_level() -> void:
	clear_field()
	defeated_in_level = 0
	ninjas_to_defeat = target_for_level()
	spawn_timer = 0.8
	state = State.BANNER
	state_timer = 1.2
	fade_in(0.5)
	show_msg("LIVELLO %d\n\nVelocita' x%.2f" % [level, speed_mult()])
	action_button.visible = false
	skip_button.visible = false
	chapter_button.visible = false
	chapter3_button.visible = false
	update_hud()


func level_cleared(after_boss: bool = false) -> void:
	if not after_boss and level % BOSS_EVERY == 0:
		start_boss()
		return
	state = State.CLEAR
	state_timer = 3.6
	for n in ninjas:
		if is_instance_valid(n):
			n.queue_free()
	ninjas.clear()
	Fx.celebrate(self, LAUNCH_POINT + Vector2(0, -60))
	add_shake(0.3)
	var bonus := ""
	if level % 3 == 0 and lives < MAX_LIVES:
		lives += 1
		heart_anim[lives - 1] = 0.0
		Fx.celebrate(self, heart_pos(lives - 1), 18)
		bonus = "\n\nI monaci del tempio rinforzano le difese: +1 vita!"
	var line: String = NIGHT_LINES[(level - 1) % NIGHT_LINES.size()]
	if after_boss:
		line = "Il Jonin dell'Ombra Rossa cade dal muro e sparisce nel fumo.\n+%d punti" % BOSS_BONUS
	show_msg("Livello %d superato!\n\n%s%s" % [level, line, bonus], 40)
	update_hud()


func game_over() -> void:
	state = State.GAME_OVER
	if score > high_score:
		high_score = score
		save_high_score()
	clear_field()
	add_shake(1.0)
	show_msg("L'amuleto e' stato rubato!\n\nSolo una discendente della stirpe reale potra' domarne il potere. Un samurai e' gia' in cammino per trovarla.\n\nPunteggio: %d\nLivello: %d\nRecord: %d" % [score, level, high_score], 34)
	action_button.text = "RIPROVA"
	action_button.visible = true
	chapter_button.visible = true
	chapter3_button.visible = false
	pop_in(action_button)
	update_hud()


func clear_field() -> void:
	if boss != null and is_instance_valid(boss):
		boss.queue_free()
	boss = null
	for n in ninjas:
		if is_instance_valid(n):
			n.queue_free()
	for s in shurikens:
		if is_instance_valid(s):
			s.queue_free()
	ninjas.clear()
	shurikens.clear()
	popups.clear()


# ------------------------- LOOP -------------------------

func _process(delta: float) -> void:
	throw_cd = maxf(throw_cd - delta, 0.0)
	anim_time += delta
	for h in hideouts:
		h.visible = state != State.MENU
	for d in decor:
		d.visible = state != State.MENU
	battlement.visible = state != State.MENU
	shake_button.visible = state == State.MENU
	flash_button.visible = state == State.MENU
	throw_anim = maxf(throw_anim - delta, 0.0)
	cloud_x = fmod(cloud_x + 6.0 * delta, W)   # le nuvole scorrono piano
	flash = maxf(flash - delta * 2.5, 0.0)
	update_fx(delta)

	# Aggiorna i popup dei punti
	for p in popups:
		p["t"] += delta
	popups = popups.filter(func(p): return p["t"] < 0.8)

	match state:
		State.BANNER:
			state_timer -= delta
			if state_timer <= 0.0:
				state = State.PLAYING
				var tw := create_tween()
				tw.tween_property(msg_label, "modulate:a", 0.0, 0.2)
				tw.tween_callback(func():
					if state == State.PLAYING:
						msg_label.visible = false)
		State.CLEAR:
			state_timer -= delta
			if state_timer <= 0.0:
				level += 1
				start_level()
		State.PLAYING:
			update_playing(delta)

	# Pulisce i riferimenti a nodi eliminati
	ninjas = ninjas.filter(func(n): return is_instance_valid(n))
	shurikens = shurikens.filter(func(s): return is_instance_valid(s))
	queue_redraw()
	front.queue_redraw()
	overlay.queue_redraw()


func update_fx(delta: float) -> void:
	var playing := state != State.MENU
	ambient.visible = playing
	camera.zoom = Vector2.ONE * (ZOOM_PLAY if playing else 1.0)
	if not playing:
		camera.reset()
	var m := post.material as ShaderMaterial
	m.set_shader_parameter("mist", 1.0 if playing else 0.0)
	m.set_shader_parameter("vignette", 0.55 if playing else 0.35)
	m.set_shader_parameter("damage", flash * Juice.flash_scale())
	for k in heart_anim.keys():
		heart_anim[k] += delta
		if heart_anim[k] > 0.6:
			heart_anim.erase(k)


func update_playing(delta: float) -> void:
	if demo:
		demo_t -= delta
		if demo_t <= 0.0 and throw_cd <= 0.0:
			for n in ninjas:
				if is_instance_valid(n) and n.is_hittable():
					throw_shuriken(n.hit_center())
					demo_t = randf_range(0.7, 1.2)
					break
	# Spawn dei ninja
	spawn_timer -= delta
	if spawn_timer <= 0.0 and ninjas.size() < max_concurrent():
		spawn_ninja()
		spawn_timer = spawn_interval() * randf_range(0.7, 1.3)

	# Collisioni shuriken <-> ninja
	for s in shurikens:
		if not is_instance_valid(s):
			continue
		for n in ninjas:
			if not is_instance_valid(n) or not n.is_hittable():
				continue
			if s.global_position.distance_to(n.hit_center()) < Ninja.HIT_RADIUS + Shuriken.RADIUS:
				on_ninja_hit(n, s.velocity.normalized())
				s.queue_free()
				break


func spawn_ninja() -> void:
	# Sbuca dal bosco in alto e corre verso un albero libero
	var x := randf_range(60.0, W - 60.0)
	var first := pick_hideout(0, Vector2(x, SPAWN_Y), null)
	if first == null:
		return   # tutti gli alberi sono occupati: riprova al prossimo giro
	var ninja := Ninja.new()
	first.occupant = ninja
	ninja.setup(Vector2(x, SPAWN_Y), first, run_speed(), hide_time(), LAUNCH_POINT, ROW_YS, pick_hideout)
	ninja.attacked.connect(_on_ninja_attacked)
	add_child(ninja)
	ninjas.append(ninja)


# Sceglie (e prenota) un nascondiglio libero nella fila `row` (0 alberi, 1 cespugli, 2 muretto),
# preferendo quelli vicini a `from` ma con un po' di casualita'. Restituisce null se la fila e' piena.
func pick_hideout(row: int, from: Vector2, ninja: Ninja) -> Hideout:
	var free: Array = []
	for i in range(row * 3, row * 3 + 3):
		var h: Hideout = hideouts[i]
		if h.occupant == null or not is_instance_valid(h.occupant):
			free.append(h)
	if free.is_empty():
		return null
	free.sort_custom(func(a, b): return absf(a.position.x - from.x) < absf(b.position.x - from.x))
	# 60% il piu' vicino, altrimenti uno a caso: i percorsi non sono sempre prevedibili
	var h: Hideout = free[0] if randf() < 0.6 else free[randi() % free.size()]
	if ninja != null:
		h.occupant = ninja
	return h


func on_ninja_hit(n: Ninja, dir: Vector2 = Vector2.ZERO) -> void:
	n.die()
	combo += 1
	var points := 10 + 5 * mini(combo - 1, 10)
	score += points
	defeated_in_level += 1
	popups.append({"pos": n.hit_center() + Vector2(0, -70), "text": "+%d" % points, "t": 0.0, "combo": combo})
	# piu' alta la combo, piu' forte il colpo
	var power := 1.0 + minf(combo, 10) * 0.05
	Fx.hit(self, n.hit_center(), power, dir)
	add_shake(0.32 + minf(combo, 10) * 0.02)
	hit_stop(0.045 if combo < 5 else 0.07)
	update_hud()
	if combo >= 2:
		combo_label.scale = Vector2(1.5, 1.5)
		create_tween().tween_property(combo_label, "scale", Vector2.ONE, 0.3).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	if defeated_in_level >= ninjas_to_defeat:
		level_cleared()


# ------------------------- BOSS -------------------------

# Duello in prima persona col Jonin (vedi boss_duello.gd): copre il campo finche' non finisce
func start_boss() -> void:
	clear_field()
	state = State.BOSS
	msg_label.visible = false
	msg_panel.visible = false
	action_button.visible = false
	skip_button.visible = false
	chapter_button.visible = false
	chapter3_button.visible = false
	boss = BossDuello.new()
	boss.z_index = 80            # sopra al campo, sotto a particelle (90+) e cuori (120)
	boss.setup(level / BOSS_EVERY, demo)
	boss.damaged.connect(func(): _on_ninja_attacked(null))
	boss.scored.connect(func(pts: int, _p: Vector2):
		score += pts
		update_hud())
	boss.defeated.connect(func():
		score += BOSS_BONUS
		clear_field()
		level_cleared(true))
	add_child(boss)
	fade_in(0.4)
	add_shake(0.5)
	update_hud()


# Un ninja e' arrivato al guardiano (o uno shuriken del boss ti ha preso): perdi una vita
func _on_ninja_attacked(_n: Ninja) -> void:
	if state != State.PLAYING and state != State.BOSS:
		return
	combo = 0
	lives -= 1
	flash = 1.0
	add_shake(0.7)
	heart_anim[lives] = 0.0
	Fx.heart_break(self, heart_pos(lives))
	update_hud()
	if lives <= 0:
		game_over()


# ------------------------- INPUT -------------------------

func _unhandled_input(event: InputEvent) -> void:
	# Il touch viene convertito in click del mouse (vedi project.godot)
	if state == State.BOSS:
		if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
			boss.click(get_global_mouse_position())
		return
	if state != State.PLAYING or throw_cd > 0.0:
		return
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		throw_shuriken(get_global_mouse_position())


func throw_shuriken(target: Vector2) -> void:
	throw_cd = THROW_COOLDOWN
	throw_anim = THROW_ANIM
	var s := Shuriken.new()
	s.z_index = 100
	add_child(s)
	s.launch(LAUNCH_POINT + Vector2(0, -40), target, SHURIKEN_SPEED)
	shurikens.append(s)
	Fx.throw_puff(self, LAUNCH_POINT + Vector2(0, -40))


# ------------------------- HUD E SALVATAGGIO -------------------------

func update_hud() -> void:
	score_label.text = "Punti: %d" % score
	level_label.text = "Livello %d" % level
	combo_label.text = "COMBO x%d" % combo if combo >= 2 else ""


func load_high_score() -> void:
	var cfg := ConfigFile.new()
	if cfg.load("user://save.cfg") == OK:
		high_score = int(cfg.get_value("game", "high_score", 0))


func save_high_score() -> void:
	var cfg := ConfigFile.new()
	cfg.set_value("game", "high_score", high_score)
	cfg.save("user://save.cfg")


# ------------------------- DISEGNO -------------------------

func _draw() -> void:
	if state == State.MENU:
		# schermata del titolo: illustrazione del protagonista
		draw_rect(Rect2(0, 0, W, H), Color("#101030"))
		draw_texture_rect(hero_tex, Rect2(0, 0, W, H), false)
		return
	# Sfondo pixel art a livelli (180x320 px ingranditi x4)
	var full := Rect2(0, 0, W, H)
	draw_texture_rect(bg["sky"], full, false)
	# alone della luna (pulsa piano)
	var mr := 175.0 + sin(anim_time * 0.8) * 8.0
	draw_texture_rect(Fx.soft(), Rect2(MOON_POS - Vector2(mr, mr), Vector2(mr, mr) * 2.0), false, Color(1.0, 0.95, 0.8, 0.22))
	draw_texture_rect(bg["clouds"], Rect2(-cloud_x, 0, W, H), false)
	draw_texture_rect(bg["clouds"], Rect2(W - cloud_x, 0, W, H), false)
	draw_texture_rect(bg["mountains"], full, false)
	draw_texture_rect(bg["treeline"], full, false)
	draw_texture_rect(bg["ground"], full, false)
	# velo notturno sul prato: piu' fitto lontano, si dirada verso il muro illuminato
	for i in 24:
		var y := 330.0 + i * 28.0
		var a := 0.3 * (1.0 - float(i) / 24.0)
		draw_rect(Rect2(-40, y, W + 80, 28.0), Color(0.03, 0.05, 0.17, a))
	# Lampo rosso quando perdi una vita (i bordi rossi li disegna lo shader post.gdshader)
	if flash > 0.0:
		draw_rect(Rect2(-40, -40, W + 80, H + 80), Color(1, 0.1, 0.1, 0.06 * flash * Juice.flash_scale()))


# Sul camminamento, davanti ai merli (z 36): il guardiano
func _draw_front() -> void:
	if state == State.MENU:
		return
	# Giocatore (guardiano, visto da dietro)
	var p := LAUNCH_POINT
	front.draw_texture_rect(Fx.soft(), Rect2(p.x - 80, p.y + 26, 160, 40), false, Color(0, 0, 0.05, 0.4))
	if throw_anim > 0.0:
		Sprites.draw(front, "guard_throw", mini(THROW_FIRST + int((1.0 - throw_anim / THROW_ANIM) * (THROW_FRAMES - THROW_FIRST)), THROW_FRAMES - 1), p + Vector2(0, 48), GUARD_SCALE, false, Color.WHITE, 7.0)
	else:
		Sprites.draw(front, "guard_idle", 0, p + Vector2(0, 48), GUARD_SCALE, false, Color.WHITE, 7.0)


# Disegnato sopra a ninja e nascondigli: cuori e punti
func _draw_overlay() -> void:
	if state == State.MENU:
		return
	# Vite (cuori) in alto: quello appena perso/guadagnato si gonfia e trema
	for i in 5:
		if i < lives or i < 3 or heart_anim.has(i):
			var pos := heart_pos(i)
			var sc := 3.0
			if heart_anim.has(i):
				var k: float = heart_anim[i] / 0.6
				sc *= 1.0 + 0.6 * (1.0 - k) * (1.0 - k)
				pos += Vector2(randf_range(-4, 4), randf_range(-4, 4)) * (1.0 - k)
				pos.y += 7.0 * (sc - 3.0)   # cresce attorno al centro, non dal basso
			overlay.draw_texture_rect(Fx.soft(), Rect2(pos + Vector2(-26, -44), Vector2(52, 52)), false, Color(1, 0.2, 0.3, 0.25) if i < lives else Color(0, 0, 0, 0))
			Sprites.draw(overlay, "heart", 0 if i < lives else 1, pos, sc)
	# Popup punti: entrano grandi, salgono e svaniscono; il colore si scalda con la combo
	var font := ThemeDB.fallback_font
	for pp in popups:
		var t: float = pp["t"]
		var a: float = clampf((0.8 - t) / 0.3, 0.0, 1.0)
		var size := int(40.0 * (1.0 + 0.7 * maxf(0.0, 1.0 - t / 0.12)))
		var c: int = pp["combo"]
		var col := Color(1, 0.92, 0.35) if c < 4 else (Color(1, 0.6, 0.2) if c < 8 else Color(1, 0.3, 0.45))
		col.a = a
		var tw := font.get_string_size(pp["text"], HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
		var pos: Vector2 = pp["pos"] + Vector2(-tw * 0.5, -70.0 * t)
		overlay.draw_string_outline(font, pos, pp["text"], HORIZONTAL_ALIGNMENT_LEFT, -1, size, 10, Color(0.1, 0.02, 0.05, a))
		overlay.draw_string(font, pos, pp["text"], HORIZONTAL_ALIGNMENT_LEFT, -1, size, col)
