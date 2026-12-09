import sys; sys.path.insert(0,'../校准'); from tr import *
import warnings, os; warnings.simplefilter('ignore')
tag=sys.argv[1]; PX=242.0; win=(10.,10.,19.,19.); B=pickle.load(open(f'bench/{tag}.pkl','rb'))
if os.path.exists(f'work/{tag}_p242.png'): img=np.asarray(Image.open(f'work/{tag}_p242.png')); idm=np.load(f'work/{tag}_p242_id.npy')
else: img,idm=render(B['strokes'],PX,win,mess=1.0); Image.fromarray(img).save(f'work/{tag}_p242.png'); np.save(f'work/{tag}_p242_id.npy',idm)
hp,th,coh=prep_stri(img,PX); rng=np.random.default_rng(3); H,W=idm.shape; N=2500; m=0.5*PX; xs=rng.uniform(m,W-1-m,N); ys=rng.uniform(m,H-1-m,N); ids,vis,laid=seed_truth(B,idm,PX,win,xs,ys)
L,c,_,_=trace_stri2(hp,th,PX,xs,ys,lag_mm=2.0,ndip=5,thr=0.3); pickle.dump(dict(ids=ids,vis=vis,laid=laid,L=L,cens=c),open(f'work/{tag}_stri2.pkl','wb')); ok=np.isfinite(vis); print(tag,'stri2 traced med %.2f true-in-window %.2f laid %.2f'%(np.median(L[ok]),np.median(vis[ok]),np.median(laid[ok])),flush=True)
