extends RefCounted
## Read town linear spans in Godot axes. Shapes and fitting rules are resolved by the producer.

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

const FORMAT := "via.linear-spans/1"


static func _vector(value: Variant, length: int) -> bool:
	if not value is Array or value.size() != length:
		return false
	for item in value:
		if not (item is float or item is int) or not is_finite(float(item)):
			return false
	return true


static func validate(assembly: Variant) -> String:
	if not assembly is Dictionary or assembly.get("format") != FORMAT:
		return "unsupported linear span assembly format"
	if not assembly.get("members") is Dictionary or not assembly.get("gaps") is Array:
		return "linear span assembly needs members and gaps"
	if not assembly.get("assets", {}) is Dictionary:
		return "invalid linear span asset bindings"
	var names := {}
	for gap in assembly.gaps:
		if not gap is String or gap.is_empty() or names.has(gap):
			return "invalid or duplicate linear span gap"
		names[gap] = true
	for id in assembly.members:
		var member: Variant = assembly.members[id]
		if not id is String or id.is_empty() or names.has(id) or not member is Dictionary:
			return "invalid linear span member or occupied gap: %s" % id
		if not member.get("from") is String or not member.get("to") is String or member["from"].is_empty() or member["to"].is_empty():
			return "missing mount identity on span %s" % id
		match member.get("kind"):
			"stock":
				if not member.get("asset") is String or member.asset.is_empty() or not _vector(member.get("transform"), 12):
					return "invalid stock asset or transform on span %s" % id
			"cord":
				var points: Variant = member.get("points")
				if not points is Array or points.size() != 3:
					return "invalid cord on span %s" % id
				for point in points:
					if not _vector(point, 3):
						return "invalid cord point on span %s" % id
			_:
				return "unknown member kind on span %s" % id
	return ""


static func stock_transform(member: Dictionary) -> Transform3D:
	## P * asset_to_world * inverse(P), with P(x,y,z) = (x,z,-y).
	var m: Array = member.transform
	var basis := Basis(Vector3(m[0], m[8], -m[4]), Vector3(m[2], m[10], -m[6]), Vector3(-m[1], -m[9], m[5]))
	return Transform3D(basis, Vector3(m[3], m[11], -m[7]))


static func cord_points(member: Dictionary) -> PackedVector3Array:
	var points := PackedVector3Array()
	for p: Array in member.points:
		points.append(Vector3(p[0], p[2], -p[1]))
	return points
