extends RefCounted
class_name Sprites

# Libreria per disegnare gli sprite cartoon/anime (strisce orizzontali di fotogrammi,
# generate da tools/gen_sprites.py). Si usa da dentro una _draw():
#   Sprites.draw(self, "ninja_run", frame, pos_piedi, scala, flip, colore)
# L'origine e' il centro-basso del fotogramma (i piedi).

# I PNG sono RES volte piu' grandi delle misure logiche (tools/gen_sprites.py, R = 6)
const RES := 6.0
# Margine trasparente attorno a ogni fotogramma, in unita' logiche (gen_sprites.py, PAD = 6).
# Le misure in INFO sono quelle del riquadro senza margine.
const PAD := 6.0

static var _tex: Dictionary = {}
static var _frames: Dictionary = {}

# Dimensione del fotogramma per ogni sprite (larghezza, altezza, n. fotogrammi)
const INFO := {
	"samurai_run": [60, 76, 6], "samurai_jump": [60, 76, 3], "samurai_slash": [60, 76, 4],
	"samurai_hurt": [60, 76, 2], "guard_idle": [60, 76, 1], "guard_throw": [76, 76, 22],
	"ninja_run": [36, 46, 6], "fast_run": [36, 46, 6], "ninja_idle": [36, 46, 4],
	"ninja_death": [56, 66, 4], "fast_death": [56, 66, 4],
	"ninja_attack": [60, 62, 4], "fast_attack": [60, 62, 4],
	"Bambino_girandola_camminata": [30, 42, 6], "Contadina_gerla_camminata": [30, 42, 6],
	"Contadino_anziano_camminata": [30, 42, 6], "Portatore_camminata": [30, 42, 6],
	"barrier": [48, 36, 1], "pine": [44, 70, 1], "sakura": [56, 70, 1],
	"lantern": [24, 40, 4], "torii": [192, 132, 1], "bush": [56, 40, 1], "tree": [60, 80, 1],
	"bush_ajisai": [56, 40, 1], "bush_karikomi": [56, 40, 1],
	"tree_oak": [60, 80, 1], "tree_maple": [60, 80, 1], "tree_pine": [60, 80, 1], "tree_cedar": [60, 80, 1],
	"wall": [60, 36, 1], "wall_breach": [60, 36, 1],
"shuriken": [16, 16, 4], "amulet": [40, 40, 4], "altar": [40, 30, 1],
	"heart": [16, 14, 2],
	"boss_idle": [80, 92, 2], "boss_throw": [80, 92, 3], "boss_hurt": [80, 92, 1],
	"kaze_run": [60, 62, 6], "kaze_attack": [60, 62, 4], "kaze_block": [60, 62, 1], "kaze_hurt": [60, 62, 1],
}


# Le immagini sono divise per capitolo: si cerca il nome in queste cartelle, nell'ordine
const DIRS := ["comuni", "capitolo1_castello", "capitolo2_bosco", "capitolo3_villaggio"]


static func tex(name: String) -> Texture2D:
	if not _tex.has(name):
		for d in DIRS:
			var p := "res://assets/%s/%s.png" % [d, name]
			if ResourceLoader.exists(p):
				_tex[name] = load(p)
				break
		assert(_tex.has(name), "Immagine non trovata in assets/: " + name)
	return _tex[name]


static func count(name: String) -> int:
	return int(INFO[name][2])


# Disegna il fotogramma `frame` (si riavvolge da solo). `pos` = centro-basso.
# `foot_pad` = pixel vuoti sotto i piedi nel fotogramma (per far toccare terra).
# `rot` = rotazione in radianti attorno a `pos`.
# `stretch` = schiacciamento/allungamento (x, y) attorno a `pos`, per squash & stretch.
static func draw(ci: CanvasItem, name: String, frame: int, pos: Vector2, scale: float,
		flip: bool = false, color: Color = Color.WHITE, foot_pad: float = 0.0, center: bool = false,
		rot: float = 0.0, stretch: Vector2 = Vector2.ONE) -> void:
	var info: Array = INFO[name]
	var w: float = info[0]
	var h: float = info[1]
	var n: int = info[2]
	var f := posmod(frame, n)
	var sx := scale * (-1.0 if flip else 1.0)
	ci.draw_set_transform(pos, rot, Vector2(sx * stretch.x, scale * stretch.y))
	var oy := -h + foot_pad
	if center:
		oy = -h * 0.5
	# il fotogramma nella texture include il margine PAD su ogni lato
	var fw := w + 2.0 * PAD
	var fh := h + 2.0 * PAD
	ci.draw_texture_rect_region(tex(name), Rect2(-w * 0.5 - PAD, oy - PAD, fw, fh),
			Rect2(f * fw * RES, 0, fw * RES, fh * RES), color)
	ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
