import sys; sys.path.insert(0,'../校准'); from tr import *
import warnings; warnings.simplefilter('ignore')
RGB=np.asarray(Image.open(SN8).convert('RGB')); H,W,_=RGB.shape; print(RGB.shape,flush=True)
Lab,th,coh=prep_colour(RGB,REF); rng=np.random.default_rng(11); T,wst,pl=across_T(Lab,th,REF,rng,N=40000); print('T %.2f wstar %.2f cm plateau %.2f'%(T,wst,pl),flush=True)
N=40000; m=0.3*REF; xs=rng.uniform(m,W-1-m,N); ys=rng.uniform(m,H-1-m,N); out=dict(T=T,wstar=wst,plateau=pl,xs=xs,ys=ys)
# bare canvas rule from ../起伏/common.py (canvas_mask), applied to the r8 image
r,g,b=[RGB[...,i].astype(np.float32) for i in range(3)]; bare=(r>150)&(r-b>30)&(r-b<95)&(r-g<40)&(r-g>2)&(g-b>15); out['bare_frac']=float(bare.mean()); out['seed_bare']=bare[ys.astype(int),xs.astype(int)]; print('bare canvas fraction %.3f'%bare.mean(),flush=True)
for k in (0.35,0.5,0.65):
    L,c,ends=trace_colour(Lab,th,REF,xs,ys,k*T); out[f'k{k}']=L; out[f'c{k}']=c; out[f'e{k}']=ends; print('k',k,'p10/25/50/75/90/99',np.round(np.percentile(L,[10,25,50,75,90,99]),2),'share>10cm %.3f >20 %.3f censored %.3f'%((L>10).mean(),(L>20).mean(),c.mean()),flush=True)
pickle.dump(out,open('work/sn_colour.pkl','wb'))
