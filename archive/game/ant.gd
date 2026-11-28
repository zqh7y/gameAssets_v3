class_name Ant
extends Unit
## An ant: picks the nearest fruit it can see, runs to it (through linked ant holes when that is
## quicker), grabs it and eats it. With nothing in sight it goes to where it last saw a fruit, then wanders.

enum State { MOVE, HOLE, EAT }

const CHOMPS := [4, 12, 20, 28]      # eaten-strip frames where the mandibles shut (4th = swallow)
const POUNCE_TIME := 0.1             # seconds to jump from where it caught the fruit to its bite spot
const OVERLAP := 3.0                 # px the mouth reaches into the fruit at a chomp

var state := State.MOVE
var eat_rate := 1.0
var target: Fruit = null
var _speed_tiles := 1.0
var _think_left := 0.0
var _cells: Array[Vector2i] = []
var _next := 0
var _hole: Array = []                # [enter, exit, pair] of the route being walked
var _last_seen := Vector2.INF
var _wander := Vector2i(-1, -1)
var _hole_time := 0.0
# eating
var _eat_k := 0.0                    # eaten-strip frame (float) = 12 per second x eat speed
var _side := -1.0                    # -1: ant on the fruit's left, 1: on its right
var _dist: Array[float] = []         # ant-to-fruit distance at each of the 4 chomps
var _pounce_from := Vector2.ZERO
var _pounce := 1.0
var _splashed := false
var _splash: Dictionary = {}


func setup(p_battle: Battle, p_kind: String, pos: Vector2) -> void:
	battle = p_battle
	kind = p_kind
	var stats: Dictionary = Config.ANTS[kind]
	art_scale = stats["scale"]
	_speed_tiles = stats["speed"]
	speed = _speed_tiles * battle.arena.tile.x
	eat_rate = stats["eat"]
	position = pos
	anim_time = randf() * 2.0
	_think_left = randf() * Config.ANT_THINK_TIME


func _ready() -> void:
	super()
	_show_walk()


func _walk_meta() -> Dictionary:
	return battle.meta[kind + "_walk"]


func _show_walk() -> void:
	var m := _walk_meta()
	show_strip(kind + "_walk", (m["left"] + m["right"]) / 2.0)


func _show_bite() -> void:
	# keep the back of the body where it was when walking
	var m := _walk_meta()
	show_strip(kind + "_bite", battle.meta[kind + "_bite"]["left"] + (m["right"] - m["left"]) / 2.0)


func tick(delta: float) -> void:
	match state:
		State.MOVE:
			_tick_move(delta)
		State.HOLE:
			_tick_hole(delta)
		State.EAT:
			_tick_eat(delta)


# ------------------------------------------------------------------ chasing

func _tick_move(delta: float) -> void:
	anim_time += delta
	sprite.frame = int(anim_time * float(Config.ANTS[kind]["walk_fps"])) % sprite.hframes
	if target != null and (not is_instance_valid(target) or target.state != Fruit.State.RUN):
		target = null
	if target != null and target.hiding:            # it slipped into a bush: go where it was last seen
		_wander = battle.arena.clamp_cell(battle.arena.cell_of(_last_seen))
		target = null
		_route_to(_wander)
	_think_left -= delta
	if _think_left <= 0.0:
		_think_left = Config.ANT_THINK_TIME
		_think()
	var arena := battle.arena
	var old := position
	if target != null:
		_last_seen = target.position
		var gap := position.distance_to(target.position)
		if gap < Config.CATCH_RANGE * arena.tile.x:
			_start_eating(target)
			return
		if gap < 1.3 * arena.tile.x and _clear_line(target.position):
			move_toward_point(target.position, delta)
		else:
			_follow_route(delta)
	else:
		_follow_route(delta)
	var dx := position.x - old.x
	if absf(dx) > 0.2 * speed * delta:
		var f := 1.0 if dx > 0.0 else -1.0
		if f != facing:
			facing = f
			_apply_scale(1.0)


func _clear_line(to: Vector2) -> bool:
	var arena := battle.arena
	for i in range(1, 5):
		if not arena.walkable(arena.cell_of(position.lerp(to, i / 4.0)), false):
			return false
	return true


func _think() -> void:
	var arena := battle.arena
	var best: Fruit = null
	var best_score := INF
	for f in battle.fruits:
		if f.state != Fruit.State.RUN or f.hiding:
			continue
		var score := position.distance_to(f.position) / arena.tile.x
		score += Config.ANT_SPREAD * battle.chasers(f, self)
		if f == target:
			score -= Config.ANT_KEEP_TARGET
		if score < best_score:
			best_score = score
			best = f
	target = best
	if target != null:
		_route_to(arena.cell_of(target.position))
	else:
		var here := arena.cell_of(position)
		if _wander.x < 0 or here == _wander or _next >= _cells.size():
			_wander = arena.random_ant_cell(battle.rng, 4, arena.rows - 6)
		_route_to(_wander)


func _route_to(cell: Vector2i) -> void:
	var arena := battle.arena
	var route := arena.ant_route(arena.cell_of(position), cell, _speed_tiles, battle.hole_ready)
	_cells = route["cells"]
	_hole = route["hole"]
	_next = 1 if _cells.size() > 1 else _cells.size()


func _follow_route(delta: float) -> void:
	var arena := battle.arena
	if _next < _cells.size():
		if move_toward_point(arena.center_of(_cells[_next]), delta):
			_next += 1
	elif not _hole.is_empty():
		if move_toward_point(arena.center_of(_hole[0]), delta):
			_enter_hole()


# ------------------------------------------------------------------ ant holes

func _enter_hole() -> void:
	if not battle.hole_ready(_hole[2]):
		_hole = []
		_think_left = 0.0
		return
	battle.use_hole(_hole[2])
	state = State.HOLE
	_hole_time = 0.0


func _tick_hole(delta: float) -> void:
	var travel := Config.HOLE_TRAVEL_TIME
	var fade := minf(0.2, travel / 3.0)
	_hole_time += delta
	var t := _hole_time
	if t < fade:                                       # drop in
		_apply_scale(1.0 - 0.8 * t / fade)
		sprite.modulate.a = 1.0 - t / fade
	elif t < travel - fade:                            # underground
		sprite.modulate.a = 0.0
		position = battle.arena.center_of(_hole[1])
	elif t < travel:                                   # pop out
		var u := (t - (travel - fade)) / fade
		_apply_scale(0.2 + 0.8 * u)
		sprite.modulate.a = u
	else:
		_apply_scale(1.0)
		sprite.modulate.a = 1.0
		state = State.MOVE
		_hole = []
		_cells = []
		_think_left = 0.0


# ------------------------------------------------------------------ eating

func _start_eating(f: Fruit) -> void:
	state = State.EAT
	target = f
	_side = -1.0 if position.x <= f.position.x else 1.0
	facing = -_side
	f.grab(_side)
	_show_bite()
	eat_rate = float(Config.ANTS[kind]["eat"]) / f.hp
	_eat_k = 0.0
	_splashed = false
	_splash = battle.pick_splash(f)
	_measure_bite_spots(f)
	_pounce_from = position
	_pounce = 0.0


## Where the ant stands at each chomp so its mouth lands on the fruit's newest bite mark
## (same measuring as scripts/eat_preview.py).
func _measure_bite_spots(f: Fruit) -> void:
	var bite: Dictionary = battle.meta[kind + "_bite"]
	var bitten: Dictionary = battle.meta[f.kind + "_bitten"]
	var anchor := float(bite["left"]) + (float(_walk_meta()["right"]) - float(_walk_meta()["left"])) / 2.0
	var tip_x := (float(bite["tip"][0]) - anchor) * art_scale
	var tip_h := (float(bite["ground"]) - float(bite["tip"][1])) * art_scale
	var row := int(round(float(bitten["ground"]) - tip_h / f.art_scale))
	_dist.clear()
	for i in 4:
		var edges: Array = bitten["left_edge"][i]
		var edge := -1
		for r in 80:                                   # nearest row that has fruit in it
			for rr in [row + r, row - r]:
				if edge < 0 and rr >= 0 and rr < edges.size() and int(edges[rr]) >= 0:
					edge = int(edges[rr])
		var edge_x := (edge - float(bitten["w"]) / 2.0) * f.art_scale
		_dist.append(tip_x - edge_x - OVERLAP)


func _distance_at(k: float) -> float:
	if k <= CHOMPS[0]:
		return _dist[0]
	for i in 3:
		var c0: int = CHOMPS[i]
		var c1: int = CHOMPS[i + 1]
		if k <= c1:
			var u := clampf((k - (c0 + 2)) / float(maxi(1, (c1 - 3) - (c0 + 2))), 0.0, 1.0)
			u = u * u * (3.0 - 2.0 * u)
			return lerpf(_dist[i], _dist[i + 1], u)
	return _dist[3]


func _tick_eat(delta: float) -> void:
	_eat_k += delta * Config.BITE_FPS * eat_rate
	var k := int(_eat_k)
	sprite.frame = k % sprite.hframes
	if is_instance_valid(target):
		target.show_eaten_frame(k)
		var spot := target.position + Vector2(_side * _distance_at(_eat_k), 0.0)
		_pounce = minf(1.0, _pounce + delta / POUNCE_TIME)
		position = _pounce_from.lerp(spot, _pounce)
		if k >= Config.SPLASH_FRAME and not _splashed:
			_splashed = true
			battle.start_splash(_splash, target.position)
	if k >= 32:                                        # frame 31 (empty) has been shown: done
		if is_instance_valid(target):
			target.finish_eaten()
		target = null
		state = State.MOVE
		_show_walk()
		_think_left = 0.0
