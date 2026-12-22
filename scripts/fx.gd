extends RefCounted
class_name Fx

# ---------------------------------------------------------------
#  EFFETTI VISIVI (particelle, bagliori, onde d'urto)
#  Tutto e' creato da codice: nessun asset in piu' da importare.
#  Ogni funzione aggiunge al nodo `parent` un effetto che si
#  autodistrugge quando ha finito.
# ---------------------------------------------------------------

static var _soft: Texture2D
static var _streak: Texture2D
static var _leaf: Texture2D
static var _add: CanvasItemMaterial


# ------------------------- TEXTURE GENERATE -------------------------

# Cerchio morbido bianco (alone, fumo, lucciole)
static func soft() -> Texture2D:
	if _soft == null:
		var g := Gradient.new()
		g.offsets = PackedFloat32Array([0.0, 0.35, 1.0])
		g.colors = PackedColorArray([Color(1, 1, 1, 1), Color(1, 1, 1, 0.45), Color(1, 1, 1, 0)])
		var t := GradientTexture2D.new()
		t.gradient = g
		t.width = 64
		t.height = 64
		t.fill = GradientTexture2D.FILL_RADIAL
		t.fill_from = Vector2(0.5, 0.5)
		t.fill_to = Vector2(1.0, 0.5)
		_soft = t
	return _soft


# Scia verticale sottile (scintille: si allinea alla direzione del moto)
static func streak() -> Texture2D:
	if _streak == null:
		_streak = _make_tex(8, 32, func(u: float, v: float) -> float:
			return exp(-u * u * 5.0) * clampf(1.0 - v * v, 0.0, 1.0))
	return _streak


# Foglia / petalo (ellisse a punta)
static func leaf() -> Texture2D:
	if _leaf == null:
		_leaf = _make_tex(24, 12, func(u: float, v: float) -> float:
			var w := 1.0 - u * u          # piu' stretta verso le punte
			return clampf((w - absf(v)) * 6.0, 0.0, 1.0))
	return _leaf


static func _make_tex(w: int, h: int, alpha: Callable) -> ImageTexture:
	var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
	for y in h:
		for x in w:
			var u := (x + 0.5) / w * 2.0 - 1.0
			var v := (y + 0.5) / h * 2.0 - 1.0
			img.set_pixel(x, y, Color(1, 1, 1, alpha.call(u, v)))
	return ImageTexture.create_from_image(img)


# Materiale additivo: i colori si sommano (luce)
static func additive() -> CanvasItemMaterial:
	if _add == null:
		_add = CanvasItemMaterial.new()
		_add.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	return _add


static func ramp(colors: Array, offsets: Array) -> Gradient:
	var g := Gradient.new()
	g.offsets = PackedFloat32Array(offsets)
	g.colors = PackedColorArray(colors)
	return g


static func curve(points: Array) -> Curve:
	var c := Curve.new()
	for p in points:
		c.add_point(p)
	return c


# Particelle "a esplosione": partono tutte insieme e poi il nodo si elimina
static func _burst(parent: Node, pos: Vector2, z: int, tex: Texture2D, amount: int, life: float) -> CPUParticles2D:
	var p := CPUParticles2D.new()
	p.emitting = false
	p.position = pos
	p.z_index = z
	p.texture = tex
	p.amount = maxi(amount, 1)
	p.lifetime = life
	p.one_shot = true
	p.explosiveness = 1.0
	p.gravity = Vector2.ZERO
	p.spread = 180.0
	parent.add_child(p)
	p.finished.connect(p.queue_free)
	return p


# ------------------------- EFFETTI DI GIOCO -------------------------

# Ninja colpito: scintille, fumo scuro e onda d'urto.
# `dir` (facoltativo) = direzione del colpo: un fascio di scintille prosegue in quella direzione.
static func hit(parent: Node, pos: Vector2, power: float = 1.0, dir: Vector2 = Vector2.ZERO) -> void:
	if dir != Vector2.ZERO:
		var d := _burst(parent, pos, 95, streak(), int(10 * power), 0.32)
		d.material = additive()
		d.direction = dir
		d.spread = 28.0
		d.initial_velocity_min = 600.0
		d.initial_velocity_max = 1100.0 * power
		d.damping_min = 1400.0
		d.damping_max = 1900.0
		d.particle_flag_align_y = true
		d.scale_amount_min = 1.0
		d.scale_amount_max = 1.9
		d.scale_amount_curve = curve([Vector2(0, 1), Vector2(1, 0.2)])
		d.color_ramp = ramp([Color(1, 1, 1, 1), Color(0.75, 0.9, 1, 1), Color(0.5, 0.75, 1, 0)], [0.0, 0.35, 1.0])
		d.emitting = true
	var s := _burst(parent, pos, 95, streak(), int(16 * power), 0.4)
	s.material = additive()
	s.initial_velocity_min = 350.0
	s.initial_velocity_max = 750.0 * power
	s.damping_min = 700.0
	s.damping_max = 1000.0
	s.particle_flag_align_y = true
	s.scale_amount_min = 0.9
	s.scale_amount_max = 1.7
	s.scale_amount_curve = curve([Vector2(0, 1), Vector2(1, 0.2)])
	s.color_ramp = ramp([Color(1, 1, 1, 1), Color(1, 0.85, 0.3, 1), Color(1, 0.35, 0.1, 0)], [0.0, 0.4, 1.0])
	s.emitting = true

	var m := _burst(parent, pos, 94, soft(), 9, 0.75)
	m.emission_shape = CPUParticles2D.EMISSION_SHAPE_SPHERE
	m.emission_sphere_radius = 22.0
	m.initial_velocity_min = 40.0
	m.initial_velocity_max = 120.0
	m.damping_min = 100.0
	m.damping_max = 160.0
	m.gravity = Vector2(0, -50)
	m.scale_amount_min = 1.1
	m.scale_amount_max = 1.8
	m.scale_amount_curve = curve([Vector2(0, 0.45), Vector2(1, 1)])
	m.color_ramp = ramp([Color(0.3, 0.26, 0.36, 0.75), Color(0.12, 0.1, 0.16, 0.0)], [0.0, 1.0])
	m.emitting = true

	ring(parent, pos, Color(1, 0.95, 0.7), 18.0, 105.0 * power, 0.28, 12.0)


# Il ninja sbuca o si ritira: foglie (cespuglio, albero) o polvere (muro)
static func poof(parent: Node, pos: Vector2, z: int, leaves: bool, strength: float = 1.0) -> void:
	if leaves:
		var l := _burst(parent, pos, z, leaf(), int(7 * strength), 0.9)
		l.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
		l.emission_rect_extents = Vector2(40, 16)
		l.direction = Vector2.UP
		l.spread = 70.0
		l.initial_velocity_min = 120.0
		l.initial_velocity_max = 260.0
		l.gravity = Vector2(0, 450)
		l.angle_min = 0.0
		l.angle_max = 360.0
		l.angular_velocity_min = -420.0
		l.angular_velocity_max = 420.0
		l.scale_amount_min = 0.8
		l.scale_amount_max = 1.3
		l.color_initial_ramp = ramp([Color("#2f7a34"), Color("#86d15f")], [0.0, 1.0])
		l.color_ramp = ramp([Color(1, 1, 1, 1), Color(1, 1, 1, 1), Color(1, 1, 1, 0)], [0.0, 0.7, 1.0])
		l.emitting = true
	else:
		var d := _burst(parent, pos, z, soft(), int(8 * strength), 0.6)
		d.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
		d.emission_rect_extents = Vector2(70, 8)
		d.direction = Vector2.UP
		d.spread = 80.0
		d.initial_velocity_min = 50.0
		d.initial_velocity_max = 140.0
		d.damping_min = 150.0
		d.damping_max = 220.0
		d.gravity = Vector2(0, -20)
		d.scale_amount_min = 0.6
		d.scale_amount_max = 1.0
		d.scale_amount_curve = curve([Vector2(0, 0.5), Vector2(1, 1)])
		d.color_ramp = ramp([Color(0.78, 0.75, 0.7, 0.55), Color(0.6, 0.58, 0.56, 0.0)], [0.0, 1.0])
		d.emitting = true


# Sbuffo al lancio dello shuriken
static func throw_puff(parent: Node, pos: Vector2) -> void:
	var p := _burst(parent, pos, 99, soft(), 6, 0.3)
	p.material = additive()
	p.initial_velocity_min = 60.0
	p.initial_velocity_max = 160.0
	p.damping_min = 300.0
	p.damping_max = 400.0
	p.scale_amount_min = 0.25
	p.scale_amount_max = 0.5
	p.color_ramp = ramp([Color(0.8, 0.9, 1, 0.6), Color(0.8, 0.9, 1, 0)], [0.0, 1.0])
	p.emitting = true
	ring(parent, pos, Color(0.8, 0.9, 1.0), 6.0, 40.0, 0.18, 5.0)


# Cuore perso: frammenti rossi che cadono
static func heart_break(parent: Node, pos: Vector2) -> void:
	var p := _burst(parent, pos, 121, leaf(), 9, 0.8)
	p.direction = Vector2.UP
	p.spread = 100.0
	p.initial_velocity_min = 150.0
	p.initial_velocity_max = 320.0
	p.gravity = Vector2(0, 900)
	p.angle_max = 360.0
	p.angular_velocity_min = -600.0
	p.angular_velocity_max = 600.0
	p.scale_amount_min = 0.5
	p.scale_amount_max = 0.9
	p.color_initial_ramp = ramp([Color("#c4172c"), Color("#ff5a6a")], [0.0, 1.0])
	p.color_ramp = ramp([Color(1, 1, 1, 1), Color(1, 1, 1, 0)], [0.6, 1.0])
	p.emitting = true


# Pioggia di scintille dorate (livello superato, vita in piu')
static func celebrate(parent: Node, pos: Vector2, amount: int = 36) -> void:
	var p := _burst(parent, pos, 96, soft(), amount, 1.3)
	p.material = additive()
	p.explosiveness = 0.85
	p.direction = Vector2.UP
	p.spread = 55.0
	p.initial_velocity_min = 250.0
	p.initial_velocity_max = 620.0
	p.gravity = Vector2(0, 420)
	p.scale_amount_min = 0.15
	p.scale_amount_max = 0.38
	p.color_initial_ramp = ramp([Color(1, 0.85, 0.35), Color(0.5, 0.9, 1.0)], [0.0, 1.0])
	p.color_ramp = ramp([Color(1, 1, 1, 1), Color(1, 1, 1, 0)], [0.6, 1.0])
	p.emitting = true
	ring(parent, pos, Color(1, 0.9, 0.5), 20.0, 180.0, 0.5, 10.0)


# Taglio di spada (capitolo 2): linea di luce lungo il fendente, scintille nella sua
# direzione e un piccolo anello. `size` adatta l'effetto alla distanza del nemico.
static func slash(parent: Node, pos: Vector2, dir: Vector2, power: float = 1.0, size: float = 1.0) -> void:
	var c := Cut.new()
	c.position = pos
	c.rotation = dir.angle()
	c.z_index = 97
	c.length = 260.0 * size * power
	c.width = 14.0 * size
	c.material = additive()
	parent.add_child(c)
	hit(parent, pos, power * clampf(size, 0.6, 1.2), dir)


class Cut extends Node2D:
	var t := 0.0
	var dur := 0.18
	var length := 260.0
	var width := 14.0

	func _process(delta: float) -> void:
		t += delta
		if t >= dur:
			queue_free()
			return
		queue_redraw()

	func _draw() -> void:
		var k := t / dur
		var grow := 1.0 - pow(1.0 - minf(k * 2.5, 1.0), 3.0)   # si allunga in fretta
		var half := length * 0.5 * grow
		var w := width * (1.0 - k)
		draw_line(Vector2(-half, 0), Vector2(half, 0), Color(0.6, 0.85, 1.0, 0.55 * (1.0 - k)), w * 2.2, true)
		draw_line(Vector2(-half, 0), Vector2(half, 0), Color(1, 1, 1, 1.0 - k), maxf(w, 1.0), true)


# Polvere all'atterraggio (capitolo 2)
static func dust(parent: Node, pos: Vector2, strength: float = 1.0) -> void:
	var d := _burst(parent, pos, 3, soft(), int(8 * strength), 0.45)
	d.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	d.emission_rect_extents = Vector2(36, 4)
	d.direction = Vector2.UP
	d.spread = 75.0
	d.initial_velocity_min = 60.0
	d.initial_velocity_max = 170.0
	d.damping_min = 260.0
	d.damping_max = 340.0
	d.scale_amount_min = 0.5
	d.scale_amount_max = 0.9
	d.scale_amount_curve = curve([Vector2(0, 0.5), Vector2(1, 1)])
	d.color_ramp = ramp([Color(0.86, 0.74, 0.58, 0.6), Color(0.86, 0.74, 0.58, 0.0)], [0.0, 1.0])
	d.emitting = true


# Onda d'urto: un anello che si allarga e svanisce
static func ring(parent: Node, pos: Vector2, color: Color, r0: float, r1: float, dur: float, width: float) -> void:
	var r := Ring.new()
	r.position = pos
	r.z_index = 96
	r.color = color
	r.r0 = r0
	r.r1 = r1
	r.dur = dur
	r.width = width
	r.material = additive()
	parent.add_child(r)


class Ring extends Node2D:
	var t := 0.0
	var dur := 0.3
	var r0 := 10.0
	var r1 := 90.0
	var width := 10.0
	var color := Color.WHITE

	func _process(delta: float) -> void:
		t += delta
		if t >= dur:
			queue_free()
			return
		queue_redraw()

	func _draw() -> void:
		var k := t / dur
		var e := 1.0 - pow(1.0 - k, 3.0)
		var c := color
		c.a *= 1.0 - k
		draw_arc(Vector2.ZERO, lerpf(r0, r1, e), 0.0, TAU, 48, c, maxf(width * (1.0 - k), 1.0), true)


# ------------------------- ATMOSFERA (capitolo 1) -------------------------

# Bagliore che tremola o pulsa
class Glow extends Sprite2D:
	var base := 0.3
	var flicker := 0.1
	var speed := 8.0
	var pulse := 0.0
	var base_scale := 1.0
	var aspect := Vector2.ONE   # (1, 0.35) = pozza di luce schiacciata a terra
	var t := randf() * 10.0

	func _process(delta: float) -> void:
		t += delta
		var n := sin(t * speed) * 0.5 + sin(t * speed * 2.3 + 1.7) * 0.3 + sin(t * speed * 0.37) * 0.2
		modulate.a = base + flicker * n
		scale = aspect * base_scale * (1.0 + pulse * n)


static func glow(parent: Node, pos: Vector2, color: Color, size: float, base: float, flicker: float, speed: float, pulse: float = 0.0) -> Glow:
	var g := Glow.new()
	g.texture = soft()
	g.material = additive()
	g.position = pos
	g.modulate = color
	g.base = base
	g.flicker = flicker
	g.speed = speed
	g.pulse = pulse
	g.base_scale = size / 64.0
	parent.add_child(g)
	return g


# Petali che cadono e lucciole
static func ambient_ch1(parent: Node) -> Node2D:
	var root := Node2D.new()
	parent.add_child(root)

	# petali di ciliegio portati dal vento
	var pt := CPUParticles2D.new()
	pt.texture = leaf()
	pt.z_index = 90
	pt.amount = 16
	pt.lifetime = 13.0
	pt.preprocess = 13.0
	pt.position = Vector2(300, -30)
	pt.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	pt.emission_rect_extents = Vector2(420, 10)
	pt.direction = Vector2(0.35, 1.0)
	pt.spread = 15.0
	pt.gravity = Vector2.ZERO
	pt.initial_velocity_min = 70.0
	pt.initial_velocity_max = 120.0
	pt.angle_max = 360.0
	pt.angular_velocity_min = -160.0
	pt.angular_velocity_max = 160.0
	pt.scale_amount_min = 0.45
	pt.scale_amount_max = 0.9
	pt.color_initial_ramp = ramp([Color(1.0, 0.72, 0.82, 0.85), Color(1.0, 0.88, 0.93, 0.9)], [0.0, 1.0])
	root.add_child(pt)

	# lucciole sul prato
	var ff := CPUParticles2D.new()
	ff.texture = soft()
	ff.material = additive()
	ff.z_index = 5
	ff.amount = 16
	ff.lifetime = 4.0
	ff.preprocess = 4.0
	ff.position = Vector2(360, 720)
	ff.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	ff.emission_rect_extents = Vector2(360, 320)
	ff.spread = 180.0
	ff.gravity = Vector2(0, -6)
	ff.initial_velocity_min = 6.0
	ff.initial_velocity_max = 22.0
	ff.scale_amount_min = 0.2
	ff.scale_amount_max = 0.35
	ff.color_ramp = ramp([Color(0.8, 1, 0.4, 0), Color(0.85, 1, 0.45, 0.9), Color(0.8, 1, 0.4, 0)], [0.0, 0.5, 1.0])
	root.add_child(ff)

	return root
