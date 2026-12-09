# 校准 — tracers.  (iii) colour-jump streamline tracing at ~60 px/cm;  (v) bristle-track (striation) continuity tracing at ~242 px/cm.
import sys; sys.path.insert(0,'../校准'); from cal import *
def samp(A,x,y): return ndi.map_coordinates(A,[y,x],order=1,mode='nearest')
def orient(L,s_out):
    gx=ndi.sobel(L,1); gy=ndi.sobel(L,0); Jxx=ndi.gaussian_filter(gx*gx,s_out); Jxy=ndi.gaussian_filter(gx*gy,s_out); Jyy=ndi.gaussian_filter(gy*gy,s_out)
    return (0.5*np.arctan2(2*Jxy,Jxx-Jyy)+np.pi/2).astype(np.float32), (np.sqrt((Jxx-Jyy)**2+4*Jxy**2)/(Jxx+Jyy+1e-9)).astype(np.float32)
def seed_truth(B,idm,PXCM,win,xs,ys):
    """for seeds (px) on a bench: id of the stroke on top there and the length (cm) of the visible stretch of that stroke's centre line nearest the seed; laid length too"""
    x0,y0,x1,y1=win; H,W=idm.shape; ids=idm[np.clip(ys.astype(int),0,H-1),np.clip(xs.astype(int),0,W-1)]; vis=np.full(len(xs),np.nan); laid=np.full(len(xs),np.nan); cache={}
    S={s['id']:s for s in B['strokes']}
    for k,i in enumerate(ids):
        if i<0: continue
        if i not in cache:
            P=S[i]['P']; ix=np.floor((P[:,0]-x0)*PXCM).astype(int); iy=np.floor((P[:,1]-y0)*PXCM).astype(int); ins=(ix>=0)&(ix<W)&(iy>=0)&(iy<H); v=np.zeros(len(P),bool); v[ins]=idm[iy[ins],ix[ins]]==i
            v2=ndi.binary_closing(v,np.ones(7,bool)) if len(v)>7 else v; lab,n=ndi.label(v2); cache[i]=(P,lab,ins)
        P,lab,ins=cache[i]; j=int(np.argmin((P[:,0]-(xs[k]/PXCM+x0))**2+(P[:,1]-(ys[k]/PXCM+y0))**2)); l=lab[j]
        if l==0:
            nz=np.nonzero(lab)[0]
            if len(nz)==0: continue
            l=lab[nz[np.argmin(np.abs(nz-j))]]
        vis[k]=(lab==l).sum()*0.05; laid[k]=S[i]['L']
    return ids,vis,laid
# ---------------------------------------------------------------- (iii) colour-jump tracer
def prep_colour(RGB,PXCM):
    Lab=rgb2lab(RGB.astype(np.float32)/255)
    for c in range(3): Lab[...,c]=ndi.gaussian_filter(Lab[...,c],0.06*PXCM)
    th,coh=orient(Lab[...,0],0.15*PXCM); return Lab,th,coh
def across_T(Lab,th,PXCM,rng,N=20000,margin=1.0):
    H,W,_=Lab.shape; m=margin*PXCM; x0=rng.uniform(m,W-1-m,N); y0=rng.uniform(m,H-1-m,N); c0=np.stack([samp(Lab[...,c],x0,y0) for c in range(3)],-1); t0=samp(th,x0,y0)   # th sampled nearest-ish; fine for a statistic
    dA=np.arange(1,int(6*PXCM)+1); SA=np.zeros(len(dA))
    for sgn in (1,-1):
        for i,d in enumerate(dA[::2]):
            x=x0+sgn*d*(-np.sin(t0)); y=y0+sgn*d*np.cos(t0); ok=(x>=0)&(x<W)&(y>=0)&(y<H); cc=np.stack([samp(Lab[...,c],x,y) for c in range(3)],-1); SA[2*i]+=0.5*np.median(np.linalg.norm(cc-c0,axis=1)[ok])
    SA[1::2]=SA[::2][:len(SA[1::2])]; plateau=np.median(SA[dA>4*PXCM]); iw=int(np.argmax(SA>=plateau/2)); return float(SA[iw]),float(dA[iw]/PXCM),float(plateau)
def trace_colour(Lab,th,PXCM,xs,ys,T,ema_cm=0.4,persist_cm=0.15,maxcm=45.0):
    """follow the paint direction both ways from each seed; stop where the colour JUMPS away from the running colour (EMA over ema_cm) by more than T and stays away for persist_cm.
    Returns length cm, censored flag (ran off the image), and end points"""
    H,W,_=Lab.shape; N=len(xs); c2=np.cos(2*th); s2=np.sin(2*th); t0=0.5*np.arctan2(samp(s2,xs,ys),samp(c2,xs,ys)); col0=np.stack([samp(Lab[...,c],xs,ys) for c in range(3)],-1)
    a=1.0/(ema_cm*PXCM); pers=max(2,int(round(persist_cm*PXCM))); tot=np.zeros(N); cens=np.zeros(N,bool); ends=[]
    for sgn in (1,-1):
        x=xs.astype(np.float64).copy(); y=ys.astype(np.float64).copy(); vx=sgn*np.cos(t0); vy=sgn*np.sin(t0); ref=col0.copy(); alive=np.ones(N,bool); bad=np.zeros(N,int); good=np.zeros(N); ex=x.copy(); ey=y.copy()
        for d in range(1,int(maxcm*PXCM)+1):
            x=x+vx; y=y+vy; inside=(x>=0)&(x<W-1)&(y>=0)&(y<H-1); xx=np.clip(x,0,W-1); yy=np.clip(y,0,H-1)
            t=0.5*np.arctan2(samp(s2,xx,yy),samp(c2,xx,yy)); nx=np.cos(t); ny=np.sin(t); f=(nx*vx+ny*vy)<0; nx=np.where(f,-nx,nx); ny=np.where(f,-ny,ny); vx,vy=nx,ny
            c=np.stack([samp(Lab[...,k],xx,yy) for k in range(3)],-1); de=np.linalg.norm(c-ref,axis=1); jump=de>T
            ok=alive&~jump&inside; good[ok]=d; ex[ok]=x[ok]; ey[ok]=y[ok]; ref[ok]=(1-a)*ref[ok]+a*c[ok]; bad=np.where(jump,bad+1,0)
            out=alive&~inside; cens|=out; stop=alive&((bad>=pers)|~inside); alive&=~stop
            if not alive.any(): break
        tot+=good/PXCM; ends.append((ex,ey))
    return tot,cens,ends
# ---------------------------------------------------------------- (v) bristle-track continuity tracer
def prep_stri(RGB,PXCM):
    L=rgb2lab(RGB.astype(np.float32)/255)[...,0]; Ls=ndi.gaussian_filter(L,0.004*PXCM); hp=Ls-ndi.gaussian_filter(L,0.05*PXCM)      # keep ridges narrower than ~1 mm
    th,coh=orient(ndi.gaussian_filter(L,0.006*PXCM),0.06*PXCM); return hp.astype(np.float32),th,coh
def trace_stri(hp,th,PXCM,xs,ys,half_mm=1.0,step_mm=0.2,thr=0.35,gap_mm=1.2,maxcm=40.0,ema=0.2,shift_px=3):
    """template = the cross-profile of fine ridges at the seed (±half_mm across the paint direction).  March along; at each step correlate the local cross-profile with the template
    (allowing a small sideways shift, which also steers the path).  A stroke ends where the ridge pattern stops matching for gap_mm."""
    H,W=hp.shape; N=len(xs); c2=np.cos(2*th); s2=np.sin(2*th); t0=0.5*np.arctan2(samp(s2,xs,ys),samp(c2,xs,ys)); hw=int(round(half_mm/10*PXCM)); u=np.arange(-hw-shift_px,hw+shift_px+1,dtype=np.float64); M=2*hw+1
    st=step_mm/10*PXCM; al=np.array([-st/3,0,st/3]); gap=max(2,int(round(gap_mm/step_mm)))
    def prof(x,y,vx,vy):
        nx=-vy; ny=vx; P=np.zeros((N,len(u)),np.float32)
        for a_ in al: P+=samp(hp,(x+a_*vx)[:,None]+u[None,:]*nx[:,None],(y+a_*vy)[:,None]+u[None,:]*ny[:,None])
        return P/len(al)
    def norm(p): p=p-p.mean(1,keepdims=True); return p/(np.linalg.norm(p,axis=1,keepdims=True)+1e-6)
    tot=np.zeros(N); cens=np.zeros(N,bool); ends=[]; paths=[]
    for sgn in (1,-1):
        x=xs.astype(np.float64).copy(); y=ys.astype(np.float64).copy(); vx=sgn*np.cos(t0); vy=sgn*np.sin(t0); tem=norm(prof(x,y,vx,vy)[:,shift_px:shift_px+M]); alive=np.ones(N,bool); bad=np.zeros(N,int); good=np.zeros(N); ex=x.copy(); ey=y.copy(); px=[x.copy()]; py=[y.copy()]
        for d in range(1,int(maxcm*10/step_mm)+1):
            x=x+vx*st; y=y+vy*st; inside=(x>=2)&(x<W-3)&(y>=2)&(y<H-3); xx=np.clip(x,0,W-1); yy=np.clip(y,0,H-1)
            t=0.5*np.arctan2(samp(s2,xx,yy),samp(c2,xx,yy)); nx=np.cos(t); ny=np.sin(t); f=(nx*vx+ny*vy)<0; nx=np.where(f,-nx,nx); ny=np.where(f,-ny,ny)
            vx=0.5*vx+0.5*nx; vy=0.5*vy+0.5*ny; nn=np.hypot(vx,vy)+1e-9; vx/=nn; vy/=nn
            P=prof(xx,yy,vx,vy); best=np.full(N,-2.0); bs=np.zeros(N,int)
            for s in range(-shift_px,shift_px+1):
                q=norm(P[:,shift_px+s:shift_px+s+M]); c=(q*tem).sum(1); m=c>best; best[m]=c[m]; bs[m]=s
            match=best>thr; ok=alive&match&inside
            # steer: move the path sideways by the best shift (keeps it on the same bundle of bristle tracks)
            x=np.where(ok,x+bs*(-vy),x); y=np.where(ok,y+bs*vx,y)
            if ok.any():
                idx=np.nonzero(ok)[0]; q=norm(np.take_along_axis(P[idx],(shift_px+bs[idx])[:,None]+np.arange(M)[None,:],1)); tem[idx]=norm((1-ema)*tem[idx]+ema*q)
            good[ok]=d; ex[ok]=x[ok]; ey[ok]=y[ok]; bad=np.where(match,0,bad+1)
            out=alive&~inside; cens|=out; stop=alive&((bad>=gap)|~inside); alive&=~stop; px.append(np.where(alive|ok,x,np.nan)); py.append(np.where(alive|ok,y,np.nan))
            if not alive.any(): break
        tot+=good*step_mm/10; ends.append((ex,ey)); paths.append((np.array(px),np.array(py),good.copy()))
    return tot,cens,ends,paths
def wq(v,w,q):
    o=np.argsort(v); v=np.asarray(v)[o]; w=np.asarray(w)[o]; c=np.cumsum(w)/w.sum(); return [float(v[min(np.searchsorted(c,qq),len(v)-1)]) for qq in np.atleast_1d(q)]
def trace_stri2(hp,th,PXCM,xs,ys,half_mm=1.2,step_mm=0.2,lag_mm=1.0,thr=0.3,ndip=3,maxcm=40.0,shift_px=2,vsm=0.5):
    """bristle-track continuity, local version: a stroke continues while the cross-profile of fine ridges matches the cross-profile lag_mm behind it.
    A boundary shows as a dip of that match lasting about lag_mm; the stroke ends at the start of the first dip of ndip steps."""
    H,W=hp.shape; N=len(xs); c2=np.cos(2*th); s2=np.sin(2*th); t0=0.5*np.arctan2(samp(s2,xs,ys),samp(c2,xs,ys)); hw=int(round(half_mm/10*PXCM)); u=np.arange(-hw-shift_px,hw+shift_px+1,dtype=np.float64); M=2*hw+1
    st=step_mm/10*PXCM; al=np.array([-st/3,0,st/3]); K=max(1,int(round(lag_mm/step_mm)))
    def prof(x,y,vx,vy):
        nx=-vy; ny=vx; P=np.zeros((N,len(u)),np.float32)
        for a_ in al: P+=samp(hp,(x+a_*vx)[:,None]+u[None,:]*nx[:,None],(y+a_*vy)[:,None]+u[None,:]*ny[:,None])
        return P/len(al)
    def norm(p): p=p-p.mean(1,keepdims=True); return p/(np.linalg.norm(p,axis=1,keepdims=True)+1e-6)
    tot=np.zeros(N); cens=np.zeros(N,bool); ends=[]
    for sgn in (1,-1):
        x=xs.astype(np.float64).copy(); y=ys.astype(np.float64).copy(); vx=sgn*np.cos(t0); vy=sgn*np.sin(t0); buf=[norm(prof(x,y,vx,vy)[:,shift_px:shift_px+M])]*K; alive=np.ones(N,bool); bad=np.zeros(N,int); good=np.zeros(N); ex=x.copy(); ey=y.copy()
        for d in range(1,int(maxcm*10/step_mm)+1):
            x=x+vx*st; y=y+vy*st; inside=(x>=2)&(x<W-3)&(y>=2)&(y<H-3); xx=np.clip(x,0,W-1); yy=np.clip(y,0,H-1)
            t=0.5*np.arctan2(samp(s2,xx,yy),samp(c2,xx,yy)); nx=np.cos(t); ny=np.sin(t); f=(nx*vx+ny*vy)<0; nx=np.where(f,-nx,nx); ny=np.where(f,-ny,ny)
            vx=vsm*vx+(1-vsm)*nx; vy=vsm*vy+(1-vsm)*ny; nn=np.hypot(vx,vy)+1e-9; vx/=nn; vy/=nn
            P=prof(xx,yy,vx,vy); old=buf[0]; best=np.full(N,-2.0)
            for s in range(-shift_px,shift_px+1):
                c=(norm(P[:,shift_px+s:shift_px+s+M])*old).sum(1); best=np.maximum(best,c)
            buf=buf[1:]+[norm(P[:,shift_px:shift_px+M])]
            match=best>thr; bad=np.where(match,0,bad+1); ok=alive&inside&(bad==0); good[ok]=d; ex[ok]=x[ok]; ey[ok]=y[ok]
            out=alive&~inside; cens|=out; stop=alive&((bad>=ndip)|~inside); alive&=~stop
            if not alive.any(): break
        tot+=good*step_mm/10; ends.append((ex,ey))
    return tot,cens,ends,None
