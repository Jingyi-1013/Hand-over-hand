import sys; sys.path.insert(0,'../校准'); from tr import *
R=json.load(open('out/bench_scores.json')); C=pickle.load(open('work/sn_colour.pkl','rb')); cal=json.load(open('out/calibration.json')); sn=cal['starry_night']
RGB=np.asarray(Image.open(SN8).convert('RGB')); Lum=rgb2lab(RGB.astype(np.float32)/255)[...,0]; Lum=ndi.gaussian_filter(Lum,0.3*REF); ok=~C['seed_bare']; l=Lum[C['ys'].astype(int),C['xs'].astype(int)]; L=C['k0.5']
dark=l<30; F={}
F['dark_area_share']=float(dark[ok].mean()); F['share_gt10_dark']=float((L[ok&dark]>10).mean()); F['share_gt10_not_dark']=float((L[ok&~dark]>10).mean()); F['median_not_dark']=float(np.median(L[ok&~dark])); F['median_dark']=float(np.median(L[ok&dark])); F['q_not_dark_25_50_75_90']=[float(v) for v in np.percentile(L[ok&~dark],[25,50,75,90])]
F['share_of_all_gt10_that_is_dark']=float((dark&ok&(L>10)).sum()/max((ok&(L>10)).sum(),1))
A=92.1*72.93*(1-C['bare_frac']); sel=[r for r in R if 1.3<=r['k0.5']['q'][1]<=2.4]; out={k:[] for k in ('pieces','laid','vis_path','laid_path')}
for r in sel:
    a=r['S']**2
    for s in (1.0,r['wstar']/C['wstar']):
        out['pieces'].append(r['n_pieces']/a*s*A); out['laid'].append(r['n_laid']/a*s*A); out['vis_path'].append(r['vis_path_m']/a*s*A); out['laid_path'].append(r['laid_path_m']/a*s*A)
F['ranges']={k:[float(min(v)),float(max(v))] for k,v in out.items()}; F['laid_median_cm_in_matched_benches']=[min(r['laid_med'] for r in sel),max(r['laid_med'] for r in sel)]
F['single_layer_matched_bench']=[dict(tag=r['tag'],laid_med=r['laid_med'],piece_med=r['piece_med'],seed_laid=r['seed_laid'][1],seed_vis=r['seed_vis'][1]) for r in sel if r['cover']==1]
F['laid_over_visible_ratio_by_cover']={str(c):[round(min(r['seed_laid'][1]/r['seed_vis'][1] for r in R if r['cover']==c),2),round(max(r['seed_laid'][1]/r['seed_vis'][1] for r in R if r['cover']==c),2)] for c in (1,2,4)}
F['region_density_per_cm2_bench_cap6_all']=[round(min(r['cap6']['n']/r['S']**2 for r in R),2),round(max(r['cap6']['n']/r['S']**2 for r in R),2)]; F['true_laid_density_per_cm2_bench']=[round(min(r['n_laid']/r['S']**2 for r in R),2),round(max(r['n_laid']/r['S']**2 for r in R),2)]; F['sn_region_density_per_cm2']=round(7736/(92.1*73.7),2)
F['cap6_path_over_visible_path_bench']=[round(min(r['cap6']['path_m']/r['vis_path_m'] for r in R),2),round(max(r['cap6']['path_m']/r['vis_path_m'] for r in R),2)]; F['cap6_path_over_laid_path_bench']=[round(min(r['cap6']['path_m']/r['laid_path_m'] for r in R),2),round(max(r['cap6']['path_m']/r['laid_path_m'] for r in R),2)]
json.dump(F,open('out/final_numbers.json','w'),indent=1); print(json.dumps(F,indent=1))
