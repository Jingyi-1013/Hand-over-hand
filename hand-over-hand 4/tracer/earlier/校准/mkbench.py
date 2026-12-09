import sys; sys.path.insert(0,'../校准'); from cal import *
from multiprocessing import Pool
def one(a):
    Lmed,cover,seed,mess=a; t=time.time(); S=40.0; strokes,meta=layout(Lmed,cover,S,seed); img,idm=render(strokes,REF,(0,0,S,S),mess=mess); tr=truth(strokes,idm,REF,(0,0,S,S))
    tag=f'L{Lmed:g}_c{cover}_s{seed}_m{int(mess)}'; meta['mess']=mess; Image.fromarray(img).save(f'bench/{tag}.png'); np.save(f'bench/{tag}_id.npy',idm); pickle.dump(dict(strokes=strokes,meta=meta,truth=tr),open(f'bench/{tag}.pkl','wb'))
    L=np.array([s['L'] for s in strokes]); vm=np.array([r['vis_max'] for r in tr]); print(tag,'strokes',len(strokes),meta,'laid median %.2f  visible-max median %.2f  bare %.3f'%(np.median(L),np.median(vm[vm>0.3]),(idm<0).mean()),round(time.time()-t),'s',flush=True)
if __name__=='__main__':
    jobs=[(L,c,0,1) for L in (1,2,4,8,15,30) for c in (1,2,4)]+[(L,1,1,1) for L in (2,8)]+[(L,1,0,0) for L in (2,8)]
    if len(sys.argv)>1: jobs=[(float(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),float(sys.argv[4]))]
    with Pool(8) as p: p.map(one,jobs)
