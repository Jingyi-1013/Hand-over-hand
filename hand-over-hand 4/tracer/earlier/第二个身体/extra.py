# Extras on top of pipe.py / flow.py: long marks per square metre, hand travel between marks (one stated order rule for both paintings),
# brush-on-canvas time by the SAME motor law used for Starry Night (../动作/motion.py, read-only), and how many body positions the canvas forces.
import sys; sys.path.append('.'); sys.path.append('../动作')
import numpy as np, json, pickle
import motion as M
R={}
def nn_tour(E0,E1,start):
    n=len(E0); done=np.zeros(n,bool); pen=np.array(start,float); air=0.; jumps=[]
    for _ in range(n):
        d0=np.hypot(E0[:,0]-pen[0],E0[:,1]-pen[1]); d1=np.hypot(E1[:,0]-pen[0],E1[:,1]-pen[1]); d0[done]=np.inf; d1[done]=np.inf
        i0=int(np.argmin(d0)); i1=int(np.argmin(d1))
        if d0[i0]<=d1[i1]: air+=d0[i0]; jumps.append(d0[i0]); pen=E1[i0]; done[i0]=True
        else: air+=d1[i1]; jumps.append(d1[i1]); pen=E0[i1]; done[i1]=True
    return air,np.array(jumps)
def cover(pts,r,step=5.0):
    # greedy: fewest body positions (points on the canvas plane) such that every mark lies within r cm of one of them
    x0,x1,y0,y1=pts[:,0].min(),pts[:,0].max(),pts[:,1].min(),pts[:,1].max(); gx,gy=np.meshgrid(np.arange(x0,x1+step,step),np.arange(y0,y1+step,step)); C=np.c_[gx.ravel(),gy.ravel()]
    sub=pts[::max(1,len(pts)//4000)]; D=(np.hypot(sub[:,None,0]-C[None,:,0],sub[:,None,1]-C[None,:,1])<=r); left=np.ones(len(sub),bool); chosen=[]
    while left.any():
        j=int(np.argmax((D&left[:,None]).sum(0))); chosen.append(C[j]); left&=~D[:,j]
        if len(chosen)>500: break
    P=np.array(chosen)
    # shortest path visiting all positions once (nearest-neighbour from the leftmost): how far the body's anchor must move
    if len(P)==1: return 1,0.0
    o=[int(np.argmin(P[:,0]))]; rest=set(range(len(P)))-set(o); tot=0.
    while rest:
        j=min(rest,key=lambda k:np.hypot(*(P[k]-P[o[-1]]))); tot+=np.hypot(*(P[j]-P[o[-1]])); o.append(j); rest.discard(j)
    return len(P),float(tot)
REACH=M.L_UP+M.L_FO+M.L_HAND                                           # 31.6 + 24.8 + 25 = 81.4 cm shoulder to brush tip, arm straight (the Starry Night fork's ASSUMED body)
for name in ('sn25','monet25'):
    for cap in (6,400):
        G=pickle.load(open(f'work/{name}_cap{cap}_geom.pkl','rb')); rec=G['rec']; wcm,hcm=G['wcm'],G['hcm']; A=wcm*hcm/1e4
        L=np.array([r['L'] for r in rec]); area=np.array([r['area'] for r in rec]); main=area>=0.25
        E0=np.array([[r['x0'],r['y0']] for r in rec])[main]; E1=np.array([[r['x1'],r['y1']] for r in rec])[main]; Lm=L[main]
        air,jumps=nn_tour(E0,E1,(0,0)); T=np.array([M.stroke_duration(l) for l in Lm])
        o=dict(canvas_m2=round(A,3),n_marks=int(main.sum()),marks_per_m2=round(float(main.sum()/A)),path_on_canvas_m=round(float(Lm.sum()/100),1),
               air_between_marks_m_nearest_next_rule=round(float(air/100),1),jump_cm_median_p90_max=[round(float(v),2) for v in (np.median(jumps),np.percentile(jumps,90),jumps.max())],
               brush_on_canvas_min_at_tempo1=round(float(T.sum()/60),1),stroke_duration_s_p10_50_90=[round(float(v),2) for v in np.percentile(T,[10,50,90])],
               marks_longer_than_cm={str(c):int((L>c).sum()) for c in (10,15,20,30,50)},marks_longer_than_cm_per_m2={str(c):round(float((L>c).sum()/A),1) for c in (10,15,20,30,50)})
        if cap==6:
            mid=np.array([[r['x'],r['y']] for r in rec])[main]
            for stand in (40.,):
                for frac in (0.75,0.9,1.0):
                    r=np.sqrt(max((REACH*frac)**2-stand**2,1.)); k,tr=cover(mid,r); o[f'body_positions(reach {frac:.2f}x81.4cm, {stand:.0f}cm from canvas -> {r:.0f}cm on canvas)']=[k,round(tr/100,2)]
        R[f'{name}_cap{cap}']=o
# geometry only (no strokes measured): the MoMA triptych 200 x 1276 cm and the single panel 199.5 x 599 cm
for nm,(w,h) in dict(triptych_666_1959=(1276.,200.),panel_712_1959=(599.,199.5)).items():
    gx,gy=np.meshgrid(np.arange(2.5,w,5),np.arange(2.5,h,5)); pts=np.c_[gx.ravel(),gy.ravel()]; o={}
    for frac in (0.75,0.9,1.0):
        r=np.sqrt((REACH*frac)**2-40.**2); k,tr=cover(pts,r,step=10.0); o[f'body_positions(reach {frac:.2f}, r {r:.0f}cm)']=[k,round(tr/100,2)]
    o['one_sideways_pass_m']=round(w/100,2); R[nm]=o
json.dump(R,open('work/extra.json','w'),indent=1,ensure_ascii=False)
for k,v in R.items():
    print(k)
    for a,b in v.items(): print('   ',a,':',b)
