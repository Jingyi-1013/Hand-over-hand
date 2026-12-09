# bench scoring: every method against the known strokes.  Two truths: LAID length of the stroke (what the hand did) and VISIBLE stretch (what is left on the surface after later strokes cover parts).
import sys; sys.path.insert(0,'../校准'); from tr import *
import os
rows=[]
for c in (1,2,4):
    for Lm in (1,2,4,8,15):
        tag=f'B_L{Lm}_c{c}_s0'; B=pickle.load(open(f'bench/{tag}.pkl','rb')); S=B['meta']['S']; tr_=B['truth']
        laid=np.array([t['L'] for t in tr_ if t['inside']>0.5]); pieces=np.array([p for t in tr_ for p in t['pieces'] if p>=0.3]); vis_tot=sum(t['vis_len'] for t in tr_); laid_tot=sum(t['L']*t['inside'] for t in tr_)
        r=dict(tag=tag,Lm=Lm,cover=c,S=S,n_laid=len(laid),laid_med=float(np.median(laid)),n_pieces=len(pieces),piece_med=float(np.median(pieces)),vis_path_m=vis_tot/100,laid_path_m=laid_tot/100)
        if os.path.exists(f'work/{tag}_region.pkl'):
            R=pickle.load(open(f'work/{tag}_region.pkl','rb'))
            for nm in ('cap6','nocap'):
                L=np.array(R[nm]['L']); A=np.array(R[nm]['area']); main=A>=0.25; o=np.argsort(L); aw=L[o][np.searchsorted(np.cumsum(A[o]),A.sum()/2)]
                r[nm]=dict(n=int(len(L)),n_main=int(main.sum()),med_main=float(np.median(L[main])),aw_med=float(aw),p90=float(np.percentile(L[main],90)),max=float(L.max()),path_m=float(L.sum()/100),share_gt10=float(A[L>10].sum()/A.sum()))
        if os.path.exists(f'work/{tag}_colour.pkl'):
            C=pickle.load(open(f'work/{tag}_colour.pkl','rb')); ok=np.isfinite(C['vis']); r['seed_vis']=[float(v) for v in np.percentile(C['vis'][ok],[25,50,75,90])]; r['seed_laid']=[float(v) for v in np.percentile(C['laid'][ok],[25,50,75,90])]; r['seed_vis_gt10']=float((C['vis'][ok]>10).mean()); r['seed_laid_gt10']=float((C['laid'][ok]>10).mean()); r['T']=C['T']; r['wstar']=C['wstar']
            for k in ('k0.35','k0.5','k0.65','k1.0','flowlike'):
                L=C[k][ok]; r[k]=dict(q=[float(v) for v in np.percentile(L,[25,50,75,90])],gt10=float((L>10).mean()),rho=float(np.corrcoef(np.argsort(np.argsort(L)),np.argsort(np.argsort(C['vis'][ok])))[0,1]))
        if os.path.exists(f'work/{tag}_stri2.pkl'):
            Q=pickle.load(open(f'work/{tag}_stri2.pkl','rb')); ok=np.isfinite(Q['vis']); r['stri2']=dict(q=[float(v) for v in np.percentile(Q['L'][ok],[25,50,75,90])],truth_win=[float(v) for v in np.percentile(Q['vis'][ok],[25,50,75,90])],cens=float(Q['cens'][ok].mean()))
        rows.append(r)
json.dump(rows,open('out/bench_scores.json','w'),indent=1)
print('%-13s | laid med  vis-piece med | seed(area-wtd) vis med  laid med | cap6: n med aw | nocap: n med aw | k.35  k.5  k.65  k1  flow | stri2 (truth in 9cm win)'%'bench')
for r in rows:
    g=lambda k,f: f(r[k]) if k in r else '  -  '
    print('%-13s | %5.2f %5.2f | %5.2f %5.2f | %s | %s | %s | %s'%(r['tag'],r['laid_med'],r['piece_med'],r.get('seed_vis',[0,0])[1],r.get('seed_laid',[0,0])[1],
        g('cap6',lambda d:'%5d %4.2f %4.2f'%(d['n_main'],d['med_main'],d['aw_med'])),g('nocap',lambda d:'%5d %4.2f %5.2f'%(d['n_main'],d['med_main'],d['aw_med'])),
        ' '.join(g(k,lambda d:'%5.2f'%d['q'][1]) for k in ('k0.35','k0.5','k0.65','k1.0','flowlike')), g('stri2',lambda d:'%4.2f (%4.2f)'%(d['q'][1],d['truth_win'][1]))))
