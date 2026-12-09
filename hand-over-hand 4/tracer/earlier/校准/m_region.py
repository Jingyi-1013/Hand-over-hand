# methods (i) 12/1 region method with 6 cm2 cap, (ii) same without cap, on a known-truth bench.  Uses the read-only port in ../第二个身体/pipe.py
import sys; sys.path.insert(0,'../第二个身体'); sys.path.insert(0,'../校准')
import pipe, numpy as np, pickle, json, time
from PIL import Image
tag=sys.argv[1]; B=pickle.load(open(f'bench/{tag}.pkl','rb')); S=B['meta']['S']; REF=pipe.REF
RGB,Sm,g,rid,th=pipe.prep(f'bench/{tag}.png',S,S,REF,tag); out={}
for cap,name in ((6.0,'cap6'),(1e9,'nocap')):
    lab=pipe.segment(Sm,g,rid,th,REF,cap); rec,pairs=pipe.geometry(lab,RGB,REF)
    L=np.array([r['L'] for r in rec]); A=np.array([r['area'] for r in rec]); out[name]=dict(L=L.tolist(),area=A.tolist())
    np.save(f'work/{tag}_{name}_lab.npy',lab.astype(np.int32))
pickle.dump(out,open(f'work/{tag}_region.pkl','wb')); print(tag,'done',flush=True)
