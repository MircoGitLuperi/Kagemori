extends Node2D
class_name Shuriken

const RADIUS := 18.0
const TRAIL_LEN := 9

var velocity := Vector2.ZERO
var t := 0.0
var trail: Array[Vector2] = []   # ultime posizioni (globali) per la scia


func launch(from: Vector2, target: Vector2, speed: float) -> void:
	position = from
	velocity = (target - from).normalized() * speed


func _process(delta: float) -> void:
	trail.push_front(global_position)
	if trail.size() > TRAIL_LEN:
		trail.pop_back()
	position += velocity * delta
	queue_redraw()
	t += delta
	# Fuori dallo schermo: sparisce
	if position.x < -60 or position.x > 780 or position.y < -60 or position.y > 1340:
		queue_free()


func _draw() -> void:
	# scia: una linea che si assottiglia e sfuma
	var prev := Vector2.ZERO
	for i in trail.size():
		var p := to_local(trail[i])
		var k := 1.0 - float(i) / TRAIL_LEN
		draw_line(prev, p, Color(0.75, 0.88, 1.0, 0.55 * k), 2.0 + 12.0 * k, true)
		prev = p
	# alone
	draw_texture_rect(Fx.soft(), Rect2(-40, -40, 80, 80), false, Color(0.7, 0.85, 1.0, 0.4))
	# 4 fotogrammi + rotazione continua: sembra girare velocissimo
	Sprites.draw(self, "shuriken", int(t * 24.0), Vector2.ZERO, 3.0, false, Color.WHITE, 0.0, true, t * 14.0)
