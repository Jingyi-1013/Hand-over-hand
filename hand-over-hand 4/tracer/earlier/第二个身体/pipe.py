# Same stroke measurement for any painting, at a stated resolution (px per cm).
# It is a port of yesterday's Starry Night chain (../星夜/seg.py -> seg3.py -> geo.py, ../笔触/analyze.py -> body.py), with ONE change:
# every constant that was written in pixels there (for 60.49 px/cm) is scaled by k = PXCM/60.49 here, so the physical size of every
# smoothing step is the same at any resolution.  Run with:  python3 -I pipe.py <name> <image> <width_cm> <height_cm> <px_per_cm> <cap_cm2> [cap2 ...]
import sys; sys.path.append('.')
import numpy as np, json, time, pickle
from PIL import Image
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
Image.MAX_IMAGE_PIXELS=None
REF=60.48859934853421

def rgb2lab(A):
    a=np.where(A>0.04045,((A+0.055)/1.055)**2.4,A/12.92); M=np.array([[0.4124,0.3576,0.1805],[0.2126,0.7152,0.0722],[0.0193,0.1192,0.9505]],np.float32)
    X=a@M.T/np.array([0.9505,1,1.089],np.float32); f=np.where(X>0.008856,np.cbrt(X),7.787*X+16/116)
    return np.stack([116*f[...,1]-16,500*(f[...,0]-f[...,1]),200*(f[...,1]-f[...,2])],-1).astype(np.float32)
def orient(L,s_in,s_out):
    gx=ndi.sobel(ndi.gaussian_filter(L,s_in),1); gy=ndi.sobel(ndi.gaussian_filter(L,s_in),0)
    Jxx=ndi.gaussian_filter(gx*gx,s_out); Jxy=ndi.gaussian_filter(gx*gy,s_out); Jyy=ndi.gaussian_filter(gy*gy,s_out)
    th=0.5*np.arctan2(2*Jxy,Jxx-Jyy)+np.pi/2; return th
def smooth_along(Lab,th,half):
    H,W,_=Lab.shape; yy,xx=np.mgrid[0:H,0:W].astype(np.float32); dx=np.cos(th).astype(np.float32); dy=np.sin(th).astype(np.float32); out=np.zeros_like(Lab); n=0
    for k in range(-half,half+1):
        w=np.exp(-0.5*(k/(half/2))**2); cy=yy+dy*k; cx=xx+dx*k
        for c in range(3): out[...,c]+=w*ndi.map_coordinates(Lab[...,c],[cy,cx],order=1,mode='nearest')
        n+=w
    return out/n

def prep(img,wcm,hcm,PXCM,tag):
    t=time.time(); im=Image.open(img).convert('RGB'); W=int(round(wcm*PXCM)); H=int(round(hcm*PXCM))
    if im.size!=(W,H): im=im.resize((W,H),Image.LANCZOS)
    RGB=np.asarray(im); A=RGB.astype(np.float32)/255; k=PXCM/REF; print(tag,'work image',W,H,'px/cm %.2f'%PXCM,'k %.3f'%k,flush=True)
    Lab=rgb2lab(A); ms=int(round(3*k)); ms=ms if ms%2==1 else ms+1
    if ms>=3:
        for c in range(3): Lab[...,c]=ndi.median_filter(Lab[...,c],size=ms)
    th=orient(Lab[...,0],1.0*k,PXCM*0.12); S=smooth_along(Lab,th,max(2,int(PXCM*0.25))); th=orient(S[...,0],1.5*k,PXCM*0.15)
    g=np.zeros((H,W),np.float32)
    for c in range(3):
        s=ndi.gaussian_filter(S[...,c],1.0*k); g+=ndi.sobel(s,0)**2+ndi.sobel(s,1)**2
    g=np.sqrt(g)*k                                                     # sobel is a per-pixel difference (slope/PXCM): multiply by k so an edge of a given physical sharpness scores as it did at 60.49 px/cm
    Ls=ndi.gaussian_filter(S[...,0],PXCM*0.04); hxx=ndi.sobel(ndi.sobel(Ls,1),1); hyy=ndi.sobel(ndi.sobel(Ls,0),0); hxy=ndi.sobel(ndi.sobel(Ls,1),0)
    rid=(np.abs((hxx+hyy)/2)+np.sqrt(((hxx-hyy)/2)**2+hxy**2))*k**2
    print(tag,'prepared',round(time.time()-t),'s; edge pct',np.round(np.percentile(g[::7,::7],[50,90,99]),2),'ridge pct',np.round(np.percentile(rid[::7,::7],[50,90,99]),2),flush=True)
    return RGB,S,g,rid.astype(np.float32),th.astype(np.float32)

def segment(S,g,rid,th,PXCM,cap_cm2,SM=3.5,TE=2.1,TS=0.55,CE=1.6,CS=0.4):    # the values of the 12/1 run: `seg3.py 3.5 2.1 0.55 1.6 0.4` (STATE.md)
    t=time.time(); k=PXCM/REF; g0=g+rid; H,W=g0.shape
    lev=ndi.gaussian_filter(g0,PXCM*0.75)+2.0; g=g0/lev
    m1=np.stack([ndi.gaussian_filter(S[...,c],PXCM*0.75) for c in range(3)],-1); cs=np.sqrt(sum(ndi.gaussian_filter((S[...,c]-m1[...,c])**2,PXCM*0.75) for c in range(3)))+1.0
    gs=ndi.gaussian_filter(g,SM*k).astype(np.float64)+np.random.default_rng(0).random((H,W))*1e-7
    P=np.pad(gs,1,constant_values=np.inf); best=np.full((H,W),np.inf); tgt=np.arange(H*W).reshape(H,W)
    for oy in (-1,0,1):
        for ox in (-1,0,1):
            v=P[1+oy:1+oy+H,1+ox:1+ox+W]; m=v<best; best[m]=v[m]; yy,xx=np.nonzero(m); tgt[m]=(yy+oy)*W+(xx+ox)
    tgt=tgt.ravel()
    for _ in range(60):
        t2=tgt[tgt]
        if np.array_equal(t2,tgt): break
        tgt=t2
    u0,lab=np.unique(tgt,return_inverse=True); n0=len(u0); lab=(lab+1).reshape(H,W).astype(np.int32)
    idx=np.arange(1,n0+1); N=np.zeros(n0+1); C=np.zeros((n0+1,3)); N[1:]=ndi.sum(np.ones((H,W),np.float32),lab,idx)
    for c in range(3): C[1:,c]=ndi.sum(S[...,c],lab,idx)
    CSm=np.zeros(n0+1); CSm[1:]=ndi.mean(cs,lab,idx)
    c2=np.cos(2*th); s2=np.sin(2*th); K=[];V=[];X=[];Y=[];C2=[];S2=[]
    for A_,B_,GA,GB,sl in ((lab[:,:-1],lab[:,1:],g[:,:-1],g[:,1:],(slice(None),slice(None,-1))),(lab[:-1],lab[1:],g[:-1],g[1:],(slice(None,-1),slice(None)))):
        m=A_!=B_; lo=np.minimum(A_[m],B_[m]).astype(np.int64); hi=np.maximum(A_[m],B_[m]).astype(np.int64); K.append(lo*(n0+1)+hi); V.append(np.maximum(GA[m],GB[m])); yy,xx=np.nonzero(m); X.append(xx.astype(np.float64)); Y.append(yy.astype(np.float64)); C2.append(c2[sl][m]); S2.append(s2[sl][m])
    K=np.concatenate(K); V=np.concatenate(V); X=np.concatenate(X); Y=np.concatenate(Y); C2=np.concatenate(C2); S2=np.concatenate(S2); u,inv=np.unique(K,return_inverse=True); cnt=np.bincount(inv); pg=np.bincount(inv,V)/cnt; pa=u//(n0+1); pb=u%(n0+1)
    mx=np.bincount(inv,X)/cnt; my=np.bincount(inv,Y)/cnt; vxx=np.bincount(inv,X*X)/cnt-mx*mx; vyy=np.bincount(inv,Y*Y)/cnt-my*my; vxy=np.bincount(inv,X*Y)/cnt-mx*my
    phi=0.5*np.arctan2(2*vxy,vxx-vyy); tht=0.5*np.arctan2(np.bincount(inv,S2),np.bincount(inv,C2)); pal=np.sin(phi-tht)**2
    pal=np.where(cnt<max(3,int(round(6*k))),0.5,pal)
    thr=TS+(TE-TS)*pal**2; cth=CS+(CE-CS)*pal**2; score=pg/thr; par=np.arange(n0+1)
    def find(x):
        while par[x]!=x: par[x]=par[par[x]]; x=par[x]
        return x
    nm=0; cap=cap_cm2*PXCM**2
    for i in np.argsort(score):
        if score[i]>1: break
        a_=find(pa[i]); b_=find(pb[i])
        if a_==b_: continue
        d=np.linalg.norm(C[a_]/N[a_]-C[b_]/N[b_])/((CSm[a_]+CSm[b_])/2)
        if d<cth[i] and N[a_]+N[b_]<cap: par[b_]=a_; C[a_]+=C[b_]; CSm[a_]=(CSm[a_]*N[a_]+CSm[b_]*N[b_])/(N[a_]+N[b_]); N[a_]+=N[b_]; nm+=1
    root=np.array([find(i) for i in range(n0+1)]); u2,new=np.unique(root,return_inverse=True); lab2=new[lab].astype(np.int32)
    print('  basins',n0,'merged',nm,'regions',lab2.max(),round(time.time()-t),'s',flush=True); return lab2

def geod(mask):
    h,w=mask.shape; idx=-np.ones((h,w),np.int64); ys,xs=np.nonzero(mask); idx[ys,xs]=np.arange(len(ys)); R=[];Cc=[];D=[]
    for dy,dx,d in ((0,1,1.0),(1,0,1.0),(1,1,1.4142),(1,-1,1.4142)):
        a=idx[max(0,-dy):h-max(0,dy), max(0,-dx):w-max(0,dx)]; b=idx[max(0,dy):h, max(0,dx):w] if dx>=0 else idx[dy:h,0:w+dx]
        if dx<0: a=idx[0:h-dy,-dx:w]
        m=(a>=0)&(b>=0); R.append(a[m]); Cc.append(b[m]); D.append(np.full(m.sum(),d))
    G=coo_matrix((np.concatenate(D),(np.concatenate(R),np.concatenate(Cc))),shape=(len(ys),len(ys))).tocsr(); return G,ys,xs
def resample(p,step=0.08):
    p=np.asarray(p,float); seg=np.hypot(*np.diff(p,axis=0).T); c=np.r_[0,np.cumsum(seg)]; L=c[-1]
    if L<1e-6: return p[:1].repeat(2,0),0.
    m=max(2,int(np.ceil(L/step))+1); u=np.linspace(0,L,m); return np.c_[np.interp(u,c,p[:,0]),np.interp(u,c,p[:,1])],L
def circle(p):
    x,y=p[:,0],p[:,1]; A=np.c_[2*x,2*y,np.ones(len(x))]; b=x*x+y*y
    try: (cx,cy,c),*_=np.linalg.lstsq(A,b,rcond=None)
    except Exception: return np.nan,np.nan,np.inf,np.inf
    r=np.sqrt(max(c+cx*cx+cy*cy,0)); res=np.sqrt(np.mean((np.hypot(x-cx,y-cy)-r)**2)); return cx,cy,r,res

def geometry(lab,RGB,PXCM):
    t=time.time(); sl=ndi.find_objects(lab); BIN=0.15*PXCM; sub=2 if PXCM>=45 else 1; rec=[]; H,W=lab.shape; K_map=-np.ones((H,W),np.int32)
    for k,s in enumerate(sl):
        if s is None: continue
        m=lab[s]==k+1; a=int(m.sum())
        if a<0.02*PXCM**2: continue
        m2=m[::sub,::sub]
        if m2.sum()<6: continue
        G,ys,xs=geod(m2); c=np.argmin((ys-ys.mean())**2+(xs-xs.mean())**2)
        d0=dijkstra(G,directed=False,indices=c); d0[~np.isfinite(d0)]=-1; A=int(np.argmax(d0)); dA=dijkstra(G,directed=False,indices=A); fin=np.isfinite(dA); dA[~fin]=0; B=int(np.argmax(dA)); L2=dA[B]
        nb=max(2,int(round(L2*sub/BIN))); bi=np.minimum((dA/(L2+1e-9)*nb).astype(int),nb-1); cntb=np.bincount(bi[fin],minlength=nb).astype(float); ok=cntb>0
        cx=np.bincount(bi[fin],xs[fin],minlength=nb)[ok]/cntb[ok]; cy=np.bincount(bi[fin],ys[fin],minlength=nb)[ok]/cntb[ok]
        if len(cx)>=5: cx=ndi.uniform_filter1d(cx,3,mode='nearest'); cy=ndi.uniform_filter1d(cy,3,mode='nearest')
        px=(cx*sub+s[1].start)/PXCM; py=(cy*sub+s[0].start)/PXCM
        if len(px)<2: continue
        P,L=resample(np.c_[px,py]); L=L+0.15                                   # +0.15 cm end allowance, as in geo.py / analyze.py
        area=a/PXCM**2; w=area/max(L,1e-6)
        cxx,cyy,r,res=circle(P) if len(P)>=5 else (np.nan,np.nan,np.inf,np.inf)
        q=len(P)//3 or 1; v1=P[q]-P[0]; v2=P[-1]-P[-1-q]; turn=np.degrees(np.arctan2(v1[0]*v2[1]-v1[1]*v2[0],v1@v2))
        col=RGB[s][m].mean(0); K_map[s][m]=len(rec)
        rec.append(dict(id=k+1,L=float(L),w=float(w),area=float(area),x=float(P[len(P)//2,0]),y=float(P[len(P)//2,1]),x0=float(P[0,0]),y0=float(P[0,1]),x1=float(P[-1,0]),y1=float(P[-1,1]),
                        cx=float(cxx),cy=float(cyy),R=float(r),res=float(res),turn=float(turn),rgb=[int(v) for v in col],P=P.astype(np.float32)))
    n=len(rec); K=[];Xb=[];Yb=[]
    for A_,B_ in ((K_map[:,:-1],K_map[:,1:]),(K_map[:-1],K_map[1:])):
        m=(A_!=B_)&(A_>=0)&(B_>=0); lo=np.minimum(A_[m],B_[m]).astype(np.int64); hi=np.maximum(A_[m],B_[m]).astype(np.int64); K.append(lo*n+hi); yy,xx=np.nonzero(m); Xb.append(xx/PXCM); Yb.append(yy/PXCM)
    K=np.concatenate(K); Xb=np.concatenate(Xb); Yb=np.concatenate(Yb); u,inv=np.unique(K,return_inverse=True); cnt=np.bincount(inv)
    mx=np.bincount(inv,Xb)/cnt; my=np.bincount(inv,Yb)/cnt; vxx=np.bincount(inv,Xb*Xb)/cnt-mx*mx; vyy=np.bincount(inv,Yb*Yb)/cnt-my*my; vxy=np.bincount(inv,Xb*Yb)/cnt-mx*my
    phi=0.5*np.arctan2(2*vxy,vxx-vyy); blen=cnt/PXCM; pa=u//n; pb=u%n; minb=0.13*PXCM            # 8 px at 60.49 px/cm = 0.13 cm of shared border
    def local(k,x,y):
        P=rec[k]['P']; i=int(np.argmin((P[:,0]-x)**2+(P[:,1]-y)**2)); j0=max(0,i-2); j1=min(len(P)-1,i+2); v=P[j1]-P[j0]; return np.arctan2(v[1],v[0]), P[i]
    pairs=[]
    for i in range(len(u)):
        if cnt[i]<minb: continue
        a,b=int(pa[i]),int(pb[i]); ta,qa=local(a,mx[i],my[i]); tb,qb=local(b,mx[i],my[i])
        pairs.append((a,b,float(blen[i]),abs(np.sin(phi[i]-ta)),abs(np.sin(phi[i]-tb)),float(ta),float(tb),float(np.hypot(*(qa-qb)))))
    print('  strokes',n,'neighbour pairs',len(pairs),round(time.time()-t),'s',flush=True); return rec,pairs

def stats(rec,pairs,wcm,hcm):
    n=len(rec); g=lambda k: np.array([r[k] for r in rec]); L=g('L'); w=g('w'); area=g('area'); turn=g('turn'); R=g('R'); res=g('res'); out={}
    main=area>=0.25; pc=lambda a,q=(10,25,50,75,90): [round(float(v),2) for v in np.percentile(a,q)]
    out['n_all']=int(n); out['n_main(area>=0.25cm2)']=int(main.sum()); out['area_share_main']=round(float(area[main].sum()/area.sum()),3); out['painted_area_covered_share']=round(float(area.sum()/(wcm*hcm)),3)
    out['length_cm_main_p10_25_50_75_90']=pc(L[main]); o=np.argsort(L); out['length_cm_area_weighted_median']=round(float(L[o][np.searchsorted(np.cumsum(area[o]),area.sum()/2)]),2)
    out['length_max_cm']=round(float(L.max()),1); out['length_p99_cm']=round(float(np.percentile(L[main],99)),1); out['width_mm_main_p10_50_90']=[round(v*10,1) for v in np.percentile(w[main],[10,50,90])]
    o=np.argsort(w); out['width_mm_area_weighted_median']=round(float(w[o][np.searchsorted(np.cumsum(area[o]),area.sum()/2)]*10),1)
    out['total_path_m_all']=round(float(L.sum()/100),1); out['total_path_m_main']=round(float(L[main].sum()/100),1); out['path_m_per_m2_of_canvas']=round(float(L.sum()/100/(wcm*hcm/1e4)),1)
    sel=main&(L>=1.5); curved=sel&(np.abs(turn)>=20)&(res<0.06*L)&np.isfinite(R); straight=sel&(np.abs(turn)<10)
    out['n_len>=1.5cm']=int(sel.sum()); out['share_clearly_curved']=round(float(curved.sum()/max(sel.sum(),1)),3); out['share_nearly_straight']=round(float(straight.sum()/max(sel.sum(),1)),3)
    Rc=R[curved]; out['n_curved']=int(curved.sum()); out['arc_radius_cm_curved_p10_25_50_75_90']=pc(Rc) if len(Rc) else None
    bands=[('fingers <4 cm',0,4),('wrist 4-15 cm',4,15),('elbow 15-45 cm',15,45),('shoulder >45 cm',45,1e9)]
    out['radius_bands_share_of_curved']={nm:round(float(((Rc>=a)&(Rc<b)).mean()),3) for nm,a,b in bands}
    out['radius_bands_share_of_curved_by_length']={nm:round(float(L[curved][(Rc>=a)&(Rc<b)].sum()/L[curved].sum()),3) for nm,a,b in bands}
    lb=[('<=3 cm (finger travel)',0,3),('3-10 cm (wrist travel)',3,10),('10-30 cm (forearm, elbow)',10,30),('>30 cm (whole arm, shoulder)',30,1e9)]
    out['length_bands_share_main']={nm:round(float(((L[main]>a)&(L[main]<=b)).mean()),3) for nm,a,b in lb}
    out['length_bands_share_of_paint_area']={nm:round(float(area[main&(L>a)&(L<=b)].sum()/area[main].sum()),3) for nm,a,b in lb}
    out['length_bands_share_of_path']={nm:round(float(L[main&(L>a)&(L<=b)].sum()/L[main].sum()),3) for nm,a,b in lb}
    ang=np.degrees(np.arctan2(-(g('y1')-g('y0')),g('x1')-g('x0')))%180; hh,_=np.histogram(ang[straight],bins=np.arange(0,181,15),weights=L[straight]); hh=hh/hh.sum()
    out['straight_orientation_share_15deg_bins']=[round(float(v),3) for v in hh]; out['orientation_peak_bin_share (1/12=0.083 if none)']=round(float(hh.max()),3)
    a2=np.radians(ang[straight])*2; out['orientation_anisotropy (0 none, 1 all parallel)']=round(float(np.hypot((L[straight]*np.cos(a2)).sum(),(L[straight]*np.sin(a2)).sum())/L[straight].sum()),3)
    out['share_rising_right(0-90deg)_of_straight_length']=round(float(hh[:6].sum()),3)
    par=np.arange(n)
    def find(i):
        while par[i]!=i: par[i]=par[par[i]]; i=par[i]
        return i
    links=[]
    for a,b,bl,ea,eb,ta,tb,dd in pairs:
        if ea<0.35 and eb<0.35 and abs(np.sin(ta-tb))<0.30 and bl>=0.4*min(L[a],L[b]) and max(L[a],L[b])/min(L[a],L[b])<2.0 and min(L[a],L[b])>=1.0:
            links.append((a,b,dd)); ra,rb=find(a),find(b)
            if ra!=rb: par[rb]=ra
    root=np.array([find(i) for i in range(n)]); uu,inv,cnt=np.unique(root,return_inverse=True,return_counts=True); runsize=cnt[inv]
    out['neighbour_pairs']=len(pairs); out['side_by_side_links']=len(links); out['strokes(>=1cm)_in_runs_of_3+']=round(float(((runsize>=3)&(L>=1)).sum()/max((L>=1).sum(),1)),3)
    rs=cnt[cnt>=3]; out['runs_of_3+: count, median size, p90 size, max']=[int(len(rs)),float(np.median(rs)) if len(rs) else 0,float(np.percentile(rs,90)) if len(rs) else 0,int(rs.max()) if len(rs) else 0]
    sp={}
    for a,b,dd in links: sp.setdefault(root[a],[]).append(dd)
    cvs=[np.std(v)/np.mean(v) for r_,v in sp.items() if len(v)>=4]; allsp=np.array([dd for a,b,dd in links])
    if len(allsp): out['spacing_mm_median']=round(float(np.median(allsp)*10),1); out['spacing_CV_all_links_pooled']=round(float(allsp.std()/allsp.mean()),3)
    out['spacing_CV_within_run_median (runs with 4+ links)']=round(float(np.median(cvs)),3) if cvs else None
    lcv=[np.std(L[root==r_])/np.mean(L[root==r_]) for r_ in uu[cnt>=4]]; out['length_CV_within_run_median']=round(float(np.median(lcv)),3) if lcv else None; out['length_CV_all_strokes>=1cm']=round(float(L[L>=1].std()/L[L>=1].mean()),3)
    return out,dict(main=main,curved=curved,straight=straight,root=root,runsize=runsize)

if __name__=='__main__':
    name,img,wcm,hcm,PXCM=sys.argv[1],sys.argv[2],float(sys.argv[3]),float(sys.argv[4]),float(sys.argv[5]); caps=[float(c) for c in sys.argv[6:]] or [6.0]
    RGB,S,g,rid,th=prep(img,wcm,hcm,PXCM,name); Image.fromarray(RGB).save(f'work/{name}_work.jpg',quality=92)
    for cap in caps:
        print(name,'cap',cap,'cm2',flush=True); lab=segment(S,g,rid,th,PXCM,cap); rec,pairs=geometry(lab,RGB,PXCM); st,ex=stats(rec,pairs,wcm,hcm)
        tag=f'{name}_cap{int(cap)}'; np.save(f'work/{tag}_lab.npy',lab); pickle.dump(dict(rec=rec,pairs=pairs,PXCM=PXCM,wcm=wcm,hcm=hcm,extra=ex),open(f'work/{tag}_geom.pkl','wb')); json.dump(st,open(f'work/{tag}_stats.json','w'),indent=1,ensure_ascii=False)
        for k_,v in st.items(): print('   ',k_,':',v)
