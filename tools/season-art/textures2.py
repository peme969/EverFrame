"""Sharper leaves and petals: ridges, fine vein networks, color that changes from base to tip."""
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter as G, distance_transform_edt as edt
from scipy.spatial import cKDTree
S=768; yy,xx=np.mgrid[0:S,0:S]; px=(xx/S-.5)/.47; py=(.5-yy/S)/.47   # leaf space, y up
def noise(sig,seed): n=G(np.random.default_rng(seed).standard_normal((S,S)),sig,mode='wrap'); return (n-n.min())/np.ptp(n)
def cells(n,seed,w):
    p=np.random.default_rng(seed).uniform(0,S,(n,2)); d,_=cKDTree(p).query(np.stack([yy,xx],-1),k=2); return np.exp(-((d[...,1]-d[...,0])/w)**2)
def poly(pts,sm=1.5):
    im=Image.new('L',(S*3,S*3)); ImageDraw.Draw(im).polygon([((x*.47+.5)*S*3,(.5-y*.47)*S*3) for x,y in pts],fill=255)
    a=G(np.asarray(im.resize((S,S),Image.LANCZOS))/255.,sm); return np.clip((a-.5)*3+.5,0,1)
def curve(f,w0,w1,n=40):
    im=Image.new('L',(S*2,S*2)); d=ImageDraw.Draw(im); P=[f(t) for t in np.linspace(0,1,n)]; P=[((x*.47+.5)*S*2,(.5-y*.47)*S*2) for x,y in P]
    for i in range(n-1): d.line([P[i],P[i+1]],fill=255,width=max(1,int(2*(w0+(w1-w0)*i/n))))
    return np.asarray(im.resize((S,S),Image.LANCZOS))/255.
def mix(a,b,t): return np.array(a)*(1-t[...,None])+np.array(b)*t[...,None]
def save(n,c,m,h):
    Image.fromarray((np.dstack([np.clip(c,0,1),m])*255).astype(np.uint8)).save(f'tex2/{n}.png')
    h=(h-h.min())/np.ptp(h); Image.fromarray((h*255).astype(np.uint8)).save(f'tex2/{n}_h.png')
t=np.linspace(0,1,160)
def outline(w,lo=-1,hi=1): r=[(w(a),lo+(hi-lo)*a) for a in t]; return r+[(-x,y) for x,y in reversed(r)]
def leaf(name,w,dark,light,vein,nv,rise,seed,serr=0):
    stem=-.72; f=lambda a:np.maximum(w(np.clip(a,0,1))*(1+serr*((a*26)%1-.5)),0)
    m=np.maximum(poly(outline(f,stem,1)),poly([(.03,stem+.1),(.03,-1),(-.03,-1),(-.03,stem+.1)]))
    major=curve(lambda q:(0,-1+1.97*q),9,2); sec=np.zeros((S,S)); rr=np.random.default_rng(seed)
    for k in range(nv):
        y0=stem+.10+(1.45)*k/nv
        for s in(1,-1):
            j=rr.uniform(-.03,.03); ln=float(f((y0+rise*.7-stem)/(1-stem)))*1.02; sec=np.maximum(sec,curve(lambda q:(s*ln*q,y0+j+rise*(q**1.25)),4.2,1))
    net=cells(1500,seed,2.2)*.8+cells(300,seed+1,2.6)*.5; shade=np.clip(noise(40,seed+2)*1.2-.1,0,1)
    d=np.clip(edt(m>.5)/S/.12,0,1); inter=G(sec,16); inter/=inter.max()   # lighter by the veins, darker between
    c=mix(dark,light,np.clip(.25+.55*shade+.35*(inter-.4),0,1))*(.78+.22*d[...,None]); c=c*(1-.20*net[...,None]); v=np.clip(major*.95+sec*.75,0,1); c=mix(c,vein,v*.8)
    save(name,c,m,G(noise(9,seed+3)*.25+(1-inter)*.5-v*.75-net*.10,.8))
simple=lambda a:.46*np.sin(np.pi*a**.72)**1.05
leaf('leaf_a',simple,(.05,.23,.03),(.26,.56,.07),(.66,.84,.36),9,.30,1); leaf('leaf_b',simple,(.14,.38,.03),(.50,.76,.12),(.82,.94,.50),9,.30,2); leaf('leaf_c',simple,(.02,.13,.05),(.10,.36,.12),(.42,.62,.32),9,.30,3)
leaf('leaf_young',simple,(.30,.17,.06),(.50,.58,.14),(.80,.80,.45),8,.30,4)
heart=lambda a:.78*np.sin(np.pi*a**.50)**.85*(1-.12*a)
leaf('sunleaf_a',heart,(.05,.20,.02),(.24,.50,.07),(.62,.78,.34),7,.42,5,.09); leaf('sunleaf_b',heart,(.10,.29,.03),(.38,.62,.10),(.74,.86,.42),7,.42,6,.09)
clov=lambda a:.80*np.sin(np.pi*np.clip(a,0,1)**.95)**.55*(.55+.45*a)
m=poly(outline(clov,-1,.96)); chev=np.exp(-((py-(.18-.62*np.abs(px)**1.3))/.11)**2)*(np.abs(px)<.72); fine=(np.sin(np.arctan2(px,py+1.5)*120)*.5+.5)
save('clover',mix(mix((.07,.28,.03),(.25,.56,.08),noise(50,8)),(.62,.82,.48),chev*.55)*(1-.12*fine[...,None])*(1-.0*m[...,None]),m,-np.exp(-(px/.03)**2)*.6+fine*.12+noise(12,9)*.2)
# petals: base at y=-1, tip at y=1
def petal(name,w,base,midc,tip,ridge,nr,seed,notch=0,spots=0,veincol=None):
    pts=outline(w); 
    if notch: pts=[(x,y) for x,y in pts if not(abs(x)<.17 and y>.80)]; k=len(pts)//2; pts=pts[:k]+[(0,1-notch)]+pts[k:]
    m=poly(pts,2.2); a=np.clip((py+1)/2,0,1); wid=np.maximum(np.interp(a,t,[w(q) for q in t]),.03); u=px/wid
    rid=np.sin(u*nr*np.pi*.5+1.2*(noise(45,seed)-.5)*4)*.5+.5; rid=rid*np.clip(1.25-a*.55,0,1)
    n=noise(30,seed+1); q=np.clip(a+.25*(n-.5),0,1); c=np.where((q<.42)[...,None],mix(base,midc,np.clip(q/.42,0,1)),mix(midc,tip,np.clip((q-.42)/.58,0,1)))
    c=c*(1-ridge*rid[...,None]**2); fan=np.exp(-((((np.arctan2(px,py+1.25)*24)%1)-.5)/.09)**2)*np.clip(1.15-a,0,1)*(a>.05)
    if veincol: c=mix(c,veincol,fan*.55)
    c=c*(.90+.10*np.clip(edt(m>.5)/S/.05,0,1))[...,None]
    save(name,c,m,rid*.45+noise(20,seed+2)*.35-fan*.35)
ch=lambda a:np.maximum(.66*np.sin(np.pi*np.clip(a,0,1)**1.30)**.60,.07)
petal('cherry_a',ch,(.86,.12,.34),(1,.55,.70),(1,.82,.89),.05,5,11,.16,veincol=(.93,.36,.55)); petal('cherry_b',ch,(.90,.28,.46),(1,.80,.87),(1,.95,.97),.04,5,12,.16,veincol=(.97,.60,.72))
su=lambda a:.30*np.sin(np.pi*np.clip(a,0,1)**.82)**.72
petal('sun_a',su,(.97,.48,.0),(1,.74,.02),(1,.90,.16),.16,7,13); petal('sun_b',su,(.92,.40,.0),(1,.64,.01),(1,.82,.08),.20,7,14)
da=lambda a:.25*np.sin(np.pi*np.clip(a*.93+.05,0,1)**.62)**.45
petal('daisy',da,(.80,.86,.62),(.96,.97,.97),(1,1,1),.13,5,15)
ro=lambda a:np.maximum(.78*np.sin(np.pi*np.clip(a,0,1)**1.45)**.62,.08)
petal('butter',ro,(.92,.55,.0),(1,.80,.03),(1,.91,.16),.05,5,16,veincol=(.93,.62,.0)); petal('blue',ro,(.86,.90,1),(.28,.48,.96),(.42,.64,1),.05,5,17,veincol=(.18,.32,.82))
from glob import glob
fs=[f for f in sorted(glob('tex2/*.png')) if not f.endswith('_h.png')]; o=Image.new('RGB',(280*7,280*2),(20,22,28))
for i,f in enumerate(fs): im=Image.open(f).resize((276,276),Image.LANCZOS); o.paste(im,(i%7*280,i//7*280),im)
o.save('sheet.png'); print(len(fs),[f[5:-4] for f in fs])
# autumn oak leaves
def oakw(a):
    a=np.clip(a,0,1); env=.46*np.sin(np.pi*a**.80)**.62; return env*(.60+.40*np.cos(2*np.pi*(a*4.6+.42)))+.03
for n_,dk,lt,vn,sd in[('oak_a',(.50,.16,.02),(.95,.52,.08),(1,.80,.42),31),('oak_b',(.30,.03,.02),(.74,.14,.04),(.96,.55,.25),32),('oak_c',(.24,.09,.03),(.58,.28,.09),(.84,.60,.32),33),('oak_d',(.62,.26,.02),(1,.70,.14),(1,.90,.55),34)]: leaf(n_,oakw,dk,lt,vn,5,.34,sd)
