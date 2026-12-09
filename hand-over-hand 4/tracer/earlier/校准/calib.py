import sys; sys.path.insert(0,'../校准'); from tr import *
R=json.load(open('out/bench_scores.json')); C=pickle.load(open('work/sn_colour.pkl','rb')); res={}
# ---- calibration of the colour tracer (k=0.5): measured quantile -> true visible-stretch quantile (area-weighted), log-log line over the 15 benches
cal={}
for qi,qn in enumerate(('q25','q50','q75','q90')):
    x=np.log([r['k0.5']['q'][qi] for r in R]); y=np.log([r['seed_vis'][qi] for r in R]); b,a=np.polyfit(x,y,1); sd=float(np.std(y-(a+b*x),ddof=2)); cal[qn]=dict(a=float(a),b=float(b),sd=sd,factor95=float(np.exp(2*sd)))
res['calibration_colour_k0.5']=cal
# same for the 12/1 region method (cap 6): number-weighted median of regions vs true LAID median and vs true visible-piece median
x=np.array([r['cap6']['med_main'] for r in R]); res['region_cap6_reads']=dict(range_of_readings=[float(x.min()),float(x.max())],true_laid_median_range=[min(r['laid_med'] for r in R),max(r['laid_med'] for r in R)],true_visible_piece_median_range=[min(r['piece_med'] for r in R),max(r['piece_med'] for r in R)],
    spearman_with_laid=float(np.corrcoef(np.argsort(np.argsort(x)),np.argsort(np.argsort([r['laid_med'] for r in R])))[0,1]))
# ---- Starry Night
ok=~C['seed_bare']; L=C['k0.5'][ok]; q=np.percentile(L,[25,50,75,90]); sn={}
sn['raw_k0.5_q25_50_75_90']=[float(v) for v in q]; sn['n_seeds']=int(ok.sum()); sn['bare_canvas_frac']=C['bare_frac']; sn['wstar_mm']=C['wstar']*10
for qi,qn in enumerate(('q25','q50','q75','q90')):
    c=cal[qn]; m=float(np.exp(c['a']+c['b']*np.log(q[qi]))); sn['visible_'+qn+'_cm']=[round(m/c['factor95'],2),round(m,2),round(m*c['factor95'],2)]
bands=[('<=3',0,3),('3-10',3,10),('10-30',10,30),('>30',30,1e9)]; sn['raw_share_of_painted_area_by_visible_stretch']={n:float(((L>a)&(L<=b)).mean()) for n,a,b in bands}
for k in ('k0.35','k0.65'): Lk=C[k][ok]; sn['raw_share_gt10_'+k]=float((Lk>10).mean()); sn['raw_median_'+k]=float(np.median(Lk))
sn['raw_share_gt10']=float((L>10).mean()); sn['raw_share_gt20']=float((L>20).mean())
rat=[r['k0.5']['gt10']/r['seed_vis_gt10'] for r in R if r['seed_vis_gt10']>0.04]; sn['bench_ratio_measured_to_true_share_gt10']=[float(min(rat)),float(np.median(rat)),float(max(rat))]
sn['visible_share_gt10_range']=[round(sn['raw_share_gt10']/max(rat),3),round(sn['raw_share_gt10']/min(rat),3)]
w=1/np.maximum(L,0.3); sn['number_weighted_visible_median_raw_cm']=wq(L,w,[0.5])[0]
# ---- densities on the benches that read like Starry Night (k0.5 median within 1.3-2.4 cm), scaled by stroke width
A=92.1*72.93*(1-C['bare_frac']); sel=[r for r in R if 1.3<=r['k0.5']['q'][1]<=2.4]; rows=[]
for r in sel:
    a=r['S']**2; s=r['wstar']/C['wstar']; rows.append(dict(tag=r['tag'],k05=r['k0.5']['q'][1],pieces=r['n_pieces']/a*s*A,laid=r['n_laid']/a*s*A,vis_path=r['vis_path_m']/a*s*A,laid_path=r['laid_path_m']/a*s*A,laid_med=r['laid_med'],piece_med=r['piece_med'],cap6_n=r['cap6']['n']/a*A,cap6_path=r['cap6']['path_m']/a*A,wstar=r['wstar']))
sn['matched_benches']=rows; f=lambda k: [round(min(x[k] for x in rows)),round(max(x[k] for x in rows))]
sn['visible_pieces_range']=f('pieces'); sn['laid_strokes_range']=f('laid'); sn['visible_path_m_range']=f('vis_path'); sn['laid_path_m_range']=f('laid_path'); sn['laid_median_cm_range']=[min(x['laid_med'] for x in rows),max(x['laid_med'] for x in rows)]
res['starry_night']=sn; json.dump(res,open('out/calibration.json','w'),indent=1,ensure_ascii=False)
print(json.dumps({k:v for k,v in res.items()},indent=1,ensure_ascii=False)[:6000])
