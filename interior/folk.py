"""Folk-art style textures (all drawn here from scratch): tropical wallpaper, procession print, flower mural, line-art roundels."""
import math, random, os, numpy as np
from PIL import Image, ImageDraw, ImageFilter
import textures as T
K=(28,30,34); RED=(150,56,44); SS=2
def spl(P,closed=False,n=10):
    P=[np.array(p,float) for p in P]; N=len(P); o=[]
    for i in range(N if closed else N-1):
        g=lambda k: P[k%N] if closed else P[min(max(k,0),N-1)]
        a,b,c,d=g(i-1),g(i),g(i+1),g(i+2)
        for k in range(n): t=k/n; o.append(tuple(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3)))
    if not closed: o.append(tuple(P[-1]))
    return o
class Pen:
    """draws in local units with offset/scale/rotation/mirroring"""
    def __init__(s,d,x,y,k,rot=0,flip=1): s.d=d; s.x=x; s.y=y; s.k=k; s.c=math.cos(math.radians(rot)); s.s=math.sin(math.radians(rot)); s.f=flip
    def t(s,p): x,y=p[0]*s.f*s.k,p[1]*s.k; return (s.x+x*s.c-y*s.s,s.y+x*s.s+y*s.c)
    def poly(s,P,fill=None,line=K,w=3,closed=True,smooth=True):
        Q=[s.t(p) for p in (spl(P,closed) if smooth else P)]
        if fill and closed: s.d.polygon(Q,fill=fill)
        if line: s.d.line(Q+(Q[:2] if closed else []),fill=line,width=max(1,int(w)),joint='curve')
    def dot(s,x,y,r,fill=K,line=None,w=2): a,b=s.t((x,y)); r*=s.k; s.d.ellipse([a-r,b-r,a+r,b+r],fill=fill,outline=line,width=max(1,int(w)))
def flower(d,x,y,r,rot=0,petal=(250,248,240)):
    d.ellipse([x-r*1.0,y-r*1.0,x+r*1.0,y+r*1.0],fill=K)
    for ring,(q,n) in enumerate(((1.08,17),(.82,14),(.58,11),(.36,8))):
        for i in range(n):
            p=Pen(d,x,y,r*q,rot+360*i/n+ring*11); h=math.pi/n*.92
            p.poly([(.30,0),(.68,h*.62),(1,0),(.68,-h*.62)],petal,K,r*.03); p.poly([(.45,0),(.84,0)],None,K,r*.018,False,False)
    d.ellipse([x-r*.13,y-r*.13,x+r*.13,y+r*.13],fill=K); d.ellipse([x-r*.06,y-r*.06,x+r*.06,y+r*.06],fill=petal)
def peacock(d,x,y,k,flip=1,body=None,w=4,tail='fan'):
    p=Pen(d,x,y,k,0,flip)
    for i in range(9): # trailing plumes with eyes
        a=math.radians(118+i*13) ; L=1.0+.22*math.sin(i*.42); e=(-.18+L*math.cos(a)*1.0,.12-L*math.sin(a)*.95); m=(e[0]*.45-.16,e[1]*.55+.13)
        p.poly([(-.18,.12),m,e],None,K,w,False)
        for q in range(3,10):
            t=q/10; b=(1-t)**2; c=2*t*(1-t); X=b*-.18+c*m[0]+t*t*e[0]; Y=b*.12+c*m[1]+t*t*e[1]; u=np.array([e[0]-m[0],e[1]-m[1]]); u/=np.hypot(*u); 
            for s in(-1,1): p.poly([(X,Y),(X+u[0]*.07-s*u[1]*.06,Y+u[1]*.07+s*u[0]*.06)],None,K,w*.55,False,False)
        p.dot(*e,.085,body or (250,248,240),K,w*.8); p.dot(*e,.045,K); 
    p.poly([(-.30,.16),(-.05,-.10),(.18,-.22),(.22,-.50),(.30,-.68),(.44,-.70),(.50,-.60),(.42,-.50),(.44,-.28),(.42,.02),(.22,.24),(-.06,.28)],body,K,w*1.3)
    p.poly([(.49,-.63),(.64,-.57),(.48,-.55)],K,K,w,smooth=False); p.dot(.40,-.61,.038,(250,248,240),K,w*.7); p.dot(.405,-.61,.015)
    for i in(-1,0,1): b=(.36+i*.085,-.92+abs(i)*.03); p.poly([(.37,-.71),b],None,K,w*.8,False,False); p.dot(*b,.032)
    p.poly([(-.10,.02),(.08,-.06),(.26,-.02),(.18,.12),(0,.17)],None,K,w)
    for i in range(4): p.poly([(-.05+i*.075,.13-i*.01),(-.01+i*.075,-.0-i*.005)],None,K,w*.7,False,False)
    for i in range(5): p.dot(.33+.012*i,-.42+i*.085,.017)
    p.poly([(.24,-.46),(.34,-.43),(.43,-.46)],None,K,w,False); p.poly([(.22,-.36),(.33,-.33),(.44,-.36)],None,K,w,False)
    for q in(.06,.20): p.poly([(q,.26),(q+.01,.50)],None,K,w*1.1,False,False); p.poly([(q-.07,.52),(q+.01,.50),(q+.10,.53)],None,K,w,False,False)
def bird(d,x,y,k,w):
    p=Pen(d,x,y,k); p.poly([(-.95,.22),(-.45,-.02),(0,-.28),(.34,-.50),(.62,-.46),(.72,-.26),(.60,.02),(.30,.30),(-.10,.34),(-.45,.20)],K,K,w)
    p.poly([(.70,-.38),(.98,-.28),(.70,-.24)],K,K,w,smooth=False); L=(214,176,128); p.dot(.55,-.34,.07,L); p.dot(.55,-.34,.03)
    p.poly([(-.35,.10),(0,-.10),(.32,-.08),(.18,.14),(-.08,.20)],None,L,w)
    for i in range(5): p.dot(-.16+i*.09,.06-i*.025,.026,L)
    for i in range(3): p.poly([(-.88+i*.05,.20-i*.03),(-.45,.06+i*.045)],None,L,w*.7,False,False)
    p.poly([(.40,-.22),(.52,-.16),(.64,-.18)],None,L,w,False)
    for q in(.05,.22): p.poly([(q,.32),(q,.62),(q+.12,.66)],None,K,w*1.4,False,False)
def elephant(d,x,y,k,w,c=K,L=(214,176,128),flip=1):
    p=Pen(d,x,y,k,0,flip); p.poly([(-.78,-.10),(-.62,-.46),(-.10,-.56),(.26,-.50),(.52,-.62),(.80,-.44),(.88,-.10),(.94,.24),(1.06,.34),(1.0,.46),(.82,.36),(.74,.02),(.58,.06),(.46,.16),(.44,.66),(.20,.66),(.18,.24),(-.30,.24),(-.32,.66),(-.56,.66),(-.60,.20)],c,c,w)
    p.poly([(.24,-.44),(.46,-.42),(.48,-.10),(.30,.06),(.20,-.18)],None,L,w); p.dot(.66,-.34,.035,L); p.poly([(-.52,-.44),(-.48,.06),(.06,.06),(.08,-.50)],None,L,w,smooth=False)
    for i in range(4):
        for j in range(3): p.dot(-.40+i*.125,-.34+j*.15,.028,L)
    for q in(-.44,.32): p.poly([(q-.11,.52),(q+.11,.52)],None,L,w,False,False)
    p.poly([(-.77,-.12),(-.92,.18)],None,c,w*1.2,False,False)
def fish(d,x,y,k,w):
    L=(214,176,128); p=Pen(d,x,y,k); p.poly([(.86,0),(.50,-.34),(0,-.40),(-.46,-.12),(-.92,-.42),(-.78,0),(-.92,.42),(-.46,.12),(0,.40),(.50,.34)],K,K,w); p.dot(.58,-.08,.075,L); p.dot(.58,-.08,.03); p.poly([(.38,-.34),(.28,0),(.38,.34)],None,L,w,False)
    for i in range(4):
        for j in(-1,0,1): p.poly([(.20-i*.17,j*.17-.08),(.10-i*.17,j*.17),(.20-i*.17,j*.17+.08)],None,L,w*.8,False)
    for s in(-1,1): p.poly([(-.60,.0),(-.84,s*.26)],None,L,w*.8,False,False)
def done(n,im,q=88,size=None):
    if size: im=im.resize(size,Image.LANCZOS)
    im.save(os.path.join(T.OUT,n+'.jpg'),quality=q,optimize=True)
def veneer(h,w,seed=3):
    T.R=np.random.default_rng(seed); n=T.noise(h,w,2,10,3); x=np.arange(w)[None]/w; t=.5+.5*np.sin(2*np.pi*(x*7+n*1.6)); f=T.noise(h,w,3,150,2); return T.mix((196,164,128),(168,136,102),np.clip(.35*t+.6*f,0,1))
def tropical():
    W,H=1460,1275; r=random.Random(11); T.R=np.random.default_rng(5); base=Image.fromarray(np.clip(T.mix((236,234,232),(214,212,212),T.noise(H,W,4,5,5)),0,255).astype('uint8')).convert('RGBA')
    def put(fn):
        nonlocal base
        l=Image.new('RGBA',(W*3,H),(0,0,0,0)); fn(ImageDraw.Draw(l)); s=Image.new('RGBA',(W,H),(0,0,0,0))
        for k in range(3): s.alpha_composite(l.crop((k*W,0,k*W+W,H)))
        base=Image.alpha_composite(base,s)
    def leaf(d,x,y,L,wd,rot,g,a=225):
        p=Pen(d,x+W,y,L,rot); top=[(t/16,-wd*math.sin(math.pi*(t/16)**.8)**.8*(1-.10*(t%4==3))) for t in range(17)]; bot=[(a_,-b_) for a_,b_ in top[::-1]]; bend=lambda q:(q[0],q[1]+.16*q[0]**2)
        Q=[bend(q) for q in top+bot]; p.poly(Q,(g,g,g+3,a),(g-50,g-50,g-46,a),2,smooth=False)
        for t in range(1,24):
            u=t/24; h=wd*math.sin(math.pi*u**.8)**.8*.93
            for s in(-1,1): p.poly([bend((u-.03,0)),bend((min(1,u+.05),s*h))],None,(g-26,g-26,g-22,a),1,False,False)
        p.poly([bend((t/10,0)) for t in range(-2,11)],None,(g-66,g-66,g-60,a),4,False,False)
    def frond(d,x,y,L,rot,g,a=210):
        p=Pen(d,x+W,y,L,rot); c=lambda u:(u,.22*u*u)
        for t in range(2,30):
            u=t/30; q=.40*math.sin(math.pi*(u*.9+.08))
            for s in(-1,1): b=c(u); e=(b[0]+q*.75,b[1]+s*q); m=((b[0]+e[0])/2-.0,(b[1]+e[1])/2+s*.02); p.poly([b,(m[0]+.012,m[1]-.012*s),e,(m[0]-.012,m[1]+.012*s)],(g,g,g+4,a),(g-34,g-34,g-30,a),1,smooth=False)
        p.poly([c(t/10) for t in range(11)],None,(g-50,g-50,g-46,a),3,False,False)
    def palm(d,x,y,h,g):
        d.polygon([(x+W-9,y),(x+W+9,y),(x+W+5,y-h),(x+W-5,y-h)],fill=(g-20,g-20,g-16,220))
        for i in range(11): leaf(d,x,y-h,h*.52,.09,-90+(i-5)*24,g+(i%3)*9,225)
    put(lambda d:[frond(d,140,60,430,38,186,150),frond(d,700,-40,420,62,190,140),frond(d,1210,40,360,120,192,130)])
    put(lambda d:[palm(d,380,1290,640,168),palm(d,990,1290,500,176)])
    put(lambda d:[leaf(d,x,1290,L,.17,rt,g) for x,L,rt,g in((60,620,-78,176),(180,520,-52,164),(620,560,-98,172),(700,430,-60,182),(1180,680,-104,168),(1250,560,-66,178),(1330,640,-88,160),(860,380,-120,170))])
    put(lambda d:[leaf(d,x,1290,L,.20,rt,g) for x,L,rt,g in((520,360,-130,150),(560,330,-50,156),(1060,330,-128,152),(1110,340,-48,160),(20,330,-130,150),(1420,300,-46,156))])
    def hum(d,x,y,k,f):
        p=Pen(d,x+W,y,k,-20,f); g=(120,122,128,235); p.poly([(.95,-.10),(.42,-.14),(.42,-.08)],g,g,2,smooth=False); p.poly([(.44,-.14),(.30,-.24),(.12,-.12),(-.2,.10),(-.75,.42),(-.30,.24),(.10,.18),(.32,.0)],(176,178,182,240),g,3)
        for i in range(6): p.poly([(.10,-.06),(-.10-i*.11,-.80+i*.07),(-.05-i*.07,-.18+i*.02)],(196-i*6,)*3+(230,),g,2)
        p.dot(.33,-.14,.025,(60,60,64,255))
    put(lambda d:[hum(d,820,330,120,1),hum(d,300,250,84,-1)])
    done('wallpaper_tropical',base.convert('RGB'),86)
def procession():
    W,H=2048,860; r=random.Random(4); T.R=np.random.default_rng(8); im=Image.fromarray(np.clip(T.mix((226,206,176),(208,184,152),T.noise(H,W,90,200,2)),0,255).astype('uint8')); d=ImageDraw.Draw(im); C=[(158,58,46),(74,96,82),(52,48,50),(176,92,62)]
    def vine(y,s):
        P=[(x,y+18*math.sin(x/60)) for x in range(0,W+9,8)]; d.line(P,fill=C[1],width=7)
        for x in range(20,W,42): yy=y+18*math.sin(x/60); Pen(d,x,yy,34,-60*s if x%84<42 else 60*s).poly([(0,0),(.5,.28),(1,0),(.5,-.28)],C[x//42%2],K,2)
    for y0,y1 in((0,14),(116,126),(H-126,H-116),(H-14,H)): d.rectangle([0,y0,W,y1],fill=C[0])
    vine(66,1); vine(H-66,-1)
    def fig(x,y,h,c,c2,arm):
        p=Pen(d,x,y,h,0,1 if arm%2 else -1); p.poly([(-.05,-.56),(.05,-.56),(.19,-.05),(-.19,-.05)],c,K,3,smooth=False)
        for q in(.16,.28,.40): p.poly([(-.05-.26*(.56-q)*.95,-q),(.05+.26*(.56-q)*.95,-q)],None,(232,214,184),3,False,False)
        p.poly([(-.10,-.80),(.10,-.80),(.045,-.56),(-.045,-.56)],c2,K,3,smooth=False); p.dot(0,-.89,.072,(150,96,66),K,3); p.poly([(-.075,-.90),(0,-.985),(.075,-.92),(0,-.93)],K,K,2); p.dot(-.10,-.90,.04,K); p.dot(.03,-.89,.012,K)
        for s,e,q in(((.10,-.78),(.21,-.66),(.24,-.92 if arm<2 else -.60)),((-.10,-.78),(-.19,-.64),(-.10,-.52))): p.poly([s,e,q],None,(150,96,66),7,False,False)
        if arm==1: p.dot(.25,-.97,.055,C[3],K,2)
        for s in(-.07,.07): p.poly([(s,-.05),(s,0),(s+.05,0)],None,K,5,False,False)
    x=70; i=0
    while x<W-60:
        if i%7==5: elephant(d,x+120,H-126-(178),150 and 262/ .66*.44,4,C[2] if i%2 else C[1],(232,214,184)); x+=330
        else: fig(x,H-140,520+r.uniform(-26,20),C[i%4],C[(i+1)%4],i%3); x+=112
        i+=1
    for k in range(70): px,py=r.uniform(0,W),r.uniform(136,190); d.ellipse([px-6,py-6,px+6,py+6],fill=C[k%4])
    done('fab_procession',im,88,(1280,538))
def mural():
    W,H=1000,2200; T.R=np.random.default_rng(12); g=T.mix((206,168,88),(176,136,60),T.noise(H,W,7,4,6)); im=Image.fromarray(np.clip(g,0,255).astype('uint8')); d=ImageDraw.Draw(im); wh=(250,248,240)
    tr=Pen(d,560,0,1); tr.poly([(-70,2200),(-52,1750),(-96,1400),(-20,1000),(50,1000),(28,1400),(70,1760),(96,2200)],wh,K,9)
    for i in range(26): y=1080+i*42; tr.poly([(-40,y),(0,y+22),(34,y-4)],None,K,5,False)
    for a,b in(((540,1300),(230,960)),((590,1240),(830,930)),((560,1100),(540,800))): d.line([a,b],fill=K,width=34); d.line([a,b],fill=wh,width=18)
    for x,y,r in((150,640,150),(840,600,160),(500,470,165),(300,850,165),(700,860,170),(90,930,140),(930,900,140),(500,1010,120),(320,560,130),(680,610,135),(880,1130,112),(120,1160,112)): flower(d,x,y,r*1.02,x%37)
    peacock(d,470,1720,315,1,wh,7)
    # patterned ground
    d.rectangle([0,1985,W,H],fill=wh); d.line([(0,1985),(W,1985)],fill=K,width=12)
    for r_ in range(5):
        for c in range(26): x=c*42-(r_%2)*21; y=2002+r_*42; d.arc([x,y-21,x+42,y+21],0,180,fill=K,width=5); d.ellipse([x+16,y-1,x+26,y+9],fill=K)
    for x in(60,150,830,930): 
        for q in(-1,0,1): Pen(d,x,1985,170,-90+q*26).poly([(0,0),(.5,.16),(1,0),(.5,-.16)],wh,K,6)
    d.rectangle([0,0,W-1,H-1],outline=K,width=10); done('mural_gold',im,88,(640,1408))
def roundels():
    v=veneer(600,600,9)
    for i,fn in enumerate((bird,peacock,elephant,fish)):
        im=Image.new('RGB',(600,600),RED); m=Image.new('L',(600,600),0); ImageDraw.Draw(m).ellipse([44,44,556,556],fill=255); im.paste(Image.fromarray(np.clip(v*1.08,0,255).astype('uint8')),(0,0),m); d=ImageDraw.Draw(im); d.ellipse([44,44,556,556],outline=(104,36,30),width=8)
        if fn is peacock: fn(d,330,350,190,1,None,6)
        else: fn(d,300,300,205,7)
        done(f'motif_{i+1}',im,88,(300,300))
    v=np.clip(veneer(1000,1000,3),0,255).astype('uint8'); im=Image.fromarray(v); peacock(ImageDraw.Draw(im),560,560,370,1,None,8); done('veneer_peacock',im,86,(640,640)); done('veneer',Image.fromarray(v),86,(512,512))
def simple():
    y,x=np.mgrid[:512,:512]
    def grid(bg,l,step,w,big=None):
        im=np.ones((512,512,3))*bg; im[(x%step<w)|(y%step<w)]=l
        if big: im[(x%big<w*2)|(y%big<w*2)]=np.array(l)*.93
        return im
    T.R=np.random.default_rng(2); T.save('wall_check',grid((243,242,239),(206,207,208),32,2,128)*(.985+.03*T.noise(512,512,64,64,2)[...,None])); T.save('fab_check',grid((60,82,108),(142,160,178),64,4)*(.93+.14*T.noise(512,512,128,128,2)[...,None]))
    T.save('limewash',T.mix((226,212,200),(206,188,174),T.noise(512,512,4,4,6))); T.save('wall_linen',T.mix((232,220,204),(218,203,185),T.noise(512,512,170,5,2))); T.save('floor_greige',T.tile(T.marble((214,208,199),(188,180,170),k=20),g=(176,168,158)))
    T.save('fab_boucle',T.mix((170,140,122),(96,74,64),T.noise(256,256,70,70,2)**1.0)); T.save('fab_olive',T.fabric((150,150,104))); T.save('rug_brown',T.mix((112,84,70),(84,62,52),T.noise(512,512,150,150,2)))
def kids():
    W,H=1750,1000; T.R=np.random.default_rng(6); im=Image.fromarray(np.clip(T.fabric((238,226,206),H,W,.05),0,255).astype('uint8')); d=ImageDraw.Draw(im)
    for i,(c,x,y) in enumerate((((196,72,54),1010,190),((60,104,128),1150,120),((214,160,72),1270,215),((92,128,100),1130,290))):
        d.line(spl([(x,y+90),(1130,450),(1090,560)]),fill=K,width=5); Pen(d,x,y,95).poly([(0,-1),(.78,-.5),(.72,.35),(0,1),(-.72,.35),(-.78,-.5)],c,K,7); d.ellipse([x-42,y-55,x-20,y-25],fill=(255,250,240))
    elephant(d,820,690,300,7,(110,134,150),(238,226,206))
    for x,y,s in((250,230,1),(1500,430,.8)): 
        for q,r in((-70,48),(0,68),(74,46)): d.ellipse([x+(q-r)*s,y-r*s,x+(q+r)*s,y+r*s],fill=(255,252,246),outline=K,width=6)
        d.rectangle([x-70*s,y,x+74*s,y+44*s],fill=(255,252,246)); d.line([(x-82*s,y+46*s),(x+90*s,y+46*s)],fill=K,width=6)
    d.line(spl([(0,900),(400,880),(900,905),(1300,885),(1750,900)]),fill=K,width=9)
    for x in range(60,1750,95): Pen(d,x,893,70,-90+(x%3-1)*22).poly([(0,0),(.5,.16),(1,0),(.5,-.16)],(92,128,100),K,4)
    done('kids_blind',im,86,(1024,585))
def textiles():
    RD,GR,CR,DK=(136,40,48),(46,92,66),(226,204,164),(44,34,36)
    # long woven red panel
    W,H=1400,360; im=Image.new('RGB',(W,H),RD); d=ImageDraw.Draw(im)
    for r_ in range(5):
        for c in range(36):
            x=c*40+(r_%2)*20; y=70+r_*36; d.polygon([(x,y-15),(x+17,y),(x,y+15),(x-17,y)],outline=CR,width=3); d.ellipse([x-4,y-4,x+4,y+4],fill=(214,150,70))
    for c in range(47): x=c*30; d.polygon([(x,H),(x+15,H-92),(x+30,H)],fill=CR if c%2 else (214,150,70)); d.polygon([(x+8,H),(x+15,H-46),(x+22,H)],fill=RD); d.polygon([(x,0),(x+15,34),(x+30,0)],fill=CR)
    done('textile_red',im,88,(1050,270))
    # green beaded border with a peacock on red
    W,H=660,820; im=Image.new('RGB',(W,H),GR); d=ImageDraw.Draw(im)
    for m,c in((26,CR),(98,DK),(112,(214,150,70))): d.rectangle([m,m,W-m,H-m],outline=c,width=7)
    for x in range(62,W-40,41):
        for y in(62,H-62): d.ellipse([x-13,y-13,x+13,y+13],fill=RD,outline=CR,width=3)
    for y in range(103,H-80,41):
        for x in(62,W-62): d.ellipse([x-13,y-13,x+13,y+13],fill=RD,outline=CR,width=3)
    d.rectangle([122,122,W-122,H-122],fill=RD); peacock(d,370,440,172,1,CR,5)
    for x in range(150,W-140,40): Pen(d,x,H-130,56,-90).poly([(0,0),(.5,.2),(1,0),(.5,-.2)],GR,CR,3)
    done('textile_green',im,88,(495,615))
    # banded cream and green weave
    W,H=900,620; im=Image.new('RGB',(W,H),CR); d=ImageDraw.Draw(im); y=0
    for h,c in((90,GR),(16,CR),(26,RD),(16,CR),(120,(236,220,188)),(16,RD),(60,(214,150,70)),(16,RD),(120,(236,220,188)),(26,RD),(20,CR),(94,GR)):
        d.rectangle([0,y,W,y+h],fill=c)
        if h>=60:
            n=h/2-8
            for x in range(0,W+60,int(n*2.4)): d.polygon([(x,y+h/2-n),(x+n,y+h/2),(x,y+h/2+n),(x-n,y+h/2)],fill=RD if c!=GR else CR); d.polygon([(x,y+h/2-n*.5),(x+n*.5,y+h/2),(x,y+h/2+n*.5),(x-n*.5,y+h/2)],fill=c)
        y+=h
    done('textile_band',im,88,(675,465))
def run(): simple(); tropical(); procession(); mural(); roundels(); kids(); textiles()
if __name__=='__main__': run()
