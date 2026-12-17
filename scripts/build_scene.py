import bpy, json, math, os, sys, re
from mathutils import Vector

args = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
preview = "--preview" in args
os.makedirs("output", exist_ok=True)
with open("output/scene_plan.json", encoding="utf-8") as f:
    plan = json.load(f)

scene = bpy.context.scene
engine_ids = {item.identifier for item in scene.render.bl_rna.properties["engine"].enum_items}
scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engine_ids else "BLENDER_EEVEE"
fps = 24
duration = int(plan.get("duration", 10))
shots = plan.get("shots", [])[:6]
if len(shots) < 4:
    raise RuntimeError("Storyboard must contain at least four shots")
total_frames = duration * fps
scene.frame_start, scene.frame_end, scene.render.fps = 1, total_frames, fps
scene.render.resolution_x = 1920 if not preview else 1280
scene.render.resolution_y = 1080 if not preview else 720
scene.render.resolution_percentage = 100 if not preview else 50
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = "output/frame_"
scene.render.image_settings.color_mode = "RGBA"
scene.render.film_transparent = False
scene.render.use_file_extension = True
# Use all CPU cores assigned to the current GitHub runner.
scene.render.threads_mode = "FIXED"
scene.render.threads = max(1, int(os.getenv("BLENDER_THREADS", str(os.cpu_count() or 2))))
# Reduce EEVEE temporal samples for speed without changing final resolution.
try:
    if hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 12 if preview else 32
except Exception as exc:
    print("EEVEE sample tuning unavailable; using Blender defaults:", str(exc))
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

def mat(name, color, metallic=0.0, rough=.45, emission=0.0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = rough
    if emission:
        socket = bsdf.inputs.get("Emission Color") or bsdf.inputs.get("Emission")
        if socket: socket.default_value = (*color, 1)
        strength = bsdf.inputs.get("Emission Strength")
        if strength: strength.default_value = emission
    return m

def color_from_palette():
    names = " ".join(plan.get("palette", [])).lower()
    if any(k in names for k in ("amber","gold","orange","warm")):
        return (0.62, .22, .055)
    if any(k in names for k in ("green","emerald")):
        return (.08, .32, .18)
    if any(k in names for k in ("red","crimson")):
        return (.48, .045, .035)
    return (.055, .24, .42)

hero_mat = mat("CineForge | subject", color_from_palette(), .38, .32)
dark_mat = mat("CineForge | dark structure", (.025,.045,.065), .25, .62)
ground_mat = mat("CineForge | terrain", (.035,.055,.065), .05, .86)
accent_mat = mat("CineForge | practical light", (.95,.36,.08), .15, .28, 1.4)
stone_mat = mat("CineForge | stone", (.16,.19,.2), .05, .9)
world = bpy.data.worlds.new("CineForge atmosphere") if not bpy.data.worlds else bpy.data.worlds[0]
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (.012,.02,.032,1)
world.node_tree.nodes["Background"].inputs[1].default_value = .32
# Optional Poly Haven CC0 HDRI integration for natural reflections and ambient light.
hdri_path = os.path.join("assets", "polyhaven")
manifest_path = os.path.join(hdri_path, "asset_manifest.json")
if os.path.exists(manifest_path):
    try:
        with open(manifest_path, encoding="utf-8") as manifest_file:
            hdri_manifest = json.load(manifest_file)
        image_path = hdri_manifest.get("file", "")
        if image_path and os.path.exists(image_path):
            env_node = world.node_tree.nodes.new("ShaderNodeTexEnvironment")
            env_node.image = bpy.data.images.load(image_path, check_existing=True)
            background = world.node_tree.nodes.get("Background")
            world.node_tree.links.new(env_node.outputs["Color"], background.inputs["Color"])
            background.inputs["Strength"].default_value = .22
            print("Poly Haven HDRI loaded:", hdri_manifest.get("name", "CC0 environment"))
    except Exception as exc:
        print("Poly Haven HDRI unavailable; keeping procedural world:", str(exc))

def aim(obj, target):
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()

def add_cube(name, loc, scale, material, bevel=.08):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o=bpy.context.object; o.name=name; o.dimensions=scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(material)
    if bevel:
        mod=o.modifiers.new("Soft manufactured edges","BEVEL"); mod.width=bevel; mod.segments=3
        o.modifiers.new("Weighted corner normals","WEIGHTED_NORMAL")
    return o

def add_cylinder(name, loc, radius, depth, material, vertices=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc)
    o=bpy.context.object; o.name=name; o.data.materials.append(material)
    bevel=o.modifiers.new("Edge bevel","BEVEL"); bevel.width=.045; bevel.segments=3
    return o

def add_sphere(name, loc, radius, material):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=radius, location=loc)
    o=bpy.context.object; o.name=name; o.data.materials.append(material)
    bpy.ops.object.shade_smooth()
    return o

def add_cone(name, loc, radius, depth, material, vertices=48):
    bpy.ops.mesh.primitive_cone_add(vertices=vertices, radius1=radius, radius2=0, depth=depth, location=loc)
    o=bpy.context.object; o.name=name; o.data.materials.append(material)
    return o

def add_polyhaven_subject():
    manifest_path = os.path.join("assets", "polyhaven", "model_manifest.json")
    if not os.path.exists(manifest_path):
        return None
    try:
        with open(manifest_path, encoding="utf-8") as f:
            manifest = json.load(f)
        model_path = manifest.get("model_file", "")
        if not model_path or not os.path.isfile(model_path):
            return None
        if not hasattr(bpy.ops.import_scene, "gltf"):
            print("glTF importer unavailable; using procedural subject.")
            return None
        before = {obj.name for obj in scene.objects}
        bpy.ops.import_scene.gltf(filepath=model_path)
        imported = [obj for obj in scene.objects if obj.name not in before]
        meshes = [obj for obj in imported if obj.type == "MESH"]
        if not meshes:
            for obj in imported:
                bpy.data.objects.remove(obj, do_unlink=True)
            return None
        points = [obj.matrix_world @ Vector(corner) for obj in meshes for corner in obj.bound_box]
        minimum = Vector((min(p.x for p in points), min(p.y for p in points), min(p.z for p in points)))
        maximum = Vector((max(p.x for p in points), max(p.y for p in points), max(p.z for p in points)))
        center = (minimum + maximum) * .5
        extent = max(maximum.x-minimum.x, maximum.y-minimum.y, maximum.z-minimum.z, .001)
        scale = 4.2 / extent
        root = bpy.data.objects.new("Poly Haven | " + str(manifest.get("name", "CC0 model")), None)
        scene.collection.objects.link(root)
        for obj in imported:
            world_matrix = obj.matrix_world.copy()
            obj.parent = root
            obj.matrix_world = world_matrix
        root.scale = (scale, scale, scale)
        target = Vector((0, 0, 1.5))
        root.location = target - center * scale
        print("Using Poly Haven CC0 model:", manifest.get("asset_id"), manifest.get("name"))
        return target
    except Exception as exc:
        print("Poly Haven model import failed; using procedural subject:", str(exc))
        return None

def add_subject(shot, index):
    imported_target = add_polyhaven_subject()
    if imported_target is not None:
        return imported_target
    words = " ".join([plan.get("prompt",""), shot.get("visual",""), shot.get("environment","")]).lower()
    x,y,z = 0,0,1.1
    if any(k in words for k in ("underwater","deep-sea","deep sea","ocean","submerged","under the sea")):
        add_cube("Ancient submerged foundation",(0,0,.12),(7.5,5.5,.35),stone_mat,.16)
        add_cube("Central ruin chamber",(0,.45,1.45),(2.5,2.2,2.7),hero_mat,.12)
        add_cube("Ruin entrance",(0,-.68,1.0),(1.05,.08,1.8),dark_mat,.04)
        for xx in (-2.25,2.25):
            for yy in (-1.45,1.7):
                add_cylinder("Eroded ruin column",(xx,yy,1.55),.28,3.1,stone_mat,24)
                add_cylinder("Broken column capital",(xx,yy,3.18),.46,.24,hero_mat,24)
        add_cube("Collapsed lintel",(0,-1.45,3.05),(5.2,.55,.32),stone_mat,.09)
        for j in range(12):
            xx=-3.2+(j%4)*2.05
            yy=-2.0+(j//4)*1.5
            rock=add_sphere("Seafloor rubble",(xx,yy,.35+(j%3)*.08),.28+(j%2)*.12,stone_mat)
            rock.scale=(1.5,.8,.65)
        for j in range(7):
            xx=-2.8+j*.9
            fish=add_sphere("Distant fish silhouette",(xx,2.5,1.2+(j%3)*.45),.12,dark_mat)
            fish.scale=(2.2,.45,.55)
        x,y,z=0,-.2,1.35
    elif any(k in words for k in ("ship","vessel","boat","submarine")):
        body=add_cube("Main hull",(0,0,.75),(3.8,.85,.75),hero_mat,.22)
        body.rotation_euler[1]=-.08
        add_cube("Deckhouse",(0,0,1.45),(1.15,.72,.85),stone_mat,.12)
        for j in range(5):
            add_cube("Deck detail",(0.95-j*.42,-.05,1.18),(.12,.9,.12),accent_mat,.025)
        add_cylinder("Radar mast",(0,0,2.15),.055,.95,accent_mat)
        x,y,z=0,0,.9
    elif any(k in words for k in ("car","vehicle","truck","train","aircraft","plane")):
        add_cube("Vehicle chassis",(0,0,.85),(3.2,1.3,.55),hero_mat,.22)
        add_cube("Cabin",(0,0,1.45),(1.45,1.1,.8),stone_mat,.2)
        for xx in (-1.05,1.05):
            for yy in (-.76,.76):
                bpy.ops.mesh.primitive_torus_add(major_radius=.34,minor_radius=.12,location=(xx,yy,.48),rotation=(math.pi/2,0,0))
                bpy.context.object.data.materials.append(dark_mat)
        x,y,z=0,0,1
    elif any(k in words for k in ("building","city","tower","skyscraper","architecture")):
        for j,(xx,yy,h) in enumerate([(-1.1,.3,2.5),(0,.2,4.2),(1.15,.4,3.1)]):
            add_cube("Architecture mass",(xx,yy,h/2),(0.85,.85,h),hero_mat if j==1 else stone_mat,.06)
            for floor in range(max(2,int(h*2))):
                add_cube("Window",(xx,-.235,.45+floor*.48),(.42,.035,.19),accent_mat,.015)
        x,y,z=0,0,2
    elif any(k in words for k in ("mountain","volcano","landscape","cliff","terrain")):
        for j,(xx,yy,h,r) in enumerate([(-1.5,.5,3,1.35),(0,.7,4.3,1.6),(1.7,.8,2.8,1.25)]):
            add_cone("Rock formation",(xx,yy,h/2),r,h,stone_mat,32)
        x,y,z=0,0,1
    elif any(k in words for k in ("person","human","astronaut","figure","soldier")):
        add_sphere("Head",(0,0,2.25),.32,stone_mat)
        add_cylinder("Torso",(0,0,1.35),.42,1.25,hero_mat)
        for xx in (-.55,.55):
            arm=add_cylinder("Arm",(xx,0,1.48),.13,.95,stone_mat); arm.rotation_euler[1]=xx*.5
        for xx in (-.22,.22):
            add_cylinder("Leg",(xx,0,.48),.15,.9,dark_mat)
        add_sphere("Helmet visor",(0,-.28,2.28),.2,accent_mat)
        x,y,z=0,0,1.2
    elif any(k in words for k in ("machine","engine","mechanism","robot","industrial")):
        add_cube("Machine core",(0,0,1.15),(1.7,1.25,1.8),hero_mat,.14)
        for xx in (-1.1,1.1):
            add_cylinder("Hydraulic column",(xx,0,1.1),.17,2.2,stone_mat)
        for zz in (.55,1.35,2.05):
            add_cube("Machine crossbar",(0,0,zz),(2.7,1.45,.12),accent_mat,.025)
        add_cylinder("Rotating mechanism",(0,-.72,1.35),.48,.16,accent_mat,64)
        x,y,z=0,0,1.2
    else:
        add_cylinder("Monument plinth",(0,0,.22),1.55,.4,dark_mat,96)
        add_cube("Central constructed form",(0,0,1.25),(1.35,1.15,1.9),hero_mat,.18)
        add_sphere("Upper detail",(0,0,2.45),.48,accent_mat)
        for xx in (-1.5,1.5):
            add_cylinder("Side pillar",(xx,.15,1.15),.16,2.3,stone_mat)
        x,y,z=0,0,1.2
    return Vector((x,y,z))

def visibility_keyframes(objects, start, end):
    for obj in objects:
        obj.hide_render=True; obj.keyframe_insert(data_path="hide_render",frame=max(1,start-1))
        obj.hide_render=False; obj.keyframe_insert(data_path="hide_render",frame=start)
        obj.hide_render=False; obj.keyframe_insert(data_path="hide_render",frame=end)
        obj.hide_render=True; obj.keyframe_insert(data_path="hide_render",frame=min(total_frames,end+1))

# Shared camera with deliberate shot changes; CONSTANT interpolation creates editorial cuts.
bpy.ops.object.camera_add(location=(9,-13,7))
camera=bpy.context.object; camera.name="CineForge | director camera"; scene.camera=camera
camera.data.lens=48
shot_frames = [round(i*total_frames/len(shots))+1 for i in range(len(shots))]
shot_frames.append(total_frames)
for i,shot in enumerate(shots):
    start=shot_frames[i]; end=max(start+1,shot_frames[i+1])
    before_names={o.name for o in scene.objects}
    target=add_subject(shot,i)
    # Build an environment with foreground, midground and distant silhouettes.
    add_cube("Ground plane",(0,0,-.28),(22,22,.45),ground_mat,.02)
    for j in range(7):
        xx=(j-3)*2.6
        h=1.5+(j%3)*.8
        add_cube("Distant silhouette",(xx,5,h/2-0.2),(1.2,.5,h),dark_mat,.03)
    for j in range(5):
        xx=-4+j*2
        add_cylinder("Practical marker",(xx,-2.2,.18),.075,.36,accent_mat,16)
    # Shot-specific foreground framing.
    add_cube("Foreground frame left",(-5,-2,1.3),(.18,.3,2.6),stone_mat,.03)
    add_cube("Foreground frame right",(5,-2,1.0),(.18,.3,2.0),stone_mat,.03)
    created=[o for o in scene.objects if o.name not in before_names and o != camera]
    visibility_keyframes(created,start,end)
    # Subtle subject motion within each shot.
    for obj in created:
        if obj.name in ("Central constructed form","Machine core","Main hull","Vehicle chassis"):
            base=obj.location.copy()
            obj.location=base; obj.keyframe_insert(data_path="location",frame=start)
            obj.location=base+Vector((0,0,.12)); obj.keyframe_insert(data_path="location",frame=(start+end)//2)
            obj.location=base; obj.keyframe_insert(data_path="location",frame=end)
    cam_text=shot.get("camera","wide push-in").lower()
    if "close" in cam_text or "macro" in cam_text:
        offset=Vector((3.2,-4.3,2.5)); lens=72
    elif "low" in cam_text or "tracking" in cam_text:
        offset=Vector((7,-11,2.3)); lens=52
    elif "orbit" in cam_text:
        angle=i*1.15; offset=Vector((10*math.cos(angle),10*math.sin(angle)-5,5.5)); lens=48
    elif "pull" in cam_text or "wide" in cam_text:
        offset=Vector((11,-16,8)); lens=38
    else:
        offset=Vector((7,-11,5.5)); lens=50
    camera.location=target+offset; aim(camera,target); camera.data.lens=lens
    camera.keyframe_insert(data_path="location",frame=start)
    camera.keyframe_insert(data_path="rotation_euler",frame=start)
    camera.data.keyframe_insert(data_path="lens",frame=start)
    camera.location=target+offset*Vector((.92,.92,.96)); aim(camera,target)
    camera.keyframe_insert(data_path="location",frame=end)
    camera.keyframe_insert(data_path="rotation_euler",frame=end)
    camera.data.keyframe_insert(data_path="lens",frame=end)
    # Shot lighting is rebuilt as linked, shot-visible lights.
    underwater = any(k in (plan.get("prompt","").lower()+" "+shot.get("visual","").lower()) for k in ("underwater","deep-sea","deep sea","ocean","submerged"))
    light_specs = [
        ("Key", (4,-4,7),1450,(.18,.62,1),5),
        ("Rim",(-4,2,4),1500,(.12,.82,1),3),
        ("Fill",(-3,-4,1),700,(.08,.28,.72),4)
    ] if underwater else [
        ("Key", (4,-4,7),1450,(.62,.76,1),5),
        ("Warm rim",(-4,2,4),1900,(1,.38,.13),3),
        ("Fill",(-3,-4,1),650,(.18,.38,.8),4)
    ]
    for name,loc,power,col,size in light_specs:
        bpy.ops.object.light_add(type="AREA",location=loc)
        light=bpy.context.object; light.name=f"Shot {i+1} | {name}"
        light.data.energy=power; light.data.color=col; light.data.shape="DISK"; light.data.size=size
        aim(light,target)
        light.hide_render=True; light.keyframe_insert(data_path="hide_render",frame=max(1,start-1))
        light.hide_render=False; light.keyframe_insert(data_path="hide_render",frame=start)
        light.hide_render=False; light.keyframe_insert(data_path="hide_render",frame=end)
        light.hide_render=True; light.keyframe_insert(data_path="hide_render",frame=min(total_frames,end+1))

# Blender's default Bezier interpolation gives each shot a gentle camera move.

scene.view_settings.view_transform = "AgX" if "AgX" in bpy.context.scene.view_settings.bl_rna.properties["view_transform"].enum_items.keys() else "Standard"
scene.render.image_settings.color_mode="RGB"
scene.frame_set(1)
print("CineForge director:", plan.get("title"))
print("Storyboard shots:", len(shots), "| duration:", duration, "seconds | preview:", preview)
bpy.ops.render.render(animation=True)
