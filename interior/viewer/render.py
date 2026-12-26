import bpy,json,sys,math,os
from mathutils import Vector
glb,out,which,W,spp=sys.argv[1],sys.argv[2],sys.argv[3].split(','),int(sys.argv[4]),int(sys.argv[5])
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glb); S=bpy.context.scene
bb=[o.matrix_world@Vector(c) for o in bpy.data.objects if o.type=='MESH' for c in o.bound_box]
print('bbox',[round(min(v[i] for v in bb),2) for i in range(3)],[round(max(v[i] for v in bb),2) for i in range(3)])
print([o.name for o in bpy.data.objects][:6],len(bpy.data.objects))
P={'Marble':(.12,0),'Floor marble':(.1,0),'Floor wood':(.3,0),'Teak':(.38,0),'Walnut':(.4,0),'Oak':(.45,0),'Granite':(.2,0),'Tile':(.18,0),'Athangudi':(.2,0),'Brass':(.25,1),'Steel':(.3,1),'Chrome':(.1,1),'Mirror':(.02,1),'Ceramic':(.12,0),'Black gloss':(.06,0),'Laminate':(.35,0),'Car':(.15,0),'Leather':(.45,0)}
for m in bpy.data.materials:
    m.use_nodes=True; b=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if not b: print('no bsdf',m.name); continue
    r,me=next((v for k,v in P.items() if m.name.startswith(k)),(.85,0)); b.inputs['Roughness'].default_value=r; b.inputs['Metallic'].default_value=me
    if m.name.startswith(('LED','Lamp')): b.inputs['Emission Color'].default_value=(1,.72,.42,1); b.inputs['Emission Strength'].default_value=7 if m.name[0:3]=='LED' else 2.5
    if m.name.startswith('Glass'):
        t=m.node_tree; o=next(n for n in t.nodes if n.type=='OUTPUT_MATERIAL'); a=t.nodes.new('ShaderNodeBsdfTransparent'); g=t.nodes.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=.02; x=t.nodes.new('ShaderNodeMixShader'); x.inputs[0].default_value=.07; t.links.new(a.outputs[0],x.inputs[1]);t.links.new(g.outputs[0],x.inputs[2]);t.links.new(x.outputs[0],o.inputs['Surface'])
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.62,.78,1,1); w.node_tree.nodes['Background'].inputs[1].default_value=1.3
sd=bpy.data.lights.new('sun','SUN'); sd.energy=4.5; sd.angle=.02; sd.color=(1,.93,.82); so=bpy.data.objects.new('sun',sd); so.rotation_euler=(math.radians(42),math.radians(24),math.radians(20)); S.collection.objects.link(so)
A=[(13.45,3),(8.5,4.5),(7.8,8.7),(13.4,9.8),(2.5,8.5),(2.5,19.7),(13.4,24.2),(9.3,28.7),(13.4,14),(9,24.2),(13,28.7),(15,28.5),(1.5,12),(3.9,12),(1.5,16.5),(3.9,16.5),(10,19),(13,17.1),(7,19.5),(15,7),(5.8,14.2),(10.2,14.2),(12,21),(14.4,21),(2.5,14)]
L=[]
for x,y in A:
    d=bpy.data.lights.new('a','AREA'); big=(x,y) in A[:10]; d.energy=62 if big else 22; d.size=1.6 if big else .7; d.color=(1,.87,.72); o=bpy.data.objects.new('a',d); o.location=(x,y,2.72); o.visible_camera=False; o.visible_glossy=False; S.collection.objects.link(o); L.append(o)
S.render.engine='CYCLES'; c=S.cycles; c.device='CPU'; c.samples=spp; c.use_denoising=True; c.max_bounces=6; c.diffuse_bounces=4; c.transparent_max_bounces=12; c.sample_clamp_indirect=4; S.render.threads_mode='AUTO'; S.render.use_persistent_data=True
S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'
S.render.resolution_x=W; S.render.resolution_y=W*9//16; S.render.image_settings.file_format='JPEG'; S.render.image_settings.quality=92
cd=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cd); S.collection.objects.link(co); S.camera=co; cd.sensor_fit='VERTICAL'; cd.clip_end=500; cd.clip_start=.05
for n,e,t,f,h in json.load(open('../scenes.json')):
    if n[:2] not in which: continue
    top=n[:2] in('00','01')
    for o in bpy.data.objects:
        if o.type=='MESH':
            q=o; hid=False
            while q: hid|=any(k in q.name for k in('03 False','04 Roof')) ; q=q.parent
            lab=any(k in o.name for k in('14 Room','15 Dim')); o.hide_render=(top and hid) or (lab and n[:2]!='01')
    for o in L: o.hide_render=top
    e,t=Vector(e),Vector(t); co.location=e; co.rotation_euler=(t-e).to_track_quat('-Z','Y').to_euler() if n[:2]!='01' else (0,0,0)
    cd.type='ORTHO' if n[:2]=='01' else 'PERSP'; cd.ortho_scale=44; cd.angle=math.radians(f)
    S.view_settings.exposure=-.9 if top or n[:2] in('18',) else .1
    if n[:2]=='01': S.render.resolution_x,S.render.resolution_y=W*9//16,W
    else: S.render.resolution_x,S.render.resolution_y=W,W*9//16
    S.render.filepath=os.path.join(out,n.replace(' ','_')+'.jpg'); bpy.ops.render.render(write_still=True)
