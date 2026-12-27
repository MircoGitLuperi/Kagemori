extends Node2D

# ---------------------------------------------------------------
#  CAPITOLO 2 - IL SAMURAI (corsa su sentiero, stile Temple Run)
#  Il samurai corre da solo lungo un sentiero in prospettiva.
#  Visuale in PRIMA PERSONA: la telecamera e' negli occhi del samurai
#  (segue la corsia, sale nel salto, ondeggia nella corsa) e in basso a
#  destra si vedono le sue braccia con la katana (assets/capitolo2_bosco/katana_corsa_dx.png e mano_sx.png).
#  - Tocca a sinistra/destra per cambiare corsia, al centro per saltare
#    (da PC: frecce o A/D e su/spazio).
#  - Evita le barriere (cambia corsia) e i tronchi (salta o cambia corsia).
#  - I ninja arrivano dai lati e puntano a te: trascina il dito per
#    tagliarli prima che ti tocchino.
#  - I civili attraversano il sentiero: NON vanno tagliati.
# ---------------------------------------------------------------

const W := 720.0
const H := 1280.0
const CX := 360.0            # centro orizzontale della strada
const HY := 500.0            # orizzonte
const GY := 1070.0           # linea dei piedi del samurai (z = 0)
const FOCAL := 520.0         # forza della prospettiva
const LANE_W := 300.0        # larghezza di una corsia a z = 0 (prima persona: ~0.9 m, ci sta il carretto)
const CONTACT_Z := 45.0      # distanza a cui un nemico "tocca" il samurai
const ENEMY_SCALE := 5.6     # a misura d'uomo: la testa arriva all'orizzonte (altezza degli occhi)
const K_EN := 12.5           # ingrandimento sprite nemici (46 u logiche -> ~575 px a z = 0)
const K_RUN := 3.3           # ingrandimento sprite samurai
const DEATH_TIME := 0.45
# Civili (sprite dell'utente, 6 fotogrammi di camminata 30x42): uno a caso per ogni civile
const CIVILIANS := ["Bambino_girandola_camminata", "Contadina_gerla_camminata",
		"Contadino_anziano_camminata", "Portatore_camminata"]
const JUMP_TIME := 0.7
const JUMP_HEIGHT := 130.0
const TAP_SLOP := 26.0
const MAX_LIVES := 5
const STAGE_METERS := 300.0
const TILE := 1024.0
const HAZE := Color(0.80, 0.86, 0.62)   # foschia verde-dorata del bosco
# --- BOSCO (prova): sprite in assets/capitolo2_bosco, generati da tools/grafica/bosco/gen_bosco_sprites.py ---
const WORLD_K := 0.78       # unita' del disegno dell'anteprima -> unita' del gioco
const TREE_PX := 0.3        # px della texture per unita' del disegno (alberi)
const FERN_PX := 1.0        # idem per felci e sassi
const CALESSE_PX := 1.4     # calesse dell'utente (assets/capitolo2_bosco/calesse_*.png, ../prepara_calesse_ostacoli.py)
const CALESSE_FPS := 14.0   # fotogrammi al secondo del passo (12 fotogrammi)
const CART_LEN := 120.0     # profondita' del calesse per l'urto (disegno unico, di fronte)
const OST_PX := 0.95        # ostacoli dell'utente (assets/capitolo2_bosco/ostacolo_*.png), px -> unita' come s*7 del vecchio tronco
const CART_EXTRA := 500.0   # velocita' propria del carretto verso di noi
const FAR_Z := 4300.0
# Katana in prima persona: perno = punto tra le due mani nell'immagine, posizione e scala a schermo
# Braccia in prima persona dall'immagine Katana_corsa.png (941x1671), ritagliata in due sprite
# da sprite_valutazione/katana_corsa/ritaglia.py. Le coordinate "orig" sono quelle dell'immagine
# originale; a schermo: FP_OFF + orig * FP_K.
const FP_K := 0.72
const FP_OFF := Vector2(720.0 - 941.0 * FP_K, 1280.0 - 1671.0 * FP_K)
const KATANA_ORIGIN := Vector2(-421, -176)   # (0,0) dell'originale dentro katana_corsa_dx.png
const KATANA_GRIP := Vector2(510, 1180)      # mano destra sull'impugnatura (orig): perno del fendente
const HAND_ORIGIN := Vector2(548, -1265)     # (0,0) dell'originale dentro mano_sx.png
const HAND_WRIST := Vector2(240, 1450)       # polso sinistro (orig): perno della mano sinistra
const KATANA_REST := 0.0          # rotazione a riposo: come nel disegno, punta verso destra
const SWING_WIND := 0.045         # carica: la lama va indietro un istante
const SWING_TIME := 0.085         # colpo secco
const SWING_HOLD := 0.06          # la lama resta un attimo a fine taglio
const RETURN_TIME := 0.18         # ritorno in guardia
const SWING_TOTAL := SWING_WIND + SWING_TIME + SWING_HOLD + RETURN_TIME
const KATANA_TIP := Vector2(870, 185)        # punta della lama (orig), per la scia
const ATK_Z := 150.0              # a questa distanza il ninja si ferma davanti a te e attacca
const ATK_WIND := 0.34            # carica: spada alzata (ultimo momento per tagliarlo o schivarlo)
const ATK_HIT := 0.06             # dalla carica al colpo
const ATK_END := 0.72             # fine dell'attacco
const RUN_CYCLE := 3.0
const BOMBS_MAX := 3              # bombe fumogene: 3 per tutta la partita, poi le scorte sono finite
const BOMB_FLY := 0.24            # volo della bomba dalla mano sinistra al sentiero
const SMOKE_TIME := 3.0           # durata della cortina di fumo: niente ti puo' fare danno
const DOUBLE_TAP := 0.3           # secondi massimi tra i due tocchi
const CIVILIAN_HIT_K := 0.3       # i civili si colpiscono solo se il taglio li attraversa in pieno            # passo di corsa: sin(run_t * PI * RUN_CYCLE), un ciclo = due passi

enum State { INTRO, PLAYING, GAME_OVER }
# Duello dopo una caduta: inciampi in un ostacolo, cadi, ti volti e due ninja ti spingono le spade
# contro la tua. Tocca piu' in fretta che puoi: chi riempie prima la barra vince, poi si torna a correre.
enum Duel { NONE, FALL, TURN, RUSH, LOCK, WIN, LOSE, BACK }
const D_FALL := 0.55              # caduta in avanti
const D_TURN := 0.55              # ti rialzi in ginocchio e ti volti di scatto
const D_RUSH := 0.65              # i due ninja ti piombano addosso
const D_END := 0.75               # vittoria (li respingi) o sconfitta (ti colpiscono)
const D_BACK := 0.5               # ti volti di nuovo e riparti
const DUEL_TAPS := 16             # tocchi per riempire la tua barra
# Scena del duello disegnata dall'utente ("Duello di katane tra ninja volanti"), divisa in strati da
# tools/grafica/duello/prepara_duello.py. Coordinate in px della tela degli strati (1031 x 1173).
const DL_K := 0.93                          # scala sullo schermo
const DL_ORIGIN := Vector2(-120.0, 300.0)   # dove va l'angolo in alto a sinistra della tela
const DL_GRIP := Vector2(968.0, 570.0)      # la tua mano destra sull'impugnatura (perno del fendente)
const DL_TIP := Vector2(0.0, 455.0)         # la lama esce dal bordo sinistro qui
const DL_CONTACT := [Vector2(424.0, 442.0), Vector2(611.0, 474.0)]   # dove le loro lame premono (sx, dx)
const DL_BODY := [Vector2(248.0, 248.0), Vector2(818.0, 248.0)]      # centro dei due ninja
enum Kind { NINJA, FAST, CIVILIAN, BARRIER, LOG, CART, PINE, LANTERN, TORII, TREE, FERN, SUN, LEAF, KAZE }
# --- BOSS (Kaze, Lama del Vento): vedi la sezione BOSS in fondo ---
const BOSS_EVERY := 3             # il boss arriva alle tappe 3, 6, 9...
const BOSS_SCORE := 1000
const KZ_Z := 120.0               # distanza a cui ti corre accanto (vicinissimo)
const KZ_ATK_Z := 80.0            # si avvicina ancora per colpire
const KZ_LAT_SPEED := 5.0         # corsie al secondo quando si sposta
const KZ_JUMP := 0.5              # durata del suo salto
const KZ_WIND := 0.6              # carica dell'attacco (spada alzata, lampo rosso)
const KZ_CHAIN := 0.8             # tempo massimo tra un colpo e l'altro della catena di 3
const KZ_WOUNDS := 3              # ferite per sconfiggerlo
enum KzState { ENTER, RUN, WIND, STRIKE, BLOCK, HURT, DOWN }

const INTRO_PAGES := [
	"L'Amuleto del Sovrano e' stato rubato. Solo una discendente della stirpe reale puo' domarne il potere.",
	"Tu sei un samurai errante e credi di sapere dove trovarla. Ma anche l'Ombra Rossa la cerca, e i suoi ninja ti danno la caccia.",
	"Corri lungo il sentiero: tocca a sinistra o a destra per cambiare corsia, al centro per saltare. Trascina il dito per tagliare i ninja che arrivano dai lati. Non toccare i civili!",
]
const STAGE_LINES := [
	"Un viandante giura di aver visto una donna con un medaglione.",
	"Le tracce portano a un villaggio sul fiume. Muoviti.",
	"I ninja si fanno piu' veloci: anche loro seguono la pista.",
	"Un vecchio monaco ricorda una stirpe che viveva oltre i monti.",
	"Il vento porta voci: la discendente non e' lontana.",
	"Non fermarti, samurai. Il mondo dipende da lei.",
]


class Thing:
	var kind: int = 0
	var lat := 0.0          # posizione laterale in corsie (-1, 0, 1 = le tre corsie)
	var z := 0.0            # distanza davanti al samurai
	var vlat := 0.0         # velocita' laterale (civili)
	var lat_speed := 0.0    # quanto in fretta un ninja punta alla tua corsia
	var extra := 0.0        # velocita' propria (si somma a quella della corsa)
	var t := 0.0
	var done := false
	var dead_t := -1.0       # >= 0: tagliato, sta eseguendo l'animazione
	var atk_t := -1.0        # >= 0: il ninja ti ha raggiunto e sta sferrando il fendente
	var spare := false       # demo: questo ninja lo lascia arrivare (per mostrare l'attacco)
	var flip := false
	var variant := 0


var state: State = State.INTRO
var story_page := 0

var score := 0
var lives := 3
var combo := 0
var high_score := 0
var distance := 0.0
var stage := 1
var kills := 0

var dist_units := 0.0
var run_t := 0.0
var clock := 0.0
var spawn_timer := 1.0
var obstacle_timer := 2.0
var scen_acc := 0.0
var lantern_acc := 0.0
var torii_acc := 0.0
var flash := 0.0
var hurt_t := 0.0
var land_t := 10.0          # tempo dall'ultimo atterraggio (schiacciamento)
var camera: ShakeCamera
var lights: Node2D          # strato additivo: luce delle lanterne
var banner_timer := 0.0
var sword_timer := 0.0
var slash_flip := false
var katana_tex: Texture2D
var hand_tex: Texture2D
var left_up := 0.0          # mano sinistra: 0 = fuori dallo schermo, 1 = alzata
var swing_t := -1.0         # >= 0: fendente della katana in corso
var swing_right := true
var run_sway := 0.0         # ondeggio laterale della corsa (-1..1)
var speed_lines: Array = []  # righe di velocita' ai bordi (fuga)
var head_bob := 0.0         # ondeggio della testa nella corsa (prima persona)

var target_lane := 0
var run_lat := 0.0
var jump_t := -1.0
var jump_h := 0.0

var press_down := false
var slashing := false
var press_pos := Vector2.ZERO
var press_time := 0.0
var last_pos := Vector2.ZERO
var swipe_hits := 0
var bombs := BOMBS_MAX
var bomb_t := -1.0              # >= 0: bomba in volo
var smoke_t := -1.0             # >= 0: cortina di fumo attiva
var smoke_puffs: Array = []
var last_tap_time := -10.0
var last_tap_pos := Vector2.ZERO
var lane_before_tap := 0
var duel: Duel = Duel.NONE
var duel_t := 0.0
var duel_me := 0.0              # la tua barra (0..1): sale a ogni tocco
var duel_them := 0.0            # la barra dei ninja: sale da sola
var duel_push := 0.0            # chi sta vincendo (-1 i ninja .. 1 tu), smussato
var duel_kick := 0.0            # sobbalzo della lama a ogni tocco
var duel_behind := false        # ti sei voltato: non si vede cio' che c'e' davanti
var duel_fast := false          # uno dei due ninja e' rosso (veloce)
var demo_fall_done := false
var duel_tex: Dictionary = {}   # strati della scena del duello (tools/grafica/duello/prepara_duello.py)
var demo_tap_acc := 0.0
var kz: Thing = null             # il boss (null = non c'e')
var kz_state: KzState = KzState.RUN
var kz_t := 0.0
var kz_side := 1.0               # +1 alla tua destra, -1 a sinistra
var kz_lane := 1                 # corsia in cui vuole stare (-1, 0, 1)
var kz_reconsider := 0.0
var kz_far_t := 0.0              # > 0: si tiene lontano apposta
var kz_wounds := 0
var kz_chain := 0                # colpi di fila (1 e 2 parati, il 3 ferisce)
var kz_last_hit := -10.0
var kz_jump_t := -1.0
var kz_next_atk := 3.0
var kz_next_switch := 6.0
var kz_atk_lat := 0.0
var kz_swipe_hit := false        # un solo colpo per gesto
var boss_beaten_stage := 0
var demo_kz_t := 0.0

var things: Array = []
var effects: Array = []
var trail: Array = []
var bg: Dictionary = {}
var bosco: Dictionary = {}      # texture del bosco (e sagome bianche per la foschia)
var tree_names: Array = ["tree_cedar_0", "tree_cedar_1", "tree_cedar_2", "tree_cedar_3", "tree_broad_0", "tree_broad_1", "tree_broad_2", "tree_maple_0"]
var demo := false               # --demo: gioca da solo (per registrare il video di prova)
var demo_swipe: Dictionary = {}
var demo_cart_done := false

var hud: CanvasLayer
var score_label: Label
var stage_label: Label
var combo_label: Label
var msg_label: Label
var banner_label: Label
var action_button: Button
var skip_button: Button
var menu_button: Button


func _ready() -> void:
	randomize()
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS  # sprite lontani senza sfarfallio
	for n in ["sky", "clouds", "mountains_far", "hills_pagoda", "treeline"]:
		bg[n] = load("res://assets/capitolo2_bosco/%s.png" % n)
	katana_tex = load("res://assets/capitolo2_bosco/katana_corsa_dx.png")
	for nm in ["duello_ninja_sx", "duello_ninja_dx", "duello_katana", "duello_mano", "duello_cielo"]:
		duel_tex[nm] = load("res://assets/capitolo2_bosco/%s.png" % nm)
	hand_tex = load("res://assets/capitolo2_bosco/mano_sx.png")
	for n in tree_names + ["fern_0", "fern_1", "fern_2", "fern_3", "rock"]:
		bosco[n] = load("res://assets/capitolo2_bosco/%s.png" % n)
		bosco[n + "_sil"] = load("res://assets/capitolo2_bosco/%s_sil.png" % n)
	for i in 12:
		bosco["calesse_%d" % i] = load("res://assets/capitolo2_bosco/calesse_%d.png" % i)
		bosco["calesse_%d_sil" % i] = load("res://assets/capitolo2_bosco/calesse_%d_sil.png" % i)
	for i in 8:
		bosco["ostacolo_%d" % i] = load("res://assets/capitolo2_bosco/ostacolo_%d.png" % i)
		bosco["ostacolo_%d_sil" % i] = load("res://assets/capitolo2_bosco/ostacolo_%d_sil.png" % i)
	bosco["canopy"] = load("res://assets/capitolo2_bosco/canopy.png")
	bosco["background"] = load("res://assets/capitolo2_bosco/background.png")
	demo = "--demo" in OS.get_cmdline_user_args()
	load_high_score()
	# camera con un filo di zoom: lascia margine al tremolio senza mostrare i bordi
	camera = ShakeCamera.new()
	camera.position = Vector2(W, H) * 0.5
	camera.zoom = Vector2.ONE * 1.06   # margine per tremolio e inclinazione della corsa
	camera.ignore_rotation = false
	for i in 22:
		speed_lines.append({"a": randf_range(0.0, TAU), "r": randf(), "v": randf_range(2.2, 3.4)})
	add_child(camera)
	camera.make_current()
	build_atmosphere()
	build_ui()
	start_intro()
	if demo or "--boss" in OS.get_cmdline_user_args():
		new_game()
		obstacle_timer = 1.0
	if "--boss" in OS.get_cmdline_user_args():   # prova: parte dalla tappa del boss
		distance = STAGE_METERS * (BOSS_EVERY - 1)
		stage = BOSS_EVERY
		start_boss()


func _exit_tree() -> void:
	Juice.cancel()   # se si cambia scena durante un fermo-immagine


# Luce delle lanterne (sommata, non tinta dalla nebbia) e petali di ciliegio nel vento
func build_atmosphere() -> void:
	lights = Node2D.new()
	lights.material = Fx.additive()
	lights.z_index = 80
	lights.draw.connect(_draw_lights)
	add_child(lights)

	var pt := CPUParticles2D.new()
	pt.texture = Fx.leaf()
	pt.z_index = 90
	pt.amount = 22
	pt.lifetime = 8.0
	pt.preprocess = 8.0
	pt.position = Vector2(W * 0.6, -40)
	pt.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	pt.emission_rect_extents = Vector2(W * 0.7, 10)
	pt.direction = Vector2(-0.3, 1.0)
	pt.spread = 18.0
	pt.gravity = Vector2(0, 25)
	pt.initial_velocity_min = 110.0
	pt.initial_velocity_max = 190.0
	pt.angle_max = 360.0
	pt.angular_velocity_min = -200.0
	pt.angular_velocity_max = 200.0
	pt.scale_amount_min = 0.5
	pt.scale_amount_max = 1.0
	# foglie secche e verdi che cadono dalle fronde
	pt.color_initial_ramp = Fx.ramp([Color("#e8a43a"), Color("#d4682e"), Color("#9cc24a")], [0.0, 0.5, 1.0])
	add_child(pt)
	# pulviscolo dorato che brilla nei raggi di sole
	var mo := CPUParticles2D.new()
	mo.texture = Fx.soft()
	mo.material = Fx.additive()
	mo.z_index = 85
	mo.amount = 26
	mo.lifetime = 5.0
	mo.preprocess = 5.0
	mo.position = Vector2(W * 0.5, 620)
	mo.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	mo.emission_rect_extents = Vector2(W * 0.5, 460)
	mo.direction = Vector2(0.3, -1.0)
	mo.spread = 60.0
	mo.gravity = Vector2.ZERO
	mo.initial_velocity_min = 6.0
	mo.initial_velocity_max = 22.0
	mo.scale_amount_min = 0.12
	mo.scale_amount_max = 0.28
	mo.color_ramp = Fx.ramp([Color(1, 0.95, 0.6, 0.0), Color(1, 0.95, 0.6, 0.8), Color(1, 0.9, 0.5, 0.0)], [0.0, 0.5, 1.0])
	add_child(mo)


func _draw_lights() -> void:
	# (le chiazze di sole sul sentiero sono in draw_sun_patches: stanno sul terreno, sotto a tutto il resto)
	# raggi di luce obliqui che filtrano dalle chiome
	var shafts := [[130.0, 0.16, 70.0], [300.0, 0.12, 40.0], [470.0, 0.18, 90.0], [610.0, 0.1, 50.0], [40.0, 0.08, 35.0]]
	for i in shafts.size():
		var x0: float = shafts[i][0] - run_lat * 40.0
		var wd: float = shafts[i][2]
		var k: float = shafts[i][1] * (0.75 + 0.25 * sin(TAU * clock / 3.0 * (1 + i % 2) + i))
		var top := Color(1.0, 0.95, 0.7, k)
		var bot := Color(1.0, 0.95, 0.7, 0.0)
		lights.draw_polygon(PackedVector2Array([Vector2(x0 - wd * 0.3, -40), Vector2(x0 + wd * 0.3, -40),
				Vector2(x0 + 260.0 + wd, 1100), Vector2(x0 + 260.0 - wd, 1100)]),
				PackedColorArray([top, top, bot, bot]))


# ------------------------- DIFFICOLTA' -------------------------

func scroll_speed() -> float:
	return minf(560.0 + 45.0 * (stage - 1), 1300.0)

func spawn_interval() -> float:
	return maxf(1.7 - 0.09 * (stage - 1), 0.6)

func obstacle_interval() -> float:
	return maxf(2.6 - 0.12 * (stage - 1), 1.3)

func time_to_contact() -> float:
	return maxf(2.5 - 0.08 * (stage - 1), 1.3)

func civilian_chance() -> float:
	return 0.2

func fast_chance() -> float:
	if stage < 3:
		return 0.0
	return minf(0.1 * (stage - 2), 0.35)


# ------------------------- PROSPETTIVA -------------------------

func proj_s(z: float) -> float:
	return FOCAL / (FOCAL + maxf(z, -FOCAL * 0.7))

# La telecamera e' negli occhi del samurai: segue la sua corsia (run_lat),
# sale nel salto (il terreno scende) e ondeggia coi passi.
func proj(lat: float, z: float) -> Vector2:
	var s := proj_s(z)
	return Vector2(CX + (lat - run_lat) * LANE_W * s - run_sway * 14.0 * s, HY + (GY - HY + jump_h * 0.9 - head_bob) * s)

func fog(z: float, start: float, span: float, max_amount: float) -> float:
	return clampf((z - start) / span, 0.0, max_amount)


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
	stage_label = make_label(34, Vector2(W - 354, 18), 330, HORIZONTAL_ALIGNMENT_RIGHT)
	combo_label = make_label(30, Vector2(24, 62), 330, HORIZONTAL_ALIGNMENT_LEFT)
	combo_label.add_theme_color_override("font_color", Color("#ffd24a"))
	combo_label.pivot_offset = Vector2(80, 22)

	banner_label = make_label(34, Vector2(40, 190), W - 80, HORIZONTAL_ALIGNMENT_CENTER)
	banner_label.size = Vector2(W - 80, 200)
	banner_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	banner_label.visible = false

	msg_label = make_label(40, Vector2(40, 230), W - 80, HORIZONTAL_ALIGNMENT_CENTER)
	msg_label.size = Vector2(W - 80, 500)
	msg_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	msg_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART

	action_button = make_button("AVANTI", Vector2((W - 340) / 2.0, 760), Vector2(340, 110), 44)
	action_button.pressed.connect(_on_action_pressed)
	skip_button = make_button("SALTA", Vector2((W - 220) / 2.0, 900), Vector2(220, 80), 32)
	skip_button.pressed.connect(new_game)
	menu_button = make_button("MENU", Vector2((W - 220) / 2.0, 900), Vector2(220, 80), 32)
	menu_button.pressed.connect(go_to_menu)


func show_msg(text: String, font_size: int = 40) -> void:
	msg_label.text = text
	msg_label.add_theme_font_size_override("font_size", font_size)
	msg_label.visible = true


func update_hud() -> void:
	score_label.text = "Punti: %d" % score
	stage_label.text = "Tappa %d  -  %d m" % [stage, int(distance)]
	combo_label.text = "COMBO x%d" % combo if combo >= 2 else ""


# ------------------------- STATI -------------------------

func start_intro() -> void:
	state = State.INTRO
	story_page = 0
	clear_field()
	prefill_scenery()
	show_story_page()
	update_hud()


func show_story_page() -> void:
	var text: String = INTRO_PAGES[story_page]
	if story_page == 0:
		text = "CAPITOLO 2: IL SAMURAI\n\n" + text
	show_msg(text, 36)
	var last := story_page == INTRO_PAGES.size() - 1
	action_button.text = "CORRI!" if last else "AVANTI"
	action_button.visible = true
	skip_button.visible = true
	menu_button.visible = false


func _on_action_pressed() -> void:
	match state:
		State.INTRO:
			story_page += 1
			if story_page >= INTRO_PAGES.size():
				new_game()
			else:
				show_story_page()
		_:
			new_game()


func new_game() -> void:
	clear_field()
	score = 0
	lives = 3
	combo = 0
	distance = 0.0
	stage = 1
	kills = 0
	spawn_timer = 1.4
	obstacle_timer = 3.0
	hurt_t = 0.0
	target_lane = 0
	run_lat = 0.0
	jump_t = -1.0
	jump_h = 0.0
	swing_t = -1.0
	bombs = BOMBS_MAX
	bomb_t = -1.0
	smoke_t = -1.0
	smoke_puffs.clear()
	end_duel()
	kz = null
	boss_beaten_stage = 0
	prefill_scenery()
	state = State.PLAYING
	msg_label.visible = false
	action_button.visible = false
	skip_button.visible = false
	menu_button.visible = false
	show_banner("Tappa 1\n" + STAGE_LINES[0])
	update_hud()


func show_banner(text: String) -> void:
	banner_label.text = text
	banner_label.visible = true
	banner_timer = 3.5


func game_over(why: String = "L'Ombra Rossa ti ha fermato.") -> void:
	state = State.GAME_OVER
	press_down = false
	slashing = false
	if score > high_score:
		high_score = score
		save_high_score()
	end_boss()
	things = things.filter(func(th): return th.kind >= Kind.PINE)
	banner_label.visible = false
	show_msg(why + "\n\nLa discendente e' ancora li' fuori, da qualche parte...\n\nPunteggio: %d\nDistanza: %d m\nRecord: %d" % [score, int(distance), high_score], 34)
	action_button.text = "RIPROVA"
	action_button.visible = true
	menu_button.visible = true
	skip_button.visible = false
	update_hud()


func go_to_menu() -> void:
	get_tree().change_scene_to_file("res://main.tscn")


func clear_field() -> void:
	things.clear()
	effects.clear()
	trail.clear()
	banner_label.visible = false


# ------------------------- SCENEGGIATURA DEL PERCORSO -------------------------

func prefill_scenery() -> void:
	things.clear()
	var z := 40.0
	while z < FAR_Z:
		spawn_forest(z)
		z += 40.0


func add_scenery(kind: int, lat: float, z: float, variant: int = 0, size: float = 1.0) -> void:
	var th := Thing.new()
	th.kind = kind
	th.lat = lat
	th.z = z
	th.variant = variant
	th.extra = size
	th.flip = lat > 0.0          # la luce degli alberi viene sempre dal sentiero
	things.append(th)


# Un tratto di bosco lungo 40 unita': file di alberi, felci al bordo del sentiero,
# sottobosco, chiazze di sole e foglie secche (stessa densita' dell'anteprima).
func spawn_forest(z: float) -> void:
	for side in [-1.0, 1.0]:
		var zz := z + randf_range(0.0, 40.0)
		if randf() < 0.29:          # fila interna, a ridosso del sentiero
			var r := randf()
			var v := randi_range(0, 3) if r < 0.6 else (randi_range(4, 6) if r < 0.92 else 7)
			add_scenery(Kind.TREE, side * randf_range(2.1, 2.8), zz, v, randf_range(0.85, 1.15))
		if randf() < 0.38:          # file esterne
			add_scenery(Kind.TREE, side * randf_range(3.1, 6.8), zz + 20.0, randi_range(0, 3) if randf() < 0.7 else randi_range(4, 6), randf_range(0.95, 1.25))
		if randf() < 0.46:          # bordo del sentiero: felci, cespugli, sassi
			var r2 := randf()
			var kv := randi_range(0, 3)
			if r2 > 0.86:
				kv = 4                  # sasso
			elif r2 > 0.78:
				kv = 5                  # cespuglio
			add_scenery(Kind.FERN, side * randf_range(1.72, 2.05), zz + 10.0, kv, randf_range(0.85, 1.3))
		if randf() < 0.42:          # sottobosco tra gli alberi
			add_scenery(Kind.FERN, side * randf_range(2.3, 5.0), zz + 30.0, randi_range(0, 3), randf_range(1.0, 1.6))
	if randf() < 0.3:
		add_scenery(Kind.SUN, randf_range(-1.3, 1.3), z, 0, randf_range(0.25, 0.55))
	for i in 2:
		if randf() < 0.75:
			add_scenery(Kind.LEAF, randf_range(-1.5, 1.5), z + randf_range(0.0, 40.0), randi_range(0, 3), randf_range(0.0, PI))


# ------------------------- LOOP -------------------------

func _process(delta: float) -> void:
	clock += delta
	flash = maxf(flash - delta * 2.5, 0.0)
	sword_timer = maxf(sword_timer - delta, 0.0)
	hurt_t = maxf(hurt_t - delta, 0.0)
	land_t += delta
	update_smoke(delta)
	if swing_t >= 0.0:
		swing_t += delta
		if swing_t >= SWING_TOTAL:
			swing_t = -1.0
	# passi della corsa: la testa scende a ogni appoggio (fermo nel salto)
	var bob_target := 0.0
	if state == State.PLAYING and jump_t < 0.0 and duel == Duel.NONE:
		bob_target = 18.0 * absf(sin(run_t * PI * RUN_CYCLE))
	head_bob = lerpf(head_bob, bob_target, minf(delta * 28.0, 1.0))
	# fuga: il corpo ondeggia di lato a ogni passo e la testa si inclina un po'
	var sway_target := 0.0
	if state == State.PLAYING and jump_t < 0.0 and duel == Duel.NONE:
		sway_target = sin(run_t * PI * RUN_CYCLE)
	run_sway = lerpf(run_sway, sway_target, minf(delta * 18.0, 1.0))
	camera.rotation = 0.016 * run_sway + 0.004 * sin(clock * 23.0) * absf(run_sway)
	duel_camera()
	for sl in speed_lines:
		sl["r"] += delta * sl["v"]
		if sl["r"] > 1.0:
			sl["r"] -= 1.0
			sl["a"] = randf_range(0.0, TAU)

	for e in effects:
		e["t"] += delta
	effects = effects.filter(func(e): return e["t"] < 0.9)
	for p in trail:
		p["t"] += delta
	trail = trail.filter(func(p): return p["t"] < 0.22)

	if banner_timer > 0.0:
		banner_timer -= delta
		if banner_timer <= 0.0:
			banner_label.visible = false

	if state == State.PLAYING:
		update_playing(delta)
	else:
		# sullo sfondo del menu il sentiero scorre piano
		var v := 260.0
		dist_units += v * delta
		run_t += delta * 0.5
		for th in things:
			th.z -= v * delta
		things = things.filter(func(th): return th.z > -120.0)
		scen_acc += v * delta
		while scen_acc >= 40.0:
			scen_acc -= 40.0
			spawn_forest(FAR_Z)
	queue_redraw()
	lights.queue_redraw()


func update_playing(delta: float) -> void:
	if duel != Duel.NONE:
		update_duel(delta)
		return
	var v := scroll_speed()
	if demo:
		demo_ai(delta, v)
	dist_units += v * delta
	run_t += delta
	distance += v * delta / 60.0

	# corsia e salto
	run_lat = move_toward(run_lat, float(target_lane), delta * 7.0)
	if jump_t >= 0.0:
		jump_t += delta
		if jump_t >= JUMP_TIME:
			jump_t = -1.0
			jump_h = 0.0
			land_t = 0.0
			Fx.dust(self, proj(run_lat, 0.0))
		else:
			var k := jump_t / JUMP_TIME
			jump_h = 4.0 * JUMP_HEIGHT * k * (1.0 - k)

	var new_stage := 1 + int(distance / STAGE_METERS)
	if kz != null:
		new_stage = stage
	if new_stage != stage:
		stage = new_stage
		show_banner("Tappa %d\n%s" % [stage, STAGE_LINES[(stage - 1) % STAGE_LINES.size()]])
	update_hud()
	if boss_due():
		start_boss()
	update_boss(delta, v)
	if demo:
		demo_boss(delta)

	spawn_timer -= delta
	if spawn_timer <= 0.0 and kz == null:   # durante il boss niente altri ninja, solo ostacoli
		spawn_wave(v)
		spawn_timer = spawn_interval() * randf_range(0.75, 1.25)
	obstacle_timer -= delta
	if obstacle_timer <= 0.0:
		spawn_obstacles(v)
		obstacle_timer = obstacle_interval() * randf_range(0.8, 1.3)

	# scenario lungo il sentiero
	scen_acc += v * delta
	while scen_acc >= 40.0:
		scen_acc -= 40.0
		spawn_forest(FAR_Z)

	update_things(delta, v)
	if demo and lives <= 0:
		lives = 3
	if lives <= 0:
		game_over()


func update_things(delta: float, v: float) -> void:
	var keep: Array = []
	for th in things:
		th.t += delta
		var k: int = th.kind
		if k == Kind.KAZE:
			keep.append(th)
			continue
		if th.dead_t >= 0.0:
			th.dead_t += delta
			th.z -= v * delta
			if th.dead_t < DEATH_TIME:
				keep.append(th)
			continue
		if k == Kind.NINJA or k == Kind.FAST:
			if th.atk_t >= 0.0:
				# attacco: resta davanti a te (corre alla tua velocita'), non ti insegue piu' di lato
				var t0: float = th.atk_t
				th.atk_t += delta
				var hit_at := ATK_WIND + ATK_HIT
				if t0 < hit_at and th.atk_t >= hit_at:
					if absf(th.lat - run_lat) < 0.7 and not smoke_active():
						th.done = true
						effects.append({"type": "gash", "t": 0.0, "col": Color.RED})
						lose_life(screen_center(th), "Colpito!")
				if th.atk_t >= ATK_END:
					if th.done:
						# ha colpito: sparisce in una nuvola di fumo
						add_burst(screen_center(th), Color("#2a2a40"))
						continue
					# ha mancato (hai cambiato corsia): ti supera correndo
					th.atk_t = -1.0
					th.done = true
				keep.append(th)
				continue
			th.z -= (v + th.extra) * delta
			if not th.done and not smoke_active():
				var step: float = th.lat_speed * delta
				th.lat += clampf(run_lat - th.lat, -step, step)
				if th.z <= ATK_Z and absf(th.lat - run_lat) < 0.9:
					th.atk_t = 0.0
		elif k == Kind.CIVILIAN:
			th.z -= (v + th.extra) * delta
			th.lat += th.vlat * delta
		elif k == Kind.CART:
			# il calesse e' a th.z, profondo CART_LEN: non si salta, si schiva
			th.z -= (v + th.extra) * delta
			if not th.done and th.z <= CONTACT_Z and th.z + CART_LEN > -30.0 and absf(th.lat - run_lat) < 0.6:
				th.done = true
				lose_life(Vector2(CX, 700), "Il carretto!")
		elif k == Kind.BARRIER or k == Kind.LOG:
			th.z -= v * delta
			if not th.done and th.z <= CONTACT_Z and th.z > -30.0 and absf(th.lat - run_lat) < 0.6:
				if not (k == Kind.LOG and jump_h > 55.0):
					th.done = true
					start_duel()
		else:
			th.z -= v * delta
		if th.z > (-140.0 - CART_LEN if k == Kind.CART else -140.0) and absf(th.lat) < 7.0:
			keep.append(th)
	things = keep


func spawn_wave(v: float) -> void:
	var n := 1
	if stage >= 3 and randf() < 0.35:
		n = 2
	if stage >= 6 and randf() < 0.25:
		n = 3
	for i in n:
		spawn_enemy(v, float(i) * 160.0)


func spawn_enemy(v: float, z_extra: float) -> void:
	var th := Thing.new()
	var side := 1.0 if randf() < 0.5 else -1.0
	if randf() < civilian_chance():
		th.kind = Kind.CIVILIAN
		th.variant = randi() % CIVILIANS.size()
		th.lat = side * 3.4
		th.vlat = -side * randf_range(1.2, 2.0)
		th.extra = -40.0
		th.z = randf_range(900.0, 2000.0) + z_extra
	else:
		var r := randf()
		th.kind = Kind.FAST if r < fast_chance() else Kind.NINJA
		th.spare = demo and randf() < 0.3
		th.extra = 260.0 if th.kind == Kind.FAST else 80.0
		var ttc := time_to_contact()
		th.z = CONTACT_Z + ttc * (v + th.extra) + z_extra
		if randf() < 0.85:
			th.lat = side * randf_range(2.6, 3.4)
			th.lat_speed = absf(th.lat - run_lat) / ttc * 1.25
		else:
			th.lat = float(randi_range(-1, 1))
			th.lat_speed = 0.4
	things.append(th)


func spawn_cart(v: float, lane: int) -> void:
	var th := Thing.new()
	th.kind = Kind.CART
	th.lat = float(lane)
	th.extra = CART_EXTRA
	th.z = CONTACT_Z + (v + CART_EXTRA) * 2.8
	th.t = randf() * 10.0
	things.append(th)


func spawn_obstacles(v: float) -> void:
	var lanes := [-1, 0, 1]
	lanes.shuffle()
	if demo and not demo_cart_done:
		demo_cart_done = true
		spawn_cart(v, 0)
		return
	if randf() < 0.3:
		spawn_cart(v, lanes[0])
		return
	var n := 1
	if stage >= 3 and randf() < 0.5:
		n = 2
	for i in n:
		var th := Thing.new()
		th.kind = Kind.LOG   # nel bosco niente muretti: solo ostacoli da saltare (sassi, rami, tronchi)
		th.variant = randi() % 8
		th.flip = randf() < 0.5
		th.lat = float(lanes[i])
		th.z = CONTACT_Z + v * 2.6
		things.append(th)


# ------------------------- CONTROLLI -------------------------

func change_lane(dir: int) -> void:
	target_lane = clampi(target_lane + dir, -1, 1)


func do_jump() -> void:
	if jump_t < 0.0:
		jump_t = 0.0


func tap(p: Vector2) -> void:
	if p.x < W * 0.34:
		change_lane(-1)
	elif p.x > W * 0.66:
		change_lane(1)
	else:
		do_jump()


func _input(event: InputEvent) -> void:
	if state != State.PLAYING:
		return
	if duel != Duel.NONE:
		# nel duello conta solo quanto in fretta tocchi (schermo o qualsiasi tasto)
		# (il tocco sullo schermo arriva come clic del mouse: non si conta due volte)
		if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
			duel_tap()
		elif event is InputEventKey and event.pressed and not event.echo:
			duel_tap()
		press_down = false
		slashing = false
		return
	if event is InputEventKey and event.pressed and not event.echo:
		var kc: int = event.keycode
		if kc == KEY_LEFT or kc == KEY_A:
			change_lane(-1)
		elif kc == KEY_RIGHT or kc == KEY_D:
			change_lane(1)
		elif kc == KEY_UP or kc == KEY_W or kc == KEY_SPACE:
			do_jump()
		elif kc == KEY_B or kc == KEY_SHIFT:
			throw_bomb()
		return
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		if event.pressed:
			press_down = true
			slashing = false
			swipe_hits = 0
			kz_swipe_hit = false
			press_pos = get_global_mouse_position()
			last_pos = press_pos
			press_time = Time.get_ticks_msec() / 1000.0
			trail.clear()
		else:
			var held := Time.get_ticks_msec() / 1000.0 - press_time
			if press_down and not slashing and held < 0.4:
				var now := Time.get_ticks_msec() / 1000.0
				if now - last_tap_time < DOUBLE_TAP and press_pos.distance_to(last_tap_pos) < 160.0:
					# doppio tocco: bomba fumogena (annulla il cambio di corsia del primo tocco)
					target_lane = lane_before_tap
					last_tap_time = -10.0
					throw_bomb()
				else:
					lane_before_tap = target_lane
					last_tap_time = now
					last_tap_pos = press_pos
					tap(press_pos)
			press_down = false
			slashing = false
	elif event is InputEventMouseMotion and press_down:
		var p := get_global_mouse_position()
		if not slashing and p.distance_to(press_pos) > TAP_SLOP:
			slashing = true
			start_swing(p.x > press_pos.x)
			last_pos = press_pos
			trail.append({"p": press_pos, "t": 0.0})
		if slashing:
			slash_segment(last_pos, p)
			trail.append({"p": p, "t": 0.0})
			last_pos = p


# ------------------------- TAGLIO -------------------------

func is_enemy(th: Thing) -> bool:
	return th.dead_t < 0.0 and (th.kind == Kind.NINJA or th.kind == Kind.FAST or th.kind == Kind.CIVILIAN)


func screen_center(th: Thing) -> Vector2:
	var s := proj_s(th.z)
	return proj(th.lat, th.z) + Vector2(0, -50.0 * ENEMY_SCALE * s)


func hit_radius(th: Thing) -> float:
	return clampf(45.0 * ENEMY_SCALE * proj_s(th.z), 40.0, 200.0)


func dist_to_segment(p: Vector2, a: Vector2, b: Vector2) -> float:
	var ab := b - a
	var len2 := ab.length_squared()
	if len2 < 0.001:
		return p.distance_to(a)
	var k := clampf((p - a).dot(ab) / len2, 0.0, 1.0)
	return p.distance_to(a + ab * k)


func slash_segment(a: Vector2, b: Vector2) -> void:
	if a.distance_to(b) < 2.0:
		return
	kz_slash(a, b)
	for th in things:
		var rad := hit_radius(th) * (CIVILIAN_HIT_K if th.kind == Kind.CIVILIAN else 1.0)
		if is_enemy(th) and th.z < 3000.0 and dist_to_segment(screen_center(th), a, b) < rad:
			slice(th, (b - a).normalized())
	if lives <= 0 and state == State.PLAYING:
		game_over()


func start_swing(right: bool) -> void:
	swing_right = right
	swing_t = 0.0


func slice(th: Thing, dir: Vector2) -> void:
	sword_timer = 0.26
	slash_flip = dir.x > 0.0
	th.dead_t = 0.0
	th.flip = dir.x < 0.0
	var at := screen_center(th)
	if th.kind == Kind.CIVILIAN:
		add_burst(at, Color("#d9c9a0"))
		lose_life(at, "Un civile!")
		return
	kills += 1
	combo += 1
	swipe_hits += 1
	var base := 15 if th.kind == Kind.FAST else 10
	var points := base + 5 * mini(combo - 1, 10) + 10 * (swipe_hits - 1)
	score += points
	add_burst(at, Color("#c43b3b") if th.kind == Kind.FAST else Color("#2a2a40"))
	# impatto: linea del taglio + scintille e tremolio (piu' forti se ne tagli piu' d'uno).
	# Niente fermo-immagine: la corsa non si interrompe quando colpisci (richiesta dell'utente).
	var multi := swipe_hits >= 2
	Fx.slash(self, at, dir, 1.25 if multi else 1.0, clampf(proj_s(th.z) * 1.3, 0.45, 1.2))
	camera.add_trauma(0.7 if multi else 0.45)
	if combo >= 2:
		combo_label.scale = Vector2(1.5, 1.5)
		var tw := create_tween().set_ignore_time_scale(true)
		tw.tween_property(combo_label, "scale", Vector2.ONE, 0.3).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	var label := "+%d" % points
	if swipe_hits >= 2:
		label += "  x%d!" % swipe_hits
	effects.append({"type": "text", "pos": at + Vector2(0, -40), "text": label, "col": Color(1, 0.9, 0.3), "t": 0.0})


func smoke_active() -> bool:
	return smoke_t >= 0.0 and smoke_t < SMOKE_TIME


func lose_life(at: Vector2, text: String) -> void:
	if hurt_t > 0.0 or smoke_active():
		return
	lives -= 1
	combo = 0
	flash = 1.0
	hurt_t = 0.7
	# colpo grosso: tremolio forte, fermo-immagine e cuore che si rompe
	camera.add_trauma(0.7)
	Juice.hit_stop(0.08)
	Fx.heart_break(self, Vector2(48 + lives * 52, 113))
	effects.append({"type": "text", "pos": at + Vector2(0, -40), "text": text, "col": Color(1, 0.35, 0.35), "t": 0.0})
	update_hud()


func add_burst(at: Vector2, col: Color) -> void:
	var parts: Array = []
	for i in 9:
		var ang := randf() * TAU
		parts.append({"dir": Vector2(cos(ang), sin(ang)) * randf_range(120.0, 320.0), "r": randf_range(5.0, 11.0)})
	effects.append({"type": "burst", "pos": at, "col": col, "parts": parts, "t": 0.0})


# ------------------------- SALVATAGGIO -------------------------

func load_high_score() -> void:
	var cfg := ConfigFile.new()
	if cfg.load("user://save.cfg") == OK:
		high_score = int(cfg.get_value("game", "high_score_samurai", 0))


func save_high_score() -> void:
	var cfg := ConfigFile.new()
	cfg.load("user://save.cfg")   # mantiene il record del capitolo 1
	cfg.set_value("game", "high_score_samurai", high_score)
	cfg.save("user://save.cfg")


# ------------------------- DISEGNO -------------------------

func _draw() -> void:
	if duel_behind:
		draw_sky_view()   # sei a terra sulla schiena: guardi in su
	else:
		draw_background()
		draw_ground()
		draw_sun_patches()

		# Oggetti lontani -> vicini; in prima persona il samurai non si vede, solo braccia e katana
		var sorted: Array = things.duplicate()
		sorted.sort_custom(func(a, b): return a.z > b.z)
		for th in sorted:
			draw_thing(th)
		if duel != Duel.NONE:
			# sotto lo schermo (la caduta guarda in basso): ancora sentiero
			draw_rect(Rect2(-120, H - 4, W + 240, 900), Color("#8a6640"))
		# fronde in primo piano in cima allo schermo, mosse dal vento
		var sway := sin(TAU * clock / 3.0) * 6.0
		draw_texture_rect(bosco["canopy"], Rect2(-20 + sway - run_lat * 12.0, -30 - jump_h * 0.25, 760, 420), false)
	draw_duel_ninjas()
	draw_smoke()
	draw_speed_lines()
	draw_katana()
	draw_bomb()
	draw_duel_overlay()

	# Scia della spada
	for i in range(1, trail.size()):
		var a: float = 1.0 - float(trail[i]["t"]) / 0.22
		draw_line(trail[i - 1]["p"], trail[i]["p"], Color(0.85, 0.95, 1.0, a), 3.0 + 10.0 * a)

	# Effetti
	var font := ThemeDB.fallback_font
	for e in effects:
		var k: float = float(e["t"])
		var c: Color = e["col"]
		if e["type"] == "gash":
			# taglio del ninja sullo schermo: squarcio diagonale da in alto a destra a in basso a sinistra
			var al := clampf(1.0 - k / 0.7, 0.0, 1.0)
			var grow := clampf(k / 0.07, 0.0, 1.0)
			var a0 := Vector2(W + 40.0, 180.0)
			var a1 := a0.lerp(Vector2(-40.0, 1100.0), grow)
			# squarcio a fuso: largo al centro, appuntito alle estremita'
			var dir := (a1 - a0)
			var nrm := Vector2(-dir.y, dir.x).normalized()
			for layer in [[60.0, Color(0.45, 0.0, 0.04, 0.5 * al)], [30.0, Color(0.92, 0.07, 0.1, 0.9 * al)], [8.0, Color(1.0, 0.9, 0.9, al)]]:
				var hw: float = layer[0]
				var pts := PackedVector2Array()
				for i in 9:
					var f := i / 8.0
					pts.append(a0 + dir * f + nrm * hw * sin(f * PI))
				for i in range(8, -1, -1):
					var f := i / 8.0
					pts.append(a0 + dir * f - nrm * hw * 0.6 * sin(f * PI))
				draw_colored_polygon(pts, layer[1])
			continue
		if e["type"] == "text":
			draw_string(font, e["pos"] + Vector2(-60, -70.0 * k), e["text"], HORIZONTAL_ALIGNMENT_LEFT, -1, 38, Color(c.r, c.g, c.b, 1.0 - k / 0.9))
		else:
			for part in e["parts"]:
				var d: Vector2 = part["dir"]
				var pp: Vector2 = e["pos"] + d * k + Vector2(0, 500.0 * k * k)
				draw_circle(pp, float(part["r"]), Color(c.r, c.g, c.b, 1.0 - k / 0.9))

	# Vite
	for i in MAX_LIVES:
		if i < lives or i < 3:
			Sprites.draw(self, "heart", 0 if i < lives else 1, Vector2(48 + i * 52, 134), 3.0)
	# Bombe fumogene rimaste (doppio tocco per lanciarle)
	if state == State.PLAYING:
		for i in BOMBS_MAX:
			draw_bomb_icon(Vector2(44 + i * 44, 190), 15.0, i < bombs)
	draw_duel_hud()
	if duel == Duel.NONE:
		draw_boss_hud()
	if flash > 0.0:
		draw_rect(Rect2(-40, -40, W + 80, H + 80), Color(1, 0.1, 0.1, 0.35 * flash * Juice.flash_scale()))


func draw_background() -> void:
	# sottobosco: verde scuro in alto, luce dorata in fondo al sentiero, file di cedri nella foschia
	draw_rect(Rect2(-60, -400, W + 120, 420), Color("#1b3326"))
	draw_texture_rect(bosco["background"], Rect2(-30 - run_lat * 18.0, 0, W + 60, 560), false)


func strip(z1: float, z2: float, lat_l: float, lat_r: float, col: Color) -> void:
	var a := proj(lat_l, z1)
	var b := proj(lat_r, z1)
	var c := proj(lat_r, z2)
	var d := proj(lat_l, z2)
	draw_colored_polygon(PackedVector2Array([a, b, c, d]), col)


func draw_ground() -> void:
	draw_rect(Rect2(-60, HY, W + 120, H - HY + 60), HAZE)
	var stripe := 240.0
	var idx := int(floor(dist_units / stripe))
	var r := dist_units - float(idx) * stripe
	for j in range(19, -3, -1):
		var z1 := float(j) * stripe - r
		var z2 := z1 + stripe
		if z2 < -320.0:
			continue
		z1 = maxf(z1, -320.0)
		var odd := posmod(idx + j, 2) == 1
		var f := fog(z2, 300.0, 4000.0, 0.95)
		# sottobosco su tutta la larghezza
		var g := Color("#46672f") if odd else Color("#3e5d2b")
		var pa := proj(0.0, z1)
		var pb := proj(0.0, z2)
		draw_colored_polygon(PackedVector2Array([Vector2(-60, pa.y), Vector2(W + 60, pa.y), Vector2(W + 60, pb.y), Vector2(-60, pb.y)]), g.lerp(HAZE, f))
		# erba al bordo, sentiero di terra battuta e solchi delle ruote
		strip(z1, z2, -1.62, 1.62, Color("#5f7a34").lerp(HAZE, f))
		strip(z1, z2, -1.5, 1.5, (Color("#9a7448") if odd else Color("#916c42")).lerp(HAZE, f))
		var dc := Color("#83603a").lerp(HAZE, f)
		strip(z1, z2, -0.55, -0.45, dc)
		strip(z1, z2, 0.45, 0.55, dc)
	# bagliore all'orizzonte, in fondo al sentiero
	for i in 8:
		draw_rect(Rect2(-60, HY - 14.0 + i * 6.0, W + 120, 6.0), Color(1.0, 0.95, 0.72, 0.45 - absf(i - 3.0) * 0.1))


# Chiazze di sole sul sentiero: disegnate subito dopo il terreno, cosi' restano sotto a
# ninja, civili, ostacoli, calesse e katana (prima erano nello strato delle luci, sopra a tutto).
func draw_sun_patches() -> void:
	for th in things:
		if th.kind != Kind.SUN or th.z < -200.0 or th.z > 3200.0:
			continue
		var s := proj_s(th.z)
		var pos := proj(th.lat, th.z)
		var near := 1.0 - fog(th.z, 400.0, 2800.0, 1.0)
		var rx: float = th.extra * LANE_W * s
		draw_set_transform(pos, 0.0, Vector2(1.0, 0.28))
		draw_texture_rect(Fx.soft(), Rect2(-rx, -rx, rx * 2.0, rx * 2.0), false, Color(1.0, 0.93, 0.62, 0.38 * near))
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


# Ombra morbida e allungata verso di noi: il sole del tramonto e' davanti, all'orizzonte.
# Colore viola caldo (complementare del cielo arancio) invece del nero.
func draw_shadow(pos: Vector2, s: float, radius: float) -> void:
	draw_set_transform(pos + Vector2(0, radius * s * 0.22), 0.0, Vector2(s, s * 0.46))
	var r := radius * 1.45
	draw_texture_rect(Fx.soft(), Rect2(-r, -r, r * 2.0, r * 2.0), false, Color(0.05, 0.1, 0.05, 0.5))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


func fog_color(f: float) -> Color:
	var c := Color.WHITE.lerp(HAZE, f)
	c.a = 1.0 - f * 0.4
	return c


# Sprite del bosco: origine in basso al centro (foot = px vuoti sotto la base),
# foschia sovrapposta con la sagoma bianca tinta di HAZE, alpha per l'entrata all'orizzonte.
func draw_bosco(name: String, pos: Vector2, scale: float, flip: bool, f: float, alpha: float, foot: float) -> void:
	var tex: Texture2D = bosco[name]
	var sz := tex.get_size()
	draw_set_transform(pos, 0.0, Vector2(-scale if flip else scale, scale))
	var at := Vector2(-sz.x * 0.5, -sz.y + foot)
	draw_texture(tex, at, Color(1, 1, 1, alpha))
	if f > 0.01:
		draw_texture(bosco[name + "_sil"], at, Color(HAZE.r, HAZE.g, HAZE.b, f * alpha))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


func draw_cart(th: Thing) -> void:
	# calesse disegnato dall'utente: cavallo e carretto di fronte in un solo sprite, 12 fotogrammi del passo
	var sc := proj_s(th.z) * CALESSE_PX
	var p := proj(th.lat, th.z)
	var f := fog(th.z, 1300.0, 3500.0, 0.55)
	var fade := clampf((FAR_Z - th.z) / 500.0, 0.0, 1.0)
	var fr := posmod(int(th.t * CALESSE_FPS), 12)
	draw_shadow(p, sc * 1.3, 120.0)
	draw_bosco("calesse_%d" % fr, p, sc, false, f, fade, 6.0)


func draw_thing(th: Thing) -> void:
	if th.z > FAR_Z or th.z < -400.0:
		return
	if th.kind == Kind.CART:
		draw_cart(th)
		return
	if th.kind == Kind.TREE or th.kind == Kind.FERN:
		var st := proj_s(th.z)
		var p := proj(th.lat, th.z)
		if p.x < -700.0 or p.x > W + 700.0:
			return
		var fade := clampf((FAR_Z - th.z) / 500.0, 0.0, 1.0)
		var ff := fog(th.z, 300.0, 3500.0, 0.72)
		if th.kind == Kind.TREE:
			draw_bosco(tree_names[th.variant], p, st * WORLD_K / TREE_PX * th.extra, th.flip, ff, fade, 2.0)
		elif th.variant == 5:
			Sprites.draw(self, "bush", 0, p + Vector2(0, 3.0 * st), st * 3.2 * th.extra, th.flip, fog_color(ff))
		else:
			var nm := "rock" if th.variant == 4 else "fern_%d" % th.variant
			draw_bosco(nm, p, st * WORLD_K / FERN_PX * th.extra, th.flip, ff, fade, 6.0)
		return
	if th.kind == Kind.LEAF:
		if th.z > 3000.0:
			return
		var sl := proj_s(th.z)
		var cols := [Color("#d98a3a"), Color("#e8b04a"), Color("#b8562e"), Color("#c9a04a")]
		# foglia secca a terra: ellisse ruotata e schiacciata dalla prospettiva
		draw_set_transform_matrix(Transform2D(0.0, Vector2(1.0, 0.4), 0.0, proj(th.lat, th.z)) * Transform2D(th.extra, Vector2(14.0 * sl, 7.0 * sl), 0.0, Vector2.ZERO))
		draw_circle(Vector2.ZERO, 1.0, (cols[th.variant] as Color).lerp(HAZE, fog(th.z, 300.0, 3000.0, 0.9)))
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		return
	if th.kind == Kind.SUN:
		return
	var s := proj_s(th.z)
	var pos := proj(th.lat, th.z)
	match th.kind:
		Kind.NINJA, Kind.FAST, Kind.CIVILIAN:
			var col := fog_color(fog(th.z, 1300.0, 3500.0, 0.55))
			if th.dead_t >= 0.0:
				var d := mini(int(th.dead_t / DEATH_TIME * 4.0), 3)
				draw_shadow(pos, s * ENEMY_SCALE, 22.0)
				if th.kind == Kind.CIVILIAN:
					# civile colpito: cade all'indietro e svanisce (non ha un'animazione propria)
					var k := clampf(th.dead_t / DEATH_TIME, 0.0, 1.0)
					var back := 1.0 if th.vlat < 0.0 else -1.0
					var c2 := col
					c2.a *= 1.0 - k * k
					Sprites.draw(self, CIVILIANS[th.variant], 0, pos + Vector2(0, 3.0 * s), s * K_EN * 0.9, th.vlat < 0.0, c2, 0.0, false, back * k * 1.3)
					return
				var nm := "fast_death" if th.kind == Kind.FAST else "ninja_death"
				Sprites.draw(self, nm, d, pos, s * K_EN, th.flip, col, 10.0)
				return
			draw_shadow(pos, s * ENEMY_SCALE, 22.0)
			var fr := int(th.t * 10.0 + th.lat * 3.0)
			if th.kind == Kind.CIVILIAN:
				# il civile cammina di lato: guarda dove va
				Sprites.draw(self, CIVILIANS[th.variant], fr, pos + Vector2(0, 3.0 * s), s * K_EN * 0.9, th.vlat < 0.0, col)
			else:
				if th.atk_t >= 0.0:
					# fendente: carica (spada alta, trema un filo) -> colpo -> fine -> ritorno
					var af := 0
					var at: float = th.atk_t
					if at >= ATK_WIND + ATK_HIT + 0.17:
						af = 3
					elif at >= ATK_WIND + ATK_HIT:
						af = 2
					elif at >= ATK_WIND:
						af = 1
					var jit := Vector2.ZERO
					if af == 0:
						jit = Vector2(sin(at * 70.0), 0.0) * 3.0 * s
					var an := "fast_attack" if th.kind == Kind.FAST else "ninja_attack"
					Sprites.draw(self, an, af, pos + Vector2(0, 3.0 * s) + jit, s * K_EN, false, col)
					return
				var nm := "fast_run" if th.kind == Kind.FAST else "ninja_run"
				if th.kind == Kind.FAST:
					fr = int(th.t * 16.0)
				Sprites.draw(self, nm, fr, pos + Vector2(0, 3.0 * s), s * K_EN, false, col)
		Kind.BARRIER:
			draw_shadow(pos, s * 2.0, 90.0)
			Sprites.draw(self, "barrier", 0, pos + Vector2(0, 3.0 * s), s * 7.0, false, fog_color(fog(th.z, 600.0, 3600.0, 0.9)))
		Kind.LOG:
			draw_shadow(pos, s * 2.0, 90.0)
			var fade := clampf((FAR_Z - th.z) / 500.0, 0.0, 1.0)
			draw_bosco("ostacolo_%d" % th.variant, pos + Vector2(0, 3.0 * s), s * OST_PX, th.flip, fog(th.z, 600.0, 3600.0, 0.9), fade, 6.0)
		Kind.PINE:
			Sprites.draw(self, "sakura" if th.variant == 1 else "pine", 0, pos + Vector2(0, 3.0 * s), s * 3.8, false, fog_color(fog(th.z, 400.0, 3200.0, 0.92)))
		Kind.LANTERN:
			Sprites.draw(self, "lantern", int(clock * 6.0 + th.lat * 2.0), pos + Vector2(0, 3.0 * s), s * 3.2, false, fog_color(fog(th.z, 400.0, 3200.0, 0.92)))
		Kind.KAZE:
			draw_kaze(th)
		Kind.TORII:
			Sprites.draw(self, "torii", 0, proj(0.0, th.z) + Vector2(0, 4.0 * s), s * 3.7, false, fog_color(fog(th.z, 500.0, 3300.0, 0.9)))


func ease_out(k: float) -> float:
	return 1.0 - pow(1.0 - k, 3.0)


# Righe di velocita': partono dal punto di fuga e corrono verso i bordi (sensazione di fuga).
func draw_speed_lines() -> void:
	if state != State.PLAYING or duel != Duel.NONE:
		return
	var c := Vector2(CX, HY + 40.0)
	for sl in speed_lines:
		var d := Vector2.from_angle(sl["a"])
		var r: float = sl["r"]
		var r0 := 380.0 + 700.0 * r * r
		var len := 90.0 + 220.0 * r
		var al := 0.32 * sin(r * PI)
		draw_line(c + d * r0, c + d * (r0 + len), Color(1.0, 1.0, 0.92, al), 2.0 + 3.0 * r)


func ease_out_back(k: float) -> float:
	var c1 := 1.3
	var c3 := c1 + 1.0
	return 1.0 + c3 * pow(k - 1.0, 3.0) + c1 * pow(k - 1.0, 2.0)


# Rotazione e spostamento extra del braccio destro nel fendente, al tempo t dall'inizio.
# Carica (la lama va indietro) -> colpo secco con un filo di "oltre" -> pausa -> ritorno.
func swing_pose(t: float) -> Array:
	var a0 := -0.95 if swing_right else 0.4      # carica
	var a1 := 0.85 if swing_right else -1.15     # fine del taglio
	var p0 := Vector2(-140.0, 10.0) if swing_right else Vector2(30.0, 10.0)
	var p1 := Vector2(70.0, 30.0) if swing_right else Vector2(-170.0, 70.0)
	if t < SWING_WIND:
		var k := ease_out(t / SWING_WIND)
		return [lerpf(0.0, a0, k), Vector2.ZERO.lerp(p0, k)]
	t -= SWING_WIND
	if t < SWING_TIME:
		var k := ease_out_back(t / SWING_TIME)
		return [lerpf(a0, a1, k), p0.lerp(p1, k)]
	t -= SWING_TIME
	if t < SWING_HOLD:
		return [a1, p1]
	t -= SWING_HOLD
	var k2 := smoothstep(0.0, 1.0, t / RETURN_TIME)
	return [lerpf(a1, 0.0, k2), p1.lerp(Vector2.ZERO, k2)]


# Braccia e katana in prima persona (immagine Katana_corsa), in fuga.
# Corsa: la mano sinistra pompa su e giu', entrando e uscendo dal bordo basso dello schermo
# a ritmo coi passi; il braccio destro con la katana fa il movimento opposto.
# Fendente: carica, colpo secco con copie sfumate della lama e scia della punta.
func draw_katana() -> void:
	if duel != Duel.NONE:
		draw_duel_katana()
		return
	var step := sin(run_t * PI * RUN_CYCLE)     # un ciclo ogni due passi (sinistro + destro)
	var blink := hurt_t > 0.0 and int(hurt_t * 20.0) % 2 == 0
	var col := Color(1, 1, 1, 0.6 if blink else 1.0)
	var shake := Vector2.ZERO
	if hurt_t > 0.45:
		shake = Vector2(randf_range(-6, 6), randf_range(-6, 6))
	var lag := float(target_lane) - run_lat     # cambio corsia: le braccia restano un attimo indietro

	# --- mano sinistra: pompa forte e veloce ---
	var want := 0.5 + 0.5 * step
	if jump_h > 0.0:
		want = maxf(want, clampf(jump_h / JUMP_HEIGHT * 1.3, 0.0, 1.0))   # nel salto si alza
	if swing_t >= 0.0:
		want = 0.0                                   # nel fendente si toglie di mezzo
	if bomb_t >= 0.0:
		want = 1.0                                   # lancia la bomba
	if state != State.PLAYING:
		want = 0.55
	left_up = lerpf(left_up, want, minf(get_process_delta_time() * 24.0, 1.0))
	var u := smoothstep(0.0, 1.0, left_up)
	var hp := FP_OFF + HAND_WRIST * FP_K
	hp += Vector2(lerpf(-90.0, 30.0, u), lerpf(600.0, -80.0, u))   # giu' fuori schermo -> su
	hp += Vector2(-lag * 30.0 - run_sway * 10.0, head_bob * 1.2) + shake
	var ha := lerpf(-0.55, 0.12, u)              # in basso il braccio si apre verso l'esterno
	var hk := FP_K * lerpf(0.9, 1.1, u)           # in alto e' piu' vicino agli occhi: un po' piu' grande
	draw_set_transform(hp, ha, Vector2.ONE * hk)
	draw_texture(hand_tex, -(HAND_WRIST + HAND_ORIGIN), col)

	# --- braccio destro + katana ---
	var ang := KATANA_REST
	var pos := FP_OFF + KATANA_GRIP * FP_K
	pos.y += head_bob * 1.6 - step * 26.0
	pos.x += 10.0 * step - run_sway * 8.0
	ang += 0.06 * step
	pos.x -= lag * 40.0
	ang -= lag * 0.12
	pos.y += jump_h * 0.35
	ang -= jump_h * 0.0008
	pos += shake
	var tip := (KATANA_TIP - KATANA_GRIP) * FP_K
	if swing_t >= 0.0:
		var striking := swing_t >= SWING_WIND and swing_t < SWING_WIND + SWING_TIME + SWING_HOLD * 0.5
		if striking:
			# scia della punta: arco luminoso sugli ultimi istanti del colpo
			var pts := PackedVector2Array()
			for i in 9:
				var tt := maxf(swing_t - i * 0.012, SWING_WIND)
				var pp: Array = swing_pose(tt)
				pts.append(pos + pp[1] + tip.rotated(ang + pp[0]))
			for i in range(1, pts.size()):
				var f := 1.0 - float(i) / pts.size()
				draw_line(pts[i - 1], pts[i], Color(1.0, 1.0, 1.0, 0.85 * f), 4.0 + 26.0 * f)
			# copie sfumate della lama (effetto mosso)
			for i in [3, 2, 1]:
				var gp: Array = swing_pose(maxf(swing_t - i * 0.018, SWING_WIND))
				draw_set_transform(pos + gp[1], ang + gp[0], Vector2.ONE * FP_K)
				draw_texture(katana_tex, -(KATANA_GRIP + KATANA_ORIGIN), Color(0.85, 0.95, 1.0, 0.22 / i))
		var sp: Array = swing_pose(swing_t)
		ang += sp[0]
		pos += sp[1]
	draw_set_transform(pos, ang, Vector2.ONE * FP_K)
	draw_texture(katana_tex, -(KATANA_GRIP + KATANA_ORIGIN), col)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


# ------------------------- BOMBA FUMOGENA -------------------------
# Doppio tocco: la mano sinistra lancia una bomba sul sentiero; scoppia in una cortina di fumo nero
# che copre tutto. Per SMOKE_TIME secondi niente ti fa danno (ninja, carretti, tronchi) e i ninja
# vicini ti perdono di vista; poi il fumo si apre ai lati mentre ci corri attraverso.

const BOMB_FROM := Vector2(215, 1070)
const BOMB_TO := Vector2(360, 780)

func throw_bomb() -> void:
	if state != State.PLAYING or bomb_t >= 0.0 or smoke_active():
		return
	if bombs <= 0:
		effects.append({"type": "text", "pos": Vector2(CX - 150, 620), "text": "Bombe finite!", "col": Color(1.0, 0.55, 0.45), "t": 0.0})
		return
	bombs -= 1
	bomb_t = 0.0


func bomb_burst() -> void:
	smoke_t = 0.0
	smoke_puffs.clear()
	camera.add_trauma(0.35)
	for i in 54:
		var ang := randf_range(0.0, TAU)
		var sp := randf_range(250.0, 1100.0)
		smoke_puffs.append({
			"p": BOMB_TO + Vector2.from_angle(ang) * randf_range(0.0, 90.0),
			"v": Vector2.from_angle(ang) * sp * Vector2(1.0, 0.8),
			"r": randf_range(30.0, 60.0),
			"rmax": randf_range(190.0, 330.0),
			"shade": randf_range(0.05, 0.24),
			"spin": randf_range(-1.0, 1.0),
		})
	# i ninja vicini ti perdono di vista: smettono di inseguirti e chi stava attaccando va a vuoto
	for th in things:
		if (th.kind == Kind.NINJA or th.kind == Kind.FAST) and th.dead_t < 0.0 and th.z < 1400.0:
			th.done = true
	effects.append({"type": "text", "pos": Vector2(CX - 40, 560), "text": "Fumo!", "col": Color(0.85, 0.85, 0.9), "t": 0.0})


func update_smoke(delta: float) -> void:
	if bomb_t >= 0.0:
		bomb_t += delta
		if bomb_t >= BOMB_FLY:
			bomb_t = -1.0
			bomb_burst()
	if smoke_t < 0.0:
		return
	smoke_t += delta
	if smoke_t >= SMOKE_TIME:
		smoke_t = -1.0
		smoke_puffs.clear()
		return
	var center := Vector2(CX, HY + 260.0)
	for pf in smoke_puffs:
		# prima si allarga di colpo, poi (ci corri dentro) si apre verso i bordi e il basso
		pf["v"] *= pow(0.02, delta)
		var out: Vector2 = (pf["p"] - center)
		if smoke_t > 0.9:
			pf["v"] += out.normalized() * (smoke_t - 0.9) * 1500.0 * delta
		pf["p"] += pf["v"] * delta
		pf["r"] = lerpf(pf["r"], pf["rmax"] * (1.0 + maxf(smoke_t - 0.9, 0.0) * 0.6), minf(delta * 7.0, 1.0))


func smoke_density() -> float:
	if smoke_t < 0.0:
		return 0.0
	if smoke_t < 0.25:
		return smoke_t / 0.25
	if smoke_t < 1.1:
		return 1.0
	return clampf(1.0 - (smoke_t - 1.1) / (SMOKE_TIME - 1.1), 0.0, 1.0)


func draw_smoke() -> void:
	if smoke_t < 0.0:
		return
	var dens := smoke_density()
	# velo scuro su tutto lo schermo: dentro la cortina non si vede quasi niente
	draw_rect(Rect2(-60, -60, W + 120, H + 120), Color(0.02, 0.02, 0.04, 0.5 * dens))
	var tex := Fx.soft()
	for pf in smoke_puffs:
		var r: float = pf["r"]
		var sh: float = pf["shade"]
		var c := Color(sh, sh, sh + 0.02, 0.85 * dens)
		var p: Vector2 = pf["p"]
		draw_set_transform(p, float(pf["spin"]) * smoke_t * 0.6, Vector2.ONE)
		draw_texture_rect(tex, Rect2(-r, -r, r * 2.0, r * 2.0), false, c)
		# riccioli piu' chiari sul bordo superiore dei batuffoli
		draw_texture_rect(tex, Rect2(-r * 0.6, -r * 0.95, r * 1.2, r * 1.0), false, Color(sh + 0.2, sh + 0.2, sh + 0.23, 0.42 * dens))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


func draw_bomb() -> void:
	if bomb_t < 0.0:
		return
	var k := bomb_t / BOMB_FLY
	var p := BOMB_FROM.lerp(BOMB_TO, k) + Vector2(0, -260.0 * sin(k * PI))
	draw_bomb_icon(p, lerpf(30.0, 14.0, k), true, bomb_t * 14.0)


func draw_bomb_icon(c: Vector2, r: float, full: bool, rot: float = -0.5) -> void:
	if not full:
		draw_arc(c, r, 0.0, TAU, 24, Color(1, 1, 1, 0.35), 2.0)
		return
	draw_circle(c + Vector2(r * 0.12, r * 0.15), r, Color(0, 0, 0, 0.35))
	draw_circle(c, r, Color("#15131c"))
	draw_circle(c + Vector2(-r * 0.35, -r * 0.35), r * 0.28, Color(1, 1, 1, 0.35))
	var fdir := Vector2.from_angle(rot - PI * 0.5)
	var f0 := c + fdir * r * 0.9
	var f1 := f0 + fdir * r * 0.55 + fdir.orthogonal() * r * 0.2
	draw_line(f0, f1, Color("#b89a6a"), maxf(2.0, r * 0.18))
	var flick := 0.7 + 0.3 * sin(clock * 40.0)
	draw_circle(f1, r * 0.22 * flick, Color(1.0, 0.75, 0.2))
	draw_circle(f1, r * 0.11, Color(1.0, 1.0, 0.8))



# ------------------------- DUELLO DOPO UNA CADUTA -------------------------

func start_duel() -> void:
	if hurt_t > 0.0 or smoke_active():
		return
	duel = Duel.FALL
	duel_t = 0.0
	duel_me = 0.0
	duel_them = 0.0
	duel_push = 0.0
	duel_kick = 0.0
	duel_behind = false
	duel_fast = stage >= 2 and randf() < 0.5
	jump_t = -1.0
	jump_h = 0.0
	swing_t = -1.0
	press_down = false
	slashing = false
	trail.clear()
	demo_swipe = {}
	demo_tap_acc = 0.0
	combo = 0
	camera.add_trauma(0.45)
	effects.append({"type": "text", "pos": Vector2(CX - 40, 640), "text": "Inciampato!", "col": Color(1, 0.85, 0.4), "t": 0.0})
	update_hud()


func end_duel() -> void:
	duel = Duel.NONE
	duel_behind = false
	if camera:
		camera.position = Vector2(W, H) * 0.5


# Barra dei ninja: piu' si va avanti, piu' in fretta si riempie
func duel_enemy_time() -> float:
	return maxf(2.6, 4.2 - 0.15 * float(stage - 1))


func duel_tap() -> void:
	if duel != Duel.LOCK:
		return
	duel_me = minf(duel_me + 1.0 / DUEL_TAPS, 1.0)
	duel_kick = 1.0
	camera.add_trauma(0.14)
	var pts := duel_contacts()
	Fx.hit(self, pts[randi() % 2], 0.6)


func update_duel(delta: float) -> void:
	duel_t += delta
	duel_kick = maxf(duel_kick - delta * 6.0, 0.0)
	match duel:
		Duel.FALL:
			if duel_t >= D_FALL:
				camera.add_trauma(0.6)
				Fx.dust(self, Vector2(CX, 1150), 1.4)
				next_duel(Duel.TURN)
		Duel.TURN:
			if duel_t >= D_TURN * 0.5:
				duel_behind = true
			if duel_t >= D_TURN:
				next_duel(Duel.RUSH)
		Duel.RUSH:
			if duel_t >= D_RUSH:
				camera.add_trauma(0.5)
				for pt in duel_contacts():
					Fx.hit(self, pt, 1.0)
				next_duel(Duel.LOCK)
		Duel.LOCK:
			if demo:
				demo_tap_acc += delta * (2.5 if "--perdi" in OS.get_cmdline_user_args() else 8.5)   # --perdi: prova della sconfitta
				while demo_tap_acc >= 1.0:
					demo_tap_acc -= 1.0
					duel_tap()
			duel_them = minf(duel_them + delta / duel_enemy_time(), 1.0)
			duel_push = lerpf(duel_push, clampf((duel_me - duel_them) * 2.0, -1.0, 1.0), minf(delta * 8.0, 1.0))
			if duel_me >= 1.0:
				# vinci: la tua lama spinge via le loro e un fendente li uccide tutti e due
				kills += 2
				score += 100
				combo = 0
				camera.add_trauma(0.8)
				Juice.hit_stop(0.06)
				for i in 2:
					var body: Vector2 = DL_ORIGIN + (DL_BODY[i] as Vector2) * DL_K
					add_burst(body, Color("#c43b3b"))
					add_burst(body + Vector2(0, 60), Color("#2a2a40"))
					Fx.slash(self, body, Vector2(-1, -0.45).normalized(), 1.6, 1.4)
				effects.append({"type": "text", "pos": Vector2(CX - 70, 560), "text": "Uccisi! +100", "col": Color(1, 0.9, 0.3), "t": 0.0})
				next_duel(Duel.WIN)
			elif duel_them >= 1.0:
				# ti sopraffanno: le loro lame passano. Duello perso = partita finita (tutti i cuori)
				effects.append({"type": "gash", "t": 0.0, "col": Color.RED})
				hurt_t = 0.0
				smoke_t = -1.0
				lose_life(Vector2(CX, 640), "Sopraffatto!")
				for i in lives:
					Fx.heart_break(self, Vector2(48 + i * 52, 113))
				lives = 0
				update_hud()
				next_duel(Duel.LOSE)
			update_hud()
		Duel.WIN, Duel.LOSE:
			if duel_t >= D_END:
				if lives <= 0 and demo and not "--perdi" in OS.get_cmdline_user_args():
					lives = 3          # la demo continua a giocare
				if lives <= 0:
					end_duel()
					game_over("I due ninja ti hanno sopraffatto.")
					return
				next_duel(Duel.BACK)
		Duel.BACK:
			if duel_t >= D_BACK * 0.5 and duel_behind:
				duel_behind = false
				# riparti con un po' di strada libera davanti
				things = things.filter(func(th): return th.kind >= Kind.PINE or th.z > 1100.0)
				obstacle_timer = maxf(obstacle_timer, 1.2)
				spawn_timer = maxf(spawn_timer, 0.8)
			if duel_t >= D_BACK:
				end_duel()
				hurt_t = maxf(hurt_t, 0.5)


func next_duel(d: Duel) -> void:
	duel = d
	duel_t = 0.0


# Vista da terra, sulla schiena: il cielo tra le chiome. Disegno dell'utente "Cielo tra le chiome
# luminose", ritagliato in verticale da tools/grafica/duello/prepara_cielo.py (1000x1600, con margine
# per tremolio e giro di scatto della telecamera). Le chiome "respirano" piano.
const SKY_SIZE := Vector2(1000.0, 1600.0)

func draw_sky_view() -> void:
	var tex: Texture2D = duel_tex["duello_cielo"]
	var sc := 1.0 + 0.012 * sin(clock * 0.9)
	var c := Vector2(W, H) * 0.5
	draw_set_transform(c, 0.006 * sin(clock * 0.6), Vector2(sc, sc))
	draw_texture_rect(tex, Rect2(-SKY_SIZE * 0.5, SKY_SIZE), false)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	# luce che filtra dall'alto a sinistra (dove nel disegno c'e' il sole)
	var g := 0.18 + 0.06 * sin(clock * 1.7)
	draw_texture_rect(Fx.soft(), Rect2(Vector2(-260, -300), Vector2(620, 620)), false, Color(1, 1, 0.85, g))


# Telecamera del duello: cadi in avanti (lo sguardo va a terra e si inclina), ti volti di scatto,
# resti piu' basso (in ginocchio) e poi ti rivolti per ripartire.
func duel_camera() -> void:
	if camera == null:
		return
	if duel == Duel.NONE:
		camera.position = Vector2(W, H) * 0.5
		return
	var off := Vector2.ZERO
	var rot := 0.0
	match duel:
		Duel.FALL:
			var k := pow(clampf(duel_t / D_FALL, 0.0, 1.0), 2.0)
			off = Vector2(30.0 * k, 230.0 * k)
			rot = 0.3 * k
		Duel.TURN:
			var k := clampf(duel_t / D_TURN, 0.0, 1.0)
			off = Vector2(whip_x(k), lerpf(230.0, 0.0, smoothstep(0.0, 1.0, k)))
			rot = lerpf(0.3, 0.0, smoothstep(0.0, 1.0, k))
		Duel.LOCK:
			rot = 0.006 * sin(clock * 37.0) * (0.5 + 0.5 * absf(duel_push))
		Duel.BACK:
			var k := clampf(duel_t / D_BACK, 0.0, 1.0)
			off = Vector2(whip_x(k), 0.0)
	camera.position = Vector2(W, H) * 0.5 + off
	camera.rotation += rot


# Spostamento orizzontale del giro di scatto: va via da un lato e rientra dall'altro
func whip_x(k: float) -> float:
	if k < 0.5:
		return 60.0 * pow(k / 0.5, 2.0)
	return -60.0 * pow(1.0 - (k - 0.5) / 0.5, 2.0)


# Uno strato della scena del duello: `pivot` (px della tela) finisce in DL_ORIGIN + pivot*DL_K + off,
# scalato di sc e ruotato di rot attorno a se'.
func draw_duel_layer(name: String, pivot: Vector2, off: Vector2, sc: float, rot: float, col: Color) -> void:
	draw_set_transform(DL_ORIGIN + pivot * DL_K + off, rot, Vector2.ONE * DL_K * sc)
	draw_texture(duel_tex[name], -pivot, col)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


# Spostamento, scala e rotazione di un ninja (i: 0 sinistra, 1 destra), attorno al punto in cui
# la sua lama preme sulla tua. Se vinci tu arretrano, se vincono loro ti vengono addosso.
func duel_ninja_pose(i: int) -> Array:
	var sd := -1.0 if i == 0 else 1.0
	var off := Vector2(sd * duel_push * 26.0, -duel_push * 22.0)
	var sc := 1.0 - duel_push * 0.07
	var rot := 0.0
	if duel == Duel.LOCK:
		off += Vector2(sin(clock * 41.0 + i), cos(clock * 37.0 + i)) * 3.0
	elif duel == Duel.RUSH:
		# piombano in volo dall'alto, dai due lati
		var k := ease_out(clampf(duel_t / D_RUSH, 0.0, 1.0))
		off = Vector2(sd * 650.0, -750.0).lerp(off, k)
		sc = lerpf(0.45, sc, k)
		rot = sd * -0.5 * (1.0 - k)
	elif duel == Duel.WIN:
		var k := clampf(duel_t / D_END, 0.0, 1.0)
		off += Vector2(sd * 90.0, -60.0) * ease_out(k)
		rot = sd * 0.25 * ease_out(k)
	elif duel == Duel.LOSE:
		var k := ease_out(clampf(duel_t / 0.3, 0.0, 1.0))
		off += Vector2(-sd * 30.0, 120.0) * k        # le lame affondano
		sc *= 1.0 + 0.35 * k
	return [off, sc, rot]


# Punti dove le lame dei ninja premono sulla tua (sullo schermo)
func duel_contacts() -> Array:
	var out: Array = []
	for i in 2:
		out.append(DL_ORIGIN + (DL_CONTACT[i] as Vector2) * DL_K + (duel_ninja_pose(i)[0] as Vector2))
	return out


# La tua katana (strato): spostamento e rotazione attorno all'impugnatura
func duel_katana_layer() -> Array:
	var off := Vector2(0.0, -duel_push * 22.0 - duel_kick * 14.0)
	var rot := -duel_push * 0.02
	var col := Color.WHITE
	match duel:
		Duel.LOCK:
			off += Vector2(sin(clock * 53.0), cos(clock * 47.0)) * (2.0 + 3.0 * absf(duel_push))
		Duel.RUSH:
			var k := smoothstep(0.0, 1.0, clampf(duel_t / (D_RUSH * 0.7), 0.0, 1.0))
			off = Vector2(80.0, 700.0).lerp(off, k)
			rot = lerpf(-0.4, rot, k)
		Duel.WIN:
			# fendente: la punta sale e spazza via tutti e due
			var k := clampf(duel_t / 0.16, 0.0, 1.0)
			rot = 1.25 * ease_out_back(k)
			off = Vector2(-30.0, -40.0) * ease_out(k)
			col.a = 1.0 - smoothstep(0.45, 0.75, duel_t / D_END)
		Duel.LOSE:
			var k := ease_out(clampf(duel_t / 0.25, 0.0, 1.0))
			off += Vector2(30.0, 230.0) * k
			rot = -0.2 * k
			col = Color(1, 1, 1, (0.6 if int(duel_t * 20.0) % 2 == 0 else 1.0) * (1.0 - smoothstep(0.5, 1.0, duel_t / D_END)))
	return [off, rot, col]


func draw_duel_katana() -> void:
	var rest_pos := FP_OFF + KATANA_GRIP * FP_K
	match duel:
		Duel.FALL:
			var k := pow(clampf(duel_t / D_FALL, 0.0, 1.0), 2.0)
			draw_set_transform(rest_pos + Vector2(60.0 * k, 900.0 * k), KATANA_REST + 0.6 * k, Vector2.ONE * FP_K)
			draw_texture(katana_tex, -(KATANA_GRIP + KATANA_ORIGIN))
			draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
			return
		Duel.TURN:
			return
		Duel.BACK:
			var k := clampf(duel_t / D_BACK, 0.0, 1.0)
			if k < 0.5:
				return
			draw_set_transform(rest_pos + Vector2(0.0, 600.0 * (1.0 - smoothstep(0.5, 1.0, k))), KATANA_REST, Vector2.ONE * FP_K)
			draw_texture(katana_tex, -(KATANA_GRIP + KATANA_ORIGIN))
			draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
			return
	var kl: Array = duel_katana_layer()
	var off: Vector2 = kl[0]
	var rot: float = kl[1]
	var col: Color = kl[2]
	# mano sinistra aperta: segue la katana, nel fendente si toglie di mezzo
	var hoff := off * 0.6
	if duel == Duel.WIN:
		hoff = Vector2(-80.0, 600.0) * ease_out(clampf(duel_t / 0.3, 0.0, 1.0))
	elif duel == Duel.LOSE:
		hoff = off
	draw_duel_layer("duello_mano", Vector2(330.0, 950.0), hoff, 1.0, 0.0, col)
	if duel == Duel.WIN and duel_t < 0.22:
		# scia della punta nel fendente
		var pts := PackedVector2Array()
		for i in 10:
			var kk := ease_out_back(clampf((duel_t - i * 0.012) / 0.16, 0.0, 1.0))
			var g := DL_ORIGIN + DL_GRIP * DL_K + Vector2(-30.0, -40.0) * kk
			pts.append(g + ((DL_TIP - DL_GRIP) * DL_K).rotated(1.25 * kk))
		for i in range(1, pts.size()):
			var f := 1.0 - float(i) / pts.size()
			draw_line(pts[i - 1], pts[i], Color(1, 1, 1, 0.9 * f), 8.0 + 40.0 * f)
	draw_duel_layer("duello_katana", DL_GRIP, off, 1.0, rot, col)
	if duel == Duel.LOCK or (duel == Duel.RUSH and duel_t > D_RUSH * 0.8):
		# scintille dove le lame si toccano
		for pt in duel_contacts():
			var n := 3 + int(duel_kick * 5.0)
			for i in n:
				var a := randf() * TAU
				var ln := randf_range(10.0, 34.0) * (1.0 + duel_kick)
				draw_line(pt, pt + Vector2.from_angle(a) * ln, Color(1.0, 0.92, 0.55, randf_range(0.5, 1.0)), randf_range(2.0, 4.0))
			draw_circle(pt, 9.0 + 8.0 * duel_kick, Color(1.0, 1.0, 0.85, 0.85))


# I due ninja volanti del disegno: piombano dall'alto, spingono le lame sulla tua,
# poi il fendente li uccide (lampo bianco, sangue, spariscono) oppure le loro lame affondano.
func draw_duel_ninjas() -> void:
	if duel != Duel.RUSH and duel != Duel.LOCK and duel != Duel.WIN and duel != Duel.LOSE:
		return
	for i in 2:
		var pose: Array = duel_ninja_pose(i)
		var col := Color.WHITE
		if duel == Duel.WIN:
			var k := clampf(duel_t / D_END, 0.0, 1.0)
			col.a = 1.0 - smoothstep(0.12, 0.55, k)
			if duel_t < 0.14:
				col = Color(3.0, 3.0, 3.0, 1.0)     # lampo bianco del colpo
		elif duel == Duel.LOSE:
			col.a = 1.0 - smoothstep(0.5, 1.0, duel_t / D_END)
		draw_duel_layer("duello_ninja_sx" if i == 0 else "duello_ninja_dx", DL_CONTACT[i], pose[0], pose[1], pose[2], col)


# Giro di scatto: lo schermo si scurisce con strisce orizzontali (effetto mosso)
func draw_duel_overlay() -> void:
	var a := 0.0
	if duel == Duel.TURN:
		a = sin(PI * clampf(duel_t / D_TURN, 0.0, 1.0))
	elif duel == Duel.BACK:
		a = sin(PI * clampf(duel_t / D_BACK, 0.0, 1.0))
	elif duel == Duel.FALL:
		a = 0.55 * smoothstep(0.6, 1.0, duel_t / D_FALL)
	if a <= 0.01:
		return
	draw_rect(Rect2(-200, -200, W + 400, H + 1200), Color(0.10, 0.11, 0.07, 0.88 * a))
	if duel != Duel.FALL:
		for i in 26:
			var y := randf_range(-100.0, H + 300.0)
			var x := randf_range(-200.0, W)
			draw_line(Vector2(x, y), Vector2(x + randf_range(200.0, 600.0), y), Color(0.95, 0.92, 0.7, 0.25 * a), randf_range(2.0, 7.0))


# Le due barre del duello: la tua (oro) e quella dei ninja (rossa)
func draw_duel_hud() -> void:
	if duel != Duel.LOCK and duel != Duel.RUSH:
		return
	var font := ThemeDB.fallback_font
	var base := Vector2(80.0, 250.0)
	var bw := W - 160.0
	var show := 1.0 if duel == Duel.LOCK else clampf((duel_t - D_RUSH * 0.6) / (D_RUSH * 0.4), 0.0, 1.0)
	if show <= 0.0:
		return
	var pulse := 1.0 + 0.08 * sin(clock * 14.0)
	var title := "TOCCA VELOCE!"
	var fs := int(52.0 * pulse)
	var tw := font.get_string_size(title, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	draw_string_outline(font, Vector2(CX - tw * 0.5, base.y), title, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, 10, Color(0, 0, 0, 0.8 * show))
	draw_string(font, Vector2(CX - tw * 0.5, base.y), title, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color(1, 0.95, 0.6, show))
	var rows: Array = [["TU", duel_me, Color("#f2c94c")], ["NINJA", duel_them, Color("#d63a3a")]]
	for i in 2:
		var y := base.y + 34.0 + i * 62.0
		var r := Rect2(base.x + 110.0, y, bw - 110.0, 40.0)
		draw_string_outline(font, Vector2(base.x, y + 32.0), rows[i][0], HORIZONTAL_ALIGNMENT_LEFT, -1, 34, 8, Color(0, 0, 0, 0.8 * show))
		draw_string(font, Vector2(base.x, y + 32.0), rows[i][0], HORIZONTAL_ALIGNMENT_LEFT, -1, 34, Color(1, 1, 1, show))
		draw_rect(r.grow(5.0), Color(0, 0, 0, 0.65 * show))
		var fill: float = rows[i][1]
		var c: Color = rows[i][2]
		c.a = show
		draw_rect(Rect2(r.position, Vector2(r.size.x * fill, r.size.y)), c)
		if i == 0 and duel_kick > 0.0:
			draw_rect(Rect2(r.position, Vector2(r.size.x * fill, r.size.y)), Color(1, 1, 1, 0.5 * duel_kick))
		draw_rect(r.grow(5.0), Color(1, 1, 1, 0.9 * show), false, 3.0)


# ------------------------- DEMO (solo per registrare il video di prova) -------------------------
# Gioca da solo: schiva barriere e carretti, salta i tronchi, taglia i ninja con uno "slide".
func demo_ai(delta: float, v: float) -> void:
	var danger := {-1: 0.0, 0: 0.0, 1: 0.0}
	for th in things:
		if th.dead_t >= 0.0:
			continue
		var lane := clampi(int(round(th.lat)), -1, 1)
		if th.kind == Kind.BARRIER or th.kind == Kind.CART:
			var vv: float = v + (th.extra if th.kind == Kind.CART else 0.0)
			var t_hit: float = (th.z - CONTACT_Z) / vv
			var t_end: float = t_hit + ((CART_LEN + 80.0) / vv if th.kind == Kind.CART else 0.2)
			if t_end > -0.1 and t_hit < 1.1:
				danger[lane] += 1.0
		elif th.kind == Kind.LOG:
			var t_hit2: float = (th.z - CONTACT_Z) / v
			if lane == target_lane and t_hit2 > 0.0 and t_hit2 < 0.2:
				if not demo_fall_done and distance > 25.0 and hurt_t <= 0.0 and not smoke_active():
					demo_fall_done = true
					th.spare = true      # questo lo prende in pieno: per mostrare il duello
				if not th.spare:
					do_jump()
	if danger[target_lane] > 0.0:
		for cand in [target_lane - 1, target_lane + 1, target_lane - 2, target_lane + 2]:
			if cand >= -1 and cand <= 1 and danger[cand] == 0.0:
				change_lane(signi(cand - target_lane))
				break
	# bomba fumogena quando un ninja sta per colpire (per mostrarla nel video)
	for th in things:
		if th.atk_t >= 0.0 and th.atk_t < 0.12 and bombs > 0 and randf() < 0.5:
			throw_bomb()
			break
	# taglio
	if demo_swipe.is_empty():
		for th in things:
			if (th.kind == Kind.NINJA or th.kind == Kind.FAST) and th.dead_t < 0.0 and not th.spare and th.z < 620.0 and th.z > 120.0:
				var right: bool = th.lat < run_lat
				demo_swipe = {"th": th, "k": 0.0, "right": right, "last": Vector2.ZERO}
				break
	if not demo_swipe.is_empty():
		var th: Thing = demo_swipe["th"]
		var c := screen_center(th)
		var dir := Vector2(1.0 if demo_swipe["right"] else -1.0, 0.45)
		var a := c - dir * 150.0
		var b := c + dir * 150.0
		var k: float = demo_swipe["k"]
		var p := a.lerp(b, k)
		if k == 0.0:
			slashing = true
			kz_swipe_hit = false
			start_swing(demo_swipe["right"])
			trail.clear()
			trail.append({"p": p, "t": 0.0})
		else:
			slash_segment(demo_swipe["last"], p)
			trail.append({"p": p, "t": 0.0})
		demo_swipe["last"] = p
		demo_swipe["k"] = k + delta / 0.12
		if k >= 1.0:
			demo_swipe = {}
			slashing = false
			swipe_hits = 0


# ------------------------- BOSS: KAZE, LAMA DEL VENTO -------------------------
# Ogni BOSS_EVERY tappe un ninja bianco ti corre accanto (nella corsia vicina, un po' avanti)
# e prova a ferirti con la spada; intanto gli ostacoli continuano ad arrivare.
# Per ferirlo devi colpirlo 3 volte di fila in fretta (entro KZ_CHAIN s l'una dall'altra):
# le prime due le para, la terza lo ferisce. Tre ferite e cade.
# Il suo attacco: alza la spada (KZ_WIND s), poi colpisce chi e' nella corsia accanto a lui.
# Si evita spostandosi dall'altra parte, o colpendolo mentre carica (lui para e rinuncia).

func boss_due() -> bool:
	return stage > boss_beaten_stage and stage % BOSS_EVERY == 0 and kz == null


func start_boss() -> void:
	kz = Thing.new()
	kz.kind = Kind.KAZE
	kz_lane = pick_kz_lane(true)
	kz_side = signf(kz_lane - target_lane)
	kz.lat = kz_lane + kz_side * 3.0
	kz.z = KZ_Z + 400.0
	kz_state = KzState.ENTER
	kz_t = 0.0
	kz_wounds = 0
	kz_chain = 0
	kz_jump_t = -1.0
	kz_next_atk = 2.5
	kz_next_switch = randf_range(4.0, 7.0)
	kz_reconsider = 0.0
	things.append(kz)
	show_banner("KAZE, LAMA DEL VENTO\nColpiscilo 3 volte di fila quando e' nella corsia accanto: le prime 2 le para, la terza lo ferisce!")
	camera.add_trauma(0.4)


func end_boss() -> void:
	if kz != null:
		things.erase(kz)
	kz = null


# Ostacoli che stanno per arrivare addosso a Kaze nella corsia `lane` (entro `horizon` secondi).
# Restituisce [secondi al contatto, true se sono tutti da saltare (ostacoli bassi)], oppure [99, true].
func kz_danger(lane: int, v: float, horizon: float = 0.9) -> Array:
	var t_min := 99.0
	var jumpable := true
	for th in things:
		if not (th.kind == Kind.LOG or th.kind == Kind.BARRIER or th.kind == Kind.CART):
			continue
		if int(round(th.lat)) != lane:
			continue
		var vv: float = v + (th.extra if th.kind == Kind.CART else 0.0)
		var length: float = CART_LEN if th.kind == Kind.CART else 40.0
		var t_hit: float = (th.z - kz.z - 40.0) / vv
		var t_end: float = (th.z + length - kz.z + 40.0) / vv
		if t_end > 0.0 and t_hit < horizon:
			t_min = minf(t_min, maxf(t_hit, 0.0))
			if th.kind != Kind.LOG:
				jumpable = false
	return [t_min, jumpable]


# Corsia dove andare: mai la tua; meglio quella accanto a te e libera da ostacoli.
# `near` = false: ogni tanto si allontana apposta (corsia a due di distanza, fuori dalla tua portata).
func pick_kz_lane(near: bool) -> int:
	var v := scroll_speed()
	var me := target_lane
	var best := kz_lane
	var best_score := -1e9
	for c in [-1, 0, 1]:
		if c == me:
			continue
		var sc := 0.0
		var adj: bool = absi(c - me) == 1
		sc += 3.0 if adj == near else 0.0
		if kz != null:
			var d: Array = kz_danger(c, v, 1.3)
			if d[0] < 99.0:
				sc -= 2.0 if d[1] else 10.0      # da evitare: i tronchi si saltano, il resto no
			sc -= absf(c - kz.lat) * 0.3        # a parita', la corsia piu' vicina
		sc += randf() * 0.2
		if sc > best_score:
			best_score = sc
			best = c
	return best


# Cambia corsia; se deve passarti davanti (dall'altro lato) lo fa con un salto
func kz_go_lane(c: int) -> void:
	if c == kz_lane:
		return
	if signf(c - run_lat) != signf(kz.lat - run_lat) and kz_jump_t < 0.0:
		kz_jump_t = 0.0
	kz_lane = c


func kz_reach() -> bool:
	return absf(kz.lat - run_lat) < 1.45


func update_boss(delta: float, v: float) -> void:
	if kz == null:
		return
	kz.t += delta
	kz_t += delta
	if kz_jump_t >= 0.0:
		kz_jump_t += delta
		if kz_jump_t >= KZ_JUMP:
			kz_jump_t = -1.0
	if absf(kz.lat - run_lat) > 0.3:
		kz_side = signf(kz.lat - run_lat)
	# il filo della catena si spezza se sei lento
	if kz_chain > 0 and clock - kz_last_hit > KZ_CHAIN:
		kz_chain = 0
		effects.append({"type": "text", "pos": screen_center(kz) + Vector2(0, -60), "text": "Troppo lento!", "col": Color(0.8, 0.85, 0.95), "t": 0.0})

	# --- schiva tutti gli ostacoli: salta quelli bassi, per gli altri cambia corsia ---
	if kz_state != KzState.DOWN:
		var d: Array = kz_danger(kz_lane, v)
		if d[0] < 99.0:
			if d[1]:
				if d[0] < 0.22 and kz_jump_t < 0.0:
					kz_jump_t = 0.0
			else:
				var c := pick_kz_lane(true)
				if c != kz_lane:
					kz_go_lane(c)
				elif kz_jump_t < 0.0 and d[0] < 0.22:
					kz_jump_t = 0.0      # nessuna corsia libera: salta anche questo
			if kz_state == KzState.WIND and not d[1]:
				set_kz(KzState.RUN)      # meglio rinunciare all'attacco
		# se gli finisci davanti (o lo lasci lontano) si risistema, dopo un attimo
		kz_reconsider -= delta
		var adj: bool = absi(kz_lane - target_lane) == 1
		if kz_lane == target_lane or (not adj and kz_far_t <= 0.0):
			if kz_reconsider <= 0.0 or kz_lane == target_lane:
				kz_go_lane(pick_kz_lane(true))
				kz_reconsider = randf_range(0.5, 1.1)
		elif adj:
			kz_reconsider = randf_range(0.5, 1.1)
		kz_far_t = maxf(kz_far_t - delta, 0.0)
		var lat_speed := KZ_LAT_SPEED * (0.5 if kz_state == KzState.HURT else 1.0)
		var goal := float(kz_lane)
		if kz_state == KzState.WIND:
			goal = kz_lane - kz_side * 0.4   # si sporge verso di te per colpire
		kz.lat = move_toward(kz.lat, goal, delta * lat_speed)

	var bob := sin(kz.t * 2.3) * 15.0
	match kz_state:
		KzState.ENTER:
			kz.z = move_toward(kz.z, KZ_Z, delta * 400.0)
			if kz_t > 1.2:
				set_kz(KzState.RUN)
		KzState.RUN:
			kz.z = move_toward(kz.z, KZ_Z + bob, delta * 200.0)
			# ogni tanto si allontana apposta: con una corsia in mezzo non lo raggiungi
			kz_next_switch -= delta
			if kz_next_switch <= 0.0:
				kz_next_switch = randf_range(4.0, 7.0)
				var far := pick_kz_lane(false)
				if absi(far - target_lane) == 2:
					kz_go_lane(far)
					kz_far_t = randf_range(1.2, 2.0)
			kz_next_atk -= delta
			var ready: bool = absi(kz_lane - target_lane) == 1 and absf(kz.lat - kz_lane) < 0.1 and kz_jump_t < 0.0
			if kz_next_atk <= 0.0 and ready and kz_danger(kz_lane, v, 1.2)[0] >= 99.0:
				set_kz(KzState.WIND)
				if demo and randf() < 0.6:
					change_lane(-int(kz_side))   # demo: si scansa
		KzState.WIND:
			# si avvicina e alza la spada
			kz.z = move_toward(kz.z, KZ_ATK_Z, delta * 500.0)
			if kz_t >= kz_wind_time():
				set_kz(KzState.STRIKE)
				if absf(kz.lat - run_lat) < 0.85 and not smoke_active():
					effects.append({"type": "gash", "t": 0.0, "col": Color.RED})
					lose_life(screen_center(kz), "Kaze ti ha colpito!")
				else:
					effects.append({"type": "text", "pos": screen_center(kz) + Vector2(0, -60), "text": "Schivato!", "col": Color(0.6, 0.95, 1.0), "t": 0.0})
		KzState.STRIKE:
			if kz_t >= 0.4:
				set_kz(KzState.RUN)
		KzState.BLOCK:
			kz.z = move_toward(kz.z, KZ_Z + bob, delta * 200.0)
			if kz_t >= 0.28:
				set_kz(KzState.RUN)
		KzState.HURT:
			# barcolla e resta un po' indietro, poi ti raggiunge di nuovo
			kz.z = move_toward(kz.z, KZ_Z + 200.0, delta * 600.0)
			if kz_t >= 1.3:
				set_kz(KzState.RUN)
		KzState.DOWN:
			kz.z -= v * delta * 0.9           # resta a terra: lo superi
			kz.lat += kz_side * delta * 1.5
			if kz_t >= 1.6:
				end_boss()
				boss_beaten_stage = stage
				score += BOSS_SCORE
				show_banner("Kaze e' caduto nel sottobosco!\n+%d punti" % BOSS_SCORE)
				update_hud()


func set_kz(st: KzState) -> void:
	kz_state = st
	kz_t = 0.0
	if st == KzState.RUN:
		kz_next_atk = randf_range(2.2, 3.8) * maxf(1.0 - 0.15 * kz_wounds, 0.6)


# la carica si accorcia a ogni ferita (si arrabbia)
func kz_wind_time() -> float:
	return KZ_WIND - 0.08 * kz_wounds


func kz_hittable() -> bool:
	return kz != null and kz_state in [KzState.RUN, KzState.WIND, KzState.STRIKE, KzState.BLOCK]


# Il tuo taglio passa su Kaze (una volta per gesto)
func kz_slash(a: Vector2, b: Vector2) -> void:
	if not kz_hittable() or kz_swipe_hit:
		return
	if dist_to_segment(screen_center(kz), a, b) > hit_radius(kz) * 1.1:
		return
	kz_swipe_hit = true
	if not kz_reach():
		# c'e' una corsia in mezzo: la spada non ci arriva
		effects.append({"type": "text", "pos": screen_center(kz) + Vector2(0, -60), "text": "Troppo lontano!", "col": Color(0.8, 0.85, 0.95), "t": 0.0})
		return
	var at := screen_center(kz)
	var dir := (b - a).normalized()
	if kz_chain > 0 and clock - kz_last_hit > KZ_CHAIN:
		kz_chain = 0
	kz_chain += 1
	kz_last_hit = clock
	sword_timer = 0.26
	if kz_chain < 3:
		# parata: scintille e clangore, e se stava caricando rinuncia all'attacco
		set_kz(KzState.BLOCK)
		Fx.slash(self, at + Vector2(0, -40), dir, 0.8, 0.7)
		add_burst(at + Vector2(0, -40), Color(1.0, 0.92, 0.5))
		camera.add_trauma(0.3)
		effects.append({"type": "text", "pos": at + Vector2(0, -60), "text": "Parata %d/3" % kz_chain, "col": Color(1.0, 0.92, 0.6), "t": 0.0})
		return
	kz_chain = 0
	kz_wounds += 1
	Fx.slash(self, at, dir, 1.4, 1.1)
	add_burst(at, Color("#c43b3b"))
	camera.add_trauma(0.75)
	Juice.hit_stop(0.06)
	score += 150
	update_hud()
	if kz_wounds >= KZ_WOUNDS:
		set_kz(KzState.DOWN)
		effects.append({"type": "text", "pos": at + Vector2(0, -60), "text": "Sconfitto!", "col": Color(1.0, 0.85, 0.3), "t": 0.0})
	else:
		set_kz(KzState.HURT)
		effects.append({"type": "text", "pos": at + Vector2(0, -60), "text": "Ferito! +150", "col": Color(1.0, 0.4, 0.35), "t": 0.0})


func draw_kaze(th: Thing) -> void:
	var s := proj_s(th.z)
	var pos := proj(th.lat, th.z)
	var col := fog_color(fog(th.z, 1300.0, 3500.0, 0.55))
	var lift := 0.0
	if kz_jump_t >= 0.0:
		var k := kz_jump_t / KZ_JUMP
		lift = 4.0 * k * (1.0 - k) * 260.0 * s
	draw_shadow(pos, s * ENEMY_SCALE * (1.0 - lift / 900.0), 22.0)
	pos += Vector2(0, 3.0 * s - lift)
	var flip := kz_side < 0.0
	var sc := s * K_EN
	match kz_state:
		KzState.WIND:
			var jit := Vector2(sin(kz_t * 70.0), 0.0) * 3.0 * s
			Sprites.draw(self, "kaze_attack", 0, pos + jit, sc, flip, col)
			# lampo sulla lama alzata: sta per colpire
			var a := 0.5 + 0.5 * sin(kz_t * 30.0)
			var g := pos + Vector2((-14.0 if flip else 14.0) * sc, -60.0 * sc)
			draw_texture_rect(Fx.soft(), Rect2(g - Vector2(90, 90), Vector2(180, 180)), false, Color(1, 0.35, 0.25, 0.6 * a))
		KzState.STRIKE:
			Sprites.draw(self, "kaze_attack", 1 + mini(int(kz_t / 0.13), 2), pos, sc, flip, col)
		KzState.BLOCK:
			Sprites.draw(self, "kaze_block", 0, pos + Vector2((6.0 if flip else -6.0) * s, 0), sc, flip, col)
		KzState.HURT:
			var c2 := col.lerp(Color(1, 0.5, 0.5), 0.5 if int(kz_t * 12.0) % 2 == 0 else 0.0)
			Sprites.draw(self, "kaze_hurt", 0, pos + Vector2(sin(kz_t * 40.0) * 5.0 * s, 0), sc, flip, c2)
		KzState.DOWN:
			var k := clampf(kz_t / 0.6, 0.0, 1.0)
			var c3 := col
			c3.a = clampf((1.6 - kz_t) / 0.5, 0.0, 1.0)
			Sprites.draw(self, "kaze_hurt", 0, pos, sc, flip, c3, 0.0, false, kz_side * k * 1.45)
		_:
			Sprites.draw(self, "kaze_run", int(th.t * 14.0), pos, sc, flip, col)
	# catena dei colpi: 3 tacche sopra la testa, con il tempo che resta per il colpo dopo
	if kz_chain > 0 and kz_state != KzState.DOWN:
		var top := pos + Vector2(0, -60.0 * sc)
		var left := clampf(1.0 - (clock - kz_last_hit) / KZ_CHAIN, 0.0, 1.0)
		for i in 3:
			var c := top + Vector2((i - 1) * 40.0, 0)
			draw_circle(c, 15.0, Color(0.1, 0.1, 0.15, 0.8))
			draw_circle(c, 11.0, Color(1.0, 0.85, 0.3) if i < kz_chain else Color(0.35, 0.35, 0.4))
		draw_rect(Rect2(top + Vector2(-60, 24), Vector2(120 * left, 8)), Color(1.0, 0.85, 0.3, 0.9))


func draw_boss_hud() -> void:
	if kz == null:
		return
	var font := ThemeDB.fallback_font
	var y := 250.0
	draw_string_outline(font, Vector2(0, y), "KAZE, LAMA DEL VENTO", HORIZONTAL_ALIGNMENT_CENTER, W, 30, 8, Color(0.02, 0.06, 0.08))
	draw_string(font, Vector2(0, y), "KAZE, LAMA DEL VENTO", HORIZONTAL_ALIGNMENT_CENTER, W, 30, Color(0.85, 1.0, 1.0))
	# tre ferite da infliggere
	for i in KZ_WOUNDS:
		var r := Rect2(W * 0.5 - 150.0 + i * 104.0, y + 12.0, 92.0, 20.0)
		draw_rect(r.grow(3.0), Color(0.05, 0.08, 0.1, 0.85))
		draw_rect(r, Color(0.2, 0.75, 0.75) if i >= kz_wounds else Color(0.3, 0.1, 0.12))


func demo_boss(delta: float) -> void:
	if not kz_hittable() or not demo_swipe.is_empty() or not kz_reach() or absf(kz.lat - run_lat) < 0.6:
		return
	demo_kz_t -= delta
	if demo_kz_t > 0.0:
		return
	if kz_chain == 0 and kz_state == KzState.WIND and randf() < 0.5:
		return
	if kz_chain == 0 and randf() < 0.3:
		demo_kz_t = 0.8      # ogni tanto aspetta (per vedere gli attacchi)
		return
	var right: bool = kz.lat < run_lat
	demo_swipe = {"th": kz, "k": 0.0, "right": right, "last": Vector2.ZERO}
	demo_kz_t = 0.32 if randf() < 0.85 else 1.2   # a volte troppo lento: la catena si spezza
