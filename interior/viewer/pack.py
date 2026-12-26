"""Packs the baked model into one self-contained HTML file. usage: pack.py bake_dir three.min.js out.html"""
import sys,os,re,json,gzip,base64,io,numpy as np,cv2
from PIL import Image
here=os.path.dirname(os.path.abspath(__file__)); root=os.path.dirname(here); sys.path.insert(0,root); bk,lib,out=sys.argv[1:4]
src=open(root+'/build.py').read(); EM=3.
tm={a:b for a,b in re.findall(r"\('([^']+)','(\w+)',[\d.]+,[\d.]+\)",src)}; lin=lambda c:[round(((v/255+.055)/1.055)**2.4 if v>10 else v/3294.6,5) for v in c]
cm={a:lin(tuple(map(int,c.split(',')))) for a,c in re.findall(r"\('([A-Z][^']+)',\((\d+,\d+,\d+)\)\)",src)}; cm.update(Glass=lin((190,220,225)),Water=lin((96,140,140)))
D={k:np.load(f'{bk}/{k}.npz') for k in 'ASB'}; allp=np.concatenate([d['pos'] for d in D.values()]); mn,mx=allp.min(0),allp.max(0); G=['base','ceil','roof','furn','ext']
A_=dict(D['A']); D['A']=A_; top=(A_['pos'][:,2]>3.14)&(A_['pos'][:,2]<3.16)&(A_['nor'][:,2]>.9); RAWLM=A_['lm']; A_['lm']=RAWLM.copy(); A_['lm'][top]=2/A_['img'].shape[0]; blob=bytearray(); prims=[]; used=set()
def add(a):
    while len(blob)%4: blob.append(0)
    o=len(blob); blob.extend(np.ascontiguousarray(a).tobytes()); return o
for k,d in D.items():
    pos=np.round((d['pos']-mn)/(mx-mn)*65535).astype('u2'); uv=d['uv']; names=list(d['names']); mc=np.repeat(d['mat'],3); gc=np.repeat(d['grp'],3)
    if k=='B':
        c=np.clip(np.nan_to_num(d['col']),.07,EM); key=np.concatenate([pos.astype('i4'),np.round(d['nor']*20).astype('i4')],1); _,inv=np.unique(key,axis=0,return_inverse=True); inv=inv.ravel(); n=np.bincount(inv); c=np.stack([np.bincount(inv,c[:,i])/n for i in range(3)],1)[inv]; col=np.round(np.sqrt(c/EM)*255).astype('u1')
    for m in np.unique(mc):
        nm=re.sub(r'\.\d+$','',str(names[m]))
        for g in np.unique(gc[mc==m]):
            s=np.nonzero((mc==m)&(gc==g))[0]; nm_t=nm in tm; cols=[pos[s].astype('i8')]; used.add(nm)
            if nm_t:
                u=uv[s]
                if np.ptp(u,axis=0).max()>40: t3=u.reshape(-1,3,2); u=(t3-np.floor(t3.min(1,keepdims=True))).reshape(-1,2)  # keep tile coordinates small
                lo=u.min(0); u=u-np.floor(lo); lo=u.min(0); rg=np.maximum(u.max(0)-lo,1e-6); uq=np.round((u-lo)/rg*65535).astype('u2'); cols.append(uq)
            if k=='B': cols.append(col[s])
            else: lq=np.round(np.clip(d['lm'][s],0,1)*65535).astype('u2'); cols.append(lq)
            rec=np.concatenate(cols,1); _,fi,iv=np.unique(rec,axis=0,return_index=True,return_inverse=True); iv=iv.ravel()
            order=np.argsort(fi); rank=np.empty_like(order); rank[order]=np.arange(len(order)); fi=fi[order]; iv=rank[iv]; w=2 if len(fi)<65536 else 4
            p=dict(s=k,g=G[g],mat=nm,n=len(fi),m=len(iv),w=w,p=add(pos[s][fi]),i=add(iv.astype(f'u{w}')))
            if nm_t: p.update(u=add(uq[fi]),ur=[float(v) for v in lo],uk=[float(v)/65535 for v in rg])
            if k=='B': p['c']=add(col[s][fi])
            else: p['l']=add(lq[fi])
            prims.append(p)
mats={}
for n in used:
    m=dict(c=cm.get(n,[1,1,1])); 
    if n in tm: m['t']=tm[n]
    if n=='LED warm': m['e']=[4,3.0,1.9]
    if n=='Lamp glow': m['e']=[2.2,1.75,1.15]
    if n=='Glass': m['o']=.16; m['r']=.25
    if n=='Water': m['o']=.75; m['r']=.4
    for a,r,mu in(('Brass',1,1),('Steel',.3,0),('Chrome',1,1),('Mirror',1,1),('Black gloss',.10,0)):
        if n==a: m['r']=r; m['m']=mu
        if n==a and mu: m['c']=[min(1,v*1.25) for v in m['c']]
    mats[n]=m
def b64(im,q): f=io.BytesIO(); im.save(f,'JPEG',quality=q,optimize=True,subsampling=0 if q>86 else 2); return base64.b64encode(f.getvalue()).decode()
tags=[]; tex=sorted({m['t'] for m in mats.values() if 't' in m})
for t in tex: tags.append((f'tx-{t}',b64(Image.open(f'{root}/textures/{t}.jpg'),82)))
def clean(k):
    """edge-aware blur that never mixes neighbouring lightmap islands"""
    a=np.clip(np.nan_to_num((np.load(f'{bk}/N.npz') if k=='N' else D[k])['img'].astype('f4')),0,EM); sz=a.shape[0]; L=(RAWLM if k in 'AN' else D[k]['lm']).reshape(-1,3,2)*sz-.5; msk=np.zeros((sz,sz),'u1')
    for t in L: cv2.fillPoly(msk,[np.round(t).astype('i4')],1)
    _,lab=cv2.connectedComponents(msk,connectivity=4)
    if k in 'AN': a[:4,:4]=.95; lab[:4,:4]=lab.max()+1
    a=np.sqrt(a)
    def blur(src,guide,r,sg,sr):
        num=np.zeros_like(src); den=np.zeros(src.shape[:2],'f4')
        for dy in range(-r,r+1):
            for dx in range(-r,r+1):
                if dx*dx+dy*dy>r*r: continue
                s=np.roll(src,(dy,dx),(0,1)); w=(np.roll(lab,(dy,dx),(0,1))==lab).astype('f4')*np.exp(-(dx*dx+dy*dy)/(2*sg*sg))
                if guide is not None: w*=np.exp(-((np.roll(guide,(dy,dx),(0,1))-guide)**2)/(2*sr*sr))
                num+=s*w[...,None]; den+=w
        return num/np.maximum(den,1e-6)[...,None]
    g=blur(a,None,4,2.2,0).mean(2); a=blur(a,g,7,4,.10); g=a.mean(2); a=blur(a,g,6,3.5,.045)
    v=(lab>0); a[~v]=0
    for _ in range(5): # bleed colours into the gutters
        n=cv2.blur(v.astype('f4'),(3,3)); b=cv2.blur(a,(3,3)); f=(~v)&(n>0); a[f]=(b[f]/n[f][:,None]); v|=f
    return a*a/EM
from concurrent.futures import ProcessPoolExecutor
with ProcessPoolExecutor(3) as ex: LMS=dict(zip('ASN',ex.map(clean,'ASN')))
for k in 'ASN':
    a=LMS[k]; a=np.where(a<.0031308,a*12.92,1.055*np.maximum(a,1e-6)**(1/2.4)-.055); a=np.round(np.clip(a+(np.random.default_rng(1).random(a.shape[:2])[...,None]-.5)/255,0,1)*255).astype('u1')[::-1]
    tags.append((f'lm-{k}',b64(Image.fromarray(a),88)))
# walkable grid from the plan itself
from shapely.geometry import box as B,Point; from shapely.ops import unary_union; from shapely import contains_xy
code=src[src.index('H=3.15'):src.index('# ---- walls: boolean')]; ns=dict(B=B,unary_union=unary_union); exec(code,ns)
door=unary_union([B(*ns['crect'](c)) for c in ns['cuts'] if c[4]==0]); walk=unary_union([ns['shell'].difference(ns['wall2d']),door,B(6.1,.1,10.7,2.95)]).difference(unary_union([ns['CY'],B(0,13.1,4.35,15.5)])).buffer(-.2)
s=.1; w,h=160,310; X,Y=np.meshgrid((np.arange(w)+.5)*s,(np.arange(h)+.5)*s); mk=contains_xy(walk,X,Y); rows=[''.join('1' if v else '0' for v in r) for r in mk]
meta=dict(q=dict(min=[float(v) for v in mn],k=[float(v)/65535 for v in mx-mn]),prims=prims,mats=mats,tex=tex,emax=EM,mask=dict(s=s,w=w,h=h,rows=rows))
z=gzip.compress(bytes(blob),9); t=open(here+'/template.html').read()
data='\n'.join(f'<script type="text/plain" id="{i}">{v}</script>' for i,v in [('meta',json.dumps(meta,separators=(',',':'))),*tags,('bin',base64.b64encode(z).decode())])
js=open(lib).read().replace('</script','<\\/script'); t=t.replace('<!--LIBS-->','<script>'+js+'</script>').replace('<!--DATA-->',data); open(out,'w').write(t)
print('raw',len(blob)/1e6,'gz',len(z)/1e6,'html MB',len(t)/1e6,'prims',len(prims),'verts',sum(p['n'] for p in prims),'tris',sum(p['m'] for p in prims)//3, sorted(used-set(tm)-set(cm)))
