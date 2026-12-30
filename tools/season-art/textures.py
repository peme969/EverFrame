"""Leaf and petal pictures (color + cut-out), used on bent planes in Blender."""
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, distance_transform_edt
S=512
rng=np.random.default_rng(4)
def noise(sig,seed): 
    n=gaussian_filter(np.random.default_rng(seed).standard_normal((S,S)),sig,mode='wrap'); return (n-n.min())/(n.max()-n.min())
def poly(pts,smooth=2.5):
    k=3; im=Image.new('L',(S*k,S*k)); ImageDraw.Draw(im).polygon([((x*.47+.5)*S*k,(.5-y*.47)*S*k) for x,y in pts],fill=255)
    a=np.asarray(im.resize((S,S),Image.LANCZOS))/255.; a=gaussian_filter(a,smooth); return np.clip((a-.5)*4+.5,0,1)
def lines(segs):
    k=2; im=Image.new('L',(S*k,S*k)); d=ImageDraw.Draw(im)
    for (x0,y0),(x1,y1),w in segs:
        n=14
        for i in range(n):
            a,b=i/n,(i+1)/n; P=lambda t:((( x0+(x1-x0)*t)*.47+.5)*S*k,(.5-(y0+(y1-y0)*t)*.47)*S*k)
            d.line([P(a),P(b)],fill=255,width=max(1,int(w*(1-.75*a)*k)))
    return gaussian_filter(np.asarray(im.resize((S,S),Image.LANCZOS))/255.,.8)
def save(name,mask,inner,outer,vein,veincol,seed,edge=.18,spots=.25,vs=.7):
    d=distance_transform_edt(mask>.5)/S; t=np.clip(d/edge,0,1)[...,None]
    n=noise(26,seed)[...,None]; t=np.clip(t*.75+(n-.5)*1.1+.1,0,1)
    c=np.array(outer)*(1-t)+np.array(inner)*t
    c=c*(1-spots*(noise(5,seed+1)[...,None]-.35)); v=(vein*vs)[...,None]; c=c*(1-v)+np.array(veincol)*v
    Image.fromarray((np.dstack([np.clip(c,0,1),mask])*255).astype(np.uint8)).save(f'tex/{name}.png')
def mirror(h): return h+[(-x,y) for x,y in reversed(h)]
maple=mirror([(0,1),(.06,.84),(.17,.82),(.13,.71),(.22,.64),(.13,.47),(.105,.34),(.29,.50),(.30,.61),(.41,.57),(.52,.70),(.56,.57),(.76,.62),(.68,.47),(.82,.36),(.64,.34),(.55,.24),(.31,.15),(.50,.08),(.64,.11),(.62,.0),(.74,-.10),(.52,-.12),(.42,-.20),(.22,-.13),(.05,-.10),(.022,-.2),(.018,-.72)])
mm=poly(maple,2)
mv=lines([((0,-.7),(0,.95),7)]+[s for sx in(1,-1) for s in[((0,-.08),(sx*.70,.55),6),((0,-.08),(sx*.66,-.06),5),((sx*.35,.24),(sx*.38,.52),3),((sx*.35,.24),(sx*.66,.34),3),((0,.4),(sx*.15,.76),3),((0,.25),(sx*.10,.44),2),((sx*.3,-.07),(sx*.5,.08),3)]])
for n,i,o,vc,s in[('maple_red',(.80,.13,.03),(.42,.02,.02),(.95,.45,.12),1),('maple_orange',(.95,.38,.04),(.72,.10,.02),(1,.72,.25),2),('maple_gold',(.98,.66,.10),(.85,.32,.03),(1,.86,.45),3),('maple_brown',(.50,.24,.08),(.26,.10,.04),(.72,.45,.2),5)]: save(n,mm,i,o,mv,vc,s)
t=np.linspace(0,1,120)
def leaf(wf,stem=.0): 
    r=[(wf(a),1-2*a*(1-stem)) for a in t]; 
    if stem: r=[(max(a,.035),b) for a,b in r]+[(.035,-1)]
    return mirror(r)
oakm=poly(leaf(lambda a:.02+.42*np.sin(np.pi*a**.85)**.7*(.68+.32*np.cos(a*2*np.pi*4.2+2.6)),.16),3)
side=lambda n,w,up:[((0,y),(s*w*np.sin(np.pi*(1-(y+1)/2)**.9),y+up),3) for y in np.linspace(-.6,.75,n) for s in(1,-1)]
oakv=lines([((0,-1),(0,.95),7)]+side(6,.36,.2))
save('oak_brown',oakm,(.62,.30,.08),(.34,.13,.04),oakv,(.85,.6,.28),7); save('oak_gold',oakm,(.86,.52,.10),(.60,.24,.04),oakv,(.98,.8,.4),8); save('oak_red',oakm,(.66,.14,.05),(.36,.04,.03),oakv,(.9,.45,.2),9)
gl=poly(leaf(lambda a:.40*np.sin(np.pi*a**.75)**1.15,.12),1); gv=lines([((0,-1),(0,.96),7)]+side(8,.36,.26))
save('leaf_green',gl,(.24,.52,.10),(.10,.30,.05),gv,(.55,.78,.3),11); save('leaf_lime',gl,(.48,.74,.14),(.25,.52,.08),gv,(.75,.92,.45),12); save('leaf_deep',gl,(.10,.34,.12),(.04,.18,.07),gv,(.35,.6,.3),13)
def petal(w,notch=0,p=1.0,q=.8):
    def f(a): return w*np.sin(np.pi*np.clip(a,0,1)**q)**p*(1 if a>.0 else 1)
    r=[(f(a),1-2*a) for a in t]; 
    if notch: r=[(0,1-notch*1.0)]+[(max(f(a),.0),1-2*a) for a in t if f(a)>.11]
    return mirror(r)
pv=lines([((0,-1),(x,.7),2) for x in np.linspace(-.5,.5,9)])
save('petal_pink',poly(petal(.62,.30,.75,.62),3),(1,.80,.87),(.98,.56,.70),pv,(.95,.45,.62),21,.3,.08,.25); save('petal_white',poly(petal(.62,.30,.75,.62),3),(1,.95,.96),(1,.82,.88),pv,(.97,.7,.8),22,.3,.05,.2)
save('petal_daisy',poly(petal(.26,.12,.6,.7),2),(1,1,.98),(.92,.93,.96),pv,(.8,.82,.86),23,.1,.05,.25); save('petal_sun',poly(petal(.32,0,.9,.8),1.5),(1,.86,.10),(1,.68,.02),pv,(.93,.55,.0),24,.12,.1,.35)
for n in('petal_pink','petal_white'):pass
from glob import glob
fs=sorted(glob('tex/*.png')); sh=Image.new('RGB',(200*7,200*((len(fs)+6)//7)),(20,20,28))
for i,f in enumerate(fs):
    im=Image.open(f).resize((196,196)); sh.paste(im,(i%7*200,i//7*200),im)
sh.save('sheet.png'); print([f[4:-4] for f in fs])
