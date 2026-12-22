extends Node
# ---------------------------------------------------------------
#  JUICE (autoload "Juice")
#  - Unico proprietario di Engine.time_scale: il fermo-immagine (hit-stop).
#    Due colpi ravvicinati non si accavallano: vale la scadenza piu' lontana
#    e alla fine si torna alla velocita' che c'era prima del primo colpo.
#  - Impostazioni di accessibilita': forza del tremolio e lampi ridotti,
#    salvate in user://save.cfg (sezione "settings").
# ---------------------------------------------------------------

const SAVE_PATH := "user://save.cfg"

var shake_strength := 1.0   # 0 = niente tremolio, 1 = pieno
var reduce_flash := false   # true = lampi e bagliori rossi attenuati

var _until := 0             # fine del fermo-immagine (microsecondi, tempo reale)
var _previous := 1.0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	load_settings()


# Fermo-immagine: il gioco rallenta quasi a zero per `duration` secondi reali.
func hit_stop(duration: float, slow: float = 0.05) -> void:
	if duration <= 0.0 or not is_inside_tree():
		return
	if _until == 0:
		_previous = Engine.time_scale
	_until = maxi(_until, Time.get_ticks_usec() + ceili(duration * 1_000_000.0))
	Engine.time_scale = minf(Engine.time_scale, maxf(slow, 0.0))


func is_stopped() -> bool:
	return _until > 0


# Da chiamare quando si cambia scena: chiude subito un fermo-immagine in corso.
func cancel() -> void:
	if _until > 0:
		Engine.time_scale = _previous
		_until = 0


func _process(_delta: float) -> void:
	if _until > 0 and Time.get_ticks_usec() >= _until:
		cancel()


func _exit_tree() -> void:
	cancel()


# Moltiplicatore per i lampi a tutto schermo
func flash_scale() -> float:
	return 0.3 if reduce_flash else 1.0


func load_settings() -> void:
	var cfg := ConfigFile.new()
	if cfg.load(SAVE_PATH) == OK:
		shake_strength = clampf(float(cfg.get_value("settings", "shake", 1.0)), 0.0, 1.0)
		reduce_flash = bool(cfg.get_value("settings", "reduce_flash", false))


func save_settings() -> void:
	var cfg := ConfigFile.new()
	cfg.load(SAVE_PATH)   # mantiene i record gia' salvati
	cfg.set_value("settings", "shake", shake_strength)
	cfg.set_value("settings", "reduce_flash", reduce_flash)
	cfg.save(SAVE_PATH)
