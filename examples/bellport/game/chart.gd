extends Control
## A survey walk. Stamps require reaching the named level on foot.
const STOPS := {
	"Water gate":[0,4,2], "Clock market":[0,25,2], "Tile court":[27,29,2],
	"Roof garden":[9.6,34,18.8], "Dyers' lane":[-28,22,2],
	"North gate":[0,176,20], "Repair yard":[85,-10,2], "Light":[-25,-73,2]
}
const INK := Color("102736ed")
const SHEET := Color("f4e4bc")
const HONEY := Color("f4ba5e")
const WATER := Color("337981")
var port
var full := false
var stamps := {}
var message := ""
var until := 0
var look := ""
var badge := ""
var hover := ""
var member := ""
var progress := ""


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func visit(p: Vector3) -> void:
	var distance := INF
	for key in STOPS:
		var v: Array=STOPS[key]
		var d := p.distance_to(Vector3(v[0],v[2],-v[1]))
		if d<3.2 and absf(p.y-v[2])<.42 and not stamps.has(key):
			stamps[key]=true
			message="Surveyed   /   "+key
			until=Time.get_ticks_msec()+3400
		if d<distance:
			distance=d
			badge=key
	if distance>17:
		badge="Bellport"
	progress="%02d  /  %02d" % [stamps.size(),STOPS.size()]


func hint() -> String:
	if look!="":
		return look
	if stamps.size()==STOPS.size():
		return "Survey complete    •    Eight seals collected"
	if Time.get_ticks_msec()<until:
		return message
	if not stamps.has("Water gate"):
		return "Enter the vaulted gate beneath the clock"
	if not stamps.has("Clock market"):
		return "Follow the red stalls to the square"
	if not stamps.has("Tile court"):
		return "Turn east at the last cart and enter the shaded passage"
	if not stamps.has("Roof garden"):
		return "Climb the courtyard stair, cross the gallery and follow the flights up"
	return "Find the remaining survey seals on your chart"


func label(at: Vector2, text: String, pt:=16, tint:=SHEET) -> void:
	draw_string(ThemeDB.fallback_font,at,text,HORIZONTAL_ALIGNMENT_LEFT,-1,pt,tint)


func plan(x: float, y: float) -> Vector2:
	return Vector2(454+x*2.07,448-y*2.07)


func chart() -> void:
	draw_rect(Rect2(0,0,1280,720),Color("081521a8"))
	draw_rect(Rect2(43,32,1194,656),INK)
	draw_rect(Rect2(69,57,772,602),WATER)
	draw_rect(Rect2(69,57,772,441),SHEET)
	draw_rect(Rect2(plan(9,9),Vector2(17,70)),WATER)
	draw_polyline(PackedVector2Array([plan(-96,-23),plan(-96,-73),plan(-19,-73)]),SHEET,14)
	for name in ["outside","street","salt","low","high","garden","bell","electric","west","steps","fork","outer_link","passage"]:
		if not port.data.paths.has(name):
			continue
		var points := PackedVector2Array()
		for q in port.data.paths[name]:
			points.append(plan(q[0],q[1]))
		draw_polyline(points, Color("9b6949") if name=="outside" else Color("c9946d"),4,true)
	for item in port.data.footprints:
		var pts := PackedVector2Array()
		for v in item:
			pts.append(plan(v[0],v[1]))
		draw_colored_polygon(pts,Color("915644"))
		pts.append(pts[0])
		draw_polyline(pts,SHEET,.86)
	var i:=0
	for key in STOPS:
		i+=1
		var xy: Array=STOPS[key]
		var spot:=plan(xy[0],xy[1])
		var complete:=stamps.has(key)
		var hue:=HONEY if complete else SHEET
		for pin in [spot,Vector2(900,173+i*42)]:
			draw_circle(pin,12,INK)
			draw_circle(pin,10,hue)
			label(pin+Vector2(-4,5),str(i),14,INK)
		label(Vector2(923,178+i*42),key,18,hue)
	label(Vector2(88,89),"N  ↑",20,INK)
	label(Vector2(113,606),"T H E    S O U N D",15)
	label(Vector2(886,103),"B E L L P O R T",27)
	label(Vector2(886,143),"PORT SURVEY     /     "+progress,15,HONEY)
	label(Vector2(886,572),"Brown line    Outer walk · 989 m",16)
	label(Vector2(886,605),"Gold seals    Places reached on foot",16)
	label(Vector2(886,642),"M    Close chart",16,HONEY)
	var p: Vector3=port.player.position
	var pos:=plan(p.x,-p.z)
	var a: float=-port.player.rotation.y
	draw_circle(pos,8,Color.WHITE)
	draw_colored_polygon(PackedVector2Array([pos+Vector2(0,-15).rotated(a),
		pos+Vector2(-7,6).rotated(a),pos+Vector2(7,6).rotated(a)]),Color("b62121"))


func _draw() -> void:
	var factor:=minf(size.x/1280.,size.y/720.)
	draw_set_transform((size-Vector2(1280,720)*factor)/2,0,Vector2.ONE*factor)
	if full:
		chart()
		return
	draw_rect(Rect2(23,21,242,65),INK)
	draw_rect(Rect2(23,21,4,65),HONEY)
	label(Vector2(42,46),"B E L L P O R T    /    "+progress,13,HONEY)
	label(Vector2(42,72),badge,18)
	var note:=hint()
	draw_rect(Rect2(23,631,maxf(664,ThemeDB.fallback_font.get_string_size(note,0,-1,17).x+38),67),INK)
	label(Vector2(40,657),note,17)
	label(Vector2(40,683),"WASD   Walk     Shift   Run     M   Chart     B   Views     I   Inspect     K   %s     R   Reload" % ("Hide trim" if port.kit.finished else "Show trim"),14,HONEY)
	if hover!="":
		var width := maxf(ThemeDB.fallback_font.get_string_size(member,0,-1,16).x,ThemeDB.fallback_font.get_string_size(hover,0,-1,16).x)
		draw_rect(Rect2(23,92,width+38,66),INK)
		label(Vector2(40,118),member,16,HONEY)
		label(Vector2(40,144),hover,16)
		draw_circle(Vector2(640,360),3,SHEET)
