class_name Battle
extends Node2D
## Battle test: the map, fruits in the bottom rows, ants at the top, one round, then the result.
## Click (or tap) after the round to play again; press R to restart at any time.

const ANIM_DIR := "res://squished_assets/anim_export/"
const SPLASH_DIR := "res://squished_assets/anim_export/death_splashes/"
const META_PATH := "res://game/data/unit_meta.json"
const SCREEN := Vector2(1080, 1920)

var arena := Arena.new()
var meta: Dictionary = {}
var rng := RandomNumberGenerator.new()
var fruits: Array[Fruit] = []
var ants: Array[Ant] = []
var total_fruits := 0
var escaped := 0
var eaten := 0
var time_left := Config.ROUND_TIME
var running := true

var _world := Node2D.new()
var _floor := Node2D.new()             # death splashes: above the map, under every unit
var _units := Node2D.new()             # y-sorted: lower on screen = drawn in front
var _textures: Dictionary = {}
var _hole_free_at: Dictionary = {}     # hole pair -> time it can be used again
var _clock := 0.0
var _splashes: Array[Dictionary] = []
var _loading: Dictionary = {}
var _hud := Label.new()
var _result := Label.new()


func _ready() -> void:
	rng.randomize()
	meta = JSON.parse_string(FileAccess.get_file_as_string(META_PATH))
	_world.position = ((SCREEN - arena.size_px) / 2.0).round()
	add_child(_world)
	var map := Sprite2D.new()
	map.texture = load(Arena.MAP_IMAGE)
	map.centered = false
	_world.add_child(map)
	_world.add_child(_floor)
	_units.y_sort_enabled = true
	_world.add_child(_units)
	_build_hud()
	_spawn_fruits()
	_spawn_ants()
	_update_hud()


func strip_texture(strip: String) -> Texture2D:
	if not _textures.has(strip):
		_textures[strip] = load(ANIM_DIR + strip + ".png")
	return _textures[strip]


# ------------------------------------------------------------------ spawning

func _spawn_fruits() -> void:
	# one slot per fruit (a whole grape bunch shares a slot) in the open rows at the bottom
	var slots := _slots(arena.rows - 4, arena.rows - 2, false)
	var i := 0
	for kind in Config.FRUIT_ARMY:
		for n in int(Config.FRUIT_ARMY[kind]):
			var cell: Vector2i = slots[i % slots.size()]
			i += 1
			var goal := clampi(cell.x + rng.randi_range(-2, 2), 0, arena.cols - 1)
			var base := arena.center_of(cell)
			if kind == "grape":
				for g in Config.GRAPES_PER_BUNCH:
					var a := TAU * g / Config.GRAPES_PER_BUNCH + 0.4
					var off := Vector2(cos(a), sin(a)) * 0.38 * arena.tile.x if g > 0 else Vector2.ZERO
					_add_fruit(kind, base + off, goal)
			else:
				_add_fruit(kind, base + _jitter(), goal)


func _add_fruit(kind: String, pos: Vector2, goal_col: int) -> void:
	var f := Fruit.new()
	f.setup(self, kind, pos, goal_col)
	_units.add_child(f)
	fruits.append(f)
	total_fruits += 1


func _spawn_ants() -> void:
	var slots := _slots(0, 2, true)
	var i := 0
	for kind in Config.ANT_ARMY:
		for n in int(Config.ANT_ARMY[kind]):
			var a := Ant.new()
			a.setup(self, kind, arena.center_of(slots[i % slots.size()]) + _jitter())
			i += 1
			_units.add_child(a)
			ants.append(a)


func _slots(row_min: int, row_max: int, for_ants: bool) -> Array[Vector2i]:
	var cells: Array[Vector2i] = []
	for r in range(row_min, row_max + 1):
		for c in range(1, arena.cols - 1):
			var cell := Vector2i(c, r)
			if arena.walkable(cell, not for_ants) and arena.tile_at(cell) == ".":
				cells.append(cell)
	# spread out: shuffle, then prefer cells not next to one already taken
	for k in range(cells.size() - 1, 0, -1):
		var j := rng.randi_range(0, k)
		var tmp := cells[k]
		cells[k] = cells[j]
		cells[j] = tmp
	var spaced: Array[Vector2i] = []
	var rest: Array[Vector2i] = []
	for cell in cells:
		var near := false
		for s in spaced:
			if absi(s.x - cell.x) <= 1 and absi(s.y - cell.y) <= 1:
				near = true
				break
		if near:
			rest.append(cell)
		else:
			spaced.append(cell)
	spaced.append_array(rest)
	return spaced


func _jitter() -> Vector2:
	return Vector2(rng.randf_range(-0.15, 0.15), rng.randf_range(-0.15, 0.15)) * arena.tile


# ------------------------------------------------------------------ the round

func _process(delta: float) -> void:
	_tick_splashes(delta)
	if not running:
		return
	_clock += delta
	time_left -= delta
	for f in fruits.duplicate():
		f.tick(delta)
	for a in ants:
		a.tick(delta)
	_spread(delta)
	_update_hud()
	if time_left <= 0.0 or fruits.is_empty():
		_end_round()


func fruit_escaped(f: Fruit) -> void:
	escaped += 1
	fruits.erase(f)
	f.queue_free()


func fruit_eaten(f: Fruit) -> void:
	eaten += 1
	fruits.erase(f)
	f.queue_free()


func chasers(f: Fruit, besides: Ant) -> int:
	var n := 0
	for a in ants:
		if a != besides and a.target == f:
			n += 1
	return n


func hole_ready(pair: int) -> bool:
	return _clock >= float(_hole_free_at.get(pair, 0.0))


func use_hole(pair: int) -> void:
	_hole_free_at[pair] = _clock + Config.HOLE_COOLDOWN


## Units walk through each other; this only nudges them apart so a crowd doesn't turn into one blob.
func _spread(delta: float) -> void:
	var movers: Array[Unit] = []
	for f in fruits:
		if f.state == Fruit.State.RUN:
			movers.append(f)
	var fruit_count := movers.size()
	for a in ants:
		if a.state == Ant.State.MOVE:
			movers.append(a)
	var radius := Config.SPREAD_RADIUS * arena.tile.x
	var push := Config.SPREAD_PUSH * arena.tile.x * delta
	for i in movers.size():
		for j in range(i + 1, movers.size()):
			if (i < fruit_count) != (j < fruit_count):
				continue                                   # fruits only spread from fruits, ants from ants
			var d := movers[j].position - movers[i].position
			var dist := d.length()
			if dist >= radius:
				continue
			var dir := d / dist if dist > 0.01 else Vector2.RIGHT.rotated(rng.randf() * TAU)
			var step := dir * push * (1.0 - dist / radius) * 0.5
			_nudge(movers[i], -step, i < fruit_count)
			_nudge(movers[j], step, j < fruit_count)


func _nudge(u: Unit, step: Vector2, is_fruit: bool) -> void:
	var to := u.position + step
	var cell := arena.cell_of(to)
	if cell.y < 0 or arena.walkable(cell, is_fruit):
		u.position = to


func _end_round() -> void:
	running = false
	var need := ceili(total_fruits * Config.ESCAPE_TO_WIN)
	var fruits_win := escaped >= need
	_result.text = "%s\nEscaped %d of %d (needed %d)\nClick to play again" % [
		"FRUITS WIN!" if fruits_win else "ANTS WIN!", escaped, total_fruits, need]
	_result.visible = true
	print("Round over after %.1f s: %s" % [_clock, _result.text.replace("\n", " | ")])
	_update_hud()


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and event.keycode == KEY_R:
		get_tree().reload_current_scene()
	elif not running and ((event is InputEventMouseButton and event.pressed) or (event is InputEventScreenTouch and event.pressed)):
		get_tree().reload_current_scene()


# ------------------------------------------------------------------ death splashes

## Picks the splash for a fruit that is being eaten and starts loading it in the background.
func pick_splash(f: Fruit) -> Dictionary:
	var v := rng.randi_range(0, 7)
	var s := {
		"anim": "%s%s_splash_%d_anim.png" % [SPLASH_DIR, f.kind, v],
		"still": "%s%s_splash_%d.png" % [SPLASH_DIR, f.kind, v],
		"scale": f.art_scale * rng.randf_range(Config.SPLASH_SCALE_MIN, Config.SPLASH_SCALE_MAX),
		"mirror": rng.randf() < 0.5,
		"angle": rng.randf() * TAU,
	}
	_load_soon(s["anim"])
	_load_soon(s["still"])
	return s


func start_splash(s: Dictionary, pos: Vector2) -> void:
	var sp := Sprite2D.new()
	sp.texture = _loaded(s["anim"])
	sp.hframes = 14
	sp.position = pos
	sp.rotation = s["angle"]
	sp.scale = Vector2(-s["scale"] if s["mirror"] else s["scale"], s["scale"])
	_floor.add_child(sp)
	_splashes.append({"sprite": sp, "t": 0.0, "still": s["still"]})


func _tick_splashes(delta: float) -> void:
	for s in _splashes.duplicate():
		s["t"] += delta
		var sp: Sprite2D = s["sprite"]
		var k := int(s["t"] * Config.SPLASH_FPS)
		if k < 13:
			sp.frame = k
		else:                                              # the last frame is the finished splash
			sp.hframes = 1
			sp.texture = _loaded(s["still"])
			_splashes.erase(s)


func _load_soon(path: String) -> void:
	if not _loading.has(path) and not ResourceLoader.has_cached(path):
		if ResourceLoader.load_threaded_request(path, "Texture2D") == OK:
			_loading[path] = true


func _loaded(path: String) -> Texture2D:
	if _loading.has(path):
		_loading.erase(path)
		return ResourceLoader.load_threaded_get(path)
	return load(path)


# ------------------------------------------------------------------ test read-out (plain text, no HUD art yet)

func _build_hud() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	for l in [_hud, _result]:
		l.add_theme_color_override("font_color", Color.WHITE)
		l.add_theme_color_override("font_outline_color", Color(0.1, 0.1, 0.1))
		l.add_theme_constant_override("outline_size", 12)
		layer.add_child(l)
	_hud.add_theme_font_size_override("font_size", 34)
	_hud.position = Vector2(20, 14)
	_result.add_theme_font_size_override("font_size", 64)
	_result.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_result.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_result.size = SCREEN
	_result.visible = false


func _update_hud() -> void:
	_hud.text = "Time %d   Escaped %d / %d   Eaten %d" % [ceili(maxf(time_left, 0.0)), escaped, total_fruits, eaten]
