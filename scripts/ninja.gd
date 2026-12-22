extends Node2D
class_name Ninja

# Nemico del capitolo 1. L'origine del nodo e' la posizione dei piedi.
#
# Percorso: sbuca dal bosco in alto -> corre a un ALBERO e si nasconde -> corre a un CESPUGLIO
# e si nasconde -> corre al MURETTO e si nasconde -> corre verso il guardiano per attaccarlo.
# Si puo' colpire SOLO mentre corre: quando e' nascosto e' invisibile e al sicuro.

signal attacked(ninja: Ninja)   # ha raggiunto il guardiano: il giocatore perde una vita

enum S { RUN, HIDDEN, DEAD }

const STAGES := 3               # albero, cespuglio, muretto; poi l'attacco
const DEAD_TIME := 0.45
const HIT_RADIUS := 52.0
const HIT_CENTER := Vector2(0, -72)
const K := 3.0                  # ingrandimento dello sprite
const FLASH_TIME := 0.12        # lampo bianco quando viene colpito
const FLASH_SHADER := preload("res://shaders/flash.gdshader")
const REACH_DIST := 80.0        # distanza dal guardiano a cui l'attacco va a segno
const STRIDE := 22.0            # pixel percorsi per ogni fotogramma della corsa
const HIDE_OFFSET := Vector2(0, -8)   # appena dietro al nascondiglio

var state: S = S.RUN
var t := 0.0
var stage := 0                  # 0 = verso l'albero, 1 = cespuglio, 2 = muretto, 3 = attacco
var target := Vector2.ZERO
var hideout: Hideout = null     # nascondiglio verso cui corre o in cui e' nascosto
var run_speed := 260.0
var hide_time := 1.2
var player_pos := Vector2.ZERO
var row_ys: Array = []          # y delle file di nascondigli, per l'ordine di disegno
var pick_hideout: Callable      # dal gioco: (stage: int, from: Vector2, ninja: Ninja) -> Hideout o null
var run_dist := randf() * 100.0
var flip := false
var bounce_t := 10.0
var mat: ShaderMaterial


func setup(spawn: Vector2, first: Hideout, speed: float, hide_s: float, player: Vector2, rows: Array, picker: Callable) -> void:
	position = spawn
	run_speed = speed
	hide_time = hide_s
	player_pos = player
	row_ys = rows
	pick_hideout = picker
	_run_to_hideout(first)


func _ready() -> void:
	mat = ShaderMaterial.new()
	mat.shader = FLASH_SHADER
	material = mat
	_update_z()
	# sbuca dal bosco con un po' di foglie
	Fx.poof(get_parent(), position + Vector2(0, -60), z_index + 1, true, 0.7)


func _exit_tree() -> void:
	_release()


# Libera il nascondiglio prenotato, cosi' altri ninja possono usarlo
func _release() -> void:
	if hideout != null and is_instance_valid(hideout) and hideout.occupant == self:
		hideout.occupant = null
	hideout = null


func _run_to_hideout(h: Hideout) -> void:
	hideout = h
	target = h.position + HIDE_OFFSET
	state = S.RUN
	t = 0.0


# Il nascondiglio si muove e perde foglie / polvere
func _rustle(strength: float) -> void:
	if hideout == null:
		return
	hideout.poke(strength)
	var side := -1.0 if flip else 1.0
	Fx.poof(get_parent(), hideout.poof_point(side), hideout.z_index + 1, hideout.has_leaves(), strength)


func _process(delta: float) -> void:
	t += delta
	match state:
		S.RUN:
			_process_run(delta)
		S.HIDDEN:
			if t >= hide_time:
				_leave_hideout()
		S.DEAD:
			mat.set_shader_parameter("flash", 1.0 - clampf(t / FLASH_TIME, 0.0, 1.0))
			if t >= DEAD_TIME:
				queue_free()
	_update_z()
	queue_redraw()


func _process_run(delta: float) -> void:
	var to := target - position
	var step := run_speed * delta
	if to.x < -4.0:
		flip = true
	elif to.x > 4.0:
		flip = false
	bounce_t += delta
	if stage >= STAGES:
		# attacco: punta il guardiano
		if position.distance_to(player_pos) <= REACH_DIST:
			Fx.poof(get_parent(), position + Vector2(0, -60), z_index + 1, false, 1.0)
			attacked.emit(self)
			queue_free()
			return
	if to.length() <= step:
		position = target
		if stage < STAGES:
			# arrivato al nascondiglio: sparisce dietro
			state = S.HIDDEN
			t = 0.0
			_rustle(1.0)
			return
	else:
		position += to.normalized() * step
		run_dist += step


func _leave_hideout() -> void:
	var next := stage + 1
	if next >= STAGES:
		# dal muretto parte all'attacco
		_rustle(0.8)
		_release()
		stage = next
		target = player_pos + Vector2(randf_range(-30.0, 30.0), 0.0)
		state = S.RUN
		bounce_t = 0.0
		t = 0.0
		return
	var h: Hideout = pick_hideout.call(next, position, self)
	if h == null:
		t = hide_time - 0.25     # la fila successiva e' piena: riprova tra poco
		return
	_rustle(0.8)
	_release()
	stage = next
	_run_to_hideout(h)
	bounce_t = 0.0


# Disegnato davanti alle file di nascondigli che ha gia' superato, dietro alle altre
func _update_z() -> void:
	var rows_passed := 0
	for y in row_ys:
		if position.y > float(y):
			rows_passed += 1
	z_index = 9 + rows_passed * 10


func is_hittable() -> bool:
	return state == S.RUN


func hit_center() -> Vector2:
	return global_position + HIT_CENTER


# Chiamato dal gioco quando uno shuriken colpisce il ninja
func die() -> void:
	_release()
	state = S.DEAD
	t = 0.0
	scale = Vector2(1.15, 0.9)
	mat.set_shader_parameter("flash", 1.0)


func _draw() -> void:
	match state:
		S.HIDDEN:
			return   # nascosto dietro al nascondiglio: non si vede e non si colpisce
		S.DEAD:
			# taglio: lampo, due meta' che scivolano via, dissolvenza
			var f := mini(int(t / DEAD_TIME * 4.0), 3)
			Sprites.draw(self, "ninja_death", f, Vector2(0, 2), K, flip, Color.WHITE, 10.0)
			return
	# ombra a terra
	draw_texture_rect(Fx.soft(), Rect2(-42, -12, 84, 24), false, Color(0, 0, 0.05, 0.35))
	# scatto fuori dal nascondiglio: si allunga e poi rimbalza
	var b := sin(bounce_t * 26.0) * exp(-bounce_t * 8.0) * 0.14
	var fr := int(run_dist / STRIDE)
	Sprites.draw(self, "ninja_run", fr, Vector2(0, 2), K, flip, Color.WHITE, 0.0, false, 0.0, Vector2(1.0 - b, 1.0 + b))
