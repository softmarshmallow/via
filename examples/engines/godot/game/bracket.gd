extends StaticBody3D
## Two reproducible bad assemblies. The support's footprint stays outside the route.


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	if "--walk" in args and ("--obstruction" in args or "--visual-only" in args):
		$Arm.mesh.size.z = 2.25
		$Collision.shape.size.z = 2.25
		$Arm.position.z = 1.125
		$Collision.position.z = 1.125
		$Collision.disabled = "--visual-only" in args
