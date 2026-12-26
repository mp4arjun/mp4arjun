"""Procedural, seamless-ish textures (original, no third-party images)."""
import numpy as np, os
from PIL import Image, ImageFilter
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'textures')
R=np.random.default_rng(7)
def noise(h,w,fy,fx,oct=4):
    """tileable value noise, fy/fx = base cells"""
    o=np.zeros((h,w)); a=1; s=0
    for _ in range(oct):
        fy_,fx_=min(fy,h),min(fx,w)
        g=R.random((fy_,fx_))
        y=np.arange(h)/h*fy_; x=np.arange(w)/w*fx_
        y0=y.astype(int);x0=x.astype(int);ty=(y-y0)[:,None];tx=(x-x0)[None]
        ty=ty*ty*(3-2*ty);tx=tx*tx*(3-2*tx)
        A=g[y0][:,x0];B=g[y0][:,(x0+1)%fx_];C=g[(y0+1)%fy_][:,x0];D=g[(y0+1)%fy_][:,(x0+1)%fx_]
        o+=a*((A*(1-tx)+B*tx)*(1-ty)+(C*(1-tx)+D*tx)*ty); s+=a; a*=.5; fy*=2; fx*=2
    return o/s
def mix(a,b,t): return np.array(a)[None,None]*(1-t[...,None])+np.array(b)[None,None]*t[...,None]
def save(n,im): Image.fromarray(np.clip(im,0,255).astype('uint8')).save(os.path.join(OUT,n+'.jpg'),quality=88)
def wood(h,w,a,b,rings=9):
    n=noise(h,w,3,1,3); y=np.arange(h)[:,None]/h
    t=.5+.5*np.sin(2*np.pi*(y*rings+n*3)); f=noise(h,w,120,3,2)
    return mix(a,b,np.clip(.55*t+.45*f,0,1))
def planks(a,b,h=512,w=1024,rows=4):
    im=np.zeros((h,w,3)); rh=h//rows
    for r in range(rows):
        p=wood(rh,w,a,b,2)*(.9+.18*R.random()); 
        j=int(w*((r*.37)%1)); p=np.roll(p,j,1); p[:, j:j+2]*=.6; p[:2]*=.65
        im[r*rh:(r+1)*rh]=p
    return im
def tile(base,h=512,w=512,ny=1,nx=1,g=(190,186,180),var=.03,px=2):
    im=base.copy()
    for r in range(ny):
        for c in range(nx):
            s=np.s_[r*h//ny:(r+1)*h//ny,c*w//nx:(c+1)*w//nx]; im[s]=im[s]*(1+var*(R.random()*2-1))
    for r in range(ny): im[r*h//ny:r*h//ny+px]=g
    for c in range(nx): im[:,c*w//nx:c*w//nx+px]=g
    return im
def marble(a,b,h=512,w=512,k=26):
    n=noise(h,w,3,3,6); v=np.exp(-np.abs(n-.5)*k*2); m=noise(h,w,4,4,5)
    return mix(a,b,np.clip(v*.55*m*1.6+.18*m,0,1))
def fabric(c,h=256,w=256,s=.10):
    y,x=np.mgrid[:h,:w]; t=((np.sin(x*np.pi/2)+np.sin(y*np.pi/2))*.25+.5)*.5+noise(h,w,64,64,2)*.5
    return np.array(c)[None,None]*(1-s+2*s*t[...,None])
def run():
    os.makedirs(OUT,exist_ok=True)
    save('teak',wood(256,1024,(139,86,48),(104,60,31),5)); save('oak',wood(256,1024,(205,172,130),(180,143,100),5))
    save('walnut',wood(256,1024,(98,68,48),(66,44,31),5))
    save('floor_wood',planks((178,130,86),(146,100,62)))
    save('floor_marble',tile(marble((238,232,222),(196,180,160)),g=(214,206,194)))
    save('marble_white',marble((246,245,243),(170,172,178)))
    save('granite',np.clip(mix((52,52,55),(120,118,116),noise(256,256,90,90,2)**2),0,255))
    save('tile_grey',tile(mix((176,174,170),(158,156,152),noise(512,512,6,6,5)),g=(140,138,134)))
    save('tile_bath',tile(mix((226,222,214),(206,200,190),noise(512,512,5,5,5)),ny=2,g=(196,192,184)))
    save('tile_green',tile(mix((104,140,126),(74,110,98),noise(512,512,9,9,4)),ny=8,nx=2,g=(214,214,206),var=.12,px=3))
    save('tile_blue',tile(mix((96,130,150),(66,98,120),noise(512,512,9,9,4)),ny=8,nx=2,g=(214,214,210),var=.12,px=3))
    save('tile_subway',tile(np.ones((512,512,3))*(240,238,232),ny=8,nx=2,g=(205,202,195),var=.02,px=3))
    # athangudi-like patterned tile
    y,x=np.mgrid[-1:1:512j,-1:1:512j]; r=np.hypot(x,y); a=np.arctan2(y,x)
    im=np.ones((512,512,3))*(233,214,170); im[r<.62+.16*np.cos(8*a)]=(150,62,44); im[r<.40+.12*np.cos(8*a)]=(233,214,170); im[r<.2]=(62,96,84)
    c=np.minimum.reduce([np.hypot(x-i,y-j) for i in(-1,1) for j in(-1,1)]); im[c<.42]=(62,96,84); im[c<.26]=(233,214,170); im[c<.12]=(150,62,44)
    im=np.asarray(Image.fromarray(im.astype('uint8')).filter(ImageFilter.GaussianBlur(1)),float)*(.94+.1*noise(512,512,8,8,3)[...,None]); im[:3]=im[:,:3]=(120,100,80)
    save('athangudi',im)
    im=mix((158,86,56),(120,58,38),noise(512,512,30,30,4)); L=np.zeros_like(im); 
    im=tile(im,ny=4,nx=2,g=(196,170,146),var=.1,px=6); s=im.copy(); s[128:256]=np.roll(im[128:256],128,1); s[384:]=np.roll(im[384:],128,1); save('laterite',s)
    save('grass',mix((92,128,58),(56,92,38),noise(512,512,60,60,3))); save('foliage',mix((86,130,62),(38,78,36),noise(256,256,20,20,3)))
    # pebbles
    pts=R.random((700,2))*512; yy,xx=np.mgrid[:512,:512]; d1=np.full((512,512),1e9);d2=d1.copy();idx=np.zeros((512,512),int)
    for i,(py,px) in enumerate(pts):
        dy=np.abs(yy-py);dy=np.minimum(dy,512-dy);dx=np.abs(xx-px);dx=np.minimum(dx,512-dx);d=np.hypot(dx,dy)
        m=d<d1; d2=np.where(m,d1,np.minimum(d2,d)); d1=np.where(m,d,d1); idx[m]=i
    col=170+R.random(700)*70; save('pebbles',(col[idx]*np.clip((d2-d1)/7,.35,1))[...,None]*np.array((1,.97,.92)))
    save('paver',tile(mix((150,144,138),(122,116,110),noise(512,512,20,20,4)),ny=4,nx=4,g=(96,92,86),var=.1,px=5))
    save('fab_cream',fabric((226,216,200)));save('fab_grey',fabric((148,146,142)));save('fab_green',fabric((92,112,92)))
    save('fab_blue',fabric((84,108,132)));save('fab_rust',fabric((176,98,64)));save('fab_mustard',fabric((202,156,74)))
    save('fab_white',fabric((242,239,232),s=.05));save('fab_taupe',fabric((164,142,122)));save('leather',mix((150,92,56),(126,72,42),noise(256,256,30,30,4)))
    # rugs
    y,x=np.mgrid[0:1:512j,0:1:768j]; b=np.minimum(np.minimum(x*1.5,(1-x)*1.5),np.minimum(y,1-y))
    im=np.ones((512,768,3))*(222,210,190); z=np.abs(((x*9)%1)-.5)+np.abs(((y*6)%1)-.5); im[z<.28]=(176,150,122); im[z<.12]=(120,92,74); im[(b<.07)]=(130,100,80); im[b<.045]=(222,210,190)
    save('rug_a',im*(.92+.16*R.random((512,768,1))))
    im=np.ones((512,768,3))*(206,208,204); q=noise(512,768,4,5,3); im[q>.53]=(130,150,154); im[q>.62]=(198,160,104); save('rug_b',im*(.92+.16*R.random((512,768,1))))
    # art
    def art(n,pal):
        im=np.ones((400,300,3))*pal[0]; y,x=np.mgrid[:400,:300]
        im[y>250+30*np.sin(x/40)]=pal[1]; im[np.hypot(x-190,y-120)<58]=pal[2]; im[y>310+22*np.sin(x/55+2)]=pal[3]; im[(np.abs(x-90-20*np.sin(y/50))<3)&(y>90)&(y<300)]=pal[3]
        save(n,im*(.95+.1*noise(400,300,40,40,2)[...,None]))
    art('art_1',[(240,230,212),(190,120,84),(214,164,76),(84,66,54)]);art('art_2',[(232,234,228),(120,150,146),(206,140,96),(50,76,84)]);art('art_3',[(236,226,214),(140,150,112),(188,90,60),(70,86,64)])
if __name__=='__main__': run()
