extends Node2D
class_name BossDuello

# ---------------------------------------------------------------
#  BOSS DEL CAPITOLO 1: duello in prima persona a colpi di shuriken
#  contro il Jonin dell'Ombra Rossa (sprite boss_idle/throw/hurt,
#  dal disegno dell'utente con tools/grafica/ninja/boss1_utente.py --install).
#  - Il boss non sta mai fermo: corre a destra e a sinistra, fa salti
#    rapidi e capriole (i mirini si muovono con lui).
#  - MIRINI ROSSI (veloci): compaiono a caso sulla sagoma del boss.
#    Toccali prima che si chiudano: il tuo shuriken va a segno.
#    Se arrivi tardi lui schiva: scarto di lato, teletrasporto o
#    sostituzione con un tronco di legno (kawarimi).
#  - MIRINI BLU (lenti): seguono gli shuriken che il boss ti lancia.
#    Toccali per intercettarli; se arrivano, perdi una vita.
#  - Toccare a vuoto costa un attimo di ricarica (niente tocchi a raffica).
#  Il nodo e' creato da main.gd (start_boss) e gli parla coi segnali.
# ---------------------------------------------------------------

signal damaged          # uno shuriken del boss ti ha preso
signal defeated         # boss sconfitto (dopo l'animazione di caduta)
signal scored(points: int, pos: Vector2)

const W := 720.0
const H := 1280.0
const BOSS_SCALE := 8.0          # sprite 80x92 logici -> ~740 px di altezza
const BODY_MID := 46.0           # centro del corpo (unita' logiche dai piedi): perno delle capriole
const FEET_Y := 1150.0
const LOG_SHEET := "res://assets/capitolo1_castello/boss_legno.png"
const LOG_K := 2.44              # scala di boss_legno.png: il boss del segno alto come in boss_idle
const LOG_SWAP := 0.32           # quando il vortice lascia il posto al tronco
const X_MIN := 170.0
const X_MAX := 550.0
const INTRO_TIME := 2.2
const TARGET_R := 54.0           # raggio dei mirini rossi
const MISS_COOLDOWN := 0.45      # tocco a vuoto
const HIT_COOLDOWN := 0.08
const PLAYER_SHOT_TIME := 0.13   # volo del tuo shuriken fino al bersaglio
# Punti del corpo dove compaiono i mirini rossi (x, altezza dai piedi) in unita' logiche dello sprite
const BODY_SPOTS := [Vector2(0, 74), Vector2(0, 57), Vector2(0, 43), Vector2(-17, 57), Vector2(17, 57),
		Vector2(-6, 28), Vector2(7, 28), Vector2(-9, 12), Vector2(10, 12), Vector2(-20, 44), Vector2(20, 44)]

enum Phase { INTRO, FIGHT, DOWN }
enum Evade { NONE, DODGE, TELEPORT, LOG }

var tier := 1                    # 1 al primo boss, poi sale ogni volta che torna
var demo := false
var phase: Phase = Phase.INTRO
var t_phase := 0.0
var t := 0.0
var hp := 10
var max_hp := 10

# --- movimento ---
var boss_x := 360.0
var run_to := 360.0              # corsa laterale: punto verso cui sta andando
var run_pause := 0.0
var jump_t := -1.0               # >= 0 durante un salto
var jump_dur := 0.5
var jump_h := 250.0
var jump_from := 360.0
var jump_to := 360.0
var jump_spin := 0.0             # giri della capriola (0 = salto semplice, +-1 = capriola)
var next_jump := 1.6
var lift := 0.0                  # altezza da terra in questo fotogramma
var spin := 0.0                  # rotazione in questo fotogramma
var lean := 0.0

# --- schivate (quando un mirino rosso scade) ---
var evade: Evade = Evade.NONE
var evade_t := 0.0
var evade_from := 360.0
var evade_to := 360.0
var vanished := false              # sparito (teletrasporto / kawarimi)
var ghosts: Array = []           # immagini residue dello scarto: {x, y, rot, t}
var ghost_cd := 0.0
var logs: Array = []             # tronchi della sostituzione: {x, t, dir}

var hurt_t := 0.0
var throw_t := -1.0              # >= 0 durante il lancio (carica -> rilascio -> fine)
var next_throw := 2.0
var next_target := 0.6
var cooldown := 0.0
var demo_t := 0.0
var targets: Array = []          # mirini rossi: {spot, off, t, life}
var incoming: Array = []         # shuriken del boss: {from, to, t, life, spin}
var shots: Array = []            # i tuoi shuriken in volo: {to, t}
var bits: Array = []             # scritte: {pos, text, t, col}
var bg: Dictionary = {}


func setup(p_tier: int, p_demo: bool) -> void:
	tier = maxi(p_tier, 1)
	demo = p_demo
	max_hp = 10 + 4 * (tier - 1)
	hp = max_hp
	for n in ["sky", "clouds", "mountains", "treeline", "ground"]:
		bg[n] = load("res://assets/capitolo1_castello/%s.png" % n)


# ------------------------- DIFFICOLTA' -------------------------

func speed() -> float:
	return 1.0 + 0.18 * (tier - 1)

# quanto resta aperto un mirino rosso: poco, bisogna essere rapidi (ancora meno quando e' ferito)
func target_life() -> float:
	var hurt_k := 1.0 - float(hp) / max_hp
	return maxf(0.85 / speed() - 0.2 * hurt_k, 0.5)

func target_every() -> float:
	return maxf(0.7 / speed(), 0.4)

# tempo di volo degli shuriken nemici (mirini blu: c'e' tempo per mirare)
func incoming_life() -> float:
	return maxf(2.1 / speed(), 1.3)

func throw_every() -> float:
	return maxf(3.0 / speed(), 1.6)

func stars_per_throw() -> int:
	var low := hp <= max_hp / 2
	return mini(1 + (1 if low else 0) + (tier - 1), 3)

# velocita' della corsa laterale (px/s)
func run_speed() -> float:
	return 300.0 * speed() * (1.0 + 0.4 * (1.0 - float(hp) / max_hp))


# ------------------------- LOOP -------------------------

func _process(delta: float) -> void:
	t += delta
	t_phase += delta
	cooldown = maxf(cooldown - delta, 0.0)
	hurt_t = maxf(hurt_t - delta, 0.0)
	for b in bits:
		b["t"] += delta
	bits = bits.filter(func(b): return b["t"] < 0.9)
	for g in ghosts:
		g["t"] += delta
	ghosts = ghosts.filter(func(g): return g["t"] < 0.35)
	for l in logs:
		l["t"] += delta
		if not l["poof"] and l["t"] >= LOG_SWAP and ResourceLoader.exists(LOG_SHEET):
			l["poof"] = true   # dal vortice esce il tronco
			Fx.poof(get_parent(), Vector2(l["x"], FEET_Y - 300), 80, false, 1.4)
	logs = logs.filter(func(l): return l["t"] < 1.6)
	for sh in shots:
		sh["t"] += delta
	shots = shots.filter(func(sh): return sh["t"] < PLAYER_SHOT_TIME)
	match phase:
		Phase.INTRO:
			if t_phase >= INTRO_TIME:
				phase = Phase.FIGHT
				t_phase = 0.0
		Phase.FIGHT:
			update_fight(delta)
		Phase.DOWN:
			lift = maxf(lift - 900.0 * delta, 0.0)
			spin = 0.0
			if t_phase >= 1.6:
				defeated.emit()
				set_process(false)
	queue_redraw()


func busy() -> bool:
	return evade != Evade.NONE or throw_t >= 0.0


func update_fight(delta: float) -> void:
	if evade != Evade.NONE:
		update_evade(delta)
	else:
		update_move(delta)

	# mirini rossi: solo quando e' visibile e non sta schivando o lanciando
	next_target -= delta
	if next_target <= 0.0 and targets.size() < 2 and not busy():
		spawn_target()
		next_target = target_every() * randf_range(0.8, 1.3)
	for tg in targets:
		tg["t"] += delta
	for tg in targets:
		if tg["t"] >= tg["life"]:   # troppo tardi: schiva
			targets.clear()
			start_evade()
			break

	# lancio: si ferma, carica 0.45 s (fotogramma 0), rilascio (1), fine del gesto (2)
	if throw_t < 0.0:
		next_throw -= delta
		if next_throw <= 0.0 and evade == Evade.NONE and jump_t < 0.0:
			throw_t = 0.0
			targets.clear()
	else:
		var before := throw_t
		throw_t += delta
		if before < 0.45 and throw_t >= 0.45:
			release_stars()
		if throw_t >= 0.85:
			throw_t = -1.0
			next_throw = throw_every() * randf_range(0.85, 1.2)

	# shuriken nemici in arrivo
	for s in incoming:
		s["t"] += delta
		if s["t"] >= s["life"]:
			s["dead"] = true
			hit_player(s["to"])
	incoming = incoming.filter(func(s): return not s.get("dead", false))

	if demo:
		demo_play(delta)


# Corsa a destra e sinistra, salti rapidi e capriole
func update_move(delta: float) -> void:
	spin = 0.0
	lift = 0.0
	if jump_t >= 0.0:
		jump_t += delta
		var k := clampf(jump_t / jump_dur, 0.0, 1.0)
		boss_x = lerpf(jump_from, jump_to, k)
		lift = 4.0 * k * (1.0 - k) * jump_h
		spin = jump_spin * TAU * ease(k, -1.6)
		lean = 0.0
		if k >= 1.0:
			jump_t = -1.0
			lift = 0.0
			spin = 0.0
			get_parent().add_shake(0.12)
			Fx.dust(get_parent(), Vector2(boss_x, FEET_Y), 0.8)
		return
	if throw_t >= 0.0:
		lean = move_toward(lean, 0.0, delta * 2.0)
		return
	# salto o capriola (anche di lato)
	next_jump -= delta
	if next_jump <= 0.0:
		jump_t = 0.0
		jump_from = boss_x
		jump_to = clampf(boss_x + randf_range(-260, 260), X_MIN, X_MAX)
		var flip := randf() < 0.55
		jump_spin = (signf(jump_to - jump_from + 0.01) if flip else 0.0)
		jump_dur = (0.62 if flip else 0.45) / sqrt(speed())
		jump_h = randf_range(260, 360) if flip else randf_range(160, 250)
		next_jump = randf_range(1.3, 2.6) / speed()
		return
	# corsa laterale con piccole pause
	if run_pause > 0.0:
		run_pause -= delta
		lean = move_toward(lean, 0.0, delta * 2.0)
		return
	var dx := run_to - boss_x
	var step := run_speed() * delta
	if absf(dx) <= step:
		boss_x = run_to
		run_to = clampf(boss_x + (1.0 if randf() < 0.5 else -1.0) * randf_range(120, 320), X_MIN, X_MAX)
		run_pause = randf_range(0.0, 0.35)
	else:
		boss_x += signf(dx) * step
		lean = move_toward(lean, signf(dx) * 0.12, delta * 1.5)


# Mirino scaduto: il boss schiva in uno di tre modi
func start_evade() -> void:
	jump_t = -1.0
	lift = 0.0
	spin = 0.0
	evade_t = 0.0
	evade_from = boss_x
	var side := 1.0 if boss_x < 360.0 else -1.0
	if randf() < 0.3:
		side = -side
	var r := randf()
	if "--kawarimi" in OS.get_cmdline_user_args():   # prova: schiva sempre col tronco
		r = 0.9
	if r < 0.4:
		evade = Evade.DODGE
		evade_to = clampf(boss_x + side * randf_range(180, 260), X_MIN, X_MAX)
		bits.append({"pos": Vector2(boss_x, FEET_Y - 760), "text": "Schivato!", "t": 0.0, "col": Color(1, 0.75, 0.4)})
	elif r < 0.7:
		evade = Evade.TELEPORT
		evade_to = pick_far_x()
		Fx.poof(get_parent(), Vector2(boss_x, FEET_Y - 360), 95, false, 1.6)
		bits.append({"pos": Vector2(boss_x, FEET_Y - 760), "text": "Svanito!", "t": 0.0, "col": Color(0.8, 0.6, 1.0)})
	else:
		evade = Evade.LOG
		evade_to = pick_far_x()
		if not ResourceLoader.exists(LOG_SHEET):   # col disegno dell'utente il fumo arriva dopo il vortice
			Fx.poof(get_parent(), Vector2(boss_x, FEET_Y - 360), 95, false, 2.0)
		logs.append({"x": boss_x, "t": 0.0, "dir": side * -1.0, "poof": false})
		bits.append({"pos": Vector2(boss_x, FEET_Y - 760), "text": "Kawarimi!", "t": 0.0, "col": Color(0.95, 0.8, 0.55)})


func pick_far_x() -> float:
	var x := randf_range(X_MIN, X_MAX)
	if absf(x - boss_x) < 200.0:
		x = X_MAX - (boss_x - X_MIN)   # dall'altra parte
	return clampf(x, X_MIN, X_MAX)


func update_evade(delta: float) -> void:
	evade_t += delta
	match evade:
		Evade.DODGE:
			# scatto laterale rapidissimo, chino, con immagini residue
			var k := clampf(evade_t / 0.2, 0.0, 1.0)
			boss_x = lerpf(evade_from, evade_to, ease(k, 0.35))
			lean = signf(evade_to - evade_from) * 0.35 * sin(k * PI)
			lift = sin(k * PI) * 40.0
			ghost_cd -= delta
			if ghost_cd <= 0.0 and k < 1.0:
				ghosts.append({"x": boss_x, "y": lift, "rot": lean, "t": 0.0})
				ghost_cd = 0.03
			if evade_t >= 0.32:
				end_evade()
		Evade.TELEPORT:
			# sparisce nel fumo e riappare altrove con un lampo
			vanished = evade_t < 0.45
			if evade_t >= 0.45 and boss_x != evade_to:
				boss_x = evade_to
				Fx.poof(get_parent(), Vector2(boss_x, FEET_Y - 360), 95, false, 1.4)
				Fx.ring(get_parent(), Vector2(boss_x, FEET_Y - 370), Color(0.75, 0.5, 1.0), 40, 320, 0.35, 8)
			if evade_t >= 0.6:
				end_evade()
		Evade.LOG:
			# al suo posto resta un tronco; lui ricade dall'alto da un'altra parte
			vanished = evade_t < 0.5
			if evade_t >= 0.5:
				boss_x = evade_to
				var k := clampf((evade_t - 0.5) / 0.3, 0.0, 1.0)
				lift = (1.0 - k * k) * 700.0
				spin = (1.0 - k) * TAU * 0.5
				if k >= 1.0:
					Fx.dust(get_parent(), Vector2(boss_x, FEET_Y), 1.0)
					get_parent().add_shake(0.2)
					end_evade()


func end_evade() -> void:
	evade = Evade.NONE
	vanished = false
	lift = 0.0
	spin = 0.0
	lean = 0.0
	next_target = 0.25
	run_to = boss_x
	next_jump = maxf(next_jump, 0.6)


func spawn_target() -> void:
	var spot: Vector2 = BODY_SPOTS[randi() % BODY_SPOTS.size()]
	for tg in targets:   # non due mirini sullo stesso punto
		if tg["spot"] == spot:
			return
	var off := Vector2(randf_range(-3, 3), randf_range(-3, 3))
	targets.append({"spot": spot, "off": off, "t": 0.0, "life": target_life(), "skip": demo and randf() < 0.4})


# Centro del corpo a schermo (perno delle capriole)
func body_center() -> Vector2:
	return Vector2(boss_x + sin(t * 2.2) * 6.0, FEET_Y - lift - BODY_MID * BOSS_SCALE)


func body_rot() -> float:
	return spin + lean


# Punto del corpo (unita' logiche dai piedi) a schermo, seguendo salti e capriole
func body_point(s: Vector2) -> Vector2:
	var local := Vector2(s.x, -(s.y - BODY_MID)) * BOSS_SCALE
	return body_center() + local.rotated(body_rot())


func target_pos(tg: Dictionary) -> Vector2:
	return body_point(tg["spot"] + tg["off"])


func hand_pos() -> Vector2:
	return body_point(Vector2(-18, 66))   # shuriken alzato nella carica (disegno dell'utente)


func release_stars() -> void:
	var n := stars_per_throw()
	var from := hand_pos()
	var xs := [180.0, 360.0, 540.0]
	xs.shuffle()
	for i in n:
		var to := Vector2(xs[i] + randf_range(-70, 70), randf_range(520, 980))
		incoming.append({"from": from, "to": to, "t": -0.15 * i, "life": incoming_life() + 0.15 * i,
				"spin": randf_range(-1, 1)})
	Fx.throw_puff(get_parent(), from)


func incoming_pos(s: Dictionary) -> Vector2:
	var k := clampf(s["t"] / s["life"], 0.0, 1.0)
	# arco: parte dalla mano, si alza un po' e piomba verso di te
	var p: Vector2 = (s["from"] as Vector2).lerp(s["to"], k * k * (3.0 - 2.0 * k) * 0.3 + k * 0.7)
	p.y -= sin(k * PI) * 60.0
	return p


# grandezza a schermo: piccolo vicino al boss, enorme quando ti arriva addosso
func incoming_size(s: Dictionary) -> float:
	var k := clampf(s["t"] / s["life"], 0.0, 1.0)
	return lerpf(1.6, 9.0, k * k)


func hit_player(at: Vector2) -> void:
	bits.append({"pos": at, "text": "Colpito!", "t": 0.0, "col": Color(1, 0.3, 0.3)})
	damaged.emit()


# ------------------------- INPUT -------------------------

# Chiamata da main.gd a ogni tocco. Prima si controllano i mirini blu (difesa).
func click(p: Vector2) -> void:
	if phase != Phase.FIGHT or cooldown > 0.0:
		return
	var best := -1
	var best_d := 1e9
	for i in incoming.size():
		var s: Dictionary = incoming[i]
		if s["t"] < 0.0:
			continue
		var d := p.distance_to(incoming_pos(s))
		if d < 70.0 + incoming_size(s) * 6.0 and d < best_d:
			best = i
			best_d = d
	if best >= 0:
		parry(best)
		return
	for i in targets.size():
		var tp := target_pos(targets[i])
		if p.distance_to(tp) < TARGET_R + 14.0:
			hit_boss(i)
			return
	# a vuoto: lo shuriken vola, ma devi ricaricare
	shots.append({"to": p, "t": 0.0})
	cooldown = MISS_COOLDOWN
	bits.append({"pos": p, "text": "Mancato", "t": 0.0, "col": Color(0.8, 0.8, 0.9)})


func parry(i: int) -> void:
	var s: Dictionary = incoming[i]
	var p := incoming_pos(s)
	incoming.remove_at(i)
	shots.append({"to": p, "t": 0.0})
	cooldown = HIT_COOLDOWN
	Fx.hit(get_parent(), p, 0.9)
	Fx.ring(get_parent(), p, Color(0.5, 0.8, 1.0), 20, 110, 0.3, 6)
	get_parent().add_shake(0.25)
	bits.append({"pos": p, "text": "Parato!", "t": 0.0, "col": Color(0.55, 0.85, 1.0)})
	scored.emit(10, p)


func hit_boss(i: int) -> void:
	var tg: Dictionary = targets[i]
	var p := target_pos(tg)
	var quick: bool = tg["t"] < tg["life"] * 0.5     # colpito presto: piu' punti
	targets.remove_at(i)
	shots.append({"to": p, "t": 0.0})
	cooldown = HIT_COOLDOWN
	hp -= 1
	hurt_t = 0.22
	Fx.hit(get_parent(), p, 1.3)
	get_parent().add_shake(0.35)
	Juice.hit_stop(0.05)
	var pts := 40 if quick else 25
	scored.emit(pts, p)
	bits.append({"pos": p, "text": "+%d" % pts, "t": 0.0, "col": Color(1, 0.9, 0.35)})
	if hp <= 0:
		phase = Phase.DOWN
		t_phase = 0.0
		targets.clear()
		incoming.clear()
		throw_t = -1.0
		jump_t = -1.0
		evade = Evade.NONE
		vanished = false
		Juice.hit_stop(0.15)
		get_parent().add_shake(0.9)
		Fx.celebrate(get_parent(), body_center())


func demo_play(delta: float) -> void:
	demo_t -= delta
	if demo_t > 0.0 or cooldown > 0.0:
		return
	for s in incoming:
		if s["t"] > s["life"] * 0.6:
			click(incoming_pos(s))
			demo_t = 0.15
			return
	for tg in targets:
		if tg["t"] > 0.25 and not tg["skip"]:
			click(target_pos(tg))
			demo_t = randf_range(0.15, 0.35)
			return


# ------------------------- DISEGNO -------------------------

func _draw() -> void:
	draw_scene()
	for l in logs:
		draw_log(l)
	draw_ghosts()
	draw_boss()
	for tg in targets:
		draw_target(target_pos(tg), tg["t"] / tg["life"], Color(1.0, 0.25, 0.22), TARGET_R)
	for s in incoming:
		if s["t"] >= 0.0:
			draw_incoming(s)
	for sh in shots:
		var k: float = sh["t"] / PLAYER_SHOT_TIME
		var p := Vector2(360, 1300).lerp(sh["to"], k)
		Sprites.draw(self, "shuriken", int(t * 24.0), p, lerpf(5.0, 2.2, k), false, Color.WHITE, 0.0, true, t * 18.0)
	draw_hud()


# Il prato visto dal camminamento, piu' da vicino (prima persona)
func draw_scene() -> void:
	var z := 1.25
	# il bordo del bosco (y 330 nello sfondo) all'altezza delle spalle del boss
	var r := Rect2(Vector2(360.0 - W * 0.5 * z, 450.0 - 330.0 * z), Vector2(W, H) * z)
	for n in ["sky", "clouds", "mountains", "treeline", "ground"]:
		draw_texture_rect(bg[n], r, false, Color(0.75, 0.78, 0.95))
	# il boss e' sul camminamento: pietre dei merli in primo piano
	draw_rect(Rect2(-40, FEET_Y - 20, W + 80, H - FEET_Y + 60), Color(0.16, 0.15, 0.2))
	for i in 9:
		var x := -40.0 + i * 100.0 + (25.0 if i % 2 else 0.0)
		draw_rect(Rect2(x, FEET_Y - 20, 96, 36), Color(0.22, 0.21, 0.27))
		draw_rect(Rect2(x - 50, FEET_Y + 20, 96, 40), Color(0.2, 0.19, 0.25))
	draw_rect(Rect2(-40, FEET_Y - 24, W + 80, 6), Color(0.08, 0.07, 0.1))
	# luce rossa dietro al boss
	if not vanished:
		draw_texture_rect(Fx.soft(), Rect2(boss_x - 360, FEET_Y - 900, 720, 900), false, Color(0.9, 0.15, 0.2, 0.22))


# Disegna lo sprite attorno al centro del corpo, ruotato (capriole e scarti)
func draw_body(name: String, frame: int, col: Color, center: Vector2, rot: float) -> void:
	Sprites.draw(self, name, frame, center + Vector2(0, BODY_MID * BOSS_SCALE).rotated(rot), BOSS_SCALE, false, col, 0.0, false, rot)


func draw_boss() -> void:
	if vanished:
		return
	var c := body_center()
	if phase == Phase.INTRO:   # salta giu' sul camminamento
		var k := clampf(t_phase / 0.6, 0.0, 1.0)
		c.y -= (1.0 - k * k) * 900.0
	var rot := body_rot()
	# ombra a terra (si stringe quando salta)
	var sh := clampf(1.0 - lift / 600.0, 0.3, 1.0)
	draw_texture_rect(Fx.soft(), Rect2(boss_x - 170 * sh, FEET_Y - 30, 340 * sh, 60), false, Color(0, 0, 0, 0.5 * sh))
	var col := Color.WHITE
	if hurt_t > 0.0:
		col = Color(1, 0.55, 0.55)
	if evade == Evade.TELEPORT and evade_t < 0.6:   # riapparso: tremola
		col.a = 0.5 + 0.5 * sin(evade_t * 80.0)
	if phase == Phase.DOWN:
		var k := clampf(t_phase / 1.2, 0.0, 1.0)
		col.a = 1.0 - k
		draw_body("boss_hurt", 0, col, c + Vector2(0, k * 60), -k * 0.5)
		return
	if hurt_t > 0.0:
		draw_body("boss_hurt", 0, col, c + Vector2(randf_range(-6, 6), 0), rot)
	elif throw_t >= 0.0:
		var f := 0 if throw_t < 0.45 else (1 if throw_t < 0.6 else 2)
		draw_body("boss_throw", f, col, c, rot)
		if f == 0:   # avviso: lampo rosso sulla mano che carica
			var a := 0.5 + 0.5 * sin(t * 30.0)
			draw_texture_rect(Fx.soft(), Rect2(hand_pos() - Vector2(70, 70), Vector2(140, 140)), false, Color(1, 0.3, 0.2, 0.5 * a))
	elif lift > 0.0 or evade == Evade.DODGE:
		draw_body("boss_throw", 2, col, c, rot)   # raccolto nel salto / chino nello scarto
	else:
		draw_body("boss_idle", int(t * 2.0), col, c, rot)


# Immagini residue dello scarto laterale
func draw_ghosts() -> void:
	for g in ghosts:
		var a: float = 0.45 * (1.0 - g["t"] / 0.35)
		var c := Vector2(g["x"], FEET_Y - g["y"] - BODY_MID * BOSS_SCALE)
		draw_body("boss_throw", 2, Color(1.0, 0.35, 0.35, a), c, g["rot"])


# Tronco della sostituzione (kawarimi) col disegno dell'utente (boss_legno.png, 4 fotogrammi da
# tools/grafica/ninja/boss1_legno.py): segno con le mani (0), vortice (1), al suo posto il tronco
# colpito dallo shuriken (2), poi il tronco con gli shuriken piantati (3) che oscilla, cade di lato e svanisce
func draw_log_sheet(l: Dictionary) -> void:
	var tt: float = l["t"]
	var f := 0 if tt < 0.12 else (1 if tt < LOG_SWAP else (2 if tt < 0.5 else 3))
	var a := clampf((1.6 - tt) / 0.4, 0.0, 1.0)
	var fall := clampf((tt - 0.75) / 0.5, 0.0, 1.0)
	var rot := 0.0
	if f == 3:
		rot = l["dir"] * (sin(tt * 18.0) * 0.05 * (1.0 - fall) + fall * fall * 1.35)
	var sc := LOG_K * (1.0 + (0.06 * sin(tt * 40.0) if f == 1 else 0.0))   # il vortice pulsa
	var tex := Sprites.tex("boss_legno")
	var fw := tex.get_width() / 4.0
	var fh := float(tex.get_height())
	draw_set_transform(Vector2(l["x"], FEET_Y + 4.0 * sc), rot, Vector2(sc, sc))
	draw_texture_rect_region(tex, Rect2(-fw * 0.5, -fh, fw, fh), Rect2(f * fw, 0, fw, fh), Color(1, 1, 1, a))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


# Tronco disegnato da codice (se manca boss_legno.png): compare nel fumo, oscilla, cade di lato e svanisce
func draw_log(l: Dictionary) -> void:
	if ResourceLoader.exists(LOG_SHEET):
		draw_log_sheet(l)
		return
	var tt: float = l["t"]
	var a := clampf((1.6 - tt) / 0.4, 0.0, 1.0)
	var fall := clampf((tt - 0.35) / 0.5, 0.0, 1.0)
	var rot: float = l["dir"] * (sin(tt * 18.0) * 0.06 * (1.0 - fall) + fall * fall * 1.35)
	var base := Vector2(l["x"], FEET_Y + 6.0)
	var hgt := 470.0
	var wid := 150.0
	draw_set_transform(base, rot, Vector2.ONE)
	var bark := Color(0.42, 0.27, 0.15, a)
	var dark := Color(0.26, 0.16, 0.08, a)
	var light := Color(0.58, 0.4, 0.24, a)
	var outline := Color(0.1, 0.06, 0.03, a)
	var body := Rect2(-wid * 0.5, -hgt, wid, hgt)
	draw_rect(body.grow(5.0), outline)
	draw_rect(body, bark)
	# venature della corteccia
	for i in 6:
		var x := -wid * 0.5 + 14.0 + i * 24.0 + (i % 2) * 6.0
		draw_line(Vector2(x, -hgt + 30), Vector2(x + 6.0 * sin(i), -18), dark, 5.0, true)
	draw_rect(Rect2(-wid * 0.5, -hgt, 22, hgt), light)
	# nodo e corda (come un manichino da allenamento)
	draw_circle(Vector2(26, -hgt * 0.42), 15, dark)
	draw_circle(Vector2(26, -hgt * 0.42), 8, bark)
	draw_rect(Rect2(-wid * 0.5 - 4, -hgt * 0.62, wid + 8, 18), Color(0.86, 0.78, 0.55, a))
	draw_rect(Rect2(-wid * 0.5 - 4, -hgt * 0.62, wid + 8, 18), outline, false, 3.0)
	# taglio in cima con gli anelli
	draw_set_transform(base + Vector2(0, -hgt).rotated(rot), rot, Vector2(1.0, 0.32))
	draw_circle(Vector2.ZERO, wid * 0.5 + 5, outline)
	draw_circle(Vector2.ZERO, wid * 0.5, Color(0.86, 0.7, 0.46, a))
	for rr in [52.0, 36.0, 20.0]:
		draw_arc(Vector2.ZERO, rr, 0, TAU, 32, Color(0.62, 0.44, 0.26, a), 3.0, true)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


# Mirino: due cerchi con tacche; l'anello esterno si stringe finche' il tempo finisce
func draw_target(p: Vector2, k: float, col: Color, r: float) -> void:
	var pop := minf(k / 0.12, 1.0)
	var rr := r * (0.6 + 0.4 * pop)
	var c := col
	c.a = 0.9
	draw_circle(p, rr, Color(col.r, col.g, col.b, 0.15))
	draw_arc(p, rr, 0, TAU, 40, c, 5.0, true)
	draw_arc(p, rr * 0.35, 0, TAU, 20, c, 4.0, true)
	for i in 4:
		var d := Vector2.from_angle(i * PI / 2.0)
		draw_line(p + d * rr * 0.55, p + d * rr * 1.15, c, 4.0, true)
	# anello che si chiude: quando tocca il mirino, e' tardi
	var outer := rr * lerpf(2.2, 1.0, clampf(k, 0.0, 1.0))
	draw_arc(p, outer, 0, TAU, 48, Color(1, 1, 1, 0.55 + 0.4 * k), 3.0, true)


func draw_incoming(s: Dictionary) -> void:
	var p := incoming_pos(s)
	var sz := incoming_size(s)
	var k: float = s["t"] / s["life"]
	draw_texture_rect(Fx.soft(), Rect2(p - Vector2(10, 10) * sz, Vector2(20, 20) * sz), false, Color(0.6, 0.8, 1.0, 0.35))
	Sprites.draw(self, "shuriken", int(t * 24.0), p, sz, false, Color.WHITE, 0.0, true, t * 16.0 * signf(s["spin"] + 0.01))
	draw_target(p, k, Color(0.35, 0.7, 1.0), 46.0 + sz * 5.0)


func draw_hud() -> void:
	var font := ThemeDB.fallback_font
	# barra della vita del boss
	var bw := 520.0
	var bx := (W - bw) * 0.5
	var by := 200.0
	var title := "JONIN DELL'OMBRA ROSSA" if tier == 1 else "JONIN DELL'OMBRA ROSSA  (x%d)" % tier
	draw_string_outline(font, Vector2(bx, by - 12), title, HORIZONTAL_ALIGNMENT_CENTER, bw, 30, 8, Color(0.1, 0, 0.02))
	draw_string(font, Vector2(bx, by - 12), title, HORIZONTAL_ALIGNMENT_CENTER, bw, 30, Color(1, 0.85, 0.8))
	draw_rect(Rect2(bx - 4, by - 4, bw + 8, 30), Color(0.1, 0.02, 0.04, 0.9))
	draw_rect(Rect2(bx, by, bw * float(maxi(hp, 0)) / max_hp, 22), Color(0.85, 0.12, 0.18))
	draw_rect(Rect2(bx, by, bw * float(maxi(hp, 0)) / max_hp, 7), Color(1, 0.45, 0.45, 0.8))
	draw_rect(Rect2(bx - 4, by - 4, bw + 8, 30), Color(0.94, 0.75, 0.29), false, 3.0)
	# scritte
	for b in bits:
		var a: float = clampf((0.9 - b["t"]) / 0.3, 0.0, 1.0)
		var col: Color = b["col"]
		col.a = a
		var size := 40
		var tw := font.get_string_size(b["text"], HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
		var pos: Vector2 = b["pos"] + Vector2(-tw * 0.5, -40 - 60.0 * b["t"])
		pos.x = clampf(pos.x, 10.0, W - tw - 10.0)
		draw_string_outline(font, pos, b["text"], HORIZONTAL_ALIGNMENT_LEFT, -1, size, 10, Color(0.05, 0.02, 0.05, a))
		draw_string(font, pos, b["text"], HORIZONTAL_ALIGNMENT_LEFT, -1, size, col)
	# presentazione
	if phase == Phase.INTRO:
		var a := clampf(minf(t_phase / 0.3, (INTRO_TIME - t_phase) / 0.3), 0.0, 1.0)
		var lines := ["IL JONIN DELL'OMBRA ROSSA", "Tocca i mirini ROSSI per colpirlo,", "i mirini BLU per parare i suoi shuriken!"]
		for i in lines.size():
			var size := 44 if i == 0 else 32
			var y := 470.0 + i * 52.0 + (10.0 if i > 0 else 0.0)
			var c := Color(1, 0.85, 0.4, a) if i == 0 else Color(1, 1, 1, a)
			draw_string_outline(font, Vector2(0, y), lines[i], HORIZONTAL_ALIGNMENT_CENTER, W, size, 10, Color(0.05, 0, 0.03, a))
			draw_string(font, Vector2(0, y), lines[i], HORIZONTAL_ALIGNMENT_CENTER, W, size, c)
