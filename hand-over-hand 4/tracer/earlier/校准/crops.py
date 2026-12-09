# six crops: left = the 12/1 regions (old), right = colour-continuity traces from random points (new, k=0.5), coloured by length
import sys; sys.path.insert(0,'../校准'); from tr import *
import warnings; warnings.simplefilter('ignore')
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
RGB=np.asarray(Image.open(SN8).convert('RGB')); H,W,_=RGB.shape; lab=np.load('../星夜/work/lab.npy'); Lab,th,coh=prep_colour(RGB,REF); C=pickle.load(open('work/sn_colour.pkl','rb')); T=C['T']
def paths(xs,ys,T,maxcm=45.0):
    N=len(xs); c2=np.cos(2*th); s2=np.sin(2*th); t0=0.5*np.arctan2(samp(s2,xs,ys),samp(c2,xs,ys)); col0=np.stack([samp(Lab[...,c],xs,ys) for c in range(3)],-1); a=1.0/(0.4*REF); pers=int(round(0.15*REF)); out=[[] for _ in range(N)]; tot=np.zeros(N)
    for sgn in (1,-1):
        x=xs.astype(float).copy(); y=ys.astype(float).copy(); vx=sgn*np.cos(t0); vy=sgn*np.sin(t0); ref=col0.copy(); alive=np.ones(N,bool); bad=np.zeros(N,int); good=np.zeros(N,int); X=[x.copy()]; Y=[y.copy()]
        for d in range(1,int(maxcm*REF)+1):
            x=x+vx; y=y+vy; inside=(x>=0)&(x<W-1)&(y>=0)&(y<H-1); xx=np.clip(x,0,W-1); yy=np.clip(y,0,H-1)
            t=0.5*np.arctan2(samp(s2,xx,yy),samp(c2,xx,yy)); nx=np.cos(t); ny=np.sin(t); f=(nx*vx+ny*vy)<0; nx=np.where(f,-nx,nx); ny=np.where(f,-ny,ny); vx,vy=nx,ny
            c=np.stack([samp(Lab[...,k],xx,yy) for k in range(3)],-1); jump=np.linalg.norm(c-ref,axis=1)>0.5*T; ok=alive&~jump&inside; good[ok]=d; ref[ok]=(1-a)*ref[ok]+a*c[ok]; bad=np.where(jump,bad+1,0); alive&=~((bad>=pers)|~inside); X.append(x.copy()); Y.append(y.copy())
            if not alive.any(): break
        X=np.array(X); Y=np.array(Y)
        for i in range(N):
            p=np.c_[X[:good[i]+1,i],Y[:good[i]+1,i]]; out[i].append(p[::-1] if sgn==1 else p)
        tot+=good/REF
    return [np.vstack([o[0],o[1]]) for o in out],tot
WIN=[('large swirl',40,19,12,8),('left sky and star',20,29,12,8),('moon',76,3,12,8),('hills',57,44,12,8),('cypress and sky',12,36,12,8),('upper-left sky',4,4,12,8)]
fig,ax=plt.subplots(6,2,figsize=(18,36),dpi=100); rng=np.random.default_rng(2); stats=[]
for r,(nm,x0,y0,w,h) in enumerate(WIN):
    X0,Y0,X1,Y1=[int(v*REF) for v in (x0,y0,x0+w,y0+h)]; im=RGB[Y0:Y1,X0:X1]; lb=lab[Y0:Y1,X0:X1]; edge=np.zeros(lb.shape,bool); edge[:,1:]|=lb[:,1:]!=lb[:,:-1]; edge[1:]|=lb[1:]!=lb[:-1]; edge=ndi.binary_dilation(edge,iterations=1)
    old=im.copy(); old[edge]=(255,255,255); ax[r,0].imshow(old,extent=(x0,x0+w,y0+h,y0)); ax[r,0].set_title(f'{nm} — OLD: {len(np.unique(lb))} pieces',fontsize=22,loc='left')
    n=260; xs=rng.uniform(X0,X1,n); ys=rng.uniform(Y0,Y1,n); P,Lg=paths(xs,ys,T); ax[r,1].imshow((im*0.55).astype(np.uint8),extent=(x0,x0+w,y0+h,y0))
    for lo,hi,colr,lw in ((0,3,'#ffffff',1.2),(3,10,'#ffd84a',2.2),(10,1e9,'#ff3b30',3.2)):
        segs=[p/REF for p,l in zip(P,Lg) if lo<l<=hi and len(p)>1]; ax[r,1].add_collection(LineCollection(segs,colors=colr,linewidths=lw,alpha=0.9))
    ax[r,1].set_xlim(x0,x0+w); ax[r,1].set_ylim(y0+h,y0); ax[r,1].set_title('NEW: white ≤3 cm · yellow 3–10 · red >10 cm',fontsize=22,loc='left')
    for a_ in ax[r]: a_.set_xticks(np.arange(x0,x0+w+1,2)); a_.set_yticks(np.arange(y0,y0+h+1,2)); a_.tick_params(labelsize=13)
    stats.append(dict(name=nm,win_cm=[x0,y0,w,h],old_regions=int(len(np.unique(lb))),new_median=float(np.median(Lg)),new_share_gt10=float((Lg>10).mean())))
fig.suptitle('Six places on The Starry Night, 12 × 8 cm each (axes: cm on the canvas)\nLEFT the old pieces.  RIGHT how far the same paint colour runs on, from 260 random points.',fontsize=24,y=0.997); plt.tight_layout(rect=(0,0,1,0.985)); fig.savefig('out/crops_old_vs_new.jpg',dpi=100,pil_kwargs=dict(quality=86)); json.dump(stats,open('out/crops_stats.json','w'),indent=1); print(stats)
