extends Node2D
class_name Decor

# Elemento di scenario (es. un albero) che riempie la scena: i ninja NON ci si nascondono.
# L'origine del nodo e' il punto a terra, al centro.

var sprite := "tree"
var sprite_scale := 3.0   # 3.0 = stessa grandezza dei nascondigli; meno = piu' lontano


func _draw() -> void:
	var w := 60.0 * sprite_scale
	draw_texture_rect(Fx.soft(), Rect2(-w * 0.55, -w * 0.13, w * 1.1, w * 0.24), false, Color(0, 0, 0.05, 0.3))
	Sprites.draw(self, sprite, 0, Vector2(0, 3), sprite_scale)
