extends Node2D
# ---------------------------------------------------------------
#  CAPITOLO 3: IL VILLAGGIO
#  L'Erede sta ferma al centro della piazza. Gli scagnozzi dell'Ombra Rossa arrivano
#  dai 4 sentieri (alto, basso, sinistra, destra): quando entrano nel cerchio lampeggiano
#  di rosso (telegrafo) e poi attaccano. SWIPE verso un nemico = pugno o calcio.
#  - scagnozzo: 1 colpo; corazzato: 2 swipe di seguito; veloce: telegrafo corto;
#  - (il ninja lanciatore di shuriken e' stato tolto: il codice resta ma non nasce piu')
#  Il samurai alleato resta nascosto: si carica con 20 colpi a segno (barra sotto i cuori) e,
#  quando un nemico sta per colpire l'Erede, sbuca dal fumo e spazza tutti i nemici di quel lato.
#  Il giocatore puo' anche chiamarlo toccando la barra (o SPAZIO): taglia i nemici di tutti i lati.
#  Ondate numerate; dopo l'ondata 10 la scena finale, poi ondate senza fine.
#
#  Grafica: se in assets/capitolo3_villaggio/ ci sono i disegni (piazza.png, erede_*.png, scagnozzo*.png,
#  ninja_lanciatore.png, samurai_ally.png: strisce orizzontali da 3
#  fotogrammi) usa quelli; altrimenti segnaposto con gli sprite gia' esistenti.
#  Prove: -- --demo (gioca da solo), --ondata N (parte dall'ondata N), --perdi (la demo sbaglia),
#         --samurai (il samurai parte gia' carico), --corazzati / --veloci / --normali (nascono solo di quel tipo),
#         --sorpasso (a sinistra e in alto un corazzato e subito dietro un veloce che lo sorpassa)
# ---------------------------------------------------------------

const W := 720.0
const H := 1280.0
const C := Vector2(360.0, 720.0)        # piedi dell'Erede, centro della piazza
const R_RING := 125.0                   # cerchio di combattimento disegnato attorno all'Erede
# dove si fermano gli scagnozzi per colpire (alto, destra, basso, sinistra): a contatto con l'Erede
const MELEE_DIST := [78.0, 98.0, 88.0, 98.0]
const HIT_EARLY := 50.0                 # si puo' colpire anche un filo prima che entri nel cerchio
const QUEUE_GAP := 78.0                 # distanza tra nemici in fila sullo stesso sentiero
const PASS_SIDE := 30.0                 # di quanto si sposta di lato chi sorpassa un compagno piu' lento
const PASS_NEAR := 70.0                 # distanza lungo il sentiero sotto cui due che corrono si "toccano"
const SPR_K := 2.5                      # scala degli sprite dei ninja (46 px logici -> ~115 px)
const EREDE_H := 150.0                  # altezza del fotogramma dei disegni dell'Erede
const ENEMY_H := 120.0                  # altezza del fotogramma dei disegni degli scagnozzi
# attacco frontale del corazzato: nel fotogramma il corpo occupa 0.563 (sopra c'e' posto per la mazza alzata),
# nella corsa 0.94 -> si disegna piu' alto per avere il corpo della stessa grandezza
const ARMOR_ATK_FRONT_H := ENEMY_H * 0.94 / 0.563
# attacco frontale del veloce: striscia alla stessa scala della corsa frontale (alta 167), qui alta 210
const FAST_ATK_FRONT_H := ENEMY_H * 210.0 / 167.0
# attacco laterale del normale: altezza della striscia perche' il corpo sia grande come in scagnozzo.png
const GRUNT_ATK_SIDE_H := 124.4
# attacco frontale del normale: corpo grande come nella corsa frontale
const GRUNT_ATK_FRONT_H := 132.3
# attacco del corazzato di lato e di spalle (dal basso): corpo grande come in scagnozzo_corazzato.png
const ARMOR_ATK_SIDE_H := 157.7
const ARMOR_ATK_BACK_H := 171.8
# corsa laterale del corazzato (8 passi): corpo grande come in scagnozzo_corazzato.png
const ARMOR_RUN_SIDE_H := 118.6
# corsa laterale del veloce (8 passi, disegno dell'utente): corpo grande come in scagnozzo_veloce.png
const FAST_RUN_SIDE_H := 96.8
# attacco laterale del veloce (8 fotogrammi, disegno dell'utente): stessa scala della corsa laterale
const FAST_ATK_SIDE_H := 132.1
# corsa di spalle (chi sale dal basso): corpo grande come in scagnozzo_corazzato.png; ordine dei fotogrammi del foglio
const ARMOR_RUN_BACK_H := 123.5
const RUN_BACK_ORDER := [1, 2, 3, 4, 5, 6, 7]  # il fotogramma 0 del foglio e' da fermo: saltato
const MAX_HEARTS := 3
const FINALE_WAVE := 10
const SWIPE_MIN := 60.0
const TAP_SLOP := 30.0

enum Dir { UP, RIGHT, DOWN, LEFT }
const DIR_VEC := [Vector2.UP, Vector2.RIGHT, Vector2.DOWN, Vector2.LEFT]
const DIR_NAME := ["ALTO", "DESTRA", "BASSO", "SINISTRA"]
# distanza dal centro a cui nascono / a cui si ferma il lanciatore, per sentiero
const SPAWN_DIST := [780.0, 420.0, 620.0, 420.0]
const THROW_DIST := [450.0, 290.0, 400.0, 290.0]

enum Kind { GRUNT, ARMOR, FAST, THROWER }
const KIND_POINTS := [10, 20, 15, 25]
enum St { RUN, TELE, ATK, AIM, DEAD, FLEE }
enum State { INTRO, PLAYING, FINALE, GAME_OVER }

const CIVILIANS := ["Bambino_girandola_camminata", "Contadina_gerla_camminata",
		"Contadino_anziano_camminata", "Portatore_camminata"]

const INTRO_PAGES := [
	"Il samurai ha seguito le tracce fino a un piccolo villaggio di campagna. La discendente della stirpe reale e' li': una ragazza che vive con la sua famiglia tra i campi di riso.",
	"Ma l'Ombra Rossa l'ha trovata per prima. I suoi scagnozzi arrivano da ogni sentiero.\n\nL'Erede non ha armi: solo pugni e calci.",
	"SWIPE verso un nemico quando lampeggia di ROSSO.\nCorazzati: due swipe di seguito.\n\nIl SAMURAI veglia nascosto: dopo 20 colpi a segno, se un nemico sta per colpirti interviene lui.
Oppure TOCCA la sua barra (o SPAZIO): taglia tutti i nemici intorno a te.",
]

var state: State = State.INTRO
var story_page := 0
var clock := 0.0
var demo := false
var demo_fail := false
var test_sam := false
var test_armor := false
var test_fast := false
var test_grunt := false

var score := 0
var high_score := 0
var hearts := MAX_HEARTS
var combo := 0
var best_combo := 0
var wave := 0
var to_spawn := 0
var spawn_t := 0.0
var test_pass := false
var wave_pause := 0.0
var finale_done := false
var endless := false
var hurt_t := 0.0
var flash := 0.0
var gameover_t := -1.0

var enemies: Array = []
var shurikens: Array = []
var effects: Array = []

# Erede: animazione in corso
var anim := "idle"
var back_punch_b := false   # alterna le mani dei pugni visti di spalle
var anim_t := 0.0
var anim_dir := 0
var anim_dur := 0.2
var swipe_cd := 0.0

# samurai alleato
const SAM_CHARGE := 20                      # colpi a segno per caricarlo (non serve farli di fila)
const SAM_H := 175.0
var sam_ready := false
var sam_charge := 0
var choosing := false
var sam_strike_t := -1.0
var sam_strike_dir := 0
var sam_all := false                  # chiamato dal giocatore: taglia i nemici di tutti i lati
const SAM_BAR_TAP := Rect2(10, 168, 420, 46)   # zona da toccare per chiamare il samurai

# finale
var finale_t := 0.0

# input
var press_down := false
var press_pos := Vector2.ZERO
var swiped := false
var trail: Array = []

# demo
var demo_t := 0.0

# grafica
var tex3: Dictionary = {}       # disegni dell'utente in assets/capitolo3_villaggio (se ci sono)
var samurai_tex: Texture2D
var camera: ShakeCamera
var hud: CanvasLayer
var score_label: Label
var wave_label: Label
var combo_label: Label
var banner_label: Label
var msg_label: Label
var action_button: Button
var second_button: Button
var banner_timer := 0.0


func _ready() -> void:
	randomize()
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	for n in ["piazza", "erede_idle", "erede_punch_dx", "erede_punch_sx", "erede_kick", "erede_kick_volante", "erede_kick_dietro", "erede_punch_dietro", "erede_punch_dietro_b", "erede_hurt",
			"scagnozzo", "scagnozzo_corazzato", "scagnozzo_veloce", "ninja_lanciatore", "samurai_ally", "scagnozzo_corazzato_fronte", "scagnozzo_veloce_fronte", "scagnozzo_fronte", "scagnozzo_corazzato_attacco_fronte", "scagnozzo_veloce_attacco_fronte", "scagnozzo_attacco_laterale", "scagnozzo_attacco_fronte", "scagnozzo_corazzato_attacco_laterale", "scagnozzo_corazzato_attacco_dietro", "scagnozzo_corazzato_corsa_laterale", "scagnozzo_corazzato_corsa_dietro", "scagnozzo_veloce_corsa_laterale", "scagnozzo_veloce_attacco_laterale"]:
		var p := "res://assets/capitolo3_villaggio/%s.png" % n
		if ResourceLoader.exists(p):
			tex3[n] = load(p)
	samurai_tex = load("res://assets/comuni/Samurai_fronte.png")
	var args := OS.get_cmdline_user_args()
	demo = "--demo" in args
	demo_fail = "--perdi" in args
	test_sam = "--samurai" in args
	test_armor = "--corazzati" in args
	test_pass = "--sorpasso" in args
	test_fast = "--veloci" in args
	test_grunt = "--normali" in args
	load_high_score()
	camera = ShakeCamera.new()
	camera.position = Vector2(W, H) * 0.5
	camera.zoom = Vector2.ONE * 1.03
	add_child(camera)
	camera.make_current()
	build_ui()
	if demo:
		var start := 1
		var i := args.find("--ondata")
		if i >= 0 and i + 1 < args.size():
			start = maxi(int(args[i + 1]), 1)
		new_game(start)
	else:
		start_intro()


func _exit_tree() -> void:
	Juice.cancel()


# ------------------------- DIFFICOLTA' A ONDATE -------------------------

func wave_count() -> int:
	return mini(5 + 2 * wave, 40)

func spawn_interval() -> float:
	return maxf(1.75 - 0.11 * (wave - 1), 0.45)

func run_speed() -> float:
	return minf(150.0 + 14.0 * (wave - 1), 420.0)

func tele_time() -> float:
	return maxf(0.9 - 0.05 * (wave - 1), 0.32)

func pick_kind() -> int:
	if test_armor:
		return Kind.ARMOR
	if test_fast:
		return Kind.FAST
	if test_grunt:
		return Kind.GRUNT
	var r := randf()
	if wave >= 3 and r < minf(0.2 + 0.03 * (wave - 3), 0.35):
		return Kind.ARMOR
	r = randf()
	if wave >= 2 and r < minf(0.18 + 0.03 * (wave - 2), 0.35):
		return Kind.FAST
	return Kind.GRUNT


func count_kind(k: int) -> int:
	var n := 0
	for e in enemies:
		if e.kind == k and e.st != St.DEAD and e.st != St.FLEE:
			n += 1
	return n


# ------------------------- UI -------------------------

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


func make_button(text: String, pos: Vector2, size: Vector2, font_size: int) -> Button:
	var b := Button.new()
	b.text = text
	b.size = size
	b.position = pos
	b.add_theme_font_size_override("font_size", font_size)
	b.visible = false
	hud.add_child(b)
	return b


func build_ui() -> void:
	hud = CanvasLayer.new()
	add_child(hud)
	score_label = make_label(34, Vector2(24, 18), 330, HORIZONTAL_ALIGNMENT_LEFT)
	wave_label = make_label(34, Vector2(W - 354, 18), 330, HORIZONTAL_ALIGNMENT_RIGHT)
	combo_label = make_label(30, Vector2(W - 354, 62), 330, HORIZONTAL_ALIGNMENT_RIGHT)
	combo_label.add_theme_color_override("font_color", Color("#ffd24a"))
	banner_label = make_label(48, Vector2(40, 330), W - 80, HORIZONTAL_ALIGNMENT_CENTER)
	banner_label.size = Vector2(W - 80, 200)
	banner_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	banner_label.visible = false
	msg_label = make_label(36, Vector2(40, 200), W - 80, HORIZONTAL_ALIGNMENT_CENTER)
	msg_label.size = Vector2(W - 80, 540)
	msg_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	msg_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	msg_label.visible = false
	action_button = make_button("AVANTI", Vector2((W - 340) / 2.0, 780), Vector2(340, 110), 44)
	action_button.pressed.connect(_on_action)
	second_button = make_button("MENU", Vector2((W - 240) / 2.0, 920), Vector2(240, 80), 32)
	second_button.pressed.connect(_on_second)


func show_msg(text: String, font_size: int = 36) -> void:
	msg_label.text = text
	msg_label.add_theme_font_size_override("font_size", font_size)
	msg_label.visible = true


func show_banner(text: String, time: float = 2.2) -> void:
	banner_label.text = text
	banner_label.visible = true
	banner_timer = time


func update_hud() -> void:
	score_label.text = "Punti: %d" % score
	wave_label.text = "Ondata %d" % wave if wave > 0 else ""
	combo_label.text = "COMBO %d  x%d" % [combo, mult()] if combo >= 2 else ""


func mult() -> int:
	return 1 + combo / 10


# ------------------------- STATI -------------------------

func start_intro() -> void:
	state = State.INTRO
	story_page = 0
	show_story_page()
	update_hud()


func show_story_page() -> void:
	var text: String = INTRO_PAGES[story_page]
	if story_page == 0:
		text = "CAPITOLO 3: IL VILLAGGIO\n\n" + text
	show_msg(text, 32)
	var last := story_page == INTRO_PAGES.size() - 1
	action_button.text = "COMBATTI!" if last else "AVANTI"
	action_button.visible = true
	second_button.text = "SALTA" if not last else "MENU"
	second_button.visible = true


func _on_action() -> void:
	match state:
		State.INTRO:
			story_page += 1
			if story_page >= INTRO_PAGES.size():
				new_game(1)
			else:
				show_story_page()
		State.FINALE:
			# continua con le ondate senza fine
			endless = true
			state = State.PLAYING
			hide_buttons()
			wave_pause = 0.01
		_:
			new_game(1)


func _on_second() -> void:
	if state == State.INTRO and story_page < INTRO_PAGES.size() - 1:
		new_game(1)
	else:
		get_tree().change_scene_to_file("res://main.tscn")


func hide_buttons() -> void:
	msg_label.visible = false
	action_button.visible = false
	second_button.visible = false


func new_game(start_wave_n: int) -> void:
	score = 0
	hearts = MAX_HEARTS
	combo = 0
	best_combo = 0
	enemies.clear()
	shurikens.clear()
	effects.clear()
	sam_ready = test_sam
	sam_charge = 0
	choosing = false
	sam_strike_t = -1.0
	hurt_t = 0.0
	gameover_t = -1.0
	finale_done = start_wave_n > FINALE_WAVE
	endless = finale_done
	anim = "idle"
	state = State.PLAYING
	hide_buttons()
	start_wave(start_wave_n)


func start_wave(n: int) -> void:
	wave = n
	to_spawn = wave_count()
	if test_pass:
		to_spawn = 0
		for d in [Dir.LEFT, Dir.UP]:
			spawn_enemy(d, Kind.ARMOR)
		get_tree().create_timer(0.5).timeout.connect(func():
			for d in [Dir.LEFT, Dir.UP]:
				spawn_enemy(d, Kind.FAST))
	spawn_t = 1.6
	wave_pause = 0.0
	show_banner("ONDATA %d" % wave)
	update_hud()


func wave_cleared() -> bool:
	if to_spawn > 0 or not shurikens.is_empty():
		return false
	for e in enemies:
		if e.st != St.DEAD and e.st != St.FLEE:
			return false
	return true


func game_over() -> void:
	state = State.GAME_OVER
	choosing = false
	if score > high_score:
		high_score = score
		save_high_score()
	show_msg("Il villaggio e' caduto...\nL'Ombra Rossa ha preso l'Erede.\n\nPunteggio: %d\nOndata: %d\nCombo migliore: %d\nRecord: %d" % [score, wave, best_combo, high_score], 34)
	action_button.text = "RIPROVA"
	action_button.visible = true
	second_button.text = "MENU"
	second_button.visible = true


func start_finale() -> void:
	state = State.FINALE
	finale_t = 0.0
	finale_done = true
	choosing = false
	Fx.celebrate(self, C + Vector2(0, -80), 50)
	show_banner("Il villaggio e' salvo!", 3.0)


# ------------------------- CICLO -------------------------

func _process(delta: float) -> void:
	clock += delta
	flash = maxf(flash - delta * 2.5, 0.0)
	hurt_t = maxf(hurt_t - delta, 0.0)
	swipe_cd = maxf(swipe_cd - delta, 0.0)
	if banner_timer > 0.0:
		banner_timer -= delta
		if banner_timer <= 0.0:
			banner_label.visible = false
	anim_t += delta
	if anim != "idle" and anim_t >= anim_dur:
		anim = "idle"
	for tr in trail:
		tr.t += delta
	trail = trail.filter(func(tr): return tr.t < 0.18)
	update_effects(delta)
	match state:
		State.PLAYING:
			update_playing(delta)
		State.FINALE:
			update_finale(delta)
	queue_redraw()


func update_playing(delta: float) -> void:
	if gameover_t >= 0.0:
		gameover_t += delta
		if gameover_t > 0.9:
			gameover_t = -1.0
			game_over()
		return
	# scelta del lato del samurai: il tempo rallenta
	var dt := delta * (0.2 if choosing else 1.0)
	if demo:
		demo_ai(delta)
	if sam_strike_t >= 0.0:
		update_sam_strike(delta)

	if wave_pause > 0.0:
		wave_pause -= delta
		if wave_pause <= 0.0:
			start_wave(wave + 1)
	else:
		spawn_t -= dt
		if to_spawn > 0 and spawn_t <= 0.0:
			spawn_group()
			spawn_t = spawn_interval() * randf_range(0.8, 1.2)

	update_enemies(dt)
	update_shurikens(dt)

	if wave_pause <= 0.0 and wave_cleared() and gameover_t < 0.0 and sam_strike_t < 0.0:
		if wave == FINALE_WAVE and not finale_done:
			start_finale()
		else:
			wave_pause = 2.4
			show_banner("Ondata %d superata!" % wave, 1.8)
			Fx.celebrate(self, C + Vector2(0, -60), 24)
	update_hud()


# ------------------------- NEMICI -------------------------

func spawn_group() -> void:
	var n := 1
	if wave >= 7 and to_spawn >= 2 and randf() < minf(0.3 + 0.03 * (wave - 7), 0.5):
		n = 2      # attacco da due lati insieme
	var dirs := [0, 1, 2, 3]
	dirs.shuffle()
	var used := 0
	for d in dirs:
		if used >= n:
			break
		if lane_count(d) >= 3:
			continue
		spawn_enemy(d, pick_kind())
		used += 1
		to_spawn -= 1


func lane_count(d: int) -> int:
	var n := 0
	for e in enemies:
		if e.dir == d and e.st != St.DEAD and e.st != St.FLEE:
			n += 1
	return n


func spawn_enemy(d: int, k: int) -> void:
	var sp := run_speed()
	var tl := tele_time()
	if k == Kind.FAST:
		sp *= 1.7
		tl *= 0.6
	elif k == Kind.ARMOR:
		sp *= 0.8
	enemies.append({"kind": k, "dir": d, "dist": SPAWN_DIST[d], "st": St.RUN, "t": 0.0,
			"hp": 2 if k == Kind.ARMOR else 1, "speed": sp, "tele": tl, "anim": randf() * 6.0,
			"throw_t": 1.0, "winding": false, "throw_anim": 0.0, "flip": randf() < 0.5, "side": 0.0})


func enemy_pos(e) -> Vector2:
	var v: Vector2 = DIR_VEC[e.dir]
	# side: spostamento di lato mentre sorpassa (perpendicolare al sentiero)
	return C + v * float(e.dist) + Vector2(-v.y, v.x) * float(e.side)


func update_enemies(dt: float) -> void:
	var keep: Array = []
	for e in enemies:
		e.t += dt
		e.anim += dt
		e.throw_anim = maxf(float(e.throw_anim) - dt, 0.0)
		match e.st:
			St.RUN:
				var limit: float = THROW_DIST[e.dir] if e.kind == Kind.THROWER else MELEE_DIST[e.dir]
				# si mette in fila solo dietro a chi si e' gia' fermato davanti all'Erede (carica / colpisce):
				# chi corre piu' veloce puo' sorpassare un compagno che corre, scartando di lato
				var side_goal := 0.0
				for o in enemies:
					if o == e or o.dir != e.dir or o.st == St.DEAD or o.st == St.FLEE:
						continue
					if o.st != St.RUN and o.kind != Kind.THROWER and o.dist < e.dist:
						limit = maxf(limit, float(o.dist) + QUEUE_GAP)
					elif o.st == St.RUN and absf(float(o.dist) - float(e.dist)) < PASS_NEAR and float(e.speed) > float(o.speed):
						side_goal = PASS_SIDE * (-1.0 if e.flip else 1.0)
				# minf: se era gia' piu' avanti della fila (stava sorpassando) non torna indietro di colpo
				e.dist = maxf(float(e.dist) - float(e.speed) * dt, minf(limit, float(e.dist)))
				e.side = move_toward(float(e.side), side_goal, 160.0 * dt)
				if e.kind == Kind.THROWER:
					if e.dist <= THROW_DIST[e.dir] + 0.5:
						e.st = St.AIM
						e.t = 0.0
						e.throw_t = 0.6
				elif e.dist <= float(MELEE_DIST[e.dir]) + 0.5:
					e.st = St.TELE
					e.t = 0.0
					Fx.ring(self, enemy_pos(e) + Vector2(0, -50), Color(1, 0.25, 0.2), 20.0, 70.0, 0.25, 6.0)
			St.TELE:
				e.side = move_toward(float(e.side), 0.0, 200.0 * dt)
				if e.t >= e.tele:
					e.st = St.ATK
					e.t = 0.0
			St.ATK:
				if e.t >= 0.2 and not sam_save(e.dir):
					lose_heart(enemy_pos(e) + Vector2(0, -60), "Colpita!")
					e.st = St.FLEE
					e.t = 0.0
			St.AIM:
				# il lanciatore si carica (lampeggia) e lancia
				e.throw_t -= dt
				e.winding = e.throw_t < 0.45
				if e.throw_t <= 0.0:
					shurikens.append({"dir": e.dir, "dist": float(e.dist) - 30.0, "speed": minf(300.0 + 12.0 * wave, 520.0),
							"back": false, "from": e, "spin": 0.0})
					e.throw_t = maxf(2.6 - 0.1 * (wave - 5), 1.4)
					e.winding = false
					e.throw_anim = 0.25
					Fx.throw_puff(self, enemy_pos(e) + Vector2(0, -60))
			St.DEAD:
				e.dist = float(e.dist) + 260.0 * dt * maxf(1.0 - e.t * 2.0, 0.0)
				if e.t >= 0.6:
					continue
			St.FLEE:
				e.dist = float(e.dist) + 420.0 * dt
				if e.t >= 0.5:
					continue
		keep.append(e)
	enemies = keep


func update_shurikens(dt: float) -> void:
	var keep: Array = []
	for s in shurikens:
		s.spin += dt
		if s.back:
			s.dist = float(s.dist) + float(s.speed) * 1.8 * dt
			var th = s.from
			if th != null and th.st == St.AIM and s.dist >= float(th.dist) - 10.0:
				kill_enemy(th, "Rimandato!")
				continue
			if s.dist > 900.0:
				continue
		else:
			s.dist = float(s.dist) - float(s.speed) * dt
			if s.dist <= 45.0:
				lose_heart(C + Vector2(0, -70), "Shuriken!")
				continue
		keep.append(s)
	shurikens = keep


func kill_enemy(e, text: String = "") -> void:
	e.st = St.DEAD
	e.t = 0.0
	combo += 1
	best_combo = maxi(best_combo, combo)
	var pts: int = KIND_POINTS[e.kind] * mult()
	score += pts
	var p := enemy_pos(e) + Vector2(0, -60)
	Fx.hit(self, p, 1.0, DIR_VEC[e.dir])
	add_text(p + Vector2(-30, -50), ("%s +%d" % [text, pts]) if text != "" else "+%d" % pts, Color(1, 0.9, 0.3))
	check_combo()


# ogni colpo a segno carica il samurai (durante il suo fendente no)
func check_combo() -> void:
	if sam_ready or sam_strike_t >= 0.0:
		return
	sam_charge += 1
	if sam_charge >= SAM_CHARGE:
		sam_ready = true
		Fx.celebrate(self, Vector2(100, 200), 20)
		show_banner("Il samurai veglia su di te!", 1.6)


func lose_heart(at: Vector2, text: String) -> void:
	if hurt_t > 0.0 or state != State.PLAYING or gameover_t >= 0.0:
		return
	hearts -= 1
	combo = 0
	hurt_t = 0.6
	flash = 1.0
	set_anim("hurt", anim_dir, 0.45)
	camera.add_trauma(0.65)
	Juice.hit_stop(0.07)
	Fx.heart_break(self, Vector2(44 + hearts * 52, 128))
	add_text(at + Vector2(-50, -30), text, Color(1, 0.35, 0.35))
	if hearts <= 0:
		gameover_t = 0.0


# ------------------------- COLPI DELL'EREDE -------------------------

func set_anim(a: String, d: int, dur: float) -> void:
	anim = a
	anim_dir = d
	anim_t = 0.0
	anim_dur = dur


# Swipe in direzione d: colpisce la cosa piu' vicina su quel lato (nemico o shuriken)
func strike(d: int) -> void:
	if swipe_cd > 0.0 or hurt_t > 0.35:
		return
	swipe_cd = 0.12
	var best = null
	var best_d := INF
	var best_type := ""
	for e in enemies:
		if e.dir != d or e.kind == Kind.THROWER:
			continue
		var ok: bool = e.st == St.TELE or (e.st == St.ATK and e.t < 0.07) or (e.st == St.RUN and e.dist <= float(MELEE_DIST[e.dir]) + HIT_EARLY)
		if ok and e.dist < best_d:
			best = e
			best_d = e.dist
			best_type = "enemy"
	for s in shurikens:
		if s.dir == d and not s.back and s.dist < 420.0 and s.dist < best_d:
			best = s
			best_d = s.dist
			best_type = "shuriken"
	# in basso calcio volante; ai lati e in alto (di spalle) pugni, calcio se e' ancora un po' lontano (o ogni tanto)
	var reach := best_d if best != null else 0.0
	var far := reach > float(MELEE_DIST[d]) + 25.0 or randf() < 0.3
	if d == Dir.UP and not far and tex3.has("erede_punch_dietro"):
		# pugni visti di spalle, alternando le mani
		back_punch_b = not back_punch_b
		set_anim("punch_dietro_b" if back_punch_b and tex3.has("erede_punch_dietro_b") else "punch_dietro", d, 0.2)
	elif d == Dir.UP or d == Dir.DOWN or far:
		set_anim("kick", d, 0.36 if d == Dir.UP and tex3.has("erede_kick_dietro") else 0.24)
	else:
		set_anim("punch_dx" if randf() < 0.5 else "punch_sx", d, 0.2)
	var dv: Vector2 = DIR_VEC[d]
	match best_type:
		"enemy":
			camera.add_trauma(0.22)
			Juice.hit_stop(0.035)
			if best.kind == Kind.ARMOR and best.hp > 1:
				# corazza incrinata: serve subito un secondo colpo
				best.hp -= 1
				best.st = St.TELE
				best.t = maxf(float(best.tele) - 0.55, 0.0)
				best.dist = float(best.dist) + 18.0
				combo += 1
				best_combo = maxi(best_combo, combo)
				Fx.hit(self, enemy_pos(best) + Vector2(0, -60), 0.7, dv)
				Fx.ring(self, enemy_pos(best) + Vector2(0, -60), Color(0.8, 0.9, 1.0), 10.0, 60.0, 0.2, 8.0)
				add_text(enemy_pos(best) + Vector2(-40, -150), "Ancora!", Color(0.8, 0.9, 1.0))
				check_combo()
			else:
				kill_enemy(best)
		"shuriken":
			best.back = true
			combo += 1
			best_combo = maxi(best_combo, combo)
			var sp := C + dv * float(best.dist) + Vector2(0, -60)
			Fx.hit(self, sp, 0.6, dv)
			add_text(sp + Vector2(-40, -40), "Deviato!", Color(0.7, 0.95, 1.0))
			check_combo()
		_:
			pass


# ------------------------- SAMURAI ALLEATO -------------------------

# Un nemico sta per colpire dal lato d: se il samurai e' carico interviene lui (niente cuore perso)
func sam_save(d: int) -> bool:
	if not sam_ready or sam_strike_t >= 0.0 or state != State.PLAYING or gameover_t >= 0.0:
		return false
	sam_strike(d)
	return true


# Il giocatore chiama il samurai (tocco sulla barra o spazio): taglia tutti i nemici intorno all'Erede
func sam_call() -> void:
	if not sam_ready or sam_strike_t >= 0.0 or state != State.PLAYING or gameover_t >= 0.0:
		return
	choosing = false
	sam_strike_t = 0.0
	sam_all = true
	Fx.throw_puff(self, sam_draw_pos() + Vector2(0, -80))
	Fx.ring(self, C + Vector2(0, -60), Color(1, 0.9, 0.5), 30.0, 260.0, 0.4, 10.0)
	camera.add_trauma(0.9)
	Juice.hit_stop(0.1)
	for d in 4:
		var dv: Vector2 = DIR_VEC[d]
		Fx.slash(self, C + dv * 140.0 + Vector2(0, -60), dv.orthogonal(), 1.6, 2.2)
	for e in enemies:
		if e.st != St.DEAD and e.st != St.FLEE:
			kill_enemy(e, "Samurai!")
	shurikens.clear()
	add_text(C + Vector2(-60, -230), "Il samurai!", Color(1, 0.9, 0.4))
	sam_ready = false
	sam_charge = 0


func sam_strike(d: int) -> void:
	choosing = false
	sam_strike_t = 0.0
	sam_strike_dir = d
	sam_all = false
	var dv: Vector2 = DIR_VEC[d]
	# sbuca dal fumo e spazza subito tutti i nemici di quel lato
	Fx.throw_puff(self, sam_draw_pos() + Vector2(0, -80))
	Fx.ring(self, sam_draw_pos() + Vector2(0, -80), Color(1, 0.9, 0.5), 20.0, 120.0, 0.3, 8.0)
	camera.add_trauma(0.7)
	Juice.hit_stop(0.08)
	Fx.slash(self, C + dv * 140.0 + Vector2(0, -60), dv.orthogonal(), 1.6, 2.2)
	for e in enemies:
		if e.dir == d and e.st != St.DEAD and e.st != St.FLEE:
			kill_enemy(e, "Samurai!")
	shurikens = shurikens.filter(func(s): return s.dir != d)
	add_text(C + Vector2(-60, -230), "Il samurai!", Color(1, 0.9, 0.4))
	# poi si ricarica da zero
	sam_ready = false
	sam_charge = 0


func update_sam_strike(delta: float) -> void:
	var before := sam_strike_t
	sam_strike_t += delta
	if before < 0.55 and sam_strike_t >= 0.55:
		Fx.throw_puff(self, sam_draw_pos() + Vector2(0, -80))   # sparisce di nuovo nel fumo
	if sam_strike_t >= 0.7:
		sam_strike_t = -1.0


# dove compare il samurai: accanto all'Erede, dal lato dell'attacco
func sam_draw_pos() -> Vector2:
	if sam_all:
		return C + Vector2(95, 10)
	var dv: Vector2 = DIR_VEC[sam_strike_dir]
	if sam_strike_dir == Dir.UP or sam_strike_dir == Dir.DOWN:
		return C + Vector2(95, dv.y * 40.0 + 10.0)
	return C + Vector2(dv.x * 60.0, 30.0)


static func ease_out(x: float) -> float:
	return 1.0 - pow(1.0 - clampf(x, 0.0, 1.0), 3.0)


# ------------------------- FINALE -------------------------

func update_finale(delta: float) -> void:
	finale_t += delta
	if finale_t < 0.5:
		return
	if finale_t >= 2.2 and finale_t - delta < 2.2:
		show_banner("La famiglia saluta l'Erede...", 3.0)
	if finale_t >= 5.4 and finale_t - delta < 5.4:
		show_banner("...che parte con il samurai verso il Guardiano.", 3.0)
	if finale_t >= 8.6 and finale_t - delta < 8.6:
		banner_label.visible = false
		if score > high_score:
			high_score = score
			save_high_score()
		show_msg("FINE DEL CAPITOLO 3\n\nL'Erede e il samurai sono in cammino verso il castello.\n\nPunteggio: %d\nRecord: %d\n\nGli scagnozzi pero' non si arrendono: continua a difendere il villaggio per battere il record!" % [score, high_score], 30)
		action_button.text = "CONTINUA"
		action_button.visible = true
		second_button.text = "MENU"
		second_button.visible = true


# Posizioni nella scena finale
func finale_family_pos(i: int) -> Vector2:
	# salgono dal sentiero in basso e si fermano nella piazza (ai lati ci sono le case)
	var target := C + Vector2(-90.0 + i * 60.0, 150.0 + (i % 2) * 20.0)
	var k := ease_out((finale_t - 0.5 - i * 0.25) / 1.6)
	return Vector2(C.x - 20.0 + i * 20.0, H + 80.0).lerp(target, k)


func finale_hero_pos() -> Vector2:
	var k := clampf((finale_t - 5.4) / 3.0, 0.0, 1.0)
	return C.lerp(Vector2(C.x - 30, -80), k * k)


func finale_sam_pos() -> Vector2:
	var near := C + Vector2(95, 10)
	var k1 := ease_out((finale_t - 0.6) / 1.5)
	var p := Vector2(W + 90.0, C.y - 10.0).lerp(near, k1)   # arriva dal sentiero a destra
	var k2 := clampf((finale_t - 5.6) / 3.0, 0.0, 1.0)
	return p.lerp(Vector2(C.x + 60, -80), k2 * k2)


# ------------------------- INPUT -------------------------

func _input(event: InputEvent) -> void:
	if state != State.PLAYING or gameover_t >= 0.0:
		return
	if event is InputEventKey and event.pressed and not event.echo:
		var kc: int = event.keycode
		var d := -1
		if kc == KEY_UP or kc == KEY_W:
			d = Dir.UP
		elif kc == KEY_RIGHT or kc == KEY_D:
			d = Dir.RIGHT
		elif kc == KEY_DOWN or kc == KEY_S:
			d = Dir.DOWN
		elif kc == KEY_LEFT or kc == KEY_A:
			d = Dir.LEFT
		if d >= 0:
			on_swipe(d)
		elif kc == KEY_SPACE:
			sam_call()
		return
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		if event.pressed:
			if sam_ready and SAM_BAR_TAP.has_point(get_global_mouse_position()):
				sam_call()
				return
			press_down = true
			swiped = false
			press_pos = get_global_mouse_position()
			trail.clear()
			trail.append({"p": press_pos, "t": 0.0})
		else:
			if press_down and not swiped and get_global_mouse_position().distance_to(press_pos) < TAP_SLOP:
				on_tap(press_pos)
			press_down = false
	elif event is InputEventMouseMotion and press_down:
		var p := get_global_mouse_position()
		trail.append({"p": p, "t": 0.0})
		if not swiped and p.distance_to(press_pos) > SWIPE_MIN:
			swiped = true
			var v := p - press_pos
			var d: int
			if absf(v.x) > absf(v.y):
				d = Dir.RIGHT if v.x > 0.0 else Dir.LEFT
			else:
				d = Dir.DOWN if v.y > 0.0 else Dir.UP
			on_swipe(d)


func on_swipe(d: int) -> void:
	strike(d)


func on_tap(_p: Vector2) -> void:
	pass      # il samurai si chiama toccando la sua barra (vedi _input)


# ------------------------- DEMO -------------------------

func demo_ai(delta: float) -> void:
	demo_t -= delta
	if demo_t > 0.0:
		return
	for s in shurikens:
		if not s.back and s.dist < 260.0:
			on_swipe(s.dir)
			demo_t = 0.15
			return
	var target = null
	for e in enemies:
		if e.st == St.TELE and e.kind != Kind.THROWER:
			if target == null or e.t / e.tele > target.t / target.tele:
				target = e
	if target != null and target.t > target.tele * (0.9 if demo_fail else 0.35):
		on_swipe(target.dir)
		demo_t = 0.12 if target.kind == Kind.ARMOR else randf_range(0.12, 0.3)


# ------------------------- EFFETTI -------------------------

func add_text(pos: Vector2, text: String, col: Color) -> void:
	effects.append({"pos": pos, "text": text, "col": col, "t": 0.0})


func update_effects(delta: float) -> void:
	for f in effects:
		f.t += delta
	effects = effects.filter(func(f): return f.t < 0.9)


# ------------------------- RECORD -------------------------

func load_high_score() -> void:
	var cfg := ConfigFile.new()
	if cfg.load("user://save.cfg") == OK:
		high_score = int(cfg.get_value("game", "high_score_villaggio", 0))


func save_high_score() -> void:
	var cfg := ConfigFile.new()
	cfg.load("user://save.cfg")   # mantiene i record degli altri capitoli
	cfg.set_value("game", "high_score_villaggio", high_score)
	cfg.save("user://save.cfg")


# ------------------------- DISEGNO -------------------------

const INK := Color(0.1, 0.08, 0.1)

func _draw() -> void:
	draw_background()
	draw_ring()
	# tutto cio' che sta in piedi nella piazza, dal fondo al davanti
	var items: Array = []
	if state == State.FINALE:
		for i in 3:
			items.append({"y": finale_family_pos(i).y, "f": "family", "i": i})
		items.append({"y": finale_hero_pos().y, "f": "hero"})
		items.append({"y": finale_sam_pos().y, "f": "sam"})
	else:
		items.append({"y": C.y, "f": "hero"})
		if sam_strike_t >= 0.0:
			items.append({"y": sam_draw_pos().y, "f": "sam"})
		for e in enemies:
			items.append({"y": enemy_pos(e).y, "f": "enemy", "e": e})
	items.sort_custom(func(a, b): return a.y < b.y)
	for it in items:
		match it.f:
			"hero":
				draw_erede(finale_hero_pos() if state == State.FINALE else C)
			"sam":
				draw_samurai(finale_sam_pos() if state == State.FINALE else sam_draw_pos())
			"enemy":
				draw_enemy(it.e)
			"family":
				var fp: Vector2 = finale_family_pos(it.i)
				var walking: bool = finale_t < 0.5 + it.i * 0.25 + 1.6
				var fr: int = int(clock * 10.0) if walking else 0
				var wave_hop: float = 0.0 if walking else absf(sin(clock * 6.0 + it.i)) * 10.0
				Sprites.draw(self, CIVILIANS[[1, 2, 0][it.i]], fr, fp - Vector2(0, wave_hop), SPR_K)
	for s in shurikens:
		var sp := C + (DIR_VEC[s.dir] as Vector2) * float(s.dist) + Vector2(0, -60)
		Sprites.draw(self, "shuriken", int(s.spin * 24.0), sp, 2.4, false, Color(1, 0.8, 0.8) if s.back else Color.WHITE, 0.0, true)
	draw_trail()
	draw_choose_overlay()
	draw_texts()
	draw_hud()
	if flash > 0.0:
		draw_rect(Rect2(-40, -40, W + 80, H + 80), Color(0.9, 0.1, 0.1, 0.28 * flash * Juice.flash_scale()))


# Segnaposto della piazza (finche' non c'e' assets/capitolo3_villaggio/piazza.png): prato, campi, sentieri,
# piazza di terra battuta, case di legno e un pozzo.
func draw_background() -> void:
	if tex3.has("piazza"):
		draw_texture_rect(tex3["piazza"], Rect2(0, 0, W, H), false)
		return
	draw_rect(Rect2(-40, -40, W + 80, H + 80), Color("#9dbd62"))
	# campi di riso a strisce
	for f in [Rect2(-20, 150, 230, 210), Rect2(510, 160, 240, 200), Rect2(-20, 1150, 250, 160)]:
		draw_rect(f, Color("#7fa84a"))
		var r: Rect2 = f
		var y := r.position.y + 14.0
		while y < r.end.y:
			draw_line(Vector2(r.position.x, y), Vector2(r.end.x, y), Color("#6a9440"), 5.0)
			y += 22.0
	# sentieri verso i 4 lati
	var path := Color("#d9b582")
	draw_rect(Rect2(C.x - 62, -40, 124, C.y), path)
	draw_rect(Rect2(C.x - 62, C.y, 124, H), path)
	draw_rect(Rect2(-40, C.y - 52, C.x, 104), path)
	draw_rect(Rect2(C.x, C.y - 52, W, 104), path)
	# piazza
	draw_circle(C + Vector2(0, -20), 300.0, Color("#c9a26c"))
	draw_circle(C + Vector2(0, -20), 290.0, Color("#e2c493"))
	for i in 40:
		var a := i * 2.399
		var rr := 40.0 + fmod(i * 97.0, 240.0)
		draw_circle(C + Vector2(0, -20) + Vector2.from_angle(a) * rr, 3.0 + fmod(i * 1.7, 3.0), Color("#cfae7c"))
	# case
	draw_house(Vector2(120, 470), 1.0)
	draw_house(Vector2(610, 470), 1.0)
	draw_house(Vector2(110, 1110), 1.1)
	# pozzo
	draw_well(Vector2(585, 1215))
	# alberelli
	for tp in [Vector2(40, 600), Vector2(690, 640), Vector2(250, 1250), Vector2(470, 160)]:
		draw_circle(tp + Vector2(0, -30), 34.0, INK)
		draw_circle(tp + Vector2(0, -30), 30.0, Color("#5f8f3a"))
		draw_circle(tp + Vector2(-8, -40), 14.0, Color("#78a84a"))


func draw_house(base: Vector2, k: float) -> void:
	var w := 170.0 * k
	var h := 90.0 * k
	draw_rect(Rect2(base.x - w * 0.5 - 4, base.y - h - 4, w + 8, h + 8), INK)
	draw_rect(Rect2(base.x - w * 0.5, base.y - h, w, h), Color("#9a6a40"))
	for i in 3:
		draw_rect(Rect2(base.x - w * 0.5 + 14 + i * 52 * k, base.y - h + 20, 36 * k, 40 * k), Color("#f3e8c8"))
		draw_line(Vector2(base.x - w * 0.5 + 32 * k + i * 52 * k, base.y - h + 20), Vector2(base.x - w * 0.5 + 32 * k + i * 52 * k, base.y - h + 20 + 40 * k), Color("#9a6a40"), 3.0)
	var roof := PackedVector2Array([Vector2(base.x - w * 0.7, base.y - h + 6), Vector2(base.x - w * 0.35, base.y - h - 70 * k),
			Vector2(base.x + w * 0.35, base.y - h - 70 * k), Vector2(base.x + w * 0.7, base.y - h + 6)])
	draw_colored_polygon(roof, Color("#a8874a"))
	draw_polyline(roof + PackedVector2Array([roof[0]]), INK, 4.0)
	for i in 6:
		var x := base.x - w * 0.55 + i * w * 0.22
		draw_line(Vector2(x, base.y - h + 2), Vector2(x + 18 * k, base.y - h - 60 * k), Color("#8c6f3a"), 2.0)


func draw_well(p: Vector2) -> void:
	draw_circle(p, 46.0, INK)
	draw_circle(p, 42.0, Color("#9b9b94"))
	draw_circle(p, 28.0, Color("#2c3a44"))
	draw_line(p + Vector2(-44, 0), p + Vector2(-44, -80), INK, 8.0)
	draw_line(p + Vector2(44, 0), p + Vector2(44, -80), INK, 8.0)
	draw_line(p + Vector2(-56, -80), p + Vector2(56, -80), Color("#7a5232"), 10.0)


func draw_ring() -> void:
	if state == State.INTRO:
		return
	var danger := false
	for e in enemies:
		if e.st == St.TELE:
			danger = true
	var col := Color(1, 0.3, 0.25, 0.55 + 0.25 * sin(clock * 18.0)) if danger else Color(1, 1, 1, 0.35)
	var n := 48
	for i in n:
		if i % 2 == 0:
			var a0 := TAU * i / n
			var a1 := TAU * (i + 1) / n
			draw_line(C + Vector2.from_angle(a0) * R_RING + Vector2(0, -20), C + Vector2.from_angle(a1) * R_RING + Vector2(0, -20), col, 4.0)


func shadow(p: Vector2, w: float) -> void:
	draw_set_transform(p, 0.0, Vector2(1.0, 0.32))
	draw_circle(Vector2.ZERO, w, Color(0, 0, 0, 0.22))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


# Erede: segnaposto disegnato da codice (ragazza in kimono rosso con lo chignon),
# finche' non ci sono i disegni assets/capitolo3_villaggio/erede_*.png
func draw_erede(f: Vector2) -> void:
	shadow(f, 34.0)
	var k := clampf(anim_t / anim_dur, 0.0, 1.0)
	var ext := sin(PI * minf(k * 1.3, 1.0))       # quanto e' disteso il colpo (0..1..0)
	var dv: Vector2 = DIR_VEC[anim_dir]
	var hurt := anim == "hurt"
	var tint := Color(1, 0.55, 0.55) if hurt and int(anim_t * 20.0) % 2 == 0 else Color.WHITE
	var tex_name := "erede_" + anim
	if anim == "kick" and (anim_dir == Dir.UP or anim_dir == Dir.DOWN) and tex3.has("erede_kick_volante"):
		tex_name = "erede_kick_volante"
		if anim_dir == Dir.UP and tex3.has("erede_kick_dietro"):
			tex_name = "erede_kick_dietro"     # verso l'alto si vede di spalle: tutti gli 8 fotogrammi
	if tex3.has(tex_name) or tex3.has("erede_idle"):
		var nm := tex_name if tex3.has(tex_name) else "erede_idle"
		var n := 8 if nm == "erede_kick_dietro" else 3
		draw_strip(nm, int(k * (n - 0.01)) if anim != "idle" else int(clock * 4.0), f, EREDE_H, anim_dir == Dir.LEFT, tint, 0.0, n)
		return
	var breathe := sin(clock * 3.0) * 1.5
	var lean := dv * 10.0 * ext if not hurt else -dv * 8.0
	var skin := Color("#f2c9a0") * tint
	var kimono := Color("#c8475a") * tint
	var dark := Color("#2b2540") * tint
	# gambe
	var hip := f + Vector2(0, -44) + lean * 0.5
	if anim == "kick":
		var foot := hip + dv * 95.0 * ext + Vector2(0, 30.0 * (1.0 - ext))
		limb(hip + Vector2(-8, 0), f + Vector2(-12, 0), 15.0, dark)
		limb(hip + Vector2(8, 0), foot, 15.0, dark)
		draw_circle(foot, 10.0, INK)
		draw_circle(foot, 7.0, Color("#3a3040"))
	else:
		limb(hip + Vector2(-9, 0), f + Vector2(-13, 0), 15.0, dark)
		limb(hip + Vector2(9, 0), f + Vector2(13, 0), 15.0, dark)
	# corpo
	var top := f + Vector2(0, -96 + breathe) + lean
	var body := PackedVector2Array([top + Vector2(-24, 0), top + Vector2(24, 0), hip + Vector2(26, 4), hip + Vector2(-26, 4)])
	draw_colored_polygon(body, kimono)
	draw_polyline(body + PackedVector2Array([body[0]]), INK, 4.0)
	draw_line(top + Vector2(-10, 0), top.lerp(hip, 0.55) + Vector2(8, 0), Color("#f3e3c8"), 4.0)
	var obi_y := top.lerp(hip, 0.62)
	draw_rect(Rect2(obi_y + Vector2(-25, -6), Vector2(50, 12)), Color("#e8b84a") * tint)
	# braccia: guardia, oppure pugno disteso verso il nemico
	var sh_l := top + Vector2(-22, 8)
	var sh_r := top + Vector2(22, 8)
	var fist_l := top + Vector2(-14, 26)
	var fist_r := top + Vector2(14, 22)
	if anim == "punch_dx":
		fist_r = sh_r + dv * 85.0 * ext + Vector2(0, 14) * (1.0 - ext)
	elif anim == "punch_sx":
		fist_l = sh_l + dv * 85.0 * ext + Vector2(0, 14) * (1.0 - ext)
	elif hurt:
		fist_l = top + Vector2(-30, -6)
		fist_r = top + Vector2(30, -6)
	limb(sh_l, fist_l, 13.0, kimono)
	limb(sh_r, fist_r, 13.0, kimono)
	for fp in [fist_l, fist_r]:
		draw_circle(fp, 10.0, INK)
		draw_circle(fp, 7.5, skin)
	# testa
	var hc := top + Vector2(0, -22)
	draw_circle(hc, 22.0, INK)
	draw_circle(hc, 19.0, skin)
	draw_circle(hc + Vector2(0, -24), 12.0, INK)
	draw_circle(hc + Vector2(0, -24), 9.5, Color("#1d1a24"))
	draw_line(hc + Vector2(-10, -30), hc + Vector2(-18, -36), Color("#d8303a"), 4.0)
	draw_line(hc + Vector2(10, -30), hc + Vector2(18, -36), Color("#d8303a"), 4.0)
	var hair := PackedVector2Array()
	for i in 13:
		var a := PI + PI * i / 12.0
		hair.append(hc + Vector2(cos(a) * 20.0, sin(a) * 18.0 + 2.0))
	hair.append(hc + Vector2(14, -2))
	hair.append(hc + Vector2(-14, -2))
	draw_colored_polygon(hair, Color("#1d1a24"))
	var eo := dv * 3.0 * ext
	draw_circle(hc + Vector2(-7, 4) + eo, 2.6, INK)
	draw_circle(hc + Vector2(7, 4) + eo, 2.6, INK)
	if anim.begins_with("punch") or anim == "kick":
		# piccola scia del colpo
		var tip: Vector2 = (fist_r if anim == "punch_dx" else fist_l) if anim != "kick" else hip + dv * 95.0 * ext
		draw_line(tip - dv * 40.0 * ext, tip, Color(1, 1, 1, 0.5 * ext), 10.0)


func limb(a: Vector2, b: Vector2, w: float, col: Color) -> void:
	draw_line(a, b, INK, w + 6.0)
	draw_circle(a, (w + 6.0) * 0.5, INK)
	draw_circle(b, (w + 6.0) * 0.5, INK)
	draw_line(a, b, col, w)
	draw_circle(a, w * 0.5, col)
	draw_circle(b, w * 0.5, col)


# Striscia orizzontale di n fotogrammi (di solito 3) dai disegni dell'utente, piedi in `f`, alta `h` px
func draw_strip(nm: String, frame: int, f: Vector2, h: float, flip: bool, col: Color, rot := 0.0, n := 3) -> void:
	var t: Texture2D = tex3[nm]
	var fw := t.get_width() / float(n)
	var fh := float(t.get_height())
	var s := h / fh
	draw_set_transform(f, rot, Vector2(s * (-1.0 if flip else 1.0), s))
	draw_texture_rect_region(t, Rect2(-fw * 0.5, -fh, fw, fh), Rect2(posmod(frame, n) * fw, 0, fw, fh), col)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


func draw_enemy(e) -> void:
	var p := enemy_pos(e)
	var a := 1.0
	var col := Color.WHITE
	if e.st == St.FLEE:
		a = 1.0 - e.t / 0.5
	shadow(p, 30.0)
	var tele: bool = e.st == St.TELE or (e.st == St.AIM and e.winding)
	if tele:
		var blink := 0.5 + 0.5 * sin(clock * 30.0)
		col = Color(1.0, 0.45 + 0.4 * (1.0 - blink), 0.45 + 0.4 * (1.0 - blink))
		# cerchio rosso a terra che si stringe: quando e' chiuso, attacca
		if e.st == St.TELE:
			var k: float = clampf(e.t / e.tele, 0.0, 1.0)
			draw_arc(p, lerpf(60.0, 26.0, k), 0, TAU, 32, Color(1, 0.2, 0.15, 0.9), 5.0)
	var run_name := "fast_run" if e.kind == Kind.FAST else "ninja_run"
	var atk_name := "fast_attack" if e.kind == Kind.FAST else "ninja_attack"
	var death_name := "fast_death" if e.kind == Kind.FAST else "ninja_death"
	var user_name: String = ["scagnozzo", "scagnozzo_corazzato", "scagnozzo_veloce", "ninja_lanciatore"][e.kind]
	var drawn: bool = tex3.has(user_name)
	if not drawn and e.kind == Kind.ARMOR:
		col *= Color(0.72, 0.78, 0.88)
	elif not drawn and e.kind == Kind.THROWER:
		col *= Color(0.7, 0.95, 0.72)
	col.a = a
	# i disegni guardano a destra: chi arriva da destra va specchiato per guardare l'Erede
	var face_left: bool = e.dir == Dir.RIGHT if (e.dir == Dir.LEFT or e.dir == Dir.RIGHT) else e.flip
	if drawn and e.st == St.DEAD:
		# cade all'indietro e svanisce
		var dk: float = clampf(e.t / 0.6, 0.0, 1.0)
		draw_strip(user_name, 1, p, ENEMY_H, face_left, Color(1, 1, 1, 1.0 - dk * 0.75),
				(0.9 if face_left else -0.9) * minf(dk * 1.6, 1.0))
		return
	if e.st == St.DEAD:
		var dk: float = clampf(e.t / 0.6, 0.0, 1.0)
		Sprites.draw(self, death_name, int(dk * 3.99), p, SPR_K, e.flip, Color(1, 1, 1, 1.0 - dk * 0.6))
		return
	if drawn:
		# 0 = corsa (con saltello), 1 = carica, 2 = colpo / lancio
		var fr := 0
		var bob := 0.0
		if e.st == St.ATK:
			fr = 2
		elif tele:
			fr = 1
		elif e.kind == Kind.THROWER and e.throw_anim > 0.0:
			fr = 2
		elif e.st == St.RUN or e.st == St.FLEE:
			bob = absf(sin(e.anim * 14.0)) * 6.0
		var front_name: String = user_name + "_fronte"
		var atk_front: bool = e.kind == Kind.ARMOR and e.dir == Dir.UP and tex3.has("scagnozzo_corazzato_attacco_fronte") 				and (e.st == St.TELE or e.st == St.ATK or (e.st == St.FLEE and e.t < 0.15))
		var fast_atk_front: bool = e.kind == Kind.FAST and e.dir == Dir.UP and tex3.has("scagnozzo_veloce_attacco_fronte") 				and (e.st == St.TELE or e.st == St.ATK or (e.st == St.FLEE and e.t < 0.16))
		var fast_atk_side: bool = e.kind == Kind.FAST and (e.dir == Dir.LEFT or e.dir == Dir.RIGHT) and tex3.has("scagnozzo_veloce_attacco_laterale") 				and (e.st == St.TELE or e.st == St.ATK or (e.st == St.FLEE and e.t < 0.16))
		var grunt_atk_side: bool = e.kind == Kind.GRUNT and (e.dir == Dir.LEFT or e.dir == Dir.RIGHT) and tex3.has("scagnozzo_attacco_laterale") 				and (e.st == St.TELE or e.st == St.ATK or (e.st == St.FLEE and e.t < 0.16))
		var grunt_atk_front: bool = e.kind == Kind.GRUNT and e.dir == Dir.UP and tex3.has("scagnozzo_attacco_fronte") 				and (e.st == St.TELE or e.st == St.ATK or (e.st == St.FLEE and e.t < 0.16))
		var armor_atk_nm := ""
		if e.kind == Kind.ARMOR and (e.st == St.TELE or e.st == St.ATK or (e.st == St.FLEE and e.t < 0.15)):
			if e.dir == Dir.DOWN:
				armor_atk_nm = "scagnozzo_corazzato_attacco_dietro"
			elif e.dir == Dir.LEFT or e.dir == Dir.RIGHT:
				armor_atk_nm = "scagnozzo_corazzato_attacco_laterale"
			if not tex3.has(armor_atk_nm):
				armor_atk_nm = ""
		if armor_atk_nm != "":
			# corazzato di lato (specchiato se viene da destra) o di spalle (sale dal basso): alza la mazza e la TIENE
			# SOPRA LA TESTA (3) finche' non colpisce, poi colpo con la scia (4, 5), impatto (6) e si rialza (7)
			var cf := 7
			if e.st == St.TELE:
				cf = 0 if e.t < 0.05 else (1 if e.t < 0.1 else (2 if e.t < 0.15 else 3))
			elif e.st == St.ATK:
				cf = 4 if e.t < 0.06 else (5 if e.t < 0.12 else 6)
			var back: bool = e.dir == Dir.DOWN
			draw_strip(armor_atk_nm, cf, p, ARMOR_ATK_BACK_H if back else ARMOR_ATK_SIDE_H, false if back else face_left, col, 0.0, 8)
		elif grunt_atk_side or grunt_atk_front:
			# normale di lato (specchiato se viene da destra) o di fronte: estrae la katana e la TIENE ALZATA (2) finche' non colpisce,
			# poi fendente (3), affondo (4) e guardia (5) prima di scappare
			var gf := 5
			if e.st == St.TELE:
				gf = 0 if e.t < 0.06 else (1 if e.t < 0.12 else 2)
			elif e.st == St.ATK:
				gf = 2 if e.t < 0.08 else 3
			elif e.t < 0.08:
				gf = 4
			if grunt_atk_front:
				# di fronte (dall'alto): stessi fotogrammi, disegno visto di fronte
				draw_strip("scagnozzo_attacco_fronte", gf, p, GRUNT_ATK_FRONT_H, false, col, 0.0, 6)
			else:
				draw_strip("scagnozzo_attacco_laterale", gf, p, GRUNT_ATK_SIDE_H, face_left, col, 0.0, 6)
		elif atk_front:
			# corazzato di fronte: in carica alza la mazza e la TIENE IN ALTO (fotogramma 4) finche' non colpisce,
			# poi colpo (5), impatto a terra (6), si rialza (7) e scappa
			var af := 6
			if e.st == St.TELE:
				af = 1 if e.t < 0.06 else (2 if e.t < 0.12 else 3)
			elif e.st == St.ATK:
				af = 4 if e.t < 0.1 else 5
			draw_strip("scagnozzo_corazzato_attacco_fronte", af, p, ARMOR_ATK_FRONT_H, false, col, 0.0, 8)
		elif fast_atk_side:
			# veloce di lato (specchiato se viene da destra): guardia (0), alza la katana (1) e la TIENE SOPRA LA TESTA (2)
			# finche' non colpisce, poi fendenti con la scia (3, 4), colpo finito (5) e torna in guardia (6, 7) prima di scappare
			var sf := 7
			if e.st == St.TELE:
				sf = 0 if e.t < 0.06 else (1 if e.t < 0.12 else 2)
			elif e.st == St.ATK:
				sf = 3 if e.t < 0.07 else (4 if e.t < 0.14 else 5)
			elif e.t < 0.08:
				sf = 6
			draw_strip("scagnozzo_veloce_attacco_laterale", sf, p, FAST_ATK_SIDE_H, face_left, col, 0.0, 8)
		elif fast_atk_front:
			# veloce di fronte: in carica estrae la katana e la TIENE ALZATA (fotogramma 3) finche' non colpisce,
			# poi fendente (4) e si rialza in guardia (5, 6) prima di scappare
			var vf := 6
			if e.st == St.TELE:
				vf = 1 if e.t < 0.06 else (2 if e.t < 0.12 else 3)
			elif e.st == St.ATK:
				vf = 3 if e.t < 0.08 else 4
			elif e.t < 0.08:
				vf = 5
			draw_strip("scagnozzo_veloce_attacco_fronte", vf, p, FAST_ATK_FRONT_H, false, col, 0.0, 7)
		elif e.dir == Dir.UP and e.st == St.RUN and tex3.has(front_name):
			# chi scende dall'alto corre verso di noi: corsa vista di fronte (disegni dell'utente, 8 fotogrammi)
			draw_strip(front_name, int(e.anim * (14.0 if e.kind == Kind.FAST else 12.0)), p, ENEMY_H, false, col, 0.0, 8)
		elif e.dir == Dir.DOWN and e.st == St.RUN and tex3.has(user_name + "_corsa_dietro"):
			# chi sale dal basso corre verso l'Erede: lo vediamo di spalle (disegni dell'utente)
			draw_strip(user_name + "_corsa_dietro", RUN_BACK_ORDER[int(e.anim * 12.0) % RUN_BACK_ORDER.size()], p, ARMOR_RUN_BACK_H, false, col, 0.0, 8)
		elif (e.dir == Dir.LEFT or e.dir == Dir.RIGHT) and (e.st == St.RUN or e.st == St.FLEE) and tex3.has(user_name + "_corsa_laterale"):
			# corsa di lato (anche quando scappa, girato all'indietro): disegni dell'utente, 8 passi.
			# Chi sale dal basso NON la usa: li' serve una corsa vista di spalle
			draw_strip(user_name + "_corsa_laterale", int(e.anim * (14.0 if e.kind == Kind.FAST else 12.0)), p,
					FAST_RUN_SIDE_H if e.kind == Kind.FAST else ARMOR_RUN_SIDE_H,
					(not face_left) if e.st == St.FLEE else face_left, col, 0.0, 8)
		else:
			draw_strip(user_name, fr, p - Vector2(0, bob), ENEMY_H, (not face_left) if e.st == St.FLEE else face_left, col)
	elif e.st == St.ATK:
		Sprites.draw(self, atk_name, int(e.t / 0.2 * 3.0) + 1, p, SPR_K * 0.77, e.flip, col)
	elif e.st == St.TELE:
		Sprites.draw(self, atk_name, 0, p, SPR_K * 0.77, e.flip, col)
	elif e.st == St.AIM:
		Sprites.draw(self, atk_name if e.winding else "ninja_idle", 0 if e.winding else int(e.anim * 5.0), p,
				SPR_K * (0.77 if e.winding else 1.0), e.flip, col)
	else:
		Sprites.draw(self, run_name, int(e.anim * 12.0), p, SPR_K, e.flip, col)
	if not tex3.has(user_name) and e.kind == Kind.ARMOR:
		draw_armor(p, e.hp, a)
	if tele:
		draw_string(ThemeDB.fallback_font, p + Vector2(-9, -132), "!", HORIZONTAL_ALIGNMENT_LEFT, -1, 46, Color(1, 0.2, 0.15, a))


# corazza segnaposto: piastra d'acciaio sul petto e sulle spalle (incrinata dopo il primo colpo)
func draw_armor(p: Vector2, hp: int, a: float) -> void:
	var steel := Color(0.62, 0.66, 0.72, a)
	var plate := PackedVector2Array([p + Vector2(-24, -92), p + Vector2(24, -92), p + Vector2(20, -58), p + Vector2(-20, -58)])
	draw_colored_polygon(plate, steel)
	draw_polyline(plate + PackedVector2Array([plate[0]]), Color(0.1, 0.1, 0.14, a), 4.0)
	draw_line(p + Vector2(-22, -80), p + Vector2(22, -80), Color(0.4, 0.42, 0.5, a), 3.0)
	draw_line(p + Vector2(-21, -69), p + Vector2(21, -69), Color(0.4, 0.42, 0.5, a), 3.0)
	if hp <= 1:
		draw_polyline(PackedVector2Array([p + Vector2(-6, -92), p + Vector2(4, -80), p + Vector2(-4, -70), p + Vector2(6, -58)]), Color(0.1, 0.1, 0.12, a), 3.0)


func draw_samurai(p: Vector2) -> void:
	# durante il gioco compare solo mentre interviene: sbuca e svanisce nel fumo
	var a := 1.0
	if state == State.PLAYING:
		a = clampf(sam_strike_t / 0.06, 0.0, 1.0) * clampf((0.7 - sam_strike_t) / 0.15, 0.0, 1.0)
	shadow(p, 40.0 * a)
	if tex3.has("samurai_ally"):
		draw_strip("samurai_ally", int(clock * 4.0) if sam_strike_t < 0.0 else 2, p, SAM_H, false, Color(1, 1, 1, a))
	else:
		# disegno del samurai dell'utente (fronte): la figura occupa ~90% dell'altezza
		var hgt := SAM_H / 0.9
		var wd := hgt * samurai_tex.get_width() / samurai_tex.get_height()
		draw_texture_rect(samurai_tex, Rect2(p + Vector2(-wd * 0.5, -hgt * 0.97), Vector2(wd, hgt)), false, Color(1, 1, 1, a))


# barra della carica del samurai nascosto, sotto i cuori
func draw_sam_bar() -> void:
	var r := Rect2(Vector2(22, 186), Vector2(150, 14))
	draw_rect(r.grow(3), INK)
	draw_rect(r, Color(0.25, 0.22, 0.2))
	var fill := 1.0 if sam_ready else float(sam_charge) / float(SAM_CHARGE)
	var col := Color("#f2c94c") if sam_ready else Color("#c9a24a")
	if sam_ready:
		col = col.lerp(Color.WHITE, 0.25 + 0.25 * sin(clock * 6.0))
	draw_rect(Rect2(r.position, Vector2(r.size.x * fill, r.size.y)), col)
	var txt := "SAMURAI PRONTO: TOCCA!" if sam_ready else "SAMURAI"
	draw_string_outline(ThemeDB.fallback_font, Vector2(184, 201), txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 22, 6, INK)
	draw_string(ThemeDB.fallback_font, Vector2(184, 201), txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 22, Color(1, 0.9, 0.4) if sam_ready else Color(0.95, 0.9, 0.8))


func draw_choose_overlay() -> void:
	if not choosing:
		return
	draw_rect(Rect2(-40, -40, W + 80, H + 80), Color(0, 0, 0, 0.35))
	for d in 4:
		var dv: Vector2 = DIR_VEC[d]
		var p := C + dv * (260.0 if d % 2 == 1 else 330.0) + Vector2(0, -40)
		var pulse := 1.0 + 0.12 * sin(clock * 8.0)
		var tri := PackedVector2Array([p + dv * 40.0 * pulse, p + dv.orthogonal() * 30.0 * pulse, p - dv.orthogonal() * 30.0 * pulse])
		draw_colored_polygon(tri, Color(1, 0.85, 0.3, 0.9))
		draw_polyline(tri + PackedVector2Array([tri[0]]), INK, 4.0)
	draw_string(ThemeDB.fallback_font, Vector2(0, 250), "Scegli il lato!", HORIZONTAL_ALIGNMENT_CENTER, W, 44, Color(1, 0.9, 0.4))


func draw_trail() -> void:
	if trail.size() < 2:
		return
	for i in range(1, trail.size()):
		var a := 1.0 - float(trail[i].t) / 0.18
		draw_line(trail[i - 1].p, trail[i].p, Color(1, 1, 1, 0.6 * a), 10.0 * a + 2.0)


func draw_texts() -> void:
	for f in effects:
		var k: float = f.t / 0.9
		var c: Color = f.col
		c.a = 1.0 - k * k
		draw_string_outline(ThemeDB.fallback_font, f.pos + Vector2(0, -50.0 * k), f.text, HORIZONTAL_ALIGNMENT_LEFT, -1, 34, 8, Color(0, 0, 0, c.a))
		draw_string(ThemeDB.fallback_font, f.pos + Vector2(0, -50.0 * k), f.text, HORIZONTAL_ALIGNMENT_LEFT, -1, 34, c)


func draw_hud() -> void:
	if state == State.INTRO:
		draw_rect(Rect2(-40, -40, W + 80, H + 80), Color(0, 0, 0, 0.45))
		return
	for i in MAX_HEARTS:
		Sprites.draw(self, "heart", 0 if i < hearts else 1, Vector2(44 + i * 52, 150), 3.0)
	if state == State.PLAYING:
		draw_sam_bar()
	if state == State.GAME_OVER or state == State.FINALE and msg_label.visible:
		draw_rect(Rect2(-40, -40, W + 80, H + 80), Color(0, 0, 0, 0.45))
