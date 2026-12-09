# bristle-track continuity (v) on ten 9x9 cm patches of the scan at 242 px/cm, plus the colour tracer (iii, k=0.5) on the same windows for comparison
import sys; sys.path.insert(0,'../校准'); from tr import *
import warnings; warnings.simplefilter('ignore')
ORG=json.load(open('out/patch_origins_px.json')); PX=242.0; out={}
for k in ORG:
    img=np.asarray(Image.open(f'work/patch_{k}_242.png').convert('RGB')); hp,th,coh=prep_stri(img,PX); rng=np.random.default_rng(3); H,W=img.shape[:2]; N=2500; m=0.5*PX; xs=rng.uniform(m,W-1-m,N); ys=rng.uniform(m,H-1-m,N)
    r,g,b=[img[...,i].astype(np.float32) for i in range(3)]; bare=(r>150)&(r-b>30)&(r-b<95)&(r-g<40)&(r-g>2)&(g-b>15); sb=bare[ys.astype(int),xs.astype(int)]
    L,c,ends,_=trace_stri2(hp,th,PX,xs,ys,lag_mm=2.0,ndip=5,thr=0.3)
    Lab,th2,_=prep_colour(img,PX); T,wst,pl=across_T(Lab,th2,PX,np.random.default_rng(5),N=6000,margin=0.5); Lc,cc,endc=trace_colour(Lab,th2,PX,xs,ys,0.5*T)
    out[k]=dict(xs=xs,ys=ys,bare=sb,L=L,cens=c,ends=ends,Lc=Lc,censc=cc,endc=endc,T=T,wstar=wst,bare_frac=float(bare.mean()))
    p=lambda a: ' '.join('%5.2f'%v for v in np.percentile(a[~sb],[25,50,75,90]))
    print('%-15s bare %.3f | bristle-track q25/50/75/90 %s censored %.2f | colour k0.5 %s censored %.2f | w* %.2f mm'%(k,bare.mean(),p(L),c[~sb].mean(),p(Lc),cc[~sb].mean(),wst*10),flush=True)
pickle.dump(out,open('work/sn_patches.pkl','wb'))
