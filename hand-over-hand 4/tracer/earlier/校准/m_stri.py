# method (v) on a 9x9 cm bench patch rendered at 242 px/cm (half of the scan's 484 px/cm)
import sys; sys.path.insert(0,'../校准'); from tr import *
tag=sys.argv[1]; PX=242.0; win=(10.,10.,19.,19.); B=pickle.load(open(f'bench/{tag}.pkl','rb')); t=time.time()
import os
if os.path.exists(f'work/{tag}_p242.png'): img=np.asarray(Image.open(f'work/{tag}_p242.png')); idm=np.load(f'work/{tag}_p242_id.npy')
else:
    img,idm=render(B['strokes'],PX,win,mess=1.0); Image.fromarray(img).save(f'work/{tag}_p242.png'); np.save(f'work/{tag}_p242_id.npy',idm)
print(tag,'patch',img.shape,round(time.time()-t),'s',flush=True)
hp,th,coh=prep_stri(img,PX); rng=np.random.default_rng(3); H,W=idm.shape; N=2500; m=0.5*PX; xs=rng.uniform(m,W-1-m,N); ys=rng.uniform(m,H-1-m,N)
ids,vis,laid=seed_truth(B,idm,PX,win,xs,ys); out=dict(ids=ids,vis=vis,laid=laid,xs=xs,ys=ys); ok=np.isfinite(vis)
for thr in (0.25,0.35,0.5):
    t=time.time(); L,c,_,_=trace_stri(hp,th,PX,xs,ys,thr=thr); out[f't{thr}']=L; out[f'c{thr}']=c
    r=np.corrcoef(np.argsort(np.argsort(L[ok])),np.argsort(np.argsort(vis[ok])))[0,1]
    print(tag,'thr',thr,'traced p25/50/75 %.2f %.2f %.2f | true visible (in window) %.2f %.2f %.2f | spearman %.2f | %ds'%(*np.percentile(L[ok],[25,50,75]),*np.percentile(vis[ok],[25,50,75]),r,time.time()-t),flush=True)
pickle.dump(out,open(f'work/{tag}_stri.pkl','wb'))
