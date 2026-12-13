extends RefCounted
## Resolve a live Godot collision shape to the original Via placement.

# MIT License
#
# Copyright (c) 2021 Bad Romance
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

static func id_from_hit(collider: Variant, shape_index: int) -> String:
	# A freed collider in a retained hit cannot bind to an Object-typed argument.
	if typeof(collider) != TYPE_OBJECT or not is_instance_valid(collider) or not collider is CollisionObject3D:
		return ""
	var body: CollisionObject3D = collider
	if shape_index < 0:
		return ""
	# shape_find_owner() reports an engine error for an invalid index.
	var rid := body.get_rid()
	var count := PhysicsServer3D.area_get_shape_count(rid) if body is Area3D else PhysicsServer3D.body_get_shape_count(rid)
	if shape_index >= count:
		return ""
	var source := body.shape_owner_get_owner(body.shape_find_owner(shape_index))
	if is_instance_valid(source) and source.has_meta(&"via_instance"):
		return _id(source)
	var node: Node = body
	while node != null:
		if node.has_meta(&"via_instance"):
			return _id(node)
		node = node.get_parent()
	return ""


static func _id(object: Object) -> String:
	var value: Variant = object.get_meta(&"via_instance")
	return String(value) if value is String or value is StringName else ""
