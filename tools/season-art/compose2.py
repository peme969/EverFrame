"""The detailed spring and summer banners: same skies as compose.py, new bar at double resolution."""
import sys, os
from datetime import datetime, date
import compose as C
from compose import *
K=2; BX0,BY0,BX1,BY1=560,560,2000,830; h2,w2=(BY1-BY0)*K,(BX1-BX0)*K
yy,xx=np.mgrid[0:h2,0:w2].astype(np.float32); xx=xx/K+BX0+.25; yy=yy/K+BY0+.25
def cap(x0,x1,r): return np.hypot(xx-np.clip(xx,x0+r,x1-r),yy-CY)-r
def ss(a,b,v): t=np.clip((v-a)/(b-a),0,1); return t*t*(3-2*t)
def line(d,c,w): return np.exp(-((d-c)/w)**2)
P2={ # rim light, glow, brightest edge
 'spring_blossom':('ffd9e8','ff5f9c','fff0f6'),'spring_meadow':('e2ffd0','86e03a','f6ffe6'),'summer_sunflower':('ffe9bd','ffb21a','fff8dc'),'summer_ocean':('cdf6ff','1fc4e8','ecfdff'),'autumn_harvest':('e4d9f7','ff8a2a','fff1dc')}
def bar2(img,t,frac):
    rim,glow,hot=[c(v) for v in P2[t]]; on=frac is not None; tip=L+max(round((R-L)*min(frac,1)),76) if on else L-400
    a=np.asarray(Image.fromarray(img[BY0:BY1,BX0:BX1].clip(0,255).astype(np.uint8)).resize((w2,h2),Image.BICUBIC)).astype(np.float32)
    di=cap(L,R,38.5); do=cap(L-8,R+8,46.5); df=cap(L,tip,38.5) if on else np.full_like(di,30.); u=(yy-CY)/38.5; I=lambda m:m[...,None]
    a*=1-.45*I(np.exp(-np.clip(do,0,None)/9)*(do>0))                                    # contact shadow around the tube
    lit=G(np.clip(.5-df,0,1),(26*K/2,30*K/2)); a+=glow*I(lit)*.40*I(do>-.5)              # light from the filling
    # empty glass: dark, see-through, brighter toward the bottom, with a soft window reflection
    ins=np.clip(.5-di*K,0,1); g=a*.30+rim*I(.035+.22*ss(-.1,1,u)**2+.10*line(di,-1.5,2.2)); g+=rim*I(.16*ss(-.80,-.62,u)*ss(-.36,-.50,u)*(.55+.45*np.sin(xx/170+1)**2)); g+=glow*I(.50*np.exp(-np.clip(xx-tip,0,None)/34)*ss(1.05,.2,np.abs(u)))
    a=a*(1-I(ins))+g*I(ins)
    # filling, shaded like a round body
    f=np.asarray(Image.open(f'pass2/{t}_fill.png').convert('RGB')).astype(np.float32); F=np.zeros_like(a); fx,fy=(680-BX0)*K,(694-BY0)*K; F[fy:fy+f.shape[0],fx:fx+f.shape[1]]=f
    F=F*I(1.10-.50*np.abs(u)**3.2-.10*u); F*=1-.42*I(np.exp(df/7)); F+=glow*I(.10*np.exp(-((u-.55)/.4)**2))
    F+=(255-F)*I(.42*ss(-.86,-.74,u)*ss(-.40,-.62,u)*ss(0,-9,df+4))*.75                        # long highlight on top
    F+=(255-F)*I(.20*line(u,.80,.055)*ss(0,-10,df+3)); F+=(hot-F)*I(.85*line(df,-1.4,1.25)*(.45+.55*ss(-1,1,u)))+0
    m=np.clip(.5-df*K,0,1); a=a*(1-I(m))+F*I(m); a+=(hot)*I(.55*line(df,1.,2.2)*(xx>tip-40)*ins)
    # the tube's wall: a thick clear rim with two sharp reflections
    wall=np.clip(.5-do*K,0,1)*np.clip(.5+di*K,0,1); near=ss(tip+40,tip-40,xx)*on; body=a*.35+(rim*(1-.5*I(near))+glow*.5*I(near))*I(.20+.30*ss(-1,1.1,u))
    body+=255*I(.85*line(do,-2.0,.85)*(.25+.75*ss(-.2,1,u))+.40*line(do,-2.2,1.)*ss(-.4,-1.05,u)+.45*line(di,1.3,.75)*(.3+.7*ss(.2,1,u))); body*=1-.45*I(line(do,-5.2,1.1))
    ang=np.arctan2(yy-CY,xx-np.clip(xx,L+38.5,R-38.5)); arc=line(np.abs(np.abs(ang)-2.45),0,.22)*(xx<L+38)+line(np.abs(np.abs(ang)-.75),0,.22)*(xx>R-38); body+=255*I(.55*arc*line(do,-3.6,1.6))
    a=a*(1-I(wall))+body*I(wall)
    a+=(255-a)*I(.50*line(ang,-2.35,.30)*line(di,-9,2.2)*(xx<L+38)+.40*line(ang,.80,.32)*line(di,-8,2.0)*(xx>R-38))
    # what lies on top, with a tight and a soft shadow
    q=np.asarray(Image.open(f'pass2/{t}_top.png')).astype(np.float32); al=q[...,3]/255; s1=G(np.roll(al,(5*K,2*K),(0,1)),2.2*K); s2=G(np.roll(al,11*K,0),7*K); a*=1-I(np.clip(.62*s1+.35*s2,0,.85))
    a=a*(1-I(al))+q[...,:3]*I(al)
    through=(1-al)*(1-np.clip(.62*s1+.35*s2,0,.85))   # how much of the bar shows past the topping
    a=np.clip(a,0,255); o=np.asarray(Image.fromarray(a.astype(np.uint8)).resize((BX1-BX0,BY1-BY0),Image.LANCZOS)).astype(np.float32)
    o+=(o-G(o,(.9,.9,0)))*.45                                                              # crisp after scaling down
    e=np.clip(np.minimum.reduce([X[BY0:BY1,BX0:BX1]-BX0,BX1-1-X[BY0:BY1,BX0:BX1],Y[BY0:BY1,BX0:BX1]-BY0,BY1-1-Y[BY0:BY1,BX0:BX1]])/12,0,1)[...,None]
    img[BY0:BY1,BX0:BX1]=img[BY0:BY1,BX0:BX1]*(1-e)+o*e
    return np.asarray(Image.fromarray((through*255).astype(np.uint8)).resize((BX1-BX0,BY1-BY0),Image.LANCZOS))
def render(t,subs=312,goal=500,change=4):
    img=sky(t)
    for p,a,b,g in(('far',.60,1.6,.85),('mid',1,.4,1),('near',.80,8,.9)):
        q=load(t,p)
        if q is not None: over(img,q,a,b,g)
    img*=1-.38*np.exp(-(np.abs(X-1280)/760)**2.4-(np.abs(Y-735)/300)**2.4)[...,None]; np.clip(img,0,255,out=img); bar2(img,t,subs/goal)
    img+=np.random.default_rng(0).uniform(-.9,.9,(H,W,1)); out=Image.fromarray(np.clip(img,0,255).round().astype(np.uint8)); d=ImageDraw.Draw(out)
    bd=Image.open(draw.ASSETS/'badge.png').convert('RGBA'); out.paste(bd,(draw.TEXT_RIGHT-bd.width,803),bd)
    when=datetime(*WHEN[t]); before=date.fromordinal(when.toordinal()-1); room=1176-draw._draw_change(d,change,before,when)-50
    for y,s,fn,z,col,w in((626,f'{subs:,} / {goal:,}','DejaVuSerif.ttf',132,(250,250,252),room),(840,f'SUBSCRIBERS  ·  {subs/goal*100:.1f}%','Lato-Medium.ttf',37,(244,242,244),660),(888,f'{draw.HANDLE}  ·  UPDATED DAILY  ·  '+f'{when:%b} {when.day}, {when.year}'.upper(),'Lato-Medium.ttf',30,SUBTLE[t],660)):
        d.text((692,y),s,font=draw._font(d,s,fn,z,w),fill=col,anchor='ls')
    return out
if __name__=='__main__':
    for t in(sys.argv[1:] or P2): render(t).save(f'out/{t}.png'); print(t,flush=True)
