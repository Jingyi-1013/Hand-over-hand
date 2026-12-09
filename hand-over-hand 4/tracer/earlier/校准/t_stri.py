import sys; sys.path.insert(0,'../校准'); from tr import *
import warnings; warnings.simplefilter('ignore')
tag=sys.argv[1]; PX=242.0; win=(10.,10.,19.,19.); B=pickle.load(open(f'bench/{tag}.pkl','rb')); img=np.asarray(Image.open(f'work/{tag}_p242.png')); idm=np.load(f'work/{tag}_p242_id.npy')
hp,th,coh=prep_stri(img,PX); rng=np.random.default_rng(3); H,W=idm.shape; N=1200; m=0.5*PX; xs=rng.uniform(m,W-1-m,N); ys=rng.uniform(m,H-1-m,N); ids,vis,laid=seed_truth(B,idm,PX,win,xs,ys); ok=np.isfinite(vis)
for kw in eval(sys.argv[2]):
    fn=kw.pop("fn",trace_stri); L,c,_,_=fn(hp,th,PX,xs,ys,**kw); r=np.corrcoef(np.argsort(np.argsort(L[ok])),np.argsort(np.argsort(vis[ok])))[0,1]
    print(tag,kw,'traced %.2f %.2f %.2f | true %.2f %.2f %.2f | rho %.2f'%(*np.percentile(L[ok],[25,50,75]),*np.percentile(vis[ok],[25,50,75]),r),flush=True)
