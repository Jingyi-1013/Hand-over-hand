import sys; sys.path.insert(0,'../校准'); from cal import *
from multiprocessing import Pool
def one(a):
    Lmed,cover,seed=a; t=time.time(); S=30.0 if Lmed<8 else 40.0; tag=f'B_L{Lmed:g}_c{cover}_s{seed}'
    import os
    if os.path.exists(f'bench/{tag}.pkl'): print(tag,'exists',flush=True); return
    strokes,meta=layout(Lmed,cover,S,seed); img,idm=render(strokes,REF,(0,0,S,S),mess=1.0); tr=truth(strokes,idm,REF,(0,0,S,S))
    meta['mess']=1.0; Image.fromarray(img).save(f'bench/{tag}.png'); np.save(f'bench/{tag}_id.npy',idm); pickle.dump(dict(strokes=strokes,meta=meta,truth=tr),open(f'bench/{tag}.pkl','wb'))
    L=np.array([s['L'] for s in strokes]); vm=np.array([r['vis_max'] for r in tr]); print(tag,'strokes',len(strokes),'laid median %.2f  visible-max median %.2f  bare %.3f'%(np.median(L),np.median(vm[vm>0.3]),(idm<0).mean()),round(time.time()-t),'s',flush=True)
if __name__=='__main__':
    jobs=[(L,c,0) for c in (1,2,4) for L in (1,2,4,8,15)]
    with Pool(2) as p: p.map(one,jobs,chunksize=1)
