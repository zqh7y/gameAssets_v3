class_name Arena
extends RefCounted
## The map: the tile grid of layout 8, tile size, linked ant holes and path finding.
## Cells are Vector2i(column, row); row 0 is the top row.

const MAP_DIR := "res://squished_assets/map_layout8/"
const MAP_IMAGE := MAP_DIR + "map_layout8.png"

var cols := 0
var rows := 0
var tile := Vector2(59.55, 59.6)
var origin := Vector2.ZERO
var size_px := Vector2(1072, 1907)
var grid: PackedStringArray = []
var holes: Array = []                 # [[cell_a, cell_b], ...] linked ant holes
var _fruit_paths := AStarGrid2D.new()
var _ant_paths := AStarGrid2D.new()


func _init() -> void:
	var info: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(MAP_DIR + "map_layout8_grid.json"))
	cols = int(info["cols"])
	rows = int(info["rows"])
	tile = Vector2(info["tile_w"], info["tile_h"])
	origin = Vector2(info["origin"][0], info["origin"][1])
	size_px = Vector2(info["width"], info["height"])
	for line in FileAccess.get_file_as_string(MAP_DIR + "layout8.txt").split("\n"):
		if line.strip_edges() != "":
			grid.append(line.strip_edges())
	var hole_info: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(MAP_DIR + "layout8_holes.json"))
	for pair in hole_info["pairs"]:
		holes.append([Vector2i(int(pair[0][1]), int(pair[0][0])), Vector2i(int(pair[1][1]), int(pair[1][0]))])
	_build(_fruit_paths, true)
	_build(_ant_paths, false)


func _build(paths: AStarGrid2D, for_fruits: bool) -> void:
	paths.region = Rect2i(0, 0, cols, rows)
	paths.cell_size = Vector2.ONE
	paths.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	paths.default_compute_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	paths.default_estimate_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	paths.update()
	for r in rows:
		for c in cols:
			var cell := Vector2i(c, r)
			var t := tile_at(cell)
			if t == "#" or t == "w" or (for_fruits and t == "h"):
				paths.set_point_solid(cell, true)
			elif t == "h":
				paths.set_point_weight_scale(cell, 40.0)   # ants only step on a hole when they mean to use it


func tile_at(cell: Vector2i) -> String:
	if cell.x < 0 or cell.y < 0 or cell.x >= cols or cell.y >= rows:
		return ""
	return grid[cell.y][cell.x]


func cell_of(pos: Vector2) -> Vector2i:
	return Vector2i(floori((pos.x - origin.x) / tile.x), floori((pos.y - origin.y) / tile.y))


func clamp_cell(cell: Vector2i) -> Vector2i:
	return Vector2i(clampi(cell.x, 0, cols - 1), clampi(cell.y, 0, rows - 1))


func center_of(cell: Vector2i) -> Vector2:
	return origin + (Vector2(cell) + Vector2(0.5, 0.5)) * tile


func walkable(cell: Vector2i, for_fruits: bool) -> bool:
	if not _fruit_paths.is_in_boundsv(cell):
		return false
	return not (_fruit_paths if for_fruits else _ant_paths).is_point_solid(cell)


func in_bush(pos: Vector2) -> bool:
	return tile_at(cell_of(pos)) == "g"


func fruit_path(from: Vector2i, to: Vector2i) -> Array[Vector2i]:
	return _fruit_paths.get_id_path(clamp_cell(from), clamp_cell(to))


## Best way for an ant to reach `to`: on foot, or through a pair of linked holes.
## Returns {"cells": cells to walk, "hole": [enter_cell, exit_cell, pair_index] or []}.
func ant_route(from: Vector2i, to: Vector2i, speed: float, hole_ready: Callable) -> Dictionary:
	from = clamp_cell(from)
	to = clamp_cell(to)
	var cells: Array[Vector2i] = _ant_paths.get_id_path(from, to)
	var best := {"cells": cells, "hole": []}
	var best_len := path_length(cells) if not cells.is_empty() else INF
	var travel := Config.HOLE_TRAVEL_TIME * speed         # tiles the ant could walk while inside the hole
	for i in holes.size():
		if not hole_ready.call(i):
			continue
		for d in 2:
			var enter: Vector2i = holes[i][d]
			var exit: Vector2i = holes[i][1 - d]
			var leg1: Array[Vector2i] = _ant_paths.get_id_path(from, enter)
			var leg2: Array[Vector2i] = _ant_paths.get_id_path(exit, to)
			if leg1.is_empty() or leg2.is_empty():
				continue
			var length := path_length(leg1) + travel + path_length(leg2)
			if length < best_len - 1.0:
				best_len = length
				best = {"cells": leg1, "hole": [enter, exit, i]}
	return best


func path_length(cells: Array[Vector2i]) -> float:
	var total := 0.0
	for i in range(1, cells.size()):
		total += Vector2(cells[i] - cells[i - 1]).length()
	return total


func random_ant_cell(rng: RandomNumberGenerator, row_min: int, row_max: int) -> Vector2i:
	for _try in 50:
		var cell := Vector2i(rng.randi_range(0, cols - 1), rng.randi_range(row_min, row_max))
		if walkable(cell, false) and tile_at(cell) != "h":
			return cell
	return Vector2i(cols / 2, (row_min + row_max) / 2)
