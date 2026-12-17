import bpy, json, math, os, sys
from mathutils import Vector
args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
preview="--preview" in args
os.makedirs("output",exist_ok=True)
p=json.load(open("output/scene_plan.json"))
sec=int(p.get("duration",10)); fps=24; end=sec*fps
s=bpy.context.scene; s.render.engine="BLENDER_EEVEE_NEXT"; s.render.fps=fps; s.frame_start=1; s.frame_end=end
s.render.resolution_x=1920 if not preview else 1280; s.render.resolution_y=1080 if not preview else 720; s.render.resolution_percentage=100 if not preview else 50
s.render.image_settings.file_format="PNG"; s.render.filepath="output/frame_"
bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
def material(name,color,metal=0,emit=0):
 m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
 b=m.node_tree.nodes.get("Principled BSDF"); b.inputs["Base Color"].default_value=(*color,1); b.inputs["Metallic"].default_value=metal; b.inputs["Roughness"].default_value=.25
 if emit: b.inputs["Emission Color"].default_value=(*color,1); b.inputs["Emission Strength"].default_value=emit
 return m
names=" ".join(p.get("colors",[])).lower()
a=(.9,.42,.08) if ("gold" in names or "amber" in names) else (.06,.35,.9)
b=(.02,.04,.12)
hero_mat=material("Hero alloy",a,.72,.08); stage_mat=material("Stage",b,.3); glow=material("Ion glow",(.08,.4,1),.2,2.2)
bpy.ops.mesh.primitive_cylinder_add(vertices=128,radius=4.7,depth=.22,location=(0,0,-1.55))
stage=bpy.context.object; stage.name="Circular stage"; stage.data.materials.append(stage_mat)
be=stage.modifiers.new("Machined bevel","BEVEL"); be.width=.1; be.segments=4
subject=str(p.get("subject","artifact")).lower()
if any(x in subject for x in ["sphere","orb","planet"]): bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=32,radius=1.05,location=(0,0,0))
else: bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1.15,location=(0,0,0))
hero=bpy.context.object; hero.name="Hero subject"; hero.data.materials.append(hero_mat)
be=hero.modifiers.new("Edge highlights","BEVEL"); be.width=.04; be.segments=3
for i,r in enumerate([1.65,2.05,2.5]):
 bpy.ops.mesh.primitive_torus_add(major_radius=r,minor_radius=.025,major_segments=96,minor_segments=12,location=(0,0,.1+i*.12),rotation=(math.radians(65+i*9),math.radians(i*12),0))
 o=bpy.context.object; o.name=f"Orbit ring {i+1}"; o.data.materials.append(glow if i==1 else hero_mat)
 o.rotation_euler.z=0; o.keyframe_insert(data_path="rotation_euler",frame=1); o.rotation_euler.z=math.tau*(1 if i%2==0 else -1); o.keyframe_insert(data_path="rotation_euler",frame=end)
for i in range(22):
 t=i*math.tau/22
 bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=8,radius=.035,location=(3.1*math.cos(t),3.1*math.sin(t),.15+.25*math.sin(i)))
 bpy.context.object.data.materials.append(glow)
hero.location.z=-.15; hero.keyframe_insert(data_path="location",frame=1); hero.location.z=.35; hero.keyframe_insert(data_path="location",frame=end//2); hero.location.z=-.15; hero.keyframe_insert(data_path="location",frame=end)
hero.rotation_euler.z=0; hero.keyframe_insert(data_path="rotation_euler",frame=1); hero.rotation_euler.z=math.tau; hero.keyframe_insert(data_path="rotation_euler",frame=end)
bpy.ops.object.camera_add(location=(8,-11,6)); cam=bpy.context.object; s.camera=cam; cam.data.lens=48
def aim(obj): obj.rotation_euler=(Vector((0,0,0))-obj.location).to_track_quat("-Z","Y").to_euler()
aim(cam); cam.location=(8,-11,6); cam.keyframe_insert(data_path="location",frame=1); cam.location=(6,-9,5.2); cam.keyframe_insert(data_path="location",frame=end); aim(cam); cam.keyframe_insert(data_path="rotation_euler",frame=end)
def light(name,loc,power,color,size):
 bpy.ops.object.light_add(type="AREA",location=loc); o=bpy.context.object; o.name=name; o.data.energy=power; o.data.color=color; o.data.shape="DISK"; o.data.size=size; aim(o)
light("Cool key",(4,-4,7),1400,(.55,.72,1),5); light("Warm rim",(-4,2,4),1800,(1,.38,.12),3); light("Blue fill",(-3,-4,1),700,(.12,.3,1),4)
w=bpy.data.worlds.new("CineForge world") if not bpy.data.worlds else bpy.data.worlds[0]; s.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(.006,.01,.025,1); w.node_tree.nodes["Background"].inputs[1].default_value=.3
s.use_nodes=True; n=s.node_tree.nodes; n.clear(); rl=n.new("CompositorNodeRLayers"); gl=n.new("CompositorNodeGlare"); gl.glare_type="FOG_GLOW"; co=n.new("CompositorNodeComposite"); s.node_tree.links.new(rl.outputs["Image"],gl.inputs["Image"]); s.node_tree.links.new(gl.outputs["Image"],co.inputs["Image"])
for ob in s.objects:
 if ob.animation_data and ob.animation_data.action:
  for fc in ob.animation_data.action.fcurves:
   for k in fc.keyframe_points: k.interpolation="BEZIER"
s.view_settings.view_transform="AgX"; s.frame_set(1)
bpy.ops.render.render(animation=True)
