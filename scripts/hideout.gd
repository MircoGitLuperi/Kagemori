extends Node2D
class_name Hideout

# Un nascondiglio da cui sbuca un ninja. L'origine del nodo e' il punto a terra, al centro.
# Per sostituire la grafica con i tuoi sprite: aggiungi un Sprite2D come figlio e
# togli il contenuto di _draw().

enum Kind { BUSH, TREE, WALL }

var kind: Kind = Kind.BUSH
var occupant: Node = null   # ninja nascosto qui o in corsa verso qui (uno alla volta)
var sprite := ""            # sprite da usare al posto di quello standard (es. "tree_maple")

# Oscillazione quando un ninja ci passa attraverso (vedi poke)
var wob_t := 10.0
var wob_amp := 0.0


# Direzione e distanza con cui il ninja sbuca da questo nascondiglio
func get_emerge_vector(side: int = 1) -> Vector2:
	match kind:
		Kind.TREE:
			return Vector2(88.0 * side, 0.0)  # sbuca di lato dal tronco
		_:
			return Vector2(0.0, -96.0)        # sbuca da dietro, verso l'alto


# Punto da cui escono foglie/polvere quando il ninja sbuca
func poof_point(side: float) -> Vector2:
	match kind:
		Kind.TREE: return position + Vector2(30.0 * side, -170.0)
		Kind.WALL: return position + Vector2(0.0, -100.0)
		_: return position + Vector2(0.0, -90.0)


func has_leaves() -> bool:
	return kind != Kind.WALL


# Fa oscillare il nascondiglio (il cespuglio si schiaccia, l'albero ondeggia)
func poke(amp: float = 1.0) -> void:
	wob_t = 0.0
	wob_amp = amp


func _process(delta: float) -> void:
	if wob_t > 1.2:
		return
	wob_t += delta
	var s := sin(wob_t * 26.0) * exp(-wob_t * 6.0) * wob_amp
	if wob_t > 1.2:
		s = 0.0
	match kind:
		Kind.TREE:
			skew = s * 0.07
		Kind.BUSH:
			scale = Vector2(1.0 + s * 0.08, 1.0 - s * 0.08)
		Kind.WALL:
			scale = Vector2(1.0 + s * 0.015, 1.0 - s * 0.015)


func _draw() -> void:
	# ombra morbida a terra
	draw_texture_rect(Fx.soft(), Rect2(-100, -26, 200, 44), false, Color(0, 0, 0.05, 0.35))
	var name := "bush"
	match kind:
		Kind.TREE: name = "tree"
		Kind.WALL: name = "wall"
	if sprite != "":
		name = sprite
	# gli sprite hanno 1 pixel di margine sotto: si abbassano un poco per toccare terra
	Sprites.draw(self, name, 0, Vector2(0, 3), 3.0)
