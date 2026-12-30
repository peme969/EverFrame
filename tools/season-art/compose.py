"""Puts a season banner together: sky, falling pieces, glass bar, filling, topping, text."""
import sys, os
from datetime import datetime, date
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'))
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter as G, rotate
import draw
W,H=2560,1440; Y,X=np.mgrid[0:H,0:W].astype(np.float32); L,R,CY=684,1872,739
c=lambda h:np.array([int(h[i:i+2],16) for i in(0,2,4)],np.float32)
def blob(x,y,sx,sy=None): return np.exp(-(((X-x)/sx)**2+((Y-y)/(sy or sx))**2))[...,None]
def noise(sx,sy,seed):
    n=G(np.random.default_rng(seed).standard_normal((H//4,W//4)).astype(np.float32),(sy/4,sx/4),mode='wrap'); n=(n-n.min())/(n.max()-n.min()); return np.asarray(Image.fromarray(n).resize((W,H),Image.BICUBIC))
def vgrad(*stops):
    ys=[s[0]*H for s in stops]; return np.stack([np.interp(Y[:,0],ys,[c(s[1])[k] for s in stops]) for k in range(3)],-1)[:,None].astype(np.float32)*np.ones((1,W,1),np.float32)
def over(img,rgba,alpha=1.,blur=0,gain=1.):
    a=rgba[...,3:].astype(np.float32)/255; p=rgba[...,:3].astype(np.float32)*a
    if blur: a=G(a,(blur,blur,0)); p=G(p,(blur,blur,0))
    a*=alpha; p*=alpha*gain; img*=1-a; img+=p
def discs(img,n,seed,rmin,rmax,color,alpha,soft=2,ring=0,avoid=True):
    r=np.random.default_rng(seed); k=0
    while k<n:
        x,y,s=r.uniform(0,W),r.uniform(0,H),r.uniform(rmin,rmax)
        if avoid and 600-s<x<1960+s and 480-s<y<950+s: continue
        k+=1; m=int(s+soft*4+2); x0,x1,y0,y1=max(0,int(x)-m),min(W,int(x)+m),max(0,int(y)-m),min(H,int(y)+m)
        if x1<=x0 or y1<=y0: continue
        d=np.hypot(X[y0:y1,x0:x1]-x,Y[y0:y1,x0:x1]-y); a=np.clip((s-d)/soft+.5,0,1)
        if ring: a=a*(.10+.9*np.clip((d/s),0,1)**7)+.8*np.exp(-(((X[y0:y1,x0:x1]-x+s*.38)/(s*.16+.6))**2+((Y[y0:y1,x0:x1]-y+s*.42)/(s*.12+.6))**2))
        a=(np.clip(a,0,1)*alpha*r.uniform(.45,1))[...,None]; img[y0:y1,x0:x1]=img[y0:y1,x0:x1]*(1-a)+np.array(color)*a
# ---------- skies ----------
def sky(t):
    if t=='spring_blossom':
        i=vgrad((0,'2a1436'),(.45,'1a0f2a'),(1,'2b1230')); i+=c('ff7fb0')*.17*blob(250,250,800,520)+c('8a6cff')*.13*blob(2300,1250,900,600); discs(i,34,5,18,64,(255,150,195),.13,8)
    if t=='spring_meadow':
        i=vgrad((0,'0d2f2b'),(.5,'0a2119'),(1,'123513')); i+=c('d8ff9a')*.17*blob(2150,120,1000,620)+c('5fd38a')*.10*blob(200,1300,900,500); discs(i,46,8,16,70,(200,255,150),.12,8)
    if t=='summer_sunflower':
        i=vgrad((0,'2a1c4a'),(.30,'63305a'),(.52,'9a4a48'),(.76,'cf7430'),(1,'5a2416')); i*=.80; i+=c('ffb347')*.42*blob(1280,1330,1500,420); discs(i,40,6,16,60,(255,205,120),.13,8)
    if t=='summer_ocean':
        i=vgrad((0,'0b6f8c'),(.35,'07506e'),(.7,'053451'),(1,'032238')); a=np.arctan2(X-1500,Y+520); ray=np.clip(np.sin(a*34+1.2)*.5+np.sin(a*57+.4)*.35+np.sin(a*19)*.4,0,2)
        i+=(ray*np.clip(1-Y/1150,0,1)**1.3)[...,None]*c('7fe9ff')*.12; i+=c('9ff4ff')*.20*blob(1450,-60,1200,360)
        discs(i,70,3,4,13,(200,246,255),.55,1.4,1); discs(i,22,4,16,40,(200,246,255),.45,1.6,1); discs(i,8,9,50,95,(170,235,250),.16,16)
        n=noise(150,20,12); fl=1255+30*np.sin(X/260)+18*np.sin(X/97+2); m=np.clip((Y-fl)/34,0,1)[...,None]; s=(c('d8b478')*.46+c('0a4a66')*.36)*(.65+.6*n[...,None])*(1-.35*np.clip((Y-fl)/200,0,1)[...,None]); i=i*(1-m)+s*m
    if t=='autumn_maple':
        i=vgrad((0,'1d0f14'),(.5,'150b10'),(1,'2a130c')); i+=c('ff7a2a')*.17*blob(2280,220,900,560)+c('c2321c')*.13*blob(180,1200,850,560); discs(i,36,7,18,62,(255,150,70),.12,8)
    if t=='autumn_harvest':
        i=vgrad((0,'0d1130'),(.45,'171636'),(.75,'2c1d3c'),(1,'1a1024')); i+=c('ffcf8a')*.34*blob(2230,560,560)
        r=np.random.default_rng(2)
        for _ in range(230):
            x,y,s=int(r.uniform(4,W-4)),int(r.uniform(4,900)),r.uniform(.5,1.5); i[y-3:y+4,x-3:x+4]+=np.exp(-((X[y-3:y+4,x-3:x+4]-x)**2+(Y[y-3:y+4,x-3:x+4]-y)**2)/(s*s))[...,None]*r.uniform(60,190)
        d=np.hypot(X-2230,Y-640); m=np.clip(205-d,0,1)[...,None]; n=noise(40,36,31)*.6+noise(15,14,32)*.4; f=(1.0-.55*np.clip((n-.52)*5,0,1)*.6+.10*(noise(8,8,33)-.5))*(1-.20*(d/205)**3); i=i*(1-m)+c('ffd9a0')*f[...,None]*m
        for k,(b,amp,col) in enumerate([(1050,42,'1d1838'),(1160,55,'161229'),(1290,40,'0e0b1b')]):
            q=b+amp*np.sin(X/(330+90*k)+k*2)+amp*.4*np.sin(X/(120+30*k)+k); 
            base=q
            if k: q=q-np.abs(noise(9,900,50+k)-.5)*60
            m=np.clip(Y-q,0,1)[...,None]; i=i*(1-m)+c(col)*m; i+=c('8f7bb0')*.10*(np.exp(-((Y-base-70)/80)**2)*m[...,0])[...,None]
    return i
# ---------- filling ----------
def tex(n): return np.asarray(Image.open(f'tex/{n}.png'))
def motif(t):
    S=256; yy,xx=np.mgrid[0:S,0:S]/(S/2)-1; r=np.hypot(xx,yy); a=np.arctan2(yy,xx)
    if t=='spring_blossom':
        R=.42+.50*np.abs(np.cos(a*2.5))**.55-.13*np.exp(-(((a*2.5/np.pi+.0)%1-.0)*0+np.abs(np.sin(a*2.5))/.16)**2); m=np.clip((R-r)*30,0,1); return m*(.62+.38*np.clip(r/R,0,1)**2)*(1-.55*np.exp(-(r/.13)**2))*(1-.45*np.exp(-(np.abs(np.cos(a*2.5))/.10)**2))
    if t=='summer_sunflower':
        core=np.clip((.40-r)*30,0,1); ray=np.clip((.13*(1.1-r)/.6*1.0-np.abs(((a/(2*np.pi)*12)%1)-.5)*r*.52)*45,0,1)*(r>.50)*(r<.96); return np.maximum(core,ray)
    n={'spring_meadow':'leaf_lime','autumn_maple':'maple_gold','autumn_harvest':'oak_gold'}[t]; q=np.asarray(Image.open(f'tex/{n}.png').resize((S,S),Image.LANCZOS)).astype(float)/255; l=q[...,:3].mean(2); l=(l-l[q[...,3]>.5].min())/np.ptp(l[q[...,3]>.5]); return q[...,3]*(.55+.6*np.clip(l,0,1))
def filling(t,tip,seed=3):
    x0,x1,y0,y1=L,tip,CY-40,CY+41; xx,yy=X[y0:y1,L:R],Y[y0:y1,L:R]; r=np.random.default_rng(seed)
    lo,hi,li=[c(v) for v in FILL[t]]; n=noise(34,16,seed)[y0:y1,L:R]; v=(yy-y0)/80
    img=(lo*(1-n[...,None])+hi*n[...,None])*(.86+.30*v[...,None])
    if t=='summer_ocean':
        q=np.sin(xx/19+3*np.sin(yy/15+xx/70))+np.sin(xx/31-yy/9+2*np.sin(xx/43)); img+=li*.34*np.exp(-(q/.30)**2)[...,None]
        for k in range(120):
            bx,by,s=r.uniform(L,R),r.uniform(y0+6,y1-6),r.uniform(2,8.5); d=np.hypot(xx-bx,yy-by); a=np.exp(-((d-s)/1.0)**2)*.75+.9*np.exp(-(((xx-bx+s*.35)/(s*.22+.4))**2+((yy-by+s*.35)/(s*.2+.4))**2)); img+=(255-img)*np.clip(a,0,1)[...,None]*.8
    else:
        m0=motif(t); k=0
        for gx in np.arange(L+34,R+30,47):
            up=k%2; k+=1
            for (cx,cy,s) in((gx,CY-15+30*up,r.uniform(44,56)),(gx+12,CY+25-50*up,r.uniform(20,28))):
                s=int(s); q=rotate(np.asarray(Image.fromarray((m0*255).clip(0,255).astype(np.uint8)).resize((s,s),Image.LANCZOS))/255.,r.uniform(0,360),reshape=False,order=1)
                ax,ay=int(cx-s/2+r.uniform(-4,4))-L,int(cy-s/2+r.uniform(-3,3))-y0; X0,X1,Y0,Y1=max(0,ax),min(R-L,ax+s),max(0,ay),min(y1-y0,ay+s)
                if X1<=X0 or Y1<=Y0: continue
                q=q[Y0-ay:Y1-ay,X0-ax:X1-ax]; sh=G(q,1.6)*.22; w=(q*((.95 if t in('spring_meadow','autumn_harvest','autumn_maple') else .78) if s>30 else .6))[...,None]; reg=img[Y0:Y1,X0:X1]; reg*=(1-sh)[...,None]; reg[:]=reg*(1-w)+li*w
        for _ in range(170): bx,by,s=r.uniform(L,R),r.uniform(y0+4,y1-4),r.uniform(.7,1.7); img+=(li*.8*np.exp(-((xx-bx)**2+(yy-by)**2)/(s*s))[...,None])
    d=np.hypot(xx-np.clip(xx,L+38,tip-38),yy-CY)-38; edge=np.exp(-((d+3)/3.2)**2)[...,None]; img=img*(1-.60*edge)+(li*.75+64)*.60*edge
    img+=c('ffffff')*.20*(np.exp(-((yy-(CY-25))/6)**2)*np.clip((-d-5)/8,0,1))[...,None]
    img*=1-.25*np.clip((d+16)/16,0,1)[...,None]*(yy<CY)[...,None]
    return img,np.clip(.5-d,0,1)[...,None],y0,y1
def bar(img,t,frac):
    tip=L+max(round((R-L)*min(frac,1)),76); lo,hi,li=[c(v) for v in FILL[t]]; d=np.hypot(X-np.clip(X,L+38,R-38),Y-CY)-38
    f=np.hypot(X-np.clip(X,L+38,tip-38),Y-CY)-38; v=np.clip((Y-(CY-45))/90,0,1)
    inside=np.clip(.5-d,0,1)[...,None]
    glass=img*.36+c(GLASS[t])*(.05+.33*v**3)[...,None]+9*np.exp(-((Y-(CY-28))/5)**2)[...,None]
    img[:]=img*(1-inside)+glass*inside
    lit=G(np.clip(.5-f,0,1)[600:900],24)[...,None]; img[600:900]+=hi*lit*.42
    fl,m,y0,y1=filling(t,tip); a=img[y0:y1,L:R]; a[:]=a*(1-m)+fl*m
    img[600:900]+=(li*.55*np.exp(-np.clip(X-tip,0,None)/30)[...,None]*(X>tip-20)[...,None]*inside*np.clip(1-np.abs(Y-CY)/46,0,1)[...,None])[600:900]*(np.clip(f,0,8)/8)[600:900,:,None]
    rim=np.clip(1-np.abs(d-3.9)/3.6,0,1)[...,None]; prof=(.30+.62*v**2+.35*np.exp(-((d-5.6)/1.0)**2)); near=np.clip((tip+20-X)/60,0,1)[...,None]
    col=(c(GLASS[t])*(1-.55*near)+(hi*.5+li*.5)*.55*near)*prof[...,None]; img[:]=img*(1-rim*.92)+col*rim*.92
FILL={'spring_blossom':('d6336f','ff86b4','ffe3ee'),'spring_meadow':('2f9e2f','8bdc3c','efffc4'),'summer_sunflower':('f08a00','ffc21f','fff3b0'),'summer_ocean':('0891b2','2dd4e6','d8fbff'),'autumn_maple':('b83208','f2791a','ffd58a'),'autumn_harvest':('a02a4c','f07f2a','ffd9a0')}
GLASS={'spring_blossom':'f3cfe0','spring_meadow':'d3efcf','summer_sunflower':'ffe3bd','summer_ocean':'c9f3fb','autumn_maple':'f1d3bd','autumn_harvest':'d9cfee'}
SUBTLE={'spring_blossom':(219,192,210),'spring_meadow':(190,212,190),'summer_sunflower':(240,214,188),'summer_ocean':(188,222,232),'autumn_maple':(221,196,180),'autumn_harvest':(204,196,222)}
WHEN={'spring_blossom':(2027,3,24),'spring_meadow':(2027,5,8),'summer_sunflower':(2027,8,14),'summer_ocean':(2027,7,3),'autumn_maple':(2027,10,9),'autumn_harvest':(2027,11,6)}
def load(t,p):
    f=f'pass/{t}_{p}.png'; return np.asarray(Image.open(f)) if os.path.exists(f) else None
def render(t,subs=312,goal=500,change=4):
    img=sky(t)
    for p,a,b,g in(('far',.60,1.6,.85),('mid',1,.4,1),('near',.80,8,.9)):
        q=load(t,p)
        if q is not None: over(img,q,a,b,g)
    img*=1-.38*np.exp(-(np.abs(X-1280)/760)**2.4-(np.abs(Y-735)/300)**2.4)[...,None]  # calm, darker area behind the text
    np.clip(img,0,255,out=img); bar(img,t,subs/goal)
    top=load(t,'top'); sh=G(np.roll(top[...,3].astype(np.float32)/255,8,0),6); img*=(1-.55*sh)[...,None]; over(img,top)
    img+=np.random.default_rng(0).uniform(-.9,.9,(H,W,1)); out=Image.fromarray(np.clip(img,0,255).round().astype(np.uint8)); d=ImageDraw.Draw(out)
    bd=Image.open(draw.ASSETS/'badge.png').convert('RGBA'); out.paste(bd,(draw.TEXT_RIGHT-bd.width,803),bd)
    when=datetime(*WHEN[t]); before=date.fromordinal(when.toordinal()-1); room=1176-draw._draw_change(d,change,before,when)-50
    for y,s,fn,z,col,w in((626,f'{subs:,} / {goal:,}','DejaVuSerif.ttf',132,(250,250,252),room),(840,f'SUBSCRIBERS  ·  {subs/goal*100:.1f}%','Lato-Medium.ttf',37,(244,242,244),660),(888,f'{draw.HANDLE}  ·  UPDATED DAILY  ·  {when:%b} {when.day}, {when.year}'.replace(f'{when:%b}',f'{when:%b}'.upper()),'Lato-Medium.ttf',30,SUBTLE[t],660)):
        d.text((692,y),s,font=draw._font(d,s,fn,z,w),fill=col,anchor='ls')
    return out
if __name__=='__main__':
    os.makedirs('out',exist_ok=True)
    for t in(sys.argv[1:] or FILL): render(t).save(f'out/{t}.png'); print(t,flush=True)
