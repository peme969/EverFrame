"""Renders the 3D pieces: what lies on the bar, and what falls around it."""
import bpy, sys, math, os
import numpy as np
from mathutils import Matrix, Vector
theme=sys.argv[1]; Q=float(sys.argv[2]) if len(sys.argv)>2 else 1.; SPP=int(sys.argv[3]) if len(sys.argv)>3 else 64
HERE=os.path.dirname(os.path.abspath(__file__)); rng=np.random.default_rng(abs(hash(theme))%1 + sum(map(ord,theme)))
U=lambda a,b:float(rng.uniform(a,b))
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene
    s.render.engine='CYCLES'; s.cycles.device='CPU'; s.cycles.samples=SPP; s.cycles.use_denoising=True; s.cycles.use_adaptive_sampling=True
    s.cycles.max_bounces=5; s.cycles.transparent_max_bounces=24
    s.render.film_transparent=True; s.render.resolution_x=2560; s.render.resolution_y=1440; s.render.resolution_percentage=int(100*Q)
    s.view_settings.view_transform='Standard'; s.render.image_settings.color_mode='RGBA'; s.render.image_settings.color_depth='8'
    cam=bpy.data.cameras.new('c'); cam.type='ORTHO'; cam.ortho_scale=25.6; o=bpy.data.objects.new('c',cam); o.location=(0,-20,0); o.rotation_euler=(math.pi/2,0,0); s.collection.objects.link(o); s.camera=o
def P(x,y,d=0): return Vector(((x-1280)/100,d,(720-y)/100))
def light(loc,to,size,power,color):
    l=bpy.data.lights.new('l','AREA'); l.size=size; l.energy=power; l.color=color; o=bpy.data.objects.new('l',l); o.location=loc
    o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); bpy.context.scene.collection.objects.link(o)
def world(c,k):
    w=bpy.data.worlds.new('w'); bpy.context.scene.world=w; w.use_nodes=True; b=w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground'); b.inputs[0].default_value=(*c,1); b.inputs[1].default_value=k
    out=next((n for n in w.node_tree.nodes if n.type=='OUTPUT_WORLD'),None) or w.node_tree.nodes.new('ShaderNodeOutputWorld'); w.node_tree.links.new(b.outputs[0],out.inputs[0])
_m={}
def nodes(name):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); return m,nt
def cut(tex,trans=.35,rough=.5):
    if tex in _m: return _m[tex]
    m,nt=nodes(tex); N,L=nt.nodes.new,nt.links.new
    im=N('ShaderNodeTexImage'); im.image=bpy.data.images.load(f'{HERE}/tex/{tex}.png'); 
    p=N('ShaderNodeBsdfPrincipled'); p.inputs['Roughness'].default_value=rough
    hsv=N('ShaderNodeHueSaturation'); info=N('ShaderNodeObjectInfo'); r=N('ShaderNodeMapRange'); r.inputs['To Min'].default_value=.7; r.inputs['To Max'].default_value=1.25; L(info.outputs['Random'],r.inputs['Value']); L(r.outputs[0],hsv.inputs['Value'])
    L(im.outputs['Color'],hsv.inputs['Color']); L(hsv.outputs[0],p.inputs['Base Color'])
    t=N('ShaderNodeBsdfTranslucent'); L(hsv.outputs[0],t.inputs['Color']); x=N('ShaderNodeMixShader'); x.inputs[0].default_value=trans; L(p.outputs[0],x.inputs[1]); L(t.outputs[0],x.inputs[2])
    tr=N('ShaderNodeBsdfTransparent'); y=N('ShaderNodeMixShader'); L(im.outputs['Alpha'],y.inputs[0]); L(tr.outputs[0],y.inputs[1]); L(x.outputs[0],y.inputs[2])
    o=N('ShaderNodeOutputMaterial'); L(y.outputs[0],o.inputs[0]); _m[tex]=m; return m
def solid(name,c,rough=.5,c2=None,scale=8,bump=0,emit=0,sub=0):
    if name in _m: return _m[name]
    m,nt=nodes(name); N,L=nt.nodes.new,nt.links.new; p=N('ShaderNodeBsdfPrincipled'); p.inputs['Base Color'].default_value=(*c,1); p.inputs['Roughness'].default_value=rough
    if sub: p.inputs['Subsurface Weight'].default_value=sub; p.inputs['Subsurface Radius'].default_value=(.1,.06,.04)
    if emit: p.inputs['Emission Color'].default_value=(*c,1); p.inputs['Emission Strength'].default_value=emit
    if c2 or bump:
        n=N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=6; tc=N('ShaderNodeTexCoord'); L(tc.outputs['Object'],n.inputs['Vector'])
        if c2:
            r=N('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.35; r.color_ramp.elements[1].position=.65; r.color_ramp.elements[0].color=(*c,1); r.color_ramp.elements[1].color=(*c2,1); L(n.outputs[0],r.inputs[0]); L(r.outputs[0],p.inputs['Base Color'])
        if bump: b=N('ShaderNodeBump'); b.inputs['Strength'].default_value=bump; b.inputs['Distance'].default_value=.03; L(n.outputs[0],b.inputs['Height']); L(b.outputs[0],p.inputs['Normal'])
    o=N('ShaderNodeOutputMaterial'); L(p.outputs[0],o.inputs[0]); _m[name]=m; return m
def mesh(name,v,f,mat,smooth=True,uv=None):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(map(float,a)) for a in v],[],[tuple(map(int,a)) for a in f]); me.materials.append(mat)
    if uv is not None:
        l=me.uv_layers.new(); 
        idx=np.empty(len(me.loops),int); me.loops.foreach_get('vertex_index',idx); l.data.foreach_set('uv',np.asarray(uv)[idx].astype(float).ravel())
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    me.update(); return me
def put(me,M):
    o=bpy.data.objects.new(me.name,me); o.matrix_world=M; bpy.context.scene.collection.objects.link(o); return o
def grid(n,m): return [(i*(m+1)+j,i*(m+1)+j+1,(i+1)*(m+1)+j+1,(i+1)*(m+1)+j) for i in range(n) for j in range(m)]
_l={}
def plane(tex,k,base=False,curl=None):
    """A bent sheet, 2 units tall. base=True puts the stalk end at the origin."""
    key=(tex,k,base)
    if key in _l: return _l[key]
    n=16; r=np.random.default_rng(k*7+3); a,b,c=(r.uniform(-.35,.35),r.uniform(-.5,.5),r.uniform(-.25,.25)) if curl is None else curl
    v=[];uv=[]
    for i in range(n+1):
        for j in range(n+1):
            x,y=j/n*2-1,i/n*2-1; z=a*y*y+b*x*x+c*x*y+(0 if curl else .06*math.sin(3*x+k)*math.cos(4*y+k)); v.append((x,y+(1 if base else 0),z-(a if base else 0))); uv.append((j/n,i/n))
    _l[key]=mesh(f'{tex}{k}',v,grid(n,n),cut(tex),uv=uv); return _l[key]
FACE=Matrix.Rotation(math.pi/2,4,'X')
def orient(spin,tx,ty): return FACE@Matrix.Rotation(tx,4,'X')@Matrix.Rotation(ty,4,'Y')@Matrix.Rotation(spin,4,'Z')
def T(p): return Matrix.Translation(p)
Sc=lambda s:Matrix.Scale(s,4)
_s={}
def ball(mat,seg=16):
    if mat.name in _s: return _s[mat.name]
    v=[(math.sin(t)*math.cos(p),math.sin(t)*math.sin(p),math.cos(t)) for t in np.linspace(0,math.pi,seg+1) for p in np.linspace(0,2*math.pi,2*seg+1)]
    _s[mat.name]=mesh('b'+mat.name,v,grid(seg,2*seg),mat); return _s[mat.name]
def sheet(tex,p,size,tilt=.9,spin=None): put(plane(tex,int(rng.integers(5))),T(p)@orient(U(0,6.28) if spin is None else spin,U(-tilt,tilt),U(-tilt,tilt))@Sc(size/200))
def blossom(p,size,tex,tilt=.6,M=None):
    M=T(p)@(M or orient(U(0,6.28),U(-tilt,tilt),U(-tilt,tilt)))@Sc(size/200)
    for i in range(5): put(plane(tex,40+i%2,True,(.16,.22,0)),M@Matrix.Rotation(i*math.tau/5,4,'Z')@Matrix.Rotation(.32,4,'X')@Matrix.Diagonal((.62,.5,.5,1)))
    c=solid('stamen',(.95,.62,.12),.5); st=solid('throat',(.80,.12,.30),.6)
    put(ball(st),M@T(Vector((0,0,.03)))@Sc(.11))
    for i in range(12): a=i*2.4; r=.12+.17*((i%4)/3); put(ball(c),M@T(Vector((r*math.cos(a),r*math.sin(a),.17+.05*(i%3))))@Sc(.035))
def disc_flower(p,size,tex,n,rings,cc,cr,w=.5,tilt=.5):
    M=T(p)@orient(U(0,6.28),U(-tilt,tilt),U(-tilt,tilt))@Sc(size/200)
    for r in range(rings):
        for i in range(n): put(plane(tex,50+i%3,True,(.10+.05*(i%3),.25,0)),M@Matrix.Rotation((i+.5*r)*math.tau/n+U(-.05,.05),4,'Z')@Matrix.Rotation(.12+.28*r,4,'X')@T(Vector((0,cr*.6,0)))@Matrix.Diagonal((w,(1-cr*.6)/2,.5,1)))
    put(ball(cc),M@Matrix.Diagonal((cr,cr,cr*.45,1)))
    for i in range(1,130 if cr>.3 else 40):
        q=math.sqrt(i/(130 if cr>.3 else 40)); a=i*2.39996; put(ball(cc),M@T(Vector((q*cr*.95*math.cos(a),q*cr*.95*math.sin(a),cr*.45*math.sqrt(max(0,1-q*q*.9)))))@Sc(cr*.085))
def pumpkin(p,size,tilt=0):
    o=solid('pump',(.85,.22,.015),.38,(.95,.36,.03),3,.15,sub=.15); s=solid('pstem',(.20,.22,.07),.7,(.32,.26,.10),6,.5)
    v=[];n,m=28,96
    for t in np.linspace(0.001,math.pi-.001,n+1):
        for f in np.linspace(0,math.tau,m+1):
            rib=1-.17*(1-abs(math.sin(f*5)))**1.6; r=math.sin(t)**.8*rib; z=math.cos(t)*.74-.30*math.exp(-(r/.33)**2)*math.copysign(1,math.cos(t)); v.append((r*math.cos(f),r*math.sin(f),z))
    k='pumpkin'; 
    if k not in _s: _s[k]=mesh(k,v,grid(n,m),o)
    M=T(p)@Matrix.Rotation(tilt,4,'Y')@Matrix.Rotation(.28,4,'X')@Matrix.Rotation(U(0,6),4,'Z')@Sc(size/200); put(_s[k],M)
    if 'pstem' not in _s:
        v=[(((.13+.1*(1-h)**3)*(1+.18*math.cos(5*f))*math.cos(f)+.22*h*h),(.13+.1*(1-h)**3)*(1+.18*math.cos(5*f))*math.sin(f),.36+.62*h) for h in np.linspace(0,1,9) for f in np.linspace(0,math.tau,25)]
        v+=[(.22,0,1.0)]; f=grid(8,24)+[(8*25+j,8*25+j+1,len(v)-1) for j in range(24)]; _s['pstem']=mesh('pstem',v,f,s)
    put(_s['pstem'],M)
def acorn(p,size,tilt):
    n=solid('nut',(.42,.17,.04),.25,(.55,.26,.07),4); c=solid('cap',(.22,.12,.05),.9,(.34,.2,.09),14,1)
    M=T(p)@Matrix.Rotation(tilt,4,'Y')@Sc(size/200); put(ball(n),M@Matrix.Diagonal((.62,.62,.95,1))); put(ball(c),M@T(Vector((0,0,.42)))@Matrix.Diagonal((.74,.74,.5,1))); put(ball(c),M@T(Vector((0,0,.98)))@Matrix.Diagonal((.08,.08,.2,1)))
def cap_height(x,peak=46,thin=13,seed=0):
    """Same silhouette idea as the snow: mounds near both ends, thin in between."""
    g=lambda c,w:np.exp(-((x-c)/w)**2); r=np.random.default_rng(seed); w=sum(r.uniform(.4,1)*np.sin(x/r.uniform(14,60)+r.uniform(0,6)) for _ in range(6))
    h=thin+(peak-thin)*np.clip(g(770,95)*.95+g(1770,120)+.35*g(960,90)+.3*g(1560,90),0,1)+w*1.3
    return np.maximum(h,5)
def mound(mat,peak,thin,seed=1,x0=676,x1=1881,rough=2.2):
    xs=np.linspace(x0,x1,700); h=cap_height(xs,peak,thin,seed); r=np.random.default_rng(seed+9)
    from numpy import interp
    na=28; ang=np.linspace(-.35,math.pi+.35,na+1); nz=r.standard_normal((701,na+1)); 
    from scipy.ndimage import gaussian_filter as G
    nz=G(nz,(3,1.5)); nz/=nz.std(); fz=G(r.standard_normal((701,na+1)),(1,.6)); fz/=fz.std(); v=[]
    for i,x in enumerate(xs):
        # follow the tube's round ends
        e=max(0,(716-x)/40,(x-1841)/40); base=697+ (40*(1-math.sqrt(max(0,1-min(e,1)**2)))); hh=h[i]*(1 if e<.02 else max(.35,1-e*.6))
        for j,a in enumerate(ang): 
            R=1+.10*nz[i,j]; v.append(P(x,base-math.sin(a)*(hh+rough*.5*fz[i,j])*R,-math.cos(a)*(.12+.30*hh/46)*R-.1))
    put(mesh('mound',v,grid(699,na),mat),Matrix()); return lambda x:float(np.interp(x,xs,h))
def blades(mats,n,hf,length,width=.9,x0=684,x1=1874,lean=.5):
    for k,mat in enumerate(mats):
        v=[];f=[]
        for _ in range(n//len(mats)):
            x=U(x0,x1); e=max(0,(712-x)/36,(x-1845)/36); b=697+34*(1-math.sqrt(max(0,1-min(e,1)**2))); q=U(.0,1); y=b-hf(x)*q*(1 if e<.02 else .5); L=length*U(.5,1.3)*(1 if e<.02 else .75); d=U(-.45,.1); le=U(-lean,lean)+((x-1280)/600)*.15; w=width*U(.6,1.3); dy=U(-.12,.12)
            i=len(v)
            for s in range(4):
                t=s/3; cx=x+le*L*t*t; cy=y-L*t*(1-.25*abs(le)*t); ww=w*(1-t)**.6
                v+= [P(cx-ww,cy,d+dy*t),P(cx+ww,cy,d+dy*t+.01)]
            f+=[(i+2*s,i+2*s+1,i+2*s+3,i+2*s+2) for s in range(3)]
        put(mesh('blades',v,f,mat),Matrix())
def starfish(p,size,spin,tilt=.35):
    m=solid('star',(.85,.16,.05),.65,(.98,.36,.14),5,.9)
    if 'star' not in _s:
        n,k=22,160; v=[]
        for q in np.linspace(0,1,n+1):
            for f in np.linspace(0,math.tau,k+1):
                c=abs(((f/math.tau*5)%1)-.5)*2; R=.34+.66*(c**2.6); r=q*R; z=.26*math.sqrt(max(0,1-q**2.2))*(.45+.55*c)*(1-.35*q); v.append((r*math.sin(f),r*math.cos(f),z))
        _s['star']=mesh('star',v,grid(n,k),m)
    M=T(p)@orient(spin,-tilt,U(-.2,.2))@Sc(size/200); put(_s['star'],M); d=solid('dots',(1,.80,.62),.6)
    for a in range(5):
        for i in range(1,8): r=.11*i+.08; put(ball(d),M@Matrix.Rotation(math.tau*(a+.5)/5+math.pi/5*1,4,'Z')@T(Vector((0,r,.27*(1-r)**.6+.02)))@Sc(.036*(1.2-r*.6)))
def scallop(p,size,spin,c,c2,tilt=.35):
    m=solid('sc'+str(c),c,.35,c2,4,.1); k='scallop'+str(c)
    if k not in _s:
        n,q=24,120; v=[]
        for r in np.linspace(0.02,1,n+1):
            for a in np.linspace(-1.12,1.12,q+1):
                rib=abs(math.sin(a*8.4)); R=r*(1+.05*rib*r)*(1-.12*(a/1.12)**4); v.append((R*math.sin(a),R*math.cos(a)-.5,.42*math.sin(math.pi*min(1,r*.62+.2))*(1-.45*(a/1.2)**2)+.07*rib*r+.012*math.sin(r*40)))
        _s[k]=mesh(k,v,grid(n,q),m)
    M=T(p)@orient(spin,-tilt,U(-.25,.25))@Sc(size/200); put(_s[k],M)
def spiral(p,size,spin):
    m=solid('spi',(.93,.72,.50),.3,(.72,.36,.18),3,.1)
    if 'spi' not in _s:
        n,q=260,20; v=[]
        for t in np.linspace(0,1,n+1):
            A=t*math.tau*6.5; g=.05+.95*t**1.35; R=.36*g; h=1-2.0*t**1.15; rr=.27*g
            for b in np.linspace(0,math.tau,q+1): d=R*.55+rr*math.cos(b); v.append((d*math.cos(A),d*math.sin(A),h+rr*1.05*math.sin(b)))
        _s['spi']=mesh('spi',v,grid(n,q),m)
    put(_s['spi'],T(p)@Matrix.Rotation(spin,4,'Y')@Matrix.Rotation(.3,4,'X')@Sc(size/200))

ONLY=sys.argv[4].split(',') if len(sys.argv)>4 else None
def render(name,box=None):
    if ONLY and name not in ONLY: return
    s=bpy.context.scene
    if box:
        x0,y0,x1,y1=box; s.render.use_border=True; s.render.use_crop_to_border=False; s.render.border_min_x=x0/2560; s.render.border_max_x=x1/2560; s.render.border_min_y=1-y1/1440; s.render.border_max_y=1-y0/1440
    else: s.render.use_border=False
    s.render.filepath=f'{HERE}/pass/{theme}_{name}.png'; bpy.ops.render.render(write_still=True)
def clear():
    for o in list(bpy.context.scene.collection.objects):
        if o.type=='MESH': bpy.data.objects.remove(o)
def lights(key,rim,amb,k=1.75):
    light((-7,-9,9),(0,0,0),5,1500*k,key); light((6,5,9),(0,0,0),6,1500*k,rim); light((0,-14,-3),(0,0,0),10,350*k,key); world(amb,.35*k)
def spots(n,smin,smax,gap,edge=0):
    """Places for falling things: denser at the sides, none behind the text."""
    out=[]; tries=0
    while len(out)<n and tries<20000:
        tries+=1; x,y=U(-20,2580),U(-20,1460); s=U(smin,smax)
        if 590-s/2<x<1970+s/2 and 470-s/2<y<960+s/2: continue
        if abs(x-1280)<650 and U(0,1)<.55: continue
        if any(math.hypot(x-a,y-b)<gap+(s+c)*.5 for a,b,c in out): continue
        out.append((x,y,s))
    return out
def falling(draw,counts=((15,70,120,90),(12,120,190,160),(46,24,48,40))):
    # sharp, near and blurred, far
    for name,(n,a,b,g) in zip(('mid','near','far'),counts):
        clear()
        for x,y,s in spots(n,a,b,g): draw(P(x,y),s)
        render(name)
def pile(draw,n,hf,smin,smax,x0=690,x1=1872,bias=True):
    for _ in range(n):
        while True:
            x=U(x0,x1); h=hf(x)
            if not bias or U(0,1)<h/40: break
        e=max(0,(712-x)/36,(x-1850)/36); s=U(smin,smax)*(.75+.25*min(1,h/34)); b=697+26*(1-math.sqrt(max(0,1-min(e,1)**2)))
        draw(P(x,b-U(.0,1)*max(0,h-s*.18),U(-.55,.05)),s)

reset(); BOX=(560,560,2000,830); ch=lambda *t:t[int(rng.integers(len(t)))]
if theme=='autumn_maple':
    lights((1,.80,.58),(1,.50,.22),(.35,.22,.18)); mound(solid('soil',(.10,.03,.012),.9,(.20,.07,.02),9,1),24,6,3); hf=lambda x:float(cap_height(np.array(x),44,13,3))
    L=lambda p,s:sheet(ch('maple_red','maple_red','maple_orange','maple_orange','maple_gold','maple_brown'),p,s,.75)
    pile(L,330,hf,36,60); pile(L,120,hf,28,40,bias=False)
    for x,y,s,t,a in[(664,712,92,'maple_red',.5),(1898,706,96,'maple_orange',-.5),(726,676,74,'maple_gold',-.4),(1826,672,74,'maple_red',.35)]: sheet(t,P(x,y,-.7),s,.35,a)
    render('top',BOX); falling(lambda p,s:sheet(ch('maple_red','maple_orange','maple_gold'),p,s,1.0))
if theme=='autumn_harvest':
    lights((1,.84,.66),(.55,.55,1),(.24,.22,.40)); mound(solid('soil',(.07,.035,.02),.9,(.15,.07,.03),9,1),22,6,5); hf=lambda x:float(cap_height(np.array(x),38,11,5))
    pile(lambda p,s:sheet(ch('oak_brown','oak_gold','oak_red','oak_gold'),p,s,.75),300,hf,34,56); pile(lambda p,s:sheet(ch('oak_brown','oak_gold','oak_red'),p,s,.75),110,hf,26,38,bias=False)
    for x,y,s,t in[(636,716,98,-.08),(706,676,58,.1),(1922,712,112,.07),(1852,674,60,-.12),(1796,676,44,.1)]: pumpkin(P(x,y,-.8),s,t)
    for x,y,s,t in[(764,672,30,.7),(786,680,28,-1.9),(1738,676,30,-.8),(1716,684,27,2.0),(1000,684,24,1.2),(1545,684,24,-1.1)]: acorn(P(x,y,-.8),s,t)
    render('top',BOX); falling(lambda p,s:sheet(ch('oak_brown','oak_gold','oak_red'),p,s,1.0),((13,60,100,110),(9,110,160,200),(34,22,42,50)))
if theme=='spring_blossom':
    lights((1,.93,.95),(1,.62,.80),(.40,.30,.42)); hf=lambda x:float(cap_height(np.array(x),42,11,7))
    bark=solid('bark',(.055,.022,.02),.8,(.13,.06,.05),14,1); mound(bark,13,6,7)
    pile(lambda p,s:sheet(ch('leaf_lime','leaf_green'),p,s*.8,.8),46,hf,26,42); pile(lambda p,s:blossom(p,s,ch('petal_pink','petal_white','petal_pink'),.7),150,hf,30,48); pile(lambda p,s:blossom(p,s,ch('petal_pink','petal_white'),.7),55,hf,24,36,bias=False)
    for x,y,s,t in[(660,714,74,'petal_pink'),(700,680,64,'petal_white'),(1896,708,78,'petal_pink'),(1846,676,64,'petal_white'),(1908,756,46,'petal_white'),(652,762,44,'petal_white')]: blossom(P(x,y,-.8),s,t,.3)
    render('top',BOX); falling(lambda p,s:sheet(ch('petal_pink','petal_pink','petal_white'),p,s*.62,1.1),((22,60,90,70),(12,120,180,170),(60,24,44,34)))
if theme=='spring_meadow':
    lights((1,.97,.84),(.70,1,.60),(.28,.42,.30)); g=[solid('g1',(.10,.34,.03),.55),solid('g2',(.22,.50,.05),.55),solid('g3',(.05,.22,.03),.6),solid('g4',(.42,.66,.10),.5)]
    mound(solid('moss',(.03,.12,.015),.95,(.10,.26,.03),12,1),26,7,11); hf=lambda x:float(cap_height(np.array(x),32,8,11)); blades(g,15000,hf,15,.95)
    y=solid('yolk',(.98,.60,.03),.6); 
    for x,yy,s in[(662,716,66),(712,676,54),(766,672,44),(1900,710,72),(1848,674,56),(1792,670,48),(1735,680,34),(842,684,32),(990,686,28),(1590,686,30),(1300,690,24)]: disc_flower(P(x,yy,-.8),s,'petal_daisy',15,1,y,.24,.42,.45)
    for x in(686,740,800,900,1120,1450,1660,1765,1822,1872): sheet(ch('leaf_lime','leaf_green'),P(x,690-hf(x)*.5,-.65),U(28,44),.6)
    render('top',BOX); falling(lambda p,s:sheet(ch('leaf_lime','leaf_green','leaf_lime'),p,s*.85,1.0),((14,60,95,100),(9,120,180,200),(40,22,40,45)))
if theme=='summer_sunflower':
    lights((1,.90,.66),(1,.62,.25),(.42,.32,.22)); hf=lambda x:float(cap_height(np.array(x),36,10,13)); c=solid('seed',(.10,.035,.01),.75,(.24,.10,.02),6)
    mound(solid('moss2',(.03,.09,.01),.95,(.08,.17,.02),12,1),18,6,13); pile(lambda p,s:sheet(ch('leaf_green','leaf_deep','leaf_green','leaf_lime'),p,s,.7),210,hf,34,54)
    for x,y,s in[(650,716,112),(722,676,66),(792,680,50),(1910,710,122),(1836,674,68),(1762,680,54),(930,686,34),(1130,688,28),(1420,688,28),(1610,686,36)]: disc_flower(P(x,y,-.8),s,'petal_sun',18,2,c,.40,.36,.35)
    render('top',BOX); falling(lambda p,s:sheet('petal_sun',p,s*.8,1.1),((18,55,85,80),(10,110,170,190),(50,22,40,40)))
if theme=='summer_ocean':
    lights((1,.98,.92),(.45,.90,1),(.22,.40,.46),1.15); mound(solid('sand',(.62,.41,.20),.95,(.80,.57,.31),60,.55),40,12,17,rough=1.2)
    starfish(P(654,712,-.9),104,.2); starfish(P(1796,678,-1.4),56,.9); scallop(P(1906,712,-.9),92,-.25,(.95,.45,.42),(1,.75,.66)); scallop(P(786,678,-1.4),54,.35,(.95,.80,.62),(.98,.62,.45)); spiral(P(724,676,-1.4),66,1.1); spiral(P(1850,680,-1.4),62,-1.0)
    w=solid('pearl',(.95,.93,.90),.15)
    for x,y,s in[(828,684,8),(842,687,5),(1742,682,8),(1728,686,5),(1000,688,5),(1552,687,6)]: put(ball(w),T(P(x,y,-1.3))@Sc(s/100))
    scallop(P(1010,686,-1.3),30,-.5,(.95,.45,.42),(1,.75,.66)); scallop(P(1540,686,-1.3),30,.5,(.95,.80,.62),(.98,.62,.45))
    render('top',BOX)
