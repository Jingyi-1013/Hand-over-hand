# method (iii) on a bench at 60.49 px/cm, several jump thresholds; saves per-seed traced vs true visible length
import sys; sys.path.insert(0,'../校准'); from tr import *
tag=sys.argv[1]; B=pickle.load(open(f'bench/{tag}.pkl','rb')); S=B['meta']['S']; RGB=np.asarray(Image.open(f'bench/{tag}.png').convert('RGB')); idm=np.load(f'bench/{tag}_id.npy')
Lab,th,coh=prep_colour(RGB,REF); rng=np.random.default_rng(5); T,wst,pl=across_T(Lab,th,REF,rng); H,W=idm.shape; N=6000; m=1.0*REF; xs=rng.uniform(m,W-1-m,N); ys=rng.uniform(m,H-1-m,N)
ids,vis,laid=seed_truth(B,idm,REF,(0,0,S,S),xs,ys); out=dict(T=T,wstar=wst,plateau=pl,ids=ids,vis=vis,laid=laid,xs=xs,ys=ys)
for k in (0.35,0.5,0.65,1.0):
    L,c,_=trace_colour(Lab,th,REF,xs,ys,k*T); out[f'k{k}']=L; out[f'c{k}']=c; ok=np.isfinite(vis); print(tag,'k',k,'traced median %.2f  true visible median %.2f  laid median %.2f  spearman %.2f'%(np.median(L[ok]),np.median(vis[ok]),np.median(laid[ok]),np.corrcoef(np.argsort(np.argsort(L[ok])),np.argsort(np.argsort(vis[ok])))[0,1]),flush=True)
L,c,_=trace_colour(Lab,th,REF,xs,ys,T,ema_cm=1e9,persist_cm=0.02); out['flowlike']=L; out['cflow']=c; print(tag,'flow-like median %.2f'%np.median(L[np.isfinite(vis)]),flush=True)
pickle.dump(out,open(f'work/{tag}_colour.pkl','wb'))
