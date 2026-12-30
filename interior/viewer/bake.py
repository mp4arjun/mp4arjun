import bpy,sys,math,numpy as np,time,os
LM,S1,S2=int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]); OUT=sys.argv[4]; EMPTY=len(sys.argv)>5  # EMPTY: lightmap of the unfurnished house
os.makedirs(OUT,exist_ok=True); T=time.time()
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath='m.glb'); S=bpy.context.scene
def grp(n):
    if '14 Room' in n or '15 Dim' in n: return None
    if '03 False' in n: return 'ceil'
    if '04 Roof' in n: return 'roof'
    if '13 Ext' in n: return 'ext'
    if any(k in n for k in('07 Cur','08 Fur','11 Decor')) and 'Staircase' not in n: return 'furn'
    return 'base'
def isA(n): return any(k in n for k in('01 Walls','02 Floors','Roof slab','Courtyard_12','Courtyard 12','_rug_')) or 'feature wall' in n or ('Ceiling' in n) or 'Site,' in n
sets={}
for o in list(bpy.data.objects):
    if o.type!='MESH': continue
    g=grp(o.name)
    if g is None: bpy.data.objects.remove(o); continue
    sets.setdefault(('S' if 'Site,' in o.name else 'A' if isA(o.name) else 'B',g),[]).append(o)
for m in bpy.data.materials:
    m.use_nodes=True; t=m.node_tree; b=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED'); b.inputs['Metallic'].default_value=0; b.inputs['Roughness'].default_value=.6
    if m.name.startswith(('LED','Lamp')): b.inputs['Emission Color'].default_value=(1,.72,.42,1); b.inputs['Emission Strength'].default_value=7 if m.name[:3]=='LED' else 2.5
    if m.name.startswith('Glass'): o=next(n for n in t.nodes if n.type=='OUTPUT_MATERIAL'); a=t.nodes.new('ShaderNodeBsdfTransparent'); t.links.new(a.outputs[0],o.inputs['Surface'])
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.62,.78,1,1); w.node_tree.nodes['Background'].inputs[1].default_value=1.3
sd=bpy.data.lights.new('sun','SUN'); sd.energy=4.5; sd.angle=.03; sd.color=(1,.93,.82); so=bpy.data.objects.new('sun',sd); so.rotation_euler=(math.radians(42),math.radians(24),math.radians(20)); S.collection.objects.link(so)
src=open('render.py').read(); A=eval(src[src.index('A=[')+2:src.index(']\n',src.index('A=['))+1])
for x,y in A:
    d=bpy.data.lights.new('a','AREA'); big=(x,y) in A[:10]; d.energy=62 if big else 22; d.size=1.6 if big else .7; d.color=(1,.87,.72); o=bpy.data.objects.new('a',d); o.location=(x,y,2.72); S.collection.objects.link(o)
S.render.engine='CYCLES'; c=S.cycles; c.device='CPU'; c.max_bounces=5; c.diffuse_bounces=4; c.sample_clamp_indirect=3; c.use_adaptive_sampling=False
def sel(os_):
    bpy.ops.object.select_all(action='DESELECT')
    for o in os_: o.select_set(True)
    bpy.context.view_layer.objects.active=os_[0]
def tag(o,g):
    a=o.data.attributes.new('grp','INT','FACE'); a.data.foreach_set('value',np.full(len(o.data.polygons),g,'i'))
G=['base','ceil','roof','furn','ext']; J={}
for k in 'ASB':
    l=[]
    for (kk,g),os_ in sets.items():
        if kk==k:
            for o in os_: tag(o,G.index(g)); l.append(o)
    sel(l); bpy.ops.object.join(); o=bpy.context.object; o.name=k; bpy.ops.object.transform_apply(); J[k]=o; print(k,len(o.data.polygons),flush=True)
b=S.render.bake; b.use_pass_direct=True; b.use_pass_indirect=True; b.use_pass_color=False; b.margin=6
def dump(o,n,**x):
    me=o.data; me.calc_loop_triangles(); nl=len(me.loops); v=np.zeros(len(me.vertices)*3,'f'); me.vertices.foreach_get('co',v); li=np.zeros(nl,'i'); me.loops.foreach_get('vertex_index',li)
    N=np.zeros(nl*3,'f'); me.corner_normals.foreach_get('vector',N); uv=np.zeros(nl*2,'f')
    if 'UVMap' in me.uv_layers: me.uv_layers['UVMap'].data.foreach_get('uv',uv)
    mi=np.zeros(len(me.polygons),'i'); me.polygons.foreach_get('material_index',mi); g=np.zeros(len(me.polygons),'i'); me.attributes['grp'].data.foreach_get('value',g)
    np.savez(f'{OUT}/{n}.npz',pos=v.reshape(-1,3)[li],nor=N.reshape(-1,3),uv=uv.reshape(-1,2),mat=mi,grp=g,names=[m.name for m in me.materials],**x)
def strip(o):
    import bmesh; bm=bmesh.new(); bm.from_mesh(o.data); y=bm.faces.layers.int['grp']; bmesh.ops.delete(bm,geom=[f for f in bm.faces if f[y]==G.index('furn')],context='FACES'); bm.to_mesh(o.data); bm.free()
if EMPTY: strip(J['B'])
for k,sz,sp in((('A',LM,S1),) if EMPTY else (('A',LM,S1),('S',LM//2,S1//2))):
    o=J[k]; sel([o]); me=o.data; print(k,[u.name for u in me.uv_layers]); l=me.uv_layers.new(name='LM'); me.uv_layers.active=l
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.remove_doubles(threshold=1e-5); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(50),island_margin=2.4/sz,margin_method='ADD'); bpy.ops.object.mode_set(mode='OBJECT')
    im=bpy.data.images.new('lm'+k,sz,sz,float_buffer=True,alpha=True)
    for m in me.materials:
        t=m.node_tree; n=t.nodes.get('LMT') or t.nodes.new('ShaderNodeTexImage'); n.name='LMT'; n.image=im; t.nodes.active=n
        for x in t.nodes:
            if x.type=='TEX_IMAGE' and x.name!='LMT' and not x.inputs[0].is_linked: u=t.nodes.new('ShaderNodeUVMap'); u.uv_map='UVMap'; t.links.new(u.outputs[0],x.inputs[0])
    if EMPTY: strip(o)
    c.samples=sp; sel([o]); print('unwrapped',time.time()-T,flush=True); bpy.ops.object.bake(type='DIFFUSE'); a=np.zeros(sz*sz*4,'f'); im.pixels.foreach_get(a)
    if EMPTY: np.savez(f'{OUT}/N.npz',img=a.reshape(sz,sz,4)[...,:3].astype('f2')); print('done',time.time()-T,flush=True); sys.exit()
    lu=np.zeros(len(me.loops)*2,'f'); me.uv_layers['LM'].data.foreach_get('uv',lu); dump(o,k,lm=lu.reshape(-1,2),img=a.reshape(sz,sz,4)[...,:3].astype('f2')); print('baked',k,time.time()-T,flush=True)
# vertex bake: sample slightly inside each triangle so corners buried in neighbours don't go black
o=J['B']; me=o.data; nl=len(me.loops); v=np.zeros(len(me.vertices)*3,'f'); me.vertices.foreach_get('co',v); li=np.zeros(nl,'i'); me.loops.foreach_get('vertex_index',li); P=v.reshape(-1,3)[li].reshape(-1,3,3); assert nl==3*len(me.polygons)
N=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]); N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9); Q=P*.8+P.mean(1,keepdims=True)*.2+N[:,None]*.002
q=bpy.data.meshes.new('q'); q.from_pydata(Q.reshape(-1,3).tolist(),[],np.arange(nl).reshape(-1,3).tolist()); m=bpy.data.materials.new('w'); m.use_nodes=True; q.materials.append(m); qo=bpy.data.objects.new('q',q); S.collection.objects.link(qo)
qo.visible_diffuse=qo.visible_shadow=qo.visible_glossy=False
ca=q.color_attributes.new('C','FLOAT_COLOR','CORNER'); q.color_attributes.active_color=ca; b.target='VERTEX_COLORS'; c.samples=S2; sel([qo]); bpy.ops.object.bake(type='DIFFUSE'); a=np.zeros(nl*4,'f'); ca.data.foreach_get('color',a); dump(o,'B',col=a.reshape(-1,4)[:,:3]); print('done',time.time()-T,flush=True)
