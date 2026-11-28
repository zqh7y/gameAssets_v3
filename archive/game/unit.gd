class_name Unit
extends Node2D
## Shared by fruits and ants: the node sits on the unit's feet (so lower on screen = drawn in front)
## and shows one animation strip at a time. Mirroring flips the art around the feet.

var battle: Battle
var kind := ""
var art_scale := 0.2
var speed := 100.0          # px per second
var facing := 1.0           # 1 = as drawn, -1 = mirrored
var sprite := Sprite2D.new()
var anim_time := 0.0


func _ready() -> void:
	sprite.centered = false
	add_child(sprite)


## Shows `strip` (a file name from anim_export, without .png). `anchor_x` is the x inside a frame that
## sits on the node; the strip's ground line sits on the node too.
func show_strip(strip: String, anchor_x: float) -> void:
	var meta: Dictionary = battle.meta[strip]
	sprite.frame = 0
	sprite.texture = battle.strip_texture(strip)
	sprite.hframes = int(meta["frames"])
	sprite.offset = Vector2(-anchor_x, -float(meta["ground"]))
	_apply_scale(1.0)


func _apply_scale(squash: float) -> void:
	sprite.scale = Vector2(facing * art_scale * squash, art_scale * squash)


func move_toward_point(point: Vector2, delta: float) -> bool:
	## Walks toward `point`; true once it is there.
	var to := point - position
	var step := speed * delta
	if to.length() <= step:
		position = point
		return true
	position += to / to.length() * step
	return false
