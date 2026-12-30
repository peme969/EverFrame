"""Writes the two layers per season that draw.py uses: python3 layers.py <repo>"""
import sys; from compose2 import *
OUT=sys.argv[1]
for season,t in(('spring','spring_blossom'),('summer','summer_sunflower'),('autumn','autumn_harvest')):
    img=sky(t)
    for p,a,b,g in(('far',.60,1.6,.85),('mid',1,.4,1),('near',.80,8,.9)):
        q=load(t,p)
        if q is not None: over(img,q,a,b,g)
    img*=1-.38*np.exp(-(np.abs(X-1280)/760)**2.4-(np.abs(Y-735)/300)**2.4)[...,None]; np.clip(img,0,255,out=img); full=img.copy()
    bar2(img,t,None); through=bar2(full,t,1.); grain=np.random.default_rng(0).uniform(-.9,.9,(H,W,1)); out=lambda q:np.clip(q+grain,0,255).round().astype(np.uint8)
    d=f'{OUT}/assets/{season}'; os.makedirs(d,exist_ok=True)
    Image.fromarray(out(img)).save(f'{d}/scene.webp',quality=100,method=6)
    Image.fromarray(np.dstack([out(full)[BY0:BY1,BX0:BX1],through])).save(f'{d}/full.webp',quality=98,method=6,exact=True)
    print(season,[os.path.getsize(f'{d}/{n}.webp') for n in('scene','full')])
