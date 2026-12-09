import sys; sys.path.insert(0,'../校准'); from cal import *
import warnings; warnings.simplefilter('ignore')
def within(img,lab):
    L=rgb2lab(img.astype(np.float32)/255); n=lab.max()+1; idx=np.arange(1,n); cnt=ndi.sum(np.ones(lab.shape),lab,idx); ok=cnt>300
    sd=[ndi.standard_deviation(L[...,c],lab,idx)[ok] for c in range(3)]; tot=np.sqrt(sum(s**2 for s in sd)); return np.median(sd[0]),np.median(tot)
def between(img,lab):
    L=rgb2lab(img.astype(np.float32)/255); n=lab.max()+1; idx=np.arange(n); m=np.stack([ndi.mean(L[...,c],lab,idx) for c in range(3)],1)
    a=lab[:,:-1]; b=lab[:,1:]; k=(a!=b)&(a>0)&(b>0); d=np.linalg.norm(m[a[k]]-m[b[k]],axis=1); return np.median(d)
tag=sys.argv[1]; b=np.asarray(Image.open(f'bench/{tag}.png')); idm=np.load(f'bench/{tag}_id.npy'); print(tag,'within true stroke: sd L %.2f total dE %.2f'%within(b,idm+1),' between %.1f'%between(b,idm+1),'bare %.3f'%(idm<0).mean())
Image.fromarray(b).crop((300,300,300+726,300+544)).resize((1088,816),Image.LANCZOS).save('work/_view_bench.jpg',quality=88)
