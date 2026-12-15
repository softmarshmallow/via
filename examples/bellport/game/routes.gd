extends RefCounted
## Tests drive the same capsule as manual play. Only the start of each independent route is set.
var game
var route := []
var bad := false
var steps := 0
var metres := 0.0
var contacts := {}
var selected := []
var highest := 0.0
var traces := {}


func run(port) -> void:
	game = port
	await game.get_tree().physics_frame
	if "--structure" in game.args:
		game.kit.show_detail(false)
	if "--sweep" in game.args:
		var probes: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(game.args[game.args.find("--sweep")+1]))
		for key in probes:
			var q: Array = probes[key]
			game.player.position=Vector3(q[0],q[2],-q[1])*.001
			var hit: KinematicCollision3D = game.player.move_and_collide(Vector3(q[3],q[5],-q[4])*.001)
			var member := ""
			if hit:
				var body: Object = hit.get_collider()
				var shape: Object = body.shape_owner_get_owner(body.shape_find_owner(hit.get_collider_shape_index()))
				member=shape.get_meta("member","terrain")
			print("PROBE ",key," ",JSON.stringify([member,game.player.position.x,-game.player.position.z,game.player.position.y]))
		game.get_tree().quit()
		return
	if "--itinerary" in game.args:
		# Only place at the start. Every subsequent point needs real movement.
		for label in game.args[game.args.find("--itinerary")+1].split(","):
			var points := []
			var walks: Dictionary = game.data.descent.walks
			if not walks.has(label) and game.data.has("passage"):
				walks=game.data.passage.walks
			if "--routes" in game.args:
				walks=JSON.parse_string(FileAccess.get_file_as_string(game.args[game.args.find("--routes")+1]))
			for p in walks[label]:
				points.append([p[0]*.001,p[1]*.001,p[2]*.001])
			await travel(label,points,4.0)
		if "--trace" in game.args:
			var stream := FileAccess.open(game.args[game.args.find("--trace")+1], FileAccess.WRITE)
			stream.store_string(JSON.stringify(traces))
			stream.close()
		if not bad:
			print("PASS itinerary")
		game.get_tree().quit(1 if bad else 0)
		return
	if not controls():
		printerr("FAIL controls, placements or materials")
		game.get_tree().quit(1)
		return
	if "--quick" in game.args:
		for name in game.args[game.args.find("--quick")+1].split(","):
			selected.append(name)
	var roof := [[0,-9],[0,13],[0,25.1],[13,25.1],[13,29],[24,29],[29,29],
		[29,39],[20.3,39],[20.3,35.5],[7.5,35.5],[7.5,46.6],[10.5,46.6],[10.5,35],
		[7.5,35],[7.5,46.5],[10.5,46.5],[10.5,35],[9.7,34,18.8]]
	var back := roof.slice(10,18)
	back.reverse()
	roof.append_array(back)
	roof.append_array([[8.7,35],[8.7,25.1],[0,25.1],[0,-9]])
	await travel("roof",roof)
	await travel("under-gallery",[[14,12],[14,45]])
	await travel("under-arch",[[0,60],[0,98,2],[0,137],[0,181,20]])
	await travel("high-road",[[-24,98],[0,98,10],[22,98]])
	await travel("steps",[[-59,65],[-59,88.8,10]])
	await travel("slope-gate",[[-16,69],[-16,77],[-16,82],[-16,91]])
	var end: float=game.data.positions.east_bank[0]
	await travel("footbridge",[[-6,-16],[13,-16,5.6],[end+8,-16,2]])
	await travel("quay-edge",[[-9,-21.94],[-3,-21.94,2]])
	await travel("towpath",[[5.4,-21],[5.4,-10,2]])
	await travel("breakwater",[[-96,-12],[-96,-73],[-25,-73,2]])
	await travel("shipwright",[[78,-9],[78,-11],[85,-11],[85,14],[79,14]])
	await travel("dyers",[[-28,5],[-28,39]])
	# Re-run the same five approaches on both sides of a live trim change.
	for enabled in [false,true]:
		game.kit.show_detail(enabled)
		var suffix := "" if enabled else "-plain"
		await travel("tenants"+suffix,[[37,13.65],[57,13.65,2]])
		await travel("weaver"+suffix,[[24,47.4],[32,47.4,2]])
		await travel("porch"+suffix,[[-14,100],[-14,111.53,10]])
		await travel("exchange"+suffix,[[51,28],[51,39,2]])
		await travel("landing"+suffix,[[-46.15,-19],[-46.15,-25.25,2.47]])
	await travel("arcade",[[-14.75,10.45],[-14.75,39]])
	if game.data.params.open_shop:
		await travel("shop",[[-11,22.5],[-27,22.5],[-27,37]])
		await travel("from-dyers",[[-27,37],[-27,22.5],[-11,22.5]])
	await travel("outside",game.data.paths.outside,8)
	# One unbroken survey from the dock. Independent tests above narrow down failures.
	var circuit := roof.duplicate()
	circuit.append_array([[-28,-9],[-28,59],[0,59],[0,98,2],[0,181,20],
		[136,181],[148,163],[148,1],[142,-9],[104,-15],[78,-15],[78,-11],[85,-11],
		[78,-11],[78,-15],[69,-10],[27,-7],[27,10.9],[0,10.9],[0,-9],
		[-82,-10],[-96,-10],[-96,-73],[-25,-73],[-96,-73],[-96,-10],[-82,-10],[0,-9]])
	if not selected or "survey" in selected:
		game.chart.stamps.clear()
	await travel("survey",circuit,7)
	if not bad and (not selected or "survey" in selected) and game.chart.stamps.size()!=game.chart.STOPS.size():
		printerr("FAIL missing seals ",game.chart.stamps)
		bad=true
	if not bad:
		print("PASS walk ",game.chart.stamps.keys())
	game.get_tree().quit(1 if bad else 0)


func travel(label: String, points: Array, speed:=6.0) -> void:
	if bad or (selected and label not in selected):
		return
	var player: CharacterBody3D = game.player
	var start: Array = points[0]
	var z: float = game.reader.ground_at(start[0],start[1])
	if "--itinerary" in game.args:
		z = start[2]
	player.position = Vector3(start[0],z+.06,-start[1])
	player.velocity = Vector3.ZERO
	if "--trace" in game.args:
		traces[label]=[]
	steps = 0
	highest = z
	metres = 0
	contacts.clear()
	for i in range(1,points.size()):
		var q: Array = points[i]
		var target := Vector3(q[0],0,-q[1])
		var wait := 0
		var previous := INF
		while true:
			var v := target-player.position
			v.y=0
			if v.length()<.095:
				break
			if v.length() >= previous-.005:
				wait+=1
			else:
				wait=0
			previous=v.length()
			if wait>35 or steps>30000:
				fail(label,i,"blocked")
				return
			await game.get_tree().physics_frame
			var old:=player.position
			game.move(v.normalized()*speed,game.get_physics_process_delta_time())
			metres+=old.distance_to(player.position)
			highest=maxf(highest,player.position.y)
			steps+=1
			if traces.has(label):
				var at := player.position
				traces[label].append([roundi(at.x*1000),roundi(-at.z*1000),roundi(at.y*1000)])
			game.chart.visit(player.position)
			if steps>10 and not player.is_on_floor():
				fail(label,i,"lost ground")
				return
			for j in player.get_slide_collision_count():
				var c := player.get_slide_collision(j)
				if c.get_normal().y < .55:
					continue
				var id: String = c.get_collider().get_meta("owner_id","terrain")
				contacts[id]=contacts.get(id,0)+1

		if q.size()>2 and absf(player.position.y-q[2])>.16:
			fail(label,i,"wrong level")
			return
	print("PASS route ",label," ",JSON.stringify({"metres":metres,"top":highest,"ticks":steps,"support":contacts}))


func fail(label: String, i: int, message: String) -> void:
	bad=true
	var p: CharacterBody3D = game.player
	printerr("FAIL ",label," leg ",i," ",message," at ",p.position)
	for j in p.get_slide_collision_count():
		var c := p.get_slide_collision(j)
		var body := c.get_collider()
		var child: Object = body.shape_owner_get_owner(body.shape_find_owner(c.get_collider_shape_index()))
		printerr(child.get_meta("member","terrain")," ",c.get_normal())


func key(code: Key) -> void:
	var event := InputEventKey.new()
	event.keycode = code
	event.pressed = true
	game.automated = false
	game._unhandled_input(event)
	game.automated = true


func rim_fit() -> bool:
	# Check the in-engine sign and order of the three axes on a plan cut.
	var slot: Array = game.kit.members["market/well/rim0/coping"]
	var stock: MultiMesh = slot[0]
	var vertices: PackedVector3Array = stock.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	# The dummy RenderingServer has no buffer readback. Test the same
	# transform before upload headlessly and the readback in displayed runs.
	var row: Array = game.data.groups["market/well/rim0"].coping
	var xf: Transform3D = game.kit.placement(row).scaled_local(Vector3(row[5],row[7],row[6]))
	if DisplayServer.get_name()!="headless":
		xf = stock.get_instance_transform(slot[1])
	var corners := {}
	for v in vertices:
		var p := xf * v
		corners[Vector3i((Vector3(p.x,-p.z,p.y)*1000.).round())] = true
	for z in [2508,2742]:
		for xy in [Vector2i(-6472,28576),Vector2i(-5928,28576),Vector2i(-6429,28849),Vector2i(-5971,28849)]:
			if not corners.has(Vector3i(xy.x,xy.y,z)):
				printerr("Wrong rim vertices ",corners)
				return false
	return corners.size()==8


func controls() -> bool:
	if not rim_fit():
		return false
	var seen := {}
	for node in game.world.find_children("*","Node3D",true,false):
		var id: String = node.get_meta("via_instance","")
		if not game.data.positions.has(id):
			continue
		var p: Array = game.data.positions[id]
		if seen.has(id) or node.global_position.distance_to(Vector3(p[0],p[2],-p[1]))>.001:
			printerr("Bad placement ",id," ",node.global_position," ",p)
			return false
		seen[id]=true
	if seen.size()!=game.data.positions.size():
		printerr("Missing placements ",seen.size())
		return false
	for id in game.paint_overrides:
		var binding: Array = game.kit.members[id]
		var c: Color = binding[2]
		var want: Color = game.kit.colour(game.paint_overrides[id])
		if Vector3(c.r,c.g,c.b).distance_to(Vector3(want.r,want.g,want.b))>.01:
			printerr("Override lost ",id,c,want)
			return false
	var query := PhysicsRayQueryParameters3D.create(Vector3(-6,3.5,23.9),Vector3(-6,1.85,23.9))
	query.exclude=[game.player.get_rid()]
	var seat: Dictionary = game.get_world_3d().direct_space_state.intersect_ray(query)
	var inserted: bool = not game.data.params.fairlead.is_empty()
	var cap := "quay/cap0_-6" + ("/fitting" if inserted else "")
	if seat.is_empty() or seat.collider.get_meta("owner_id","")!=cap or absf(seat.position.y-(2.725 if inserted else 2.225))>.001:
		printerr("Wrong cap support ",seat)
		return false
	print("PASS cap ",cap," at ",seat.position)
	var above := Vector3(-6,3.5,23.9)
	var cap_pick: String = game.kit.pick(above,Vector3(-6,2.1,23.9))
	var expected := "quay/cap0_-6/" + ("fitting/sleeve" if inserted else "top/lid")
	if cap_pick!=expected:
		printerr("Wrong cap pick ",cap_pick)
		return false
	key(KEY_M)
	if not game.chart.full:
		return false
	key(KEY_B)
	if game.chart.full or not game.review.current:
		return false
	var old_count: int = game.kit.collisions
	for show_trim in [false,true]:
		key(KEY_K)
		if game.kit.finished!=show_trim or game.kit.trim_count==0 or game.kit.collisions!=old_count:
			return false
		# Aim just above the trestle. The scale column occupies x=4.504.
		var column: String = game.kit.pick(Vector3(2,3.4,-22.95),Vector3(4.9,3.4,-22.95))
		if column!=("market/stall1_2/finish/scales/stem" if show_trim else ""):
			printerr("Wrong scale pick ",column," when trim ",show_trim)
			return false
		print("PASS pick ",cap_pick," scale ",column)
		for id in game.kit.members:
			var slot: Array = game.kit.members[id]
			var n: int = slot[0].visible_instance_count
			if (n==-1 or slot[1]<n)!=(show_trim or "/finish/" not in id):
				printerr("Wrong visible member ",id)
				return false
	print("Kit inventory ",JSON.stringify(game.kit.inventory()))
	print("PASS detail ",game.kit.trim_count," trim members, stable slots")
	key(KEY_ESCAPE)
	key(KEY_I)
	if game.shot!=-1 or not game.eye.current or not game.inspecting or game.chart.stamps:
		return false
	game.player.position = Vector3(-11,2,-22.5)
	game.eye.look_at(Vector3(-16,2.73,-22.5))
	var hit: String = game.inspect()
	var ray := PhysicsRayQueryParameters3D.create(game.eye.global_position,Vector3(-27,3.62,-22.5))
	ray.exclude=[game.player.get_rid()]
	var clear: bool=game.get_world_3d().direct_space_state.intersect_ray(ray).is_empty()
	if clear!=game.data.params.open_shop or (not clear and hit!="plots#loggia_2/shop/counter"):
		printerr("Shop obstruction ",hit," clear ",clear)
		return false
	key(KEY_I)
	game.eye.rotation = Vector3.ZERO
	print("PASS controls ",seen.size()," anchors, override, chart, views and shop ray ",hit)
	return true
