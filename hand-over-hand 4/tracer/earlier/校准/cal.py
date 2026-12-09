# 校准 — shared library.  Known-truth test canvases, stroke tracers, scoring.   Units: cm on the canvas unless a name says px.
import sys; sys.path.append('.')
import numpy as np, pickle, json, time
from PIL import Image
from scipy import ndimage as ndi
from scipy.special import erfinv as _erfinv
Image.MAX_IMAGE_PIXELS=None
HERE='../校准'
SN8='../星夜/work/starry_r8.png'      # Starry Night at 60.49 px/cm (read-only)
REF=60.48859934853421
def rgb2lab(A):
    a=np.where(A>0.04045,((A+0.055)/1.055)**2.4,A/12.92); M=np.array([[0.4124,0.3576,0.1805],[0.2126,0.7152,0.0722],[0.0193,0.1192,0.9505]],np.float32)
    X=a@M.T/np.array([0.9505,1,1.089],np.float32); f=np.where(X>0.008856,np.cbrt(X),7.787*X+16/116)
    return np.stack([116*f[...,1]-16,500*(f[...,0]-f[...,1]),200*(f[...,1]-f[...,2])],-1).astype(np.float32)

# ---------------------------------------------------------------- test canvases with KNOWN strokes
def make_field(rng,S):
    """smooth swirling direction field on an S x S cm canvas (a few vortices + a drift), like a painted sky"""
    nv=rng.integers(2,5); c=rng.uniform(-0.2*S,1.2*S,(nv,2)); sg=rng.choice([-1,1],nv); st=rng.uniform(0.5,1.5,nv); rad=rng.uniform(0.25*S,0.6*S,nv); drift=rng.uniform(0,2*np.pi)
    def th(x,y):
        vx=0.6*np.cos(drift)*np.ones_like(x,float); vy=0.6*np.sin(drift)*np.ones_like(x,float)
        for (cx,cy),s,a,r in zip(c,sg,st,rad):
            dx=x-cx; dy=y-cy; d2=dx*dx+dy*dy; w=a*np.exp(-d2/(2*r*r))/np.sqrt(d2+1.0); vx+=-s*dy*w; vy+=s*dx*w
        return np.arctan2(vy,vx)
    return th
def grow(th,x,y,L,ds=0.05,jit=0.0,rng=None):
    """centre line of length L through (x,y), following the field both ways"""
    def half(sgn,n):
        P=[]; px,py=x,y; a0=th(np.array(px),np.array(py))+(np.pi if sgn<0 else 0)+jit
        for _ in range(n):
            a=th(np.array(px),np.array(py))+jit
            if np.cos(a-a0)<0: a+=np.pi
            a0=a; px+=ds*np.cos(a); py+=ds*np.sin(a); P.append((px,py))
        return P
    n=max(1,int(round(L/ds/2))); A=half(-1,n)[::-1]; B=half(1,n); return np.array(A+[(x,y)]+B)
def layout(Lmed,cover,S=30.0,seed=0,sig=0.45):
    """stroke list.  Base layer: strokes packed side by side along the field until ~92% of the canvas is covered once (stroke lengths lognormal around Lmed,
    cut short where the lane is already taken).  cover>1: extra strokes (same length law, directions field +-25 deg) laid on top, (cover-1) canvas areas' worth."""
    rng=np.random.default_rng(seed); th=make_field(rng,S); g=0.1; n=int(S/g); occ=np.zeros((n,n),bool); strokes=[]; tries=0
    free=lambda: 1-occ.mean()
    while free()>0.08 and tries<60000:
        tries+=1; ys,xs=np.nonzero(~occ); k=rng.integers(len(ys)); x=(xs[k]+rng.random())*g; y=(ys[k]+rng.random())*g
        L=float(np.clip(Lmed*np.exp(sig*rng.normal()),0.4,60)); w=rng.uniform(0.3,0.6); P=grow(th,x,y,L)
        # walk outwards from the seed; stop a side when the lane is taken for 3 mm
        mid=len(P)//2
        def clear(i):
            xi,yi=P[i]; ix,iy=int(xi/g),int(yi/g)
            if not (0<=ix<n and 0<=iy<n): return 1    # off canvas: allowed, strokes may run off the edge
            return 0 if occ[iy,ix] else 1
        lo=mid; bad=0
        while lo>0:
            c=clear(lo-1); bad=0 if c else bad+1
            if bad>6: lo+=6; break
            lo-=1
        hi=mid; bad=0
        while hi<len(P)-1:
            c=clear(hi+1); bad=0 if c else bad+1
            if bad>6: hi-=6; break
            hi+=1
        P=P[max(lo,0):hi+1]
        if len(P)<8: 
            ix,iy=int(x/g),int(y/g); occ[iy,ix]=True; continue
        # occupy the band
        t=np.gradient(P,axis=0); t/=np.linalg.norm(t,axis=1)[:,None]+1e-9; nrm=np.c_[-t[:,1],t[:,0]]
        for o in np.arange(-w/2,w/2+1e-6,g/2):
            Q=P+nrm*o; ix=(Q[:,0]/g).astype(int); iy=(Q[:,1]/g).astype(int); ok=(ix>=0)&(ix<n)&(iy>=0)&(iy<n); occ[iy[ok],ix[ok]]=True
        strokes.append(dict(P=P,w=w,layer=0))
    area0=sum(s['w']*(len(s['P'])-1)*0.05 for s in strokes); extra=[]; a=0
    while a<(cover-1)*S*S:
        x,y=rng.uniform(0,S,2); L=float(np.clip(Lmed*np.exp(sig*rng.normal()),0.4,60)); w=rng.uniform(0.3,0.6); P=grow(th,x,y,L,jit=np.radians(rng.normal(0,25)))
        extra.append(dict(P=P,w=w,layer=1)); a+=w*L
    strokes+=extra
    for i,s in enumerate(strokes): s['id']=i; s['L']=float((len(s['P'])-1)*0.05); s['seed']=int(rng.integers(1<<30))
    return strokes,dict(S=S,Lmed=Lmed,cover=cover,seed=seed,base_free=float(free()),n_base=len(strokes)-len(extra),n_extra=len(extra))

_SN=None; _SNM=None
def sn_mean_colour(rng,x,y,r=1.0,origin=(28.0,12.0)):
    """mean colour of the 12/1 region found at a random spot within r cm of the matching place in Starry Night: stroke-to-stroke contrast then matches the painting's region-to-region contrast"""
    global _SNM
    if _SNM is None:
        A=np.asarray(Image.open(SN8).convert('RGB')).astype(np.float32); lab=np.load('../星夜/work/lab.npy'); idx=np.arange(lab.max()+1)
        _SNM=np.stack([ndi.mean(A[...,c],lab,idx)[lab] for c in range(3)],-1).astype(np.float32)
    H,W,_=_SNM.shape; a=rng.uniform(0,2*np.pi); rr=r*np.sqrt(rng.random()); px=int(np.clip((origin[0]+x+rr*np.cos(a))*REF,0,W-1)); py=int(np.clip((origin[1]+y+rr*np.sin(a))*REF,0,H-1)); return _SNM[py,px].copy()
def sn_colour(rng,x,y,origin=(28.0,12.0)):
    """colour of Starry Night at a random spot within 1.5 cm of the matching place (so neighbouring test strokes differ the way neighbouring paint does)"""
    global _SN
    if _SN is None: _SN=np.asarray(Image.open(SN8).convert('RGB')).astype(np.float32)
    H,W,_=_SN.shape; a=rng.uniform(0,2*np.pi); r=1.5*np.sqrt(rng.random()); px=int(np.clip((origin[0]+x+r*np.cos(a))*REF,3,W-4)); py=int(np.clip((origin[1]+y+r*np.sin(a))*REF,3,H-4))
    return np.median(_SN[py-2:py+3,px-2:px+3].reshape(-1,3),0)
CANVAS=np.array([196.,170.,122.])
def render(strokes,PXCM,win,minlam_px=2.5,two_tone=0.35,mess=0.0,K=None):
    K=K or dict(stri=1.9,tt=0.65,speck=0.07,ridge=14.0,lump=7.0,r1=0.8,r2=3.0)
    """paint the strokes in list order into the window win=(x0,y0,x1,y1) cm at PXCM px/cm.  Returns RGB uint8, id map (which stroke is on top; -1 bare canvas)"""
    x0,y0,x1,y1=win; W=int(round((x1-x0)*PXCM)); H=int(round((y1-y0)*PXCM)); rng0=np.random.default_rng(12345)
    img=np.empty((H,W,3),np.float32); img[:]=CANVAS; wv=ndi.gaussian_filter(rng0.normal(0,1,(H,W)),0.02*PXCM)*0  # weave added at the end
    idm=-np.ones((H,W),np.int32); pad=0.015
    for s in strokes:
        P=s['P']; w0=s['w']; L=s['L']
        if P[:,0].max()<x0-1 or P[:,0].min()>x1+1 or P[:,1].max()<y0-1 or P[:,1].min()>y1+1: continue
        rng=np.random.default_rng(s['seed']); mid=P[len(P)//2]
        if mess>0:
            c=sn_mean_colour(rng,*mid,r=K['r1']); c2=sn_mean_colour(rng,*mid,r=K['r2']) if rng.random()<K['tt'] else None
            nf=5; fs=rng.uniform(0.1,0.4,nf); fv=rng.uniform(0.02,0.06,nf)*rng.choice([-1,1],nf); fp=rng.uniform(0,2*np.pi,nf)           # elongated specks (bare canvas through thin paint)
            ls=rng.uniform(0.1,0.3,4); lv=rng.uniform(0.08,0.25,4)*rng.choice([-1,1],4); lp=rng.uniform(0,2*np.pi,4)                  # paint lumps
            spk=K['speck']*rng.uniform(0.3,2.0); tt2=rng.uniform(0.03,0.12,3); tp2=rng.uniform(0,2*np.pi,3); mixs=rng.uniform(0.3,0.9)
        else:
            c=sn_colour(rng,*mid); c2=sn_colour(rng,*mid) if rng.random()<two_tone else None
        nk=6; lam=rng.uniform(0.025,0.09,nk); lam=lam[lam*PXCM>=minlam_px] if (lam*PXCM>=minlam_px).any() else np.array([minlam_px/PXCM]); ph=rng.uniform(0,2*np.pi,len(lam)); amp=rng.uniform(0.5,1.0,len(lam)); amp*=rng.uniform(5,11)/np.sqrt((amp**2).sum())
        lam2=rng.uniform(0.12,0.3,3); ph2=rng.uniform(0,2*np.pi,3); dep=rng.uniform(0.05,0.30); rim=rng.uniform(-14,10); tb=rng.uniform(-0.15,0.15); tsl=rng.uniform(4,10); drift=rng.normal(0,7,3)
        rev=rng.random()<0.5; ds=0.05
        for i in range(len(P)-1):
            a=P[i]; b=P[i+1]; 
            if max(a[0],b[0])<x0-w0 or min(a[0],b[0])>x1+w0 or max(a[1],b[1])<y0-w0 or min(a[1],b[1])>y1+w0: continue
            t=(b-a)/ds; nrm=np.array([-t[1],t[0]]); si=i*ds; u=si/max(L,1e-6); u=1-u if rev else u; wl=w0*(1-0.22*u*u)
            bx0=int(np.floor((min(a[0],b[0])-wl/2-pad-x0)*PXCM)); bx1=int(np.ceil((max(a[0],b[0])+wl/2+pad-x0)*PXCM))+1; by0=int(np.floor((min(a[1],b[1])-wl/2-pad-y0)*PXCM)); by1=int(np.ceil((max(a[1],b[1])+wl/2+pad-y0)*PXCM))+1
            bx0=max(bx0,0); by0=max(by0,0); bx1=min(bx1,W); by1=min(by1,H)
            if bx1<=bx0 or by1<=by0: continue
            yy,xx=np.mgrid[by0:by1,bx0:bx1]; qx=(xx+0.5)/PXCM+x0-a[0]; qy=(yy+0.5)/PXCM+y0-a[1]; al=qx*t[0]+qy*t[1]; v=qx*nrm[0]+qy*nrm[1]
            first=i==0; last=i==len(P)-2
            m=(np.abs(v)<wl/2)&(al>=-pad)&(al<ds+pad)
            if first: m|=(al<0)&(al*al+v*v<(wl/2)**2)
            if last: m|=(al>=ds)&((al-ds)**2+v*v<(wl/2)**2)
            if not m.any(): continue
            vv=v[m]; uu=np.clip((si+al[m])/max(L,1e-6),0,1); uu=1-uu if rev else uu
            stri=sum(A*np.sin(2*np.pi*vv/l+p) for A,l,p in zip(amp,lam,ph)); slow=sum(np.sin(2*np.pi*vv/l+p) for l,p in zip(lam2,ph2))/3
            # dry end: each bristle lane runs out of paint at its own point near the end of the stroke
            keep=uu < (0.80+0.20*(0.5+0.5*np.sin(2*np.pi*vv/0.05+ph[0]+3*slow)))+ (0.25-dep)
            col=c[None,:]+ (drift[None,:]*(uu[:,None]-0.5)) + stri[:,None]*(0.7+0.8*uu[:,None]) + 6*slow[:,None]
            if c2 is not None:
                mix=1/(1+np.exp(-(vv/wl-tb)*tsl*2)); col=col*(1-mix[:,None]*0.7)+c2[None,:]*mix[:,None]*0.7
            edge=np.clip((np.abs(vv)-(wl/2-0.035))/0.035,0,1); col=col+rim*edge[:,None]
            ys,xs=yy[m],xx[m]
            if mess>0:
                ss=si+al[m]; col=col+stri[:,None]*(K['stri']-1)*mess
                sharp=np.clip(stri/(np.abs(amp).sum()+1e-9),-1,1)**3; col=col+K['ridge']*4*sharp[:,None]*mess                           # light and shadow on the bristle ridges
                lump=sum(np.sin(2*np.pi*ss/a_+2*np.pi*vv/b_+p_) for a_,b_,p_ in zip(ls,lv,lp))/2; col=col+K['lump']*lump[:,None]*mess
                if c2 is not None:
                    band=sum(np.sin(2*np.pi*vv/l+p+ss*3) for l,p in zip(tt2,tp2))/3; mix2=np.clip(0.5+1.5*band,0,1)*mixs; col=col*(1-mix2[:,None])+(c2[None,:]+stri[:,None])*mix2[:,None]
                f=sum(np.sin(2*np.pi*ss/a_+2*np.pi*vv/b_+p_) for a_,b_,p_ in zip(fs,fv,fp))/np.sqrt(nf/2)
                q=np.clip(spk*(0.5+uu)*mess,1e-4,0.45); zthr=np.sqrt(2)*_erfinv(1-2*q); hole=f>zthr; col[hole]=CANVAS[None,:]+np.random.default_rng(int(si*1000)%99991).normal(0,6,(int(hole.sum()),1))
            ys,xs=ys[keep],xs[keep]; img[ys,xs]=col[keep]; idm[ys,xs]=s['id']
    weave=ndi.gaussian_filter(np.random.default_rng(7).normal(0,1,(H,W)).astype(np.float32),max(0.6,0.004*PXCM)); weave/=weave.std()+1e-9
    bare=idm<0; img[bare]+=weave[bare][:,None]*9; img[~bare]+=weave[~bare][:,None]*2.0
    img=ndi.gaussian_filter(img,(0.55,0.55,0)); return np.clip(img,0,255).astype(np.uint8),idm
def truth(strokes,idm,PXCM,win):
    """per stroke: laid length, visible share of its area, longest visible stretch of its centre line (cm), total visible centre line"""
    x0,y0,x1,y1=win; H,W=idm.shape; out=[]
    for s in strokes:
        P=s['P']; ix=np.floor((P[:,0]-x0)*PXCM).astype(int); iy=np.floor((P[:,1]-y0)*PXCM).astype(int); ins=(ix>=0)&(ix<W)&(iy>=0)&(iy<H)
        vis=np.zeros(len(P),bool); vis[ins]=idm[iy[ins],ix[ins]]==s['id']
        # tolerate gaps of <=1.5 mm (dry streaks)
        v2=ndi.binary_closing(vis,np.ones(7,bool)) if len(vis)>7 else vis
        lab,n=ndi.label(v2); runs=ndi.sum(np.ones(len(v2)),lab,np.arange(1,n+1))*0.05 if n else np.array([0.])
        out.append(dict(id=s['id'],L=s['L'],w=s['w'],layer=s['layer'],inside=float(ins.mean()),vis_len=float(v2.sum()*0.05),vis_max=float(np.max(runs)),n_pieces=int(n),pieces=[float(r) for r in np.atleast_1d(runs)]))
    return out
