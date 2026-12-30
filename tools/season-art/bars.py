"""The spring and summer bars in detail: python3 bars.py <theme> <1> <samples> <top|fill>"""
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'lib.py')).read())
PART=sys.argv[4]; BOX=(560,560,2000,830); FBOX=(680,694,1876,784); FL,FR,FC=680,1876,739
from scipy.ndimage import gaussian_filter as GF
class Build:
    """Collects many small shapes into one mesh."""
    def __init__(s): s.v=[];s.f=[]
    def grid(s,V,n,m): i=len(s.v); s.v+=V; s.f+=[tuple(i+a for a in q) for q in grid(n,m)]
    def ball(s,c,r,seg=6,sq=(1,1,1)): s.grid([(c[0]+r*sq[0]*math.sin(t)*math.cos(p),c[1]+r*sq[1]*math.sin(t)*math.sin(p),c[2]+r*sq[2]*math.cos(t)) for t in np.linspace(0,math.pi,seg+1) for p in np.linspace(0,math.tau,2*seg+1)],seg,2*seg)
    def tube(s,pts,rad,seg=7,wob=0):
        P_=[Vector(p) for p in pts]; V=[]; u=None
        for i,p in enumerate(P_):
            d=(P_[min(i+1,len(P_)-1)]-P_[max(i-1,0)]).normalized(); 
            if u is None: u=d.orthogonal().normalized()
            u=(u-d*u.dot(d)).normalized(); w=d.cross(u); r=rad(i/(len(P_)-1)) if callable(rad) else rad
            for j in range(seg+1): a=math.tau*(j%seg)/seg; q=r*(1+wob*math.sin(3*a+i*.7)*.5+wob*U(-.5,.5)*(j%seg!=0)); V.append(tuple(p+u*(q*math.cos(a))+w*(q*math.sin(a))))
        s.grid(V,len(P_)-1,seg)
    def done(s,mat,M=Matrix(),name='build'): me=mesh(name,s.v,s.f,mat); return put(me,M) if M is not None else me
def glassy(name,c,rough=.03,ior=1.33):
    if name in _m: return _m[name]
    m,nt=nodes(name); p=nt.nodes.new('ShaderNodeBsdfPrincipled'); p.inputs['Base Color'].default_value=(*c,1); p.inputs['Transmission Weight'].default_value=1; p.inputs['Roughness'].default_value=rough; p.inputs['IOR'].default_value=ior
    o=nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(p.outputs[0],o.inputs[0]); _m[name]=m; return m
def gloss(name,c,rough=.25,coat=.6,c2=None,scale=6,bump=0,emit=0,sub=0):
    m=solid(name,c,rough,c2,scale,bump,0,sub); p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'); p.inputs['Coat Weight'].default_value=coat; p.inputs['Coat Roughness'].default_value=.08
    if emit: p.inputs['Emission Color'].default_value=(*c,1); p.inputs['Emission Strength'].default_value=emit
    return m
def crisp(key,rim,amb,k=1,front=.35,a=.35):
    light((-6,-8,8),(-1,0,0),1.8,1500*k,key); light((5,-7,8),(2,0,0),1.8,900*k,key); light((0,6,7),(0,0,0),7,1500*k,rim); light((0,-14,-2),(0,0,0),6,300*k*front/.35,key); world(amb,a)
def petal(tex,cup,cross,ruf,k,**kw):
    key=(tex,cup,cross,ruf,k,str(kw))
    if key in _l: return _l[key]
    n=18; r=np.random.default_rng(k+5); ph=r.uniform(0,6,3); v=[];uv=[]
    for i in range(n+1):
        for j in range(n+1):
            x,y=j/n*2-1,i/n*2-1; q=(y+1)/2; z=cup*q*q-cup*.55*q+cross*x*x*(.3+q)+ruf*q*q*math.sin(4.5*x+ph[0])*math.cos(2*y+ph[1])+r.uniform(-1,1)*0; v.append((x,y+1,z)); uv.append((j/n,i/n))
    _l[key]=mesh(f'{tex}{k}',v,grid(n,n),cut(tex,**kw),uv=uv); return _l[key]
def flat(tex,k,**kw):
    key=(tex,'leaf',k,str(kw))
    if key in _l: return _l[key]
    n=18; r=np.random.default_rng(k*3+1); a,b,c,d=r.uniform(-.5,.2),r.uniform(.15,.55),r.uniform(-.25,.25),r.uniform(.02,.06); v=[];uv=[]
    for i in range(n+1):
        for j in range(n+1): x,y=j/n*2-1,i/n*2-1; v.append((x,y,a*y*y+b*abs(x)**1.4+c*x*y+d*math.sin(9*y+k)*abs(x))); uv.append((j/n,i/n))
    _l[key]=mesh(f'{tex}L{k}',v,grid(n,n),cut(tex,**kw),uv=uv); return _l[key]
def leafy(tex,p,size,spin=None,tilt=.7,**kw): put(flat(tex,int(rng.integers(6)),**kw),T(p)@orient(U(0,6.28) if spin is None else spin,U(-tilt,tilt),U(-tilt,tilt))@Sc(size/200))
def once(k,fn):
    if k not in _s: _s[k]=fn()
    return _s[k]
def cherry(p,size,tex,tilt=.55,**kw):
    M=T(p)@orient(U(0,6.28),U(-tilt,tilt),U(-tilt,tilt))@Sc(size/200); op=U(.20,.50)
    for i in range(5): put(petal(tex,.30,.16,.10,int(rng.integers(4)),**kw),M@Matrix.Rotation(i*math.tau/5+U(-.06,.06),4,'Z')@Matrix.Rotation(op+U(-.07,.07)+(.05 if i%2 else 0),4,'X')@T(Vector((0,.03,0)))@Matrix.Diagonal((.60,.475,.5,1)))
    def fil():
        b=Build(); r=np.random.default_rng(3)
        for i in range(20): a=i*2.39996; q=.16+.24*r.uniform(); h=r.uniform(.30,.46); b.tube([(q*.15*math.cos(a),q*.15*math.sin(a),0),(q*.6*math.cos(a),q*.6*math.sin(a),h*.6),(q*math.cos(a),q*math.sin(a),h)],.011,5)
        return b.done(solid('fil',(1,.72,.80),.5),None)
    def ant():
        b=Build(); r=np.random.default_rng(3)
        for i in range(20): a=i*2.39996; q=.16+.24*r.uniform(); h=r.uniform(.30,.46); b.ball((q*math.cos(a),q*math.sin(a),h+.015),.036,5)
        return b.done(gloss('anth',(1,.62,.05),.4,.3),None)
    put(once('fil',fil),M); put(once('ant',ant),M); put(ball(solid('throat',(.62,.05,.20),.6)),M@Matrix.Diagonal((.10,.10,.06,1)))
def bud(p,size,a):
    M=T(p)@Matrix.Rotation(a,4,'Y')@Sc(size/200); put(ball(gloss('budp',(.93,.16,.38),.35,.4,(1,.45,.62),3)),M@Matrix.Diagonal((.55,.55,.85,1))); put(ball(solid('calyx',(.30,.05,.08),.5)),M@T(Vector((0,0,-.62)))@Matrix.Diagonal((.36,.36,.42,1)))
def rays(p,size,texs,n,rings,seedfn,wid,tilt=.45,open_=.12,base=.32,**kw):
    M=T(p)@orient(U(0,6.28),U(-tilt,tilt),U(-tilt,tilt))@Sc(size/200)
    for r in range(rings):
        for i in range(n): L=U(.88,1.04)*(1-.09*r); put(petal(texs[int(rng.integers(len(texs)))],U(.05,.35),.35,.07,int(rng.integers(5)),**kw),M@Matrix.Rotation((i+.5*r)*math.tau/n+U(-.07,.07),4,'Z')@Matrix.Rotation(open_+.13*r+U(-.08,.08),4,'X')@Matrix.Rotation(U(-.25,.25),4,'Y')@T(Vector((0,base*.7,.01*r)))@Matrix.Diagonal((wid,(L-base*.7)/2,.5,1)))
    seedfn(M)
def sun_center(M):
    def seeds(lo,hi,mat,r0,k):
        def f():
            b=Build()
            for i in range(1,330):
                q=math.sqrt(i/330); 
                if lo<=q<hi: a=i*2.39996; b.ball((q*.47*math.cos(a),q*.47*math.sin(a),.04+.17*math.sqrt(max(0,1-q*q*.75))-.08*math.exp(-(q/.35)**2)),r0*(.8+.4*q),4,(1,1,1.7))
            return b.done(mat,None)
        return once(k,f)
    put(seeds(0,.42,solid('sd1',(.16,.13,.02),.6),.017,'s1'),M); put(seeds(.42,.78,solid('sd2',(.055,.018,.006),.5),.020,'s2'),M); put(seeds(.78,1.01,solid('sd3',(.55,.20,.012),.6),.021,'s3'),M); put(ball(solid('sdb',(.03,.012,.004),.9)),M@Matrix.Diagonal((.46,.46,.12,1)))
def yolk(M):
    def f():
        b=Build()
        for i in range(1,120): q=math.sqrt(i/120); a=i*2.39996; b.ball((q*.25*math.cos(a),q*.25*math.sin(a),.13*math.sqrt(max(0,1-q*q*.8))),.021,4)
        return b.done(gloss('yk',(1,.55,.01),.5,.1,(.95,.36,.0),3),None)
    put(once('yk',f),M); put(ball(solid('ykb',(.75,.30,.0),.8)),M@Matrix.Diagonal((.25,.25,.11,1)))
def daisy(p,s,tilt=.45): rays(p,s,['daisy'],17,2,yolk,.42,tilt,.05,.22,trans=.2,rough=.5)
def sunflower(p,s,tilt=.3): rays(p,s,['sun_a','sun_a','sun_b'],20 if s>40 else 16,2,sun_center,.44,tilt,.03,.50,trans=.30,rough=.45,glow=.10)
def five(p,s,tex,c,tilt=.5):
    M=T(p)@orient(U(0,6.28),U(-tilt,tilt),U(-tilt,tilt))@Sc(s/200)
    for i in range(5): put(petal(tex,.25,.2,.03,i%3,trans=.2,rough=.3,coat=.4),M@Matrix.Rotation(i*math.tau/5,4,'Z')@Matrix.Rotation(.25,4,'X')@Matrix.Diagonal((.62,.5,.5,1)))
    put(ball(gloss('ctr'+str(c),c,.4,.2)),M@T(Vector((0,0,.08)))@Sc(.16))
def clover(p,s):
    M=T(p)@orient(U(0,6.28),U(-.6,.6),U(-.6,.6))@Sc(s/200)
    for i in range(3): put(petal('clover',.15,.3,.03,i,trans=.25,rough=.4),M@Matrix.Rotation(i*math.tau/3,4,'Z')@Matrix.Rotation(.18,4,'X')@Matrix.Diagonal((.55,.5,.5,1)))
def bend(x):
    e=max(0,(716-x)/40,(x-1841)/40); return 697+40*(1-math.sqrt(max(0,1-min(e,1)**2)))
def dew(n,box,s0,s1,d=-1.1):
    b=Build()
    for _ in range(n): r=U(s0,s1)/100; b.ball(P(U(box[0],box[2]),U(box[1],box[3]),d),r,10)
    b.done(glassy('dew',(1,1,1)))
def ribbon(b,uvs,x,y,L,w,le,d,cur):
    n=7; i=len(b.v); yaw=U(-.9,.9); tint=U(0,1)
    for s in range(n+1):
        t=s/n; cx=x+le*L*t+cur*L*t*t; cy=y-L*(t-.28*abs(le+cur)*t*t); ww=w*(1-t**2.2)*(.75+.5*math.sin(math.pi*min(1,t+.25)))
        for q in(-1,0,1): b.v.append(tuple(P(cx+q*ww*math.cos(yaw),cy,d-.35*t*t*abs(cur)+(.012 if q==0 else 0)+q*ww*math.sin(yaw)/100))); uvs.append((tint,t))
    b.f+=[(i+3*s+q,i+3*s+q+1,i+3*s+q+4,i+3*s+q+3) for s in range(n) for q in(0,1)]
def grassmat(name,cs):
    m,nt=nodes(name); N,L=nt.nodes.new,nt.links.new; uv=N('ShaderNodeUVMap'); sp=N('ShaderNodeSeparateXYZ'); L(uv.outputs[0],sp.inputs[0]); cr=N('ShaderNodeValToRGB'); e=cr.color_ramp.elements
    e[0].color=(*cs[0],1); e[1].color=(*cs[2],1); k=e.new(.55); k.color=(*cs[1],1); L(sp.outputs[1],cr.inputs[0]); h=N('ShaderNodeHueSaturation'); r=N('ShaderNodeMapRange'); r.inputs['To Min'].default_value=.6; r.inputs['To Max'].default_value=1.35; L(sp.outputs[0],r.inputs[0]); L(r.outputs[0],h.inputs['Value']); L(cr.outputs[0],h.inputs['Color'])
    p=N('ShaderNodeBsdfPrincipled'); p.inputs['Roughness'].default_value=.32; L(h.outputs[0],p.inputs['Base Color']); t=N('ShaderNodeBsdfTranslucent'); L(h.outputs[0],t.inputs[0]); x=N('ShaderNodeMixShader'); x.inputs[0].default_value=.35; L(p.outputs[0],x.inputs[1]); L(t.outputs[0],x.inputs[2]); o=N('ShaderNodeOutputMaterial'); L(x.outputs[0],o.inputs[0]); return m
def grass(mat,n,hf,lo,hi,w,cur=.55,x0=690,x1=1868,dep=(-.55,.15)):
    b=Build(); uv=[]
    for _ in range(n):
        x=U(x0,x1); y=bend(x)-hf(x)*U(0,.75); g=.72+.5*math.sin(x/17)*math.sin(x/41+1); ribbon(b,uv,x,y,max(6,U(lo,hi)*g*(.6+hf(x)/30)),w*U(.7,1.3),U(-.35,.35),U(*dep),U(-cur,cur))
    put(mesh('grass',b.v,b.f,mat,uv=uv),Matrix())
def backdrop(c0,c1,scale=1.2,k=1.):
    """Glowing gel behind what floats in the bar."""
    m,nt=nodes('gel'); N,L=nt.nodes.new,nt.links.new; n=N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scale; tc=N('ShaderNodeTexCoord'); L(tc.outputs['Object'],n.inputs[0]); r=N('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.36; r.color_ramp.elements[1].position=.64; r.color_ramp.elements[0].color=(*c0,1); r.color_ramp.elements[1].color=(*c1,1); L(n.outputs[0],r.inputs[0])
    e=N('ShaderNodeEmission'); e.inputs[1].default_value=k; L(r.outputs[0],e.inputs[0]); o=N('ShaderNodeOutputMaterial'); L(e.outputs[0],o.inputs[0]); put(mesh('gel',[P(FL-20,FC+70,1.6),P(FR+20,FC+70,1.6),P(FR+20,FC-70,1.6),P(FL-20,FC-70,1.6)],[(0,1,2,3)],m),Matrix())
def scatter(n,gap,x0,x1,y0,y1):
    out=[];t=0
    while len(out)<n and t<n*200:
        t+=1; x,y=U(x0,x1),U(y0,y1)
        if all((x-a)**2+(y-b)**2>gap*gap for a,b in out[-60:]) : out.append((x,y))
    return out
def heap(x,peak,thin): return thin+(peak-thin)*max(0,min(1,math.exp(-((x-775)/95)**2)+math.exp(-((x-1770)/115)**2)+.35*math.exp(-((x-985)/80)**2)+.35*math.exp(-((x-1560)/85)**2)))
reset(); bpy.context.scene.cycles.max_bounces=8; ch=lambda *t:t[int(rng.integers(len(t)))]
CLOSE=lambda name:render(name,BOX if PART=='top' else FBOX)
if theme=='spring_blossom' and PART=='top':
    crisp((1,.97,.96),(1,.76,.88),(.60,.46,.58),1.12,.45,.55); bark=solid('bk',(.030,.010,.010),.75,(.17,.075,.055),26,1.6); b=Build(); r1=[P(x,bend(x)-5+3.2*math.sin(x/37)+2*math.sin(x/13),-.05+.10*math.sin(x/29)) for x in np.arange(668,1892,5)]; b.tube(r1,lambda t:.062+.022*abs(2*t-1)+.010*math.sin(t*90),12,.22)
    b.tube([P(x,bend(x)-2-4*math.sin(x/31+1),-.25+.12*math.sin(x/23)) for x in np.arange(700,1864,6)],lambda t:.030+.008*math.sin(t*70),9,.2)
    tw=[]
    for x in np.linspace(705,1855,30):
        x+=U(-14,14); s=ch(-1,1); h=min(heap(x,46,20)*U(.7,1.0),50); q=[P(x,bend(x)-5,-.1),P(x+s*h*.4,bend(x)-5-h*.55,-.2),P(x+s*h*U(.5,1),bend(x)-4-h,-.3)]; b.tube(q,lambda t:.026*(1-.6*t),7,.15); tw.append((x+s*h*.75,bend(x)-4-h))
    b.done(bark)
    for x,y in tw: bud(P(x,y,-.35),U(11,16),U(-.7,.7))
    for x in np.linspace(700,1860,44): x+=U(-9,9); leafy(ch('leaf_young','leaf_b','leaf_young'),P(x,bend(x)-U(0,1)*heap(x,34,9),U(-.3,.0)),U(22,34),tilt=.8,rough=.3)
    for lay,(st,d) in enumerate([(25,.0),(29,-.45),(43,-.85)]):
        x=700+lay*9
        while x<1866:
            h=heap(x,40,8); s=U(34,46)+h*.22-(3 if h<14 else 0); 
            if lay<2 or h>16 or U(0,1)<.55: cherry(P(x+U(-5,5),bend(x)+3-h*(U(.35,1) if lay==0 else U(.0,.75))*.85,d),s,ch('cherry_a','cherry_b','cherry_b'),.65,trans=.32,rough=.48)
            x+=st*U(.8,1.25)*(1 if h>14 else 1.25)
    for x,y,s,t in[(660,716,84,'cherry_a'),(706,676,70,'cherry_b'),(1897,712,88,'cherry_b'),(1846,674,72,'cherry_a'),(644,764,52,'cherry_b'),(1912,764,54,'cherry_a')]: cherry(P(x,y,-1.3),s,t,.28,trans=.32,rough=.48)
    for x,y,a in[]: bud(P(x,y,-1.2),17,a)
if theme=='spring_blossom' and PART=='fill':
    crisp((1,.96,.97),(1,.78,.90),(.75,.45,.60),1.0,.5,.55); backdrop((.62,.03,.20),(1,.26,.50),.9,.95)
    for x,y in scatter(95,17,FL,FR,FC-44,FC+44): cherry(P(x,y,.95),U(24,34),'cherry_a',.8,trans=.4,rough=.4,glow=.10)
    for x,y in scatter(46,37,FL,FR,FC-34,FC+34): cherry(P(x,y,-.1),U(42,58),ch('cherry_b','cherry_b','cherry_a'),.45,trans=.4,rough=.35,glow=.16)
    for x,y in scatter(60,14,FL,FR,FC-40,FC+40): put(petal(ch('cherry_a','cherry_b'),.4,.3,.1,int(rng.integers(4)),trans=.4,rough=.35,glow=.16),T(P(x,y,-.7))@orient(U(0,6.28),U(-1,1),U(-1,1))@Matrix.Diagonal((.05,.045,.05,1))@Sc(1.3))
if theme=='spring_meadow' and PART=='top':
    crisp((1,.99,.92),(.85,1,.62),(.42,.52,.42),1.25); mound(solid('ms',(.012,.05,.008),.95,(.07,.17,.02),30,1.4),17,7,11); hf=lambda x:heap(x,30,9)
    g1=grassmat('ga',((.010,.05,.006),(.07,.28,.02),(.42,.68,.10))); g2=grassmat('gb',((.02,.09,.01),(.16,.42,.03),(.70,.86,.24))); g3=grassmat('gc',((.006,.035,.012),(.03,.17,.05),(.16,.42,.14)))
    grass(g3,2600,hf,12,26,1.5,dep=(0,.3)); grass(g1,3000,hf,11,29,1.6); grass(g2,1300,hf,11,30,1.15,.8,dep=(-.7,-.1))
    b=Build(); uv=[]   # blades that hang over the glass
    for _ in range(420): x=U(690,1868); ribbon(b,uv,x,bend(x)-3,-U(5,13),1.2,U(-.4,.4),U(-.75,-.5),U(-.6,.6))
    put(mesh('hang',b.v,b.f,g1,uv=uv),Matrix())
    for x in np.linspace(696,1864,54): x+=U(-9,9); clover(P(x,bend(x)-U(-2,.55*hf(x)),-.8),U(15,24))
    for x in np.linspace(712,1850,17): x+=U(-20,20); five(P(x,bend(x)-U(.15,.9)*hf(x),-.95),U(17,24),'butter',(.9,.5,.0))
    for c in(836,915,1052,1180,1262,1385,1478,1640,1712):
        for _ in range(6): x=c+U(-17,17); five(P(x,bend(x)-U(.1,1)*hf(x)-1,-.95),U(11,15),'blue',(1,.75,.05))
    for x,y,s in[(660,716,80),(714,676,62),(772,674,50),(1902,710,86),(1846,674,64),(1788,672,52),(1738,682,38),(868,684,38),(1004,686,34),(1326,688,30),(1566,684,36)]: daisy(P(x,y,-1.2),s)
    M=T(P(822,672,-1.25))@Matrix.Rotation(.35,4,'Y')@Sc(.085); put(ball(gloss('lb',(.80,.02,.01),.18,1)),M@Matrix.Diagonal((1.25,1,1,1))); bk=gloss('lk',(.01,.01,.01),.2,1); put(ball(bk),M@T(Vector((1.2,-.1,-.05)))@Sc(.55))
    for x,z in[(.1,.05),(-.55,.42),(.55,.45),(-.55,-.42),(.5,-.45),(-.95,0)]: put(ball(bk),M@T(Vector((x,-.86*math.sqrt(max(0,1-(x/1.25)**2-z*z))-.04,z)))@Matrix.Diagonal((.2,.12,.2,1)))
    dew(46,(700,684,1860,699),.8,1.5)
if theme=='spring_meadow' and PART=='fill':
    crisp((1,1,.92),(.9,1,.7),(.55,.8,.45),1.15,.5,.55); backdrop((.05,.30,.01),(.42,.85,.06),.9,1.0); kw=dict(trans=.45,rough=.25,glow=.24)
    for x,y in scatter(150,13,FL,FR,FC-46,FC+46): leafy(ch('leaf_a','leaf_c','leaf_a'),P(x,y,1.0),U(40,54),tilt=.7,**kw)
    for x,y in scatter(120,18,FL,FR,FC-44,FC+44): leafy(ch('leaf_b','leaf_a','leaf_b'),P(x,y,.3),U(38,52),tilt=.6,**kw)
    for x,y in scatter(48,33,FL,FR,FC-32,FC+32): leafy('leaf_b',P(x,y,-.5),U(38,50),tilt=.5,**kw)
    for x,y in scatter(15,66,FL+20,FR-20,FC-22,FC+24): daisy(P(x,y,-1.),U(24,31),.4)
    dew(170,(FL,FC-37,FR,FC+37),1.0,2.7,-1.25)
if theme=='summer_sunflower' and PART=='top':
    crisp((1,.96,.86),(1,.80,.45),(.46,.44,.34),1.35); hf=lambda x:heap(x,34,9); mound(solid('ms2',(.015,.04,.006),.95,(.05,.11,.015),20,1),10,5,13); st=Build()
    for k in range(3): st.tube([P(x,bend(x)-5+5*math.sin(x/33+k*2.1),-.35+.22*math.cos(x/33+k*2.1)) for x in np.arange(690,1870,5)],.022,7,.1)
    st.done(solid('vine',(.10,.22,.03),.5,(.20,.34,.06),20,.6))
    for d,n,s0,s1,t in[(.1,95,44,60,('sunleaf_a','leaf_c')),(-.45,95,36,54,('sunleaf_b','sunleaf_a','leaf_b')),(-.8,60,26,40,('sunleaf_b','leaf_b'))]:
        for x in np.linspace(692,1868,n): x+=U(-8,8); h=hf(x); leafy(ch(*t),P(x,bend(x)-U(-.1,.8)*h,d),U(s0,s1)*(.78+h/110),tilt=.65,rough=.33,trans=.28)
    for x,y,a in[(604,676,.7),(612,764,2.3),(1956,668,-.7),(1950,772,-2.3)]: leafy('sunleaf_b',P(x,y,-.6),74,a,.25,rough=.33)
    for x,y,s in[(652,718,134),(728,677,74),(796,679,58),(862,684,42),(1912,712,144),(1832,676,78),(1758,679,60),(1694,684,42),(968,686,42),(1062,689,32),(1164,689,36),(1276,690,30),(1380,689,36),(1486,688,33),(1592,686,44)]: sunflower(P(x,y,-1.3-.004*s),s,.28 if s>70 else .5)
if theme=='summer_sunflower' and PART=='fill':
    crisp((1,.93,.80),(1,.75,.40),(.8,.50,.22),.62,.45,.42); k=3; W_,H_=(FR-FL)*k//2*1,(110)*k//2; xs=np.linspace(FL,FR,W_); ys=np.linspace(FC-55,FC+55,H_); XX,YY=np.meshgrid(xs,ys); p=27.5; best=np.full(XX.shape,1e9); idx=np.zeros(XX.shape,int); c=0
    for row in range(-3,4):
        for col in range(-1,int((FR-FL)/p)+2):
            cx=FL+(col+.5*(row%2))*p; cy=FC+row*p*.866; dx,dy=np.abs(XX-cx),np.abs(YY-cy); d=np.maximum(dx,dx*.5+dy*.866); m=d<best; best[m]=d[m]; idx[m]=c; c+=1
    rr=np.random.default_rng(2); full=rr.uniform(.35,1,c)[idx]; wall=np.clip((best-(p/2-3.1))/2.0,0,1); wall=wall*wall*(3-2*wall); nz=GF(rr.standard_normal(XX.shape),2); nz/=nz.std(); z=.20*wall*(1+.03*nz)-.12*(1-wall)
    put(mesh('wax',[P(a,b_,-c_) for a,b_,c_ in zip(XX.ravel(),YY.ravel(),z.ravel())],grid(H_-1,W_-1),gloss('wax',(.88,.32,.02),.38,.5,(1,.55,.07),2.5,.15,.10,.2)),Matrix())
    dome=(.02+.13*full)*1.0+.035*np.clip((p/2-best)/(p/2),0,1)-.06*np.clip((best-8)/5,0,1)*-1
    h=gloss('honey',(.62,.115,.0),.06,1,(.98,.36,.006),2.2,0,.16); h2=mesh('honey',[P(a,b_,-c_) for a,b_,c_ in zip(XX.ravel(),YY.ravel(),(dome*.9-.02).ravel())],grid(H_-1,W_-1),h); put(h2,Matrix())
    b=Build()
    for _ in range(150): b.ball(P(U(FL,FR),U(FC-36,FC+36),-.14),U(.5,1.5)/100,6)
    b.done(gloss('hb',(1,.80,.30),.05,1,emit=.5))
if theme=='summer_ocean' and PART=='top':
    crisp((1,.98,.94),(.55,.95,1),(.24,.40,.46),1.05); hf=lambda x:heap(x,24,8); sand=solid('snd',(.50,.31,.14),.9,(.86,.64,.36),95,1.0); mound(sand,22,8,17,706,1852,rough=.45); b=Build(); b2=Build()
    for _ in range(5200): x=U(686,1874); a=U(.2,2.6); R=hf(x)*.93; (b if U(0,1)<.6 else b2).ball(P(x,bend(x)-math.sin(a)*R,-math.cos(a)*(.12+.30*R/46)-.1 if a<1.57 else -.45*U(.5,1)),U(.35,.85)/100,3)
    b.done(solid('gr1',(.95,.78,.50),.6)); b2.done(solid('gr2',(.42,.22,.10),.6))
    def coral(p,size,c,tip,seed,spread=.55,depth=4):
        r=np.random.default_rng(seed); A,B=Build(),Build()
        def go(q,d,L,rad,k):
            e=q+d*L*1.0; m=q+d*L*.5+Vector((r.uniform(-.1,.1),r.uniform(-.1,.1),0))*L; A.tube([q,m,e],lambda t:rad*(1-.18*t),9,.10)
            A.ball(e,rad*.86,6)
            if k==0: B.ball(e+d*rad*.2,rad*.98,7); return
            for s in range(2 if r.uniform()<.72 else 3): n=(d+Vector((r.uniform(-1,1),r.uniform(-.7,.3),r.uniform(-.25,.8)))*spread*1.15).normalized(); go(e,n,L*r.uniform(.70,.90),rad*.88,k-1)
        for s_ in range(5): go(Vector((-.12+.06*s_,0,-.62)),Vector((-.75+.375*s_,-.1+.1*(s_%2),1)).normalized(),.40,.070,depth-1)
        M=T(p)@Sc(size/200); A.done(solid(f'co{c}',c,.55,tuple(min(1,v*1.35+.03) for v in c),9,.8,sub=.1),M); B.done(solid(f'ct{c}',tip,.5,sub=.1),M)
    def anem(p,size,c,tip,seed=4):
        r=np.random.default_rng(seed); A,B=Build(),Build()
        for i in range(70): a=i*2.39996; q=math.sqrt(i/70); d=Vector((math.cos(a)*q,math.sin(a)*q*.9,.55+.6*(1-q))).normalized(); pts=[d*.12,d*.45+Vector((r.uniform(-.08,.08),0,.03)),d*.8+Vector((r.uniform(-.2,.2),0,.06))]; A.tube(pts,lambda t:.062*(1-.25*t),7); B.ball(pts[-1],.066,6)
        M=T(p)@Sc(size/200); A.done(gloss(f'an{c}',c,.35,.3,sub=.2),M); B.done(gloss(f'at{c}',tip,.3,.4),M)
    def brain(p,size,c,c2):
        n,m=70,140; v=[]
        for t in np.linspace(0,math.pi*.62,n+1):
            for f in np.linspace(0,math.tau,m+1):
                X_,Y_,Z_=math.sin(t)*math.cos(f),math.sin(t)*math.sin(f),math.cos(t); w=math.sin(9*X_+2.2*math.sin(5*Z_+3*Y_))*math.cos(8*Z_+2*math.sin(6*X_)); r=1+.07*math.tanh(3*w); v.append((X_*r,Y_*r,Z_*r*.82))
        put(mesh('br',v,grid(n,m),solid(f'brm{c}',c,.6,c2,16,.6)),T(p)@Sc(size/200))
    def weed(x,y,L,mat,k):
        b=Build(); uv=[]
        for i in range(k): ribbon(b,uv,x+U(-13,13),y+U(-3,3),L*U(.55,1.05),U(2.2,3.6),U(-.22,.22),U(-.4,.1),U(-.5,.5))
        put(mesh('weed',b.v,b.f,mat,uv=uv),Matrix())
    kelp=grassmat('kelp',((.006,.05,.03),(.03,.25,.10),(.30,.62,.18))); weed(622,752,104,kelp,15); weed(1940,752,112,kelp,16); weed(700,690,46,kelp,9); weed(1868,690,46,kelp,9)
    red,org,pur,mag,yel=((.84,.07,.10),(1,.66,.56)),((.93,.24,.03),(1,.82,.50)),((.36,.09,.62),(.86,.62,1)),((.86,.09,.36),(1,.74,.86)),((.90,.50,.03),(1,.92,.50))
    grn,pnk=((.12,.55,.46),(.80,1,.62)),((.94,.36,.46),(1,.88,.60)); K=(red,org,pur,mag,yel)
    coral(P(634,704,-.4),104,*red,3); coral(P(1930,700,-.4),116,*org,8); coral(P(676,690,-.2),70,*yel,31); coral(P(1884,688,-.2),74,*mag,33)
    # the reef: taller near the ends, low in the middle, and no two neighbours alike
    x=716;i=0
    while x<1850:
        h=heap(x,58,30); kind=(0,2,0,1,3,0,2,1)[i%8]; s_=h*U(.95,1.2); y=bend(x)-hf(x)*.55; d=U(-.55,-.25)
        if kind==0: coral(P(x,y-s_*.18,d),s_,*K[(i*2+i//8)%5],40+i,depth=4 if s_>42 else 3); x+=s_*.62
        if kind==1: anem(P(x,y-s_*.02,d-.25),s_*.86,*(grn,pnk,grn)[i%3],i); x+=s_*.60
        if kind==2: brain(P(x,y+2,d-.1),s_*.80,*[((.55,.34,.04),(.90,.68,.16)),((.08,.38,.32),(.30,.72,.55)),((.52,.16,.30),(.86,.46,.56))][i%3]); x+=s_*.62
        if kind==3: scallop(P(x,y-1,d-.4),s_*.62,U(-.4,.4),*[((.95,.45,.42),(1,.78,.68)),((.95,.80,.62),(.98,.62,.45))][i%2]); x+=s_*.50
        i+=1
    starfish(P(668,752,-1.3),86,.35,.2); scallop(P(1894,754,-1.3),76,-.3,(.95,.45,.42),(1,.78,.68),.25); spiral(P(1932,770,-1.2),48,-.5); starfish(P(1500,688,-1.2),32,.9); starfish(P(1062,689,-1.2),30,.2)
    w=gloss('prl',(.95,.90,.88),.12,1)
    for x,y,s in[(906,695,6),(1180,696,5),(1340,696,5),(1624,695,6)]: put(ball(w),T(P(x,y,-.9))@Sc(s/200*2))
if theme=='summer_ocean' and PART=='fill':
    # real caustics: light bent by a rippled surface, counted where it lands
    k=2; w,h=(FR-FL)*k,90*k; r=np.random.default_rng(6); W26=[(r.uniform(0,math.tau),r.uniform(20,62),r.uniform(0,6.28)) for _ in range(40)]; N=12_000_000; I=0
    for _ in range(7):
        X_=r.uniform(-40,FR-FL+40,N).astype(np.float32); Y_=r.uniform(-60,150,N).astype(np.float32); gx=np.zeros(N,np.float32); gy=gx.copy()
        for a,L_,ph in W26: c_=np.cos(math.tau/L_*(X_*math.cos(a)+Y_*math.sin(a)*1.25)+ph)*(L_/50); gx+=c_*math.cos(a); gy+=c_*math.sin(a)
        I=I+np.histogram2d(Y_+gy*1.12,X_+gx*1.12,bins=(h,w),range=((0,90),(0,FR-FL)))[0]
    I/=I.mean(); I=GF(I,1.0); I=np.clip((I-.45)/2.6,0,1)**.85; yy=np.linspace(0,1,h)[:,None,None]
    deep,mid,hi=np.array([.0,.28,.52]),np.array([.03,.70,.84]),np.array([.80,1,1]); base=mid*(1-yy)+deep*yy; img=base+(hi-base)*I[...,None]*(.95-.45*yy); img=np.dstack([img,np.ones((h,w))]).astype(np.float32)
    im=bpy.data.images.new('ca',w,h,float_buffer=False); im.pixels.foreach_set(np.clip(img[::-1],0,1).ravel()); m,nt=nodes('ca'); t=nt.nodes.new('ShaderNodeTexImage'); t.image=im; e=nt.nodes.new('ShaderNodeEmission'); o=nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(t.outputs[0],e.inputs[0]); nt.links.new(e.outputs[0],o.inputs[0])
    put(mesh('ca',[P(FL,FC+45,1.6),P(FR,FC+45,1.6),P(FR,FC-45,1.6),P(FL,FC-45,1.6)],[(0,1,2,3)],m,uv=[(0,0),(1,0),(1,1),(0,1)]),Matrix()); crisp((1,1,1),(.7,1,1),(.45,.8,.9),1.0,.5,.6)
    def spl(pts,k=8):
        n=len(pts); Q=[]
        for i in range(n):
            a,b,c,d=[np.array(pts[(i+j-1)%n],float) for j in range(4)]
            for t in np.linspace(0,1,k,endpoint=False): Q.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
        return Q
    def fish(p,s,c,c2,stripe,flip):
        n,m_=150,56; v=[]
        for t in np.linspace(0,1,n+1):
            H=.47*math.sin(math.pi*min(1,t*.90+.05)**.66)**.95; H=max(H,.085 if t>.5 else 0); x=1-1.72*t
            for f in np.linspace(0,math.tau,m_+1): v.append((x,.40*H*math.sin(f)*(1 if abs(math.sin(f))>0 else 1),H*math.cos(f)*(1.04 if math.cos(f)>0 else .96)))
        M=T(p)@Matrix.Rotation(U(-.16,.16),4,'Y')@Matrix.Rotation(U(-.25,.25),4,'Z')@Matrix.Diagonal((flip,1,1,1))@Sc(s/200); bodym=gloss(f'f{c}',c,.25,.7,emit=.10); me=mesh('fish',v,grid(n,m_),bodym); me.materials.append(gloss(f'fs{stripe}',stripe,.25,.7,emit=.08)); me.materials.append(gloss('fline',(.02,.01,.02),.3,.6))
        for i,q in enumerate(me.polygons):
            t=(i//m_)/n; f=(i%m_)/m_*math.tau; w=.025*math.cos(2*f); k=0
            for c0,h in((.25,.038),(.50,.045),(.80,.022)):
                d=abs(t-c0-w); k=1 if d<h else (2 if d<h+.016 and k==0 else k)
            q.material_index=k
        put(me,M)
        F=cutfin(c2)
        def fin(pts,y=0): Q=spl(pts); cx=np.mean(Q,0); V=[(cx[0],y,cx[1])]+[(q[0],y+.02*math.sin(i),q[1]) for i,q in enumerate(Q)]; put(mesh('fin',V,[(0,i+1,(i+1)%len(Q)+1) for i in range(len(Q))],F),M)
        fin([(-.62,.07),(-.85,.24),(-1.10,.40),(-1.17,.30),(-1.02,.0),(-1.17,-.30),(-1.10,-.40),(-.85,-.24),(-.62,-.07)],.0); fin([(.38,.40),(.20,.60),(-.05,.66),(-.35,.60),(-.55,.42),(-.50,.20),(0,.30)],.0); fin([(.0,-.38),(-.12,-.60),(-.36,-.62),(-.56,-.40),(-.50,-.18),(-.2,-.28)],.0); fin([(.22,-.02),(.10,.06),(-.06,.05),(-.12,-.06),(-.03,-.15),(.12,-.12)],-.26)
        put(ball(gloss('ew',(1,.95,.85),.2,1,emit=.1)),M@T(Vector((.60,-.160,.10)))@Matrix.Diagonal((.10,.05,.10,1))); put(ball(gloss('eb',(.005,.005,.01),.08,1)),M@T(Vector((.61,-.200,.10)))@Matrix.Diagonal((.066,.03,.066,1)))
    def cutfin(c): return gloss(f'fn{c}',tuple(v*.82 for v in c),.35,.4,emit=.06)
    A,B=((1,.62,.02),(1,.80,.10),(.03,.05,.12)),((1,.22,.02),(1,.42,.04),(1,.95,.90))
    for i,x in enumerate(np.linspace(FL+62,FR-70,11)): a=A if i%3==1 else B; fish(P(x+U(-12,12),FC+(-11 if i%2 else 11)+U(-6,6),-.2),U(38,46),*a,1 if i%4 else -1)
    b=Build()
    for x,y in scatter(170,9,FL,FR,FC-36,FC+36): b.ball(P(x,y,.25),(U(1.2,2.6) if U(0,1)<.72 else U(3,5.8))/100,14)
    b.done(glassy('bub',(1,1,1),.0,1.22))
if theme=='autumn_harvest':
    OAK=('oak_a','oak_b','oak_c','oak_d','oak_a','oak_d'); kw=dict(trans=.32,rough=.42,var=.22)
    def pump(p,size,tilt=0):
        def body():
            n,m=80,260; v=[]
            for t in np.linspace(.001,math.pi-.001,n+1):
                for f in np.linspace(0,math.tau,m+1):
                    g=abs(math.sin(f*5.5+.15*math.sin(3*f))); rib=1-.20*(1-g)**2.2; r=math.sin(t)**.72*rib; v.append((r*math.cos(f),r*math.sin(f),math.cos(t)*.76*(.94+.06*g)-.34*math.exp(-(r/.30)**2)*math.copysign(1,math.cos(t))))
            return mesh('pumpB',v,grid(n,m),gloss('pumpM',(.80,.17,.008),.34,.55,(.98,.36,.02),2.2,.22,sub=.08))
        def stalk():
            b=Build(); b.tube([(0,0,.30),(.01,0,.52),(.05,.01,.72),(.15,.02,.92),(.27,.03,1.04)],lambda t:.17*(1-t)**1.6+.085+.03*(t>.9),11,.35); b.ball((.27,.03,1.04),.10,5,(1,1,.4)); return b.done(solid('stalkM',(.13,.16,.05),.65,(.34,.30,.13),14,1.2),None)
        M=T(p)@Matrix.Rotation(tilt,4,'Y')@Matrix.Rotation(.30,4,'X')@Matrix.Rotation(U(-.5,.5)+(math.pi if tilt<0 else 0),4,'Z')@Sc(size/200); put(once('pumpB',body),M); put(once('stalk',stalk),M)
    def nut(p,size,a):
        def capm():
            b=Build(); b.ball((0,0,.34),.70,12,(1,1,.62))
            for i in range(150): q=i/150; t=q*1.62; f=i*2.39996; b.ball((.70*math.sin(t)*math.cos(f),.70*math.sin(t)*math.sin(f),.34+.434*math.cos(t)),.085,4,(1,1,.7))
            b.tube([(0,0,.74),(.03,0,.92),(.09,0,1.06)],.075,7); return b.done(solid('capM',(.16,.08,.03),.8,(.36,.21,.09),12,.6),None)
        def nutm(): b=Build(); b.ball((0,0,-.10),.60,16,(1,1,1.32)); b.ball((0,0,-.90),.08,6,(1,1,1.6)); return b.done(gloss('nutM',(.36,.13,.025),.18,.9,(.60,.28,.07),3),None)
        M=T(p)@Matrix.Rotation(a,4,'Y')@Matrix.Rotation(U(-.3,.3),4,'X')@Sc(size/200); put(once('capm',capm),M); put(once('nutm',nutm),M)
    def berries(x,y,d,k=7,s=5):
        b=Build(); st=Build()
        for i in range(k): q=P(x+U(-8,8),y+U(-6,5),d+U(-.08,.05)); b.ball(q,U(s*.85,s*1.1)/200*1.25,9); st.tube([P(x,y+9,d+.1),q],.006,5)
        b.done(gloss('berry',(.62,.015,.01),.12,1,(.86,.06,.02),6)); st.done(solid('bst',(.14,.07,.03),.8))
if theme=='autumn_harvest' and PART=='top':
    crisp((1,.90,.76),(.72,.62,1),(.44,.38,.52),1.25); hf=lambda x:heap(x,38,11); mound(solid('soil2',(.03,.014,.008),.95,(.09,.04,.02),14,1),14,5,5)
    for d,n,s0,s1,t in[(.1,105,46,62,('oak_c','oak_b','oak_a')),(-.4,112,40,58,OAK),(-.8,64,30,46,('oak_a','oak_d','oak_b'))]:
        for x in np.linspace(694,1866,n): x+=U(-9,9); h=hf(x); leafy(ch(*t),P(x,bend(x)-U(-.12,.75)*h,d),U(s0,s1)*(.78+h/125),tilt=.75,**kw)
    for x,y,s,a in[(632,716,60,.5),(1960,700,72,-.6),(676,772,58,2.5),(1888,776,62,-2.4),(586,752,50,1.7),(1982,768,50,-1.8)]: leafy(ch('oak_a','oak_b','oak_d'),P(x,y,-.75),s,a,.3,**kw)
    for x,y,s,t in[(630,722,118,-.07),(708,680,72,.10),(1922,718,132,.06),(1842,678,74,-.10),(1776,682,52,.12),(774,684,46,-.12)]: pump(P(x,y,-1.4),s,t)
    for x,y,s,a in[(822,681,31,2.5),(845,686,29,-2.4),(1722,682,31,-2.5),(1700,687,28,2.3),(1010,688,27,2.6),(1236,691,24,-2.5),(1470,689,26,2.4),(1580,687,27,-2.3),(1118,691,22,-2.7)]: nut(P(x,y,-1.35),s,a)
    for x in(900,1062,1180,1322,1400,1532,1640): berries(x,bend(x)-hf(x)*.55,-1.25)
if theme=='autumn_harvest' and PART=='fill':
    crisp((1,.93,.80),(1,.70,.35),(.85,.50,.25),1.05,.5,.55); backdrop((.62,.09,.0),(1,.48,.03),.9,.95); g=dict(trans=.5,rough=.3,glow=.22,var=.2)
    for x,y in scatter(150,13,FL,FR,FC-46,FC+46): leafy(ch('oak_b','oak_c','oak_a'),P(x,y,1.0),U(44,58),tilt=.7,**g)
    for x,y in scatter(105,20,FL,FR,FC-42,FC+42): leafy(ch('oak_a','oak_d','oak_b'),P(x,y,.3),U(42,58),tilt=.6,**g)
    for x,y in scatter(40,38,FL,FR,FC-28,FC+28): leafy(ch('oak_d','oak_a'),P(x,y,-.5),U(44,56),tilt=.45,**g)
    for i,(x,y) in enumerate(scatter(20,54,FL+20,FR-20,FC-18,FC+22)):
        if i%2: nut(P(x,y,-1.1),U(24,28),U(-2.8,2.8))
        else: berries(x,y,-1.0,6,4.6)
    b=Build()
    for x,y in scatter(120,9,FL,FR,FC-36,FC+36): b.ball(P(x,y,-1.2),U(.4,1.2)/100,6)
    b.done(gloss('spark',(1,.80,.40),.1,1,emit=1.2))
CLOSE(PART)
