class_name Fruit
extends Unit
## A fruit or veggie: runs along its path to the top edge and escapes. Hidden from ants inside bushes.
## Once an ant grabs it, it stands still and plays its eaten strip in step with the ant's bite.

enum State { RUN, HELD, GONE }

var state := State.RUN
var hp := 1.0
var hiding := false
var _path: Array[Vector2i] = []
var _next := 0


func setup(p_battle: Battle, p_kind: String, pos: Vector2, goal_col: int) -> void:
	battle = p_battle
	kind = p_kind
	var stats: Dictionary = Config.FRUITS[kind]
	art_scale = stats["scale"]
	speed = float(stats["speed"]) * battle.arena.tile.x
	hp = stats["hp"]
	position = pos
	anim_time = randf() * 2.0                      # so fruits don't all step in time
	var arena := battle.arena
	_path = arena.fruit_path(arena.cell_of(pos), Vector2i(goal_col, 0))
	if not _path.is_empty():
		_next = 1                                  # skip the cell it is standing on


func _ready() -> void:
	super()
	_show_walk()


func _show_walk() -> void:
	show_strip(kind + "_walk", battle.meta[kind + "_walk"]["w"] / 2.0)


func tick(delta: float) -> void:
	if state != State.RUN:
		return
	anim_time += delta
	sprite.frame = int(anim_time * Config.FRUIT_WALK_FPS) % sprite.hframes
	var arena := battle.arena
	var target: Vector2
	if _next < _path.size():
		target = arena.center_of(_path[_next])
	else:                                          # top row reached: run straight off the top edge
		target = Vector2(position.x, arena.origin.y - arena.tile.y)
	if move_toward_point(target, delta) and _next < _path.size():
		_next += 1
	hiding = arena.in_bush(position)
	sprite.modulate.a = Config.HIDDEN_FRUIT_ALPHA if hiding else 1.0
	if position.y < arena.origin.y:
		state = State.GONE
		battle.fruit_escaped(self)


## An ant has it. `ant_side` is -1 when the ant is on the left, 1 on the right.
func grab(ant_side: float) -> void:
	state = State.HELD
	hiding = false
	sprite.modulate.a = 1.0
	facing = 1.0 if ant_side < 0 else -1.0         # the eaten art is bitten from the left
	show_strip(kind + "_eaten", battle.meta[kind + "_eaten"]["w"] / 2.0)


func show_eaten_frame(frame: int) -> void:
	sprite.frame = clampi(frame, 0, sprite.hframes - 1)


func finish_eaten() -> void:
	state = State.GONE
	battle.fruit_eaten(self)
