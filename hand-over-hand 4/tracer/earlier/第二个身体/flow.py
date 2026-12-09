# Second, method-light measure of mark size, the same for any painting: follow the paint direction and ask how far the colour stays the same.
#   width  w* : stepping ACROSS the paint direction, the distance at which the colour change reaches half of its plateau
#   length    : from a random point, travel ALONG the paint direction (both ways) until the colour has changed by T,
#               where T = the change you see by stepping w* sideways (self-calibrated per painting, no stroke outlines needed)
# Run:  python3 -I flow.py <name> <image> <width_cm> <height_cm> <px_per_cm> [margin_cm]
import sys; sys.path.append('.')
import numpy as np, json
from PIL import Image
from scipy import ndimage as ndi
def rgb2lab(A):                                                    # same conversion as pipe.py
    a=np.where(A>0.04045,((A+0.055)/1.055)**2.4,A/12.92); M=np.array([[0.4124,0.3576,0.1805],[0.2126,0.7152,0.0722],[0.0193,0.1192,0.9505]],np.float32)
    X=a@M.T/np.array([0.9505,1,1.089],np.float32); f=np.where(X>0.008856,np.cbrt(X),7.787*X+16/116)
    return np.stack([116*f[...,1]-16,500*(f[...,0]-f[...,1]),200*(f[...,1]-f[...,2])],-1).astype(np.float32)
Image.MAX_IMAGE_PIXELS=None
name,img,wcm,hcm,PXCM=sys.argv[1],sys.argv[2],float(sys.argv[3]),float(sys.argv[4]),float(sys.argv[5]); margin=float(sys.argv[6]) if len(sys.argv)>6 else 1.0
im=Image.open(img).convert('RGB'); W=int(round(wcm*PXCM)); H=int(round(hcm*PXCM))
if im.size!=(W,H): im=im.resize((W,H),Image.LANCZOS)
Lab=rgb2lab(np.asarray(im).astype(np.float32)/255)
for c in range(3): Lab[...,c]=ndi.gaussian_filter(Lab[...,c],0.06*PXCM)            # 0.6 mm blur: canvas weave and bristle hairlines out, marks in
def orient(L,s_out):
    gx=ndi.sobel(L,1); gy=ndi.sobel(L,0); Jxx=ndi.gaussian_filter(gx*gx,s_out); Jxy=ndi.gaussian_filter(gx*gy,s_out); Jyy=ndi.gaussian_filter(gy*gy,s_out)
    return 0.5*np.arctan2(2*Jxy,Jxx-Jyy)+np.pi/2, np.sqrt((Jxx-Jyy)**2+4*Jxy**2)/(Jxx+Jyy+1e-9)
th,coh=orient(Lab[...,0],0.15*PXCM)                                                  # paint direction averaged over 1.5 mm
c2=np.cos(2*th).astype(np.float32); s2=np.sin(2*th).astype(np.float32)
rng=np.random.default_rng(1); N=40000; m=margin*PXCM
x0=rng.uniform(m,W-1-m,N); y0=rng.uniform(m,H-1-m,N)
def samp(A,x,y): return ndi.map_coordinates(A,[y,x],order=1,mode='nearest')
def col(x,y): return np.stack([samp(Lab[...,c],x,y) for c in range(3)],-1)
c0=col(x0,y0); t0=0.5*np.arctan2(samp(s2,x0,y0),samp(c2,x0,y0))
# ---- across: straight line perpendicular to the direction at the seed ----
dA=np.arange(1,int(6*PXCM)+1); SA=np.zeros(len(dA))
for sgn in (1,-1):
    for i,d in enumerate(dA):
        x=x0+sgn*d*(-np.sin(t0)); y=y0+sgn*d*np.cos(t0); ok=(x>=0)&(x<W)&(y>=0)&(y<H); SA[i]+=0.5*np.median(np.linalg.norm(col(x,y)-c0,axis=1)[ok])
plateau=np.median(SA[dA>4*PXCM]); half=plateau/2; iw=int(np.argmax(SA>=half)); wstar=dA[iw]/PXCM; T=SA[iw]
# ---- along: follow the direction field step by step, both ways ----
DMAX=int(60*PXCM); run=np.zeros(N); SL=np.zeros(DMAX); cntL=np.zeros(DMAX)
for sgn in (1,-1):
    x=x0.copy(); y=y0.copy(); vx=sgn*np.cos(t0); vy=sgn*np.sin(t0); alive=np.ones(N,bool); r=np.full(N,np.nan)
    for d in range(1,DMAX+1):
        x=x+vx; y=y+vy; inside=(x>=0)&(x<W)&(y>=0)&(y<H); xx=np.clip(x,0,W-1); yy=np.clip(y,0,H-1)
        t=0.5*np.arctan2(samp(s2,xx,yy),samp(c2,xx,yy)); nx=np.cos(t); ny=np.sin(t); flip=(nx*vx+ny*vy)<0; nx=np.where(flip,-nx,nx); ny=np.where(flip,-ny,ny); vx,vy=nx,ny
        de=np.linalg.norm(col(xx,yy)-c0,axis=1); ok=inside
        SL[d-1]+=np.nansum(np.where(ok,de,0)); cntL[d-1]+=ok.sum()
        stop=alive&((de>T)|~inside); r[stop]=d; alive&=~stop
        if not alive.any() and d>int(12*PXCM): break
    r[np.isnan(r)]=DMAX; run+=r/PXCM
SL=SL/np.maximum(cntL,1)
pc=lambda a,q=(10,25,50,75,90,99): [round(float(v),2) for v in np.percentile(a,q)]
bands=[('<=3 cm (finger travel)',0,3),('3-10 cm (wrist travel)',3,10),('10-30 cm (forearm, elbow)',10,30),('>30 cm (whole arm, shoulder)',30,1e9)]
out=dict(name=name,px_per_cm=PXCM,seeds=N,width_star_mm=round(wstar*10,1),threshold_dE=round(float(T),2),plateau_dE=round(float(plateau),2),
         run_length_cm_p10_25_50_75_90_99=pc(run),run_length_mean_cm=round(float(run.mean()),2),
         band_share_of_painted_area={nm:round(float(((run>a)&(run<=b)).mean()),3) for nm,a,b in bands},
         coherence_median=round(float(np.median(coh[::5,::5])),3),
         along_dE_at_cm={str(d):round(float(SL[min(int(d*PXCM)-1,len(SL)-1)]),2) for d in (0.5,1,2,3,5,10,20,30)},
         across_dE_at_cm={str(d):round(float(SA[min(int(d*PXCM)-1,len(SA)-1)]),2) for d in (0.2,0.5,1,2,3,5)})
json.dump(out,open(f'work/{name}_flow.json','w'),indent=1,ensure_ascii=False); np.savez(f'work/{name}_flow.npz',run=run,SA=SA,dA=dA/PXCM,SL=SL,x0=x0/PXCM,y0=y0/PXCM)
for k,v in out.items(): print(k,':',v)
