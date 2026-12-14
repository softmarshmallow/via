extends Node3D
## The game owns the brightness. The build owns the placement and transform.

@export var brightness := 2.0


func _ready() -> void:
	var overrides: Dictionary = get_tree().current_scene.brightness
	brightness = overrides.get(get_meta("via_instance"), brightness)
	$Glow.light_energy = brightness
