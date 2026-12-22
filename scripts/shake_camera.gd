extends Camera2D
class_name ShakeCamera
# Tremolio dello schermo a "trauma": ogni colpo aggiunge trauma (0..1), che cala da solo.
# L'ampiezza va col quadrato del trauma (i colpi piccoli quasi non si sentono, quelli
# grandi si'). Il moto usa sinusoidi sommate (non rumore casuale a ogni fotogramma, che
# "frigge") e cala in tempo reale, cosi' non resta bloccato durante il fermo-immagine.
# Serve un po' di zoom (> 1) per non mostrare i bordi vuoti mentre trema.

@export_range(0.01, 10.0) var decay := 1.8
@export var max_offset := Vector2(10, 10)

var trauma := 0.0
var _t := 0.0
var _last := 0


func add_trauma(amount: float) -> void:
	if trauma <= 0.0:
		_last = Time.get_ticks_usec()
	trauma = minf(trauma + maxf(0.0, amount), 1.0)


func _process(_delta: float) -> void:
	if trauma <= 0.0:
		return
	var now := Time.get_ticks_usec()
	var dt := (now - _last) / 1_000_000.0
	_last = now
	trauma = maxf(trauma - decay * dt, 0.0)
	var s := trauma * trauma * Juice.shake_strength
	_t += dt * 30.0
	offset = max_offset * Vector2(sin(_t * 1.7) + 0.5 * sin(_t * 3.1), sin(_t * 2.3) + 0.5 * sin(_t * 3.7)) / 1.5 * s
	if trauma <= 0.0:
		offset = Vector2.ZERO


func reset() -> void:
	trauma = 0.0
	offset = Vector2.ZERO


func _exit_tree() -> void:
	reset()
