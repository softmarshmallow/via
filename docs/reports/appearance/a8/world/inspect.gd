extends SceneTree
const Loader = preload("res://addons/via_loader/loader.gd")

func _initialize():
    run.call_deferred()

func run():
    if DisplayServer.get_name() == "headless":
        quit(4)
        return
    var camera = Camera3D.new()
    camera.projection = Camera3D.PROJECTION_ORTHOGONAL
    camera.position = Vector3(0, 1.8, 0)
    camera.rotation_degrees = Vector3(-90,0,0)
    camera.keep_aspect = Camera3D.KEEP_WIDTH
    camera.size = 6.6
    root.add_child(camera)
    var light = DirectionalLight3D.new()
    light.rotation_degrees = Vector3(-67,32,0)
    light.light_energy = 1.12
    root.add_child(light)
    var folder = OS.get_cmdline_user_args()[0]
    var cases = FileAccess.get_file_as_string(folder + "/list.txt").strip_edges().split("\n")
    var records = {}
    for tag in cases:
        var loader = Loader.new()
        var base = folder + "/" + tag
        var model = loader.load_build(base + "/build")
        if model == null or not loader.diags.records.is_empty():
            quit(2)
            return
        root.add_child(model)
        var rows = {}
        var texture_ids = []
        for node in model.find_children("*", "MultiMeshInstance3D", true, false):
            var m = node.multimesh
            var mat = m.mesh.surface_get_material(0)
            if not mat is BaseMaterial3D or not mat.albedo_texture:
                continue
            if not mat.albedo_texture.get_rid() in texture_ids:
                texture_ids.append(mat.albedo_texture.get_rid())
            var im = mat.albedo_texture.get_image()
            im.clear_mipmaps()
            im.convert(Image.FORMAT_RGB8)
            var label = node.get_meta("asset")
            if im.save_png(base + "/" + label + ".png") != OK:
                quit(3)
                return
            for k in range(m.instance_count):
                var t = m.get_instance_transform(k)
                rows[node.get_meta("names")[k]] = [label, t.origin.x, t.origin.y, t.origin.z, m.mesh.get_surface_count(), m.mesh.surface_get_array_len(0)]
        rows["texture_resources"] = texture_ids.size()
        records[tag] = rows
        for n in 4:
            await RenderingServer.frame_post_draw
        if root.get_texture().get_image().save_png(base + "/screen.png") != OK:
            quit(5)
            return
        model.free()
    var f = FileAccess.open(folder + "/loaded.json", FileAccess.WRITE)
    f.store_string(JSON.stringify(records, "  "))
    f.close()
    quit()
