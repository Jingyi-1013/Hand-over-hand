"""motion.py  —  strokes -> MOTION  (middle link of: strokes -> motion -> heartbeat)

INPUT INTERFACE (what this module needs from any stroke extractor)
  a list of strokes; each stroke is a dict
     pts       (n,2) float, ordered polyline in canvas CENTIMETRES; x from the LEFT edge, y from the TOP edge downward
               (canvas 92.1 wide x 73.7 high).  REQUIRED.
     width_mm  float, optional (only used for drawing).
     directed  bool, optional: True if pts[0] is known to be where the brush landed. If False/missing the direction is OUR choice.
     order     int, optional: position in the painting sequence. If missing, list order is used.
     rgb       (3,) 0-255, optional.
  File form: JSON  {"canvas_cm":[92.1,73.7], "strokes":[{"id":..,"pts":[[x,y],..],"width_mm":..,"directed":..,"order":..}, ..]}
  load_json(path) / save_json(path,strokes) / adapt_bichu(geom.pkl, order.npz) are provided.

THREE KINDS OF NUMBERS IN HERE  (kept apart on purpose)
  LAW     published regularities of human hand movement (cited at the place they are used)
  ASSUMED a number we picked; each one is a named constant below, with its source or the word UNSOURCED
  FREE    exactly one: TEMPO.  It scales every duration. A living person re-doing the strokes with a sensor is what would set it.
"""
import json, pickle, numpy as np
from scipy.ndimage import gaussian_filter1d

CANVAS_W, CANVAS_H = 92.1, 73.7           # cm, The Starry Night (MoMA: 73.7 x 92.1 cm)

# ---------------- ASSUMED constants ----------------
T_REF, L_REF = 0.45, 3.0     # ASSUMED, UNSOURCED: at TEMPO=1 a 3 cm stroke takes 0.45 s
ISO_EXP      = 1/3.          # ASSUMED exponent for isochrony: duration ~ length^(1/3). The LAW (Viviani & Schneider 1991) says
                             # only that average speed rises with size so duration grows much less than size; the exact
                             # exponent for brush strokes is not established here.
R_CAP        = 50.0          # cm, radius above which a path counts as straight (keeps kappa^(-1/3) finite)
R_FLOOR      = 0.3           # cm, tightest radius we trust from a polyline
AIR_T0, AIR_T1 = 0.18, 0.22  # ASSUMED, UNSOURCED: air move takes TEMPO*(0.18 + 0.22*(d/3cm)^(1/3)) s
LIFT0, LIFT_K, LIFT_MAX = 0.5, 0.2, 8.0   # ASSUMED: lift height = 0.5 cm + 0.2*travel, capped at 8 cm
RELOAD_EVERY = 8             # ASSUMED, UNSOURCED, SWITCH OFF with reload_every=None: brush goes to the palette every N strokes
PALETTE      = (10.0, CANVAS_H+15.0, 35.0)  # ASSUMED: palette held low-left, 35 cm in front of the canvas (x, y-from-top, z)
RELOAD_DWELL = 0.8           # ASSUMED s at TEMPO=1 on the palette
HEIGHT_CM, MASS_KG = 170.0, 65.0   # ASSUMED body: adult male about 1.70 m (given by the brief); 65 kg UNSOURCED
# Segment lengths as fractions of stature: Drillis & Contini 1966, as tabulated in Winter, "Biomechanics and Motor Control of
# Human Movement" (upper arm 0.186 H, forearm 0.146 H, hand 0.108 H).  Quoted from memory of the standard table; not re-checked today.
L_UP, L_FO   = 0.186*HEIGHT_CM, 0.146*HEIGHT_CM          # 31.6 cm, 24.8 cm
L_HAND       = 25.0          # ASSUMED, UNSOURCED: wrist to brush tip (half a hand ~9 cm + ~16 cm of brush beyond the fingers)
# Segment masses as fractions of body mass and centre-of-mass positions from the proximal end (Winter, same table; from memory)
M_UP, M_FO, M_HA = 0.028*MASS_KG, 0.016*MASS_KG, 0.006*MASS_KG
C_UP, C_FO, C_HA = 0.436, 0.430, 0.506
WRIST_REACH  = 3.0           # ASSUMED, UNSOURCED: the wrist+fingers move the tip at most ~3 cm away from where the forearm holds it;
                             # anything larger has to be carried by the elbow/shoulder
HAND_SIDE    = +1            # ASSUMED right hand (+1). UNSOURCED here.
MUSCLE_EFF   = 0.25          # textbook order of magnitude for positive muscular work; UNSOURCED here
WALK_NET_W   = 2.0*1.163*MASS_KG   # ASSUMED: level walking at 1.2 m/s costs ~2 MET above standing (1 MET = 1.163 W/kg). UNSOURCED.

# ---------------- I/O ----------------
def save_json(path, strokes):
    json.dump(dict(canvas_cm=[CANVAS_W,CANVAS_H], strokes=[dict(id=int(s.get('id',i)), pts=np.round(np.asarray(s['pts']),3).tolist(),
        width_mm=s.get('width_mm'), directed=bool(s.get('directed',False)), order=int(s.get('order',i)),
        rgb=[int(c) for c in s['rgb']] if s.get('rgb') is not None else None) for i,s in enumerate(strokes)]), open(path,'w'))
def load_json(path):
    d=json.load(open(path)); S=d['strokes']
    for s in S: s['pts']=np.asarray(s['pts'],float)
    return sorted(S,key=lambda s:s.get('order',0))
def adapt_bichu(geom_pkl, order_npz):
    """Adapter for the stroke fork's snapshot (geom.pkl 'rec' + order.npz). Direction ('flip') and order are THEIR replay CHOICE."""
    G=pickle.load(open(geom_pkl,'rb')); O=np.load(order_npz); rec=G['rec']; out=[]
    for rank,k in enumerate(O['order']):
        r=rec[k]; P=np.asarray(r['P'],float); P=P[::-1] if O['flip'][k] else P
        out.append(dict(id=int(r['id']), pts=P, width_mm=float(r['w'])*10, directed=False, order=rank, rgb=r['rgb']))
    return out

# ---------------- 1. TIME from geometry ----------------
def _resample(P, ds=0.05):
    P=np.asarray(P,float); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; L=d[-1]
    if L<1e-6: return np.repeat(P[:1],2,0), np.array([0,1e-3]), 1e-3
    n=max(int(np.ceil(L/ds))+1,4); s=np.linspace(0,L,n); return np.c_[np.interp(s,d,P[:,0]),np.interp(s,d,P[:,1])], s, L
def _curvature(Q, s):
    ds=s[1]-s[0]; sg=max(0.3/ds,1.0)                       # smooth over ~3 mm before differentiating
    x=gaussian_filter1d(Q[:,0],sg,mode='nearest'); y=gaussian_filter1d(Q[:,1],sg,mode='nearest')
    th=np.unwrap(np.arctan2(np.gradient(y,ds),np.gradient(x,ds))); k=np.abs(np.gradient(th,ds))
    return np.clip(k,1/R_CAP,1/R_FLOOR), abs(th[-1]-th[0])
def stroke_duration(L, tempo=1.0):
    # LAW (isochrony): Viviani & Schneider 1991, J Exp Psychol HPP 17:198 — larger movements are made faster, so duration grows
    # much less than size.  Exponent ISO_EXP is ASSUMED.  TEMPO is the one FREE parameter.
    return tempo*T_REF*(max(L,0.05)/L_REF)**ISO_EXP
def stroke_timing(P, tempo=1.0, dt=0.02):
    """-> (xy samples at dt, speed cm/s at each sample, duration s, total turn rad)"""
    Q,s,L=_resample(P); k,turn=_curvature(Q,s); T=stroke_duration(L,tempo); u=s/L
    # LAW (two-thirds power law): Lacquaniti, Terzuolo & Viviani 1983, Acta Psychologica 54:115 — tangential speed v = g * kappa^(-1/3):
    # the hand slows where the path bends.  CAVEAT: Gribble & Ostry 1996, J Neurophysiol 76:2853 show the relation can arise from
    # limb and muscle mechanics, so it describes how arms move; it is not evidence about planning.
    v_curve=k**(-1/3.)*np.clip(np.sin(np.pi*u),0,None)**0.5
    # LAW (bell-shaped speed of point-to-point reaches): minimum-jerk profile, Flash & Hogan 1985, J Neurosci 5:1688
    tau=np.linspace(0,1,400); sm=10*tau**3-15*tau**4+6*tau**5; vm=30*tau**2*(1-tau)**2; v_bell=np.interp(u,sm,vm)
    a=np.clip((np.degrees(turn)-10)/20.,0,1)               # <10 deg of turn: pure bell; >30 deg: pure power law; blend between (CHOICE)
    shape=np.clip(v_bell/v_bell.max(),0.08,None)**(1-a)*np.clip(v_curve/v_curve.max(),0.08,None)**a
    tt=np.r_[0,np.cumsum(np.diff(s)/(0.5*(shape[1:]+shape[:-1])))]; tt*=T/tt[-1]     # isochrony fixes the gain g for this stroke
    n=max(int(round(T/dt)),2); te=np.arange(n)*dt; se=np.interp(te,tt,s)
    xy=np.c_[np.interp(se,s,Q[:,0]),np.interp(se,s,Q[:,1])]; v=np.r_[np.linalg.norm(np.diff(xy,axis=0),axis=1)/dt,0]; v[-1]=v[-2] if n>2 else 0
    return xy,v,n*dt,turn

# ---------------- 2. the AIR path + full trajectory ----------------
def _mj(n): 
    tau=(np.arange(n)+0.5)/n; return 10*tau**3-15*tau**4+6*tau**5, tau
def _air(a, b, tempo, dt, lift=None):
    a=np.asarray(a,float); b=np.asarray(b,float); d=np.linalg.norm(b[:2]-a[:2])+abs(b[2]-a[2])
    T=tempo*(AIR_T0+AIR_T1*(max(d,0.01)/3.0)**ISO_EXP); n=max(int(round(T/dt)),3); s,tau=_mj(n)   # LAW: minimum-jerk reach (Flash & Hogan 1985)
    h=min(LIFT0+LIFT_K*d,LIFT_MAX) if lift is None else lift
    p=a[None]+(b-a)[None]*s[:,None]; p[:,2]+=h*(16*tau**2*(1-tau)**2)           # ASSUMED lift shape and height
    return p
def build_trajectory(strokes, tempo=1.0, dt=0.02, reload_every=RELOAD_EVERY, palette=PALETTE):
    """-> dict t, xyz (cm; x right, y from top, z out of the canvas toward the painter), on (bool on canvas), sid (stroke index or -1),
          pause (bool, hand resting on the palette), stroke table"""
    X=[];ON=[];SID=[];PA=[];tab=[]; pen=None; pal=np.array(palette,float); since=0
    def add(p,on,sid,pa=False):
        X.append(p); ON.append(np.full(len(p),on)); SID.append(np.full(len(p),sid)); PA.append(np.full(len(p),pa))
    for i,s in enumerate(strokes):
        xy,v,T,turn=stroke_timing(s['pts'],tempo,dt); p=np.c_[xy,np.zeros(len(xy))]
        if pen is not None:
            if reload_every and since>=reload_every:
                add(_air(pen,pal,tempo,dt,lift=2.0),False,-1); nd=max(int(round(tempo*RELOAD_DWELL/dt)),1); add(np.repeat(pal[None],nd,0),False,-1,True)
                add(_air(pal,p[0],tempo,dt,lift=2.0),False,-1); since=0
            else: add(_air(pen,p[0],tempo,dt),False,-1)
        n0=sum(len(x) for x in X); add(p,True,i); pen=p[-1]; since+=1
        L=np.linalg.norm(np.diff(np.asarray(s['pts']),axis=0),axis=1).sum()
        tab.append(dict(i=i,id=s.get('id',i),i0=n0,i1=n0+len(p),L=L,T=T,turn_deg=float(np.degrees(turn))))
    xyz=np.concatenate(X); on=np.concatenate(ON); sid=np.concatenate(SID); pa=np.concatenate(PA)
    return dict(t=np.arange(len(xyz))*dt, xyz=xyz, on=on, sid=sid, pause=pa, strokes=tab, dt=dt, tempo=tempo)

# ---------------- 3. the ARM ----------------
def _unit(v): return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
def to_world(xyz):   # canvas (x right, y down from top, z out) -> world (X right, Y up from the canvas bottom edge, Z toward painter)
    return np.c_[xyz[:,0], CANVAS_H-xyz[:,1], xyz[:,2]]
def anchor_path(P, sid, dt):
    """Where the forearm 'parks' the hand.  MODELLING CHOICE (not a law): during a stroke the forearm holds still at the stroke's
    centre as long as the tip stays within WRIST_REACH of it, otherwise it follows at that distance; between strokes it glides from
    one parking place to the next.  So small marks are made by the wrist/fingers and large ones drag the elbow and shoulder along."""
    P=np.asarray(P,float); O=np.zeros_like(P); on=sid>=0
    if on.any():
        idx=np.nonzero(np.diff(np.r_[-2,sid]))[0]; ends=np.r_[idx[1:],len(sid)]
        for a,b in zip(idx,ends):
            if sid[a]<0: continue
            c=P[a:b].mean(0); d=c-P[a:b]; n=np.linalg.norm(d,axis=1,keepdims=True); O[a:b]=d*np.minimum(1,WRIST_REACH/np.maximum(n,1e-9))
        ii=np.arange(len(P)); 
        for j in range(3): O[~on,j]=np.interp(ii[~on],ii[on],O[on,j])
    A=P+O
    return np.c_[[gaussian_filter1d(A[:,j],max(0.05/dt,0.5),mode='nearest') for j in range(3)]].T
def ik(tip_w, shoulder_w, dt=None, sid=None, hand=HAND_SIDE):
    """tip_w (n,3) world cm, shoulder_w (3,) -> dict S,E,W,T positions + reach ratio + joint angles. Geometry only (no dynamics).
    With dt and sid (stroke index per sample, -1 in the air) the wrist/forearm split of anchor_path is used; without, the hand is rigid."""
    P=np.asarray(tip_w,float); S=np.asarray(shoulder_w,float)[None]
    Ps=anchor_path(P,sid,dt) if (dt is not None and sid is not None) else P
    def solve(ub):
        W=P+L_HAND*_unit(Ps+L_HAND*ub-P)                           # wrist point; the hand link swings to follow the tip around the parking place
        d=np.linalg.norm(W-S,axis=1); dc=np.clip(d,abs(L_UP-L_FO)+0.5,L_UP+L_FO-0.05)
        sw=_unit(W-S); Wc=S+sw*dc[:,None]                          # if out of reach the wrist is pulled back onto the reachable shell
        a=(L_UP**2-L_FO**2+dc**2)/(2*dc); h=np.sqrt(np.clip(L_UP**2-a**2,0,None))
        ref=np.array([[0.35*hand,-1.0,0.25]]); perp=_unit(ref-(ref*sw).sum(1,keepdims=True)*sw)   # ASSUMED elbow hangs down and a little outward
        return Wc, S+sw*a[:,None]+perp*h[:,None], d/(L_UP+L_FO)
    ub=_unit(0.6*np.array([[0,0,1.]])+0.4*_unit(S-Ps)); Wc,E,reach=solve(ub)
    ub=_unit(0.3*np.array([[0,0,1.]])+0.7*_unit(E-Ps)); Wc,E,reach=solve(ub)   # ASSUMED grip: brush mostly in line with the forearm, tilted 30% toward the canvas normal
    u=_unit(E-S); f=_unit(Wc-E); g=_unit(P-Wc)
    elbow=np.degrees(np.arccos(np.clip((u*f).sum(1),-1,1)))        # 0 = straight arm
    wrist=np.degrees(np.arccos(np.clip((f*g).sum(1),-1,1)))        # 0 = hand in line with forearm
    elev=np.degrees(np.arccos(np.clip(-u[:,1],-1,1)))              # upper arm from hanging straight down
    return dict(S=np.repeat(S,len(P),0),E=E,W=Wc,T=P,reach=reach,elbow=elbow,wrist=wrist,elev=elev,u=u,f=f,g=g)
def arm_dynamics(K, dt):
    """angular speeds of the three joints, tip-travel share of each joint, kinetic+potential energy, positive mechanical power (W)."""
    def om(v): return np.cross(v,np.gradient(v,dt,axis=0))         # angular velocity of a unit vector (twist about its own axis ignored)
    wu,wf,wg=om(K['u']),om(K['f']),om(K['g'])
    w_sh=np.linalg.norm(wu,axis=1); w_el=np.linalg.norm(wf-wu,axis=1); w_wr=np.linalg.norm(wg-wf,axis=1)       # rad/s
    lev_sh=np.linalg.norm(K['T']-K['S'],axis=1); lev_el=np.linalg.norm(K['T']-K['E'],axis=1)
    contrib=np.c_[w_wr*L_HAND, w_el*lev_el, w_sh*lev_sh]           # cm/s of tip travel each joint alone would give (wrist, elbow, shoulder)
    com=[K['S']+C_UP*(K['E']-K['S']), K['E']+C_FO*(K['W']-K['E']), K['W']+C_HA*0.35*(K['T']-K['W'])]   # hand COM near the wrist end of the hand+brush link
    m=[M_UP,M_FO,M_HA]; ke=sum(0.5*mi*(np.linalg.norm(np.gradient(c,dt,axis=0),axis=1)/100)**2 for mi,c in zip(m,com))   # J
    pe=sum(mi*9.81*c[:,1]/100 for mi,c in zip(m,com)); P=np.gradient(ke+pe,dt)
    return dict(w_sh=w_sh,w_el=w_el,w_wr=w_wr,contrib=contrib,ke=ke,pe=pe,power_pos=np.clip(P,0,None),
                wrist_acc=np.linalg.norm(np.gradient(np.gradient(K['W'],dt,axis=0),dt,axis=0),axis=1)/100)        # m/s^2, what a wrist-worn sensor would add to gravity
def _comfort(K):
    r=K['reach']; c=40*np.clip(r-0.85,0,None)**2+40*np.clip(0.45-r,0,None)**2+10*(r>1.0)
    c+=(np.clip(K['elev']-60,0,None)/30.)**2+(np.clip(K['wrist']-35,0,None)/20.)**2
    return c
def find_shoulder(tip_w, grid=5.0, xr=(-25,115), yr=(-45,85), zr=(30,75), tol=0.10):
    """Search the shoulder position (world cm) from which the given tip positions are most comfortably reachable.
    COMFORT IS OUR DEFINITION (reach between 45% and 85% of arm length, upper arm raised < 60 deg, wrist bent < 35 deg).
    Returns best (3,), the region within tol of the best cost (bounding box + points), and the cost grid. It says where a body of the
    ASSUMED size would be comfortable, not where the painter was."""
    P=np.asarray(tip_w); P=P[::max(len(P)//600,1)]
    xs=np.arange(xr[0],xr[1]+.1,grid); ys=np.arange(yr[0],yr[1]+.1,grid); zs=np.arange(zr[0],zr[1]+.1,grid)
    C=np.zeros((len(xs),len(ys),len(zs)))
    for i,x in enumerate(xs):
        for j,y in enumerate(ys):
            for k,z in enumerate(zs): C[i,j,k]=_comfort(ik(P,(x,y,z))).mean()
    i,j,k=np.unravel_index(C.argmin(),C.shape); best=np.array([xs[i],ys[j],zs[k]]); m=C<=C.min()*(1+tol)+1e-9
    I,J,Kk=np.nonzero(m); box=[(xs[I].min(),xs[I].max()),(ys[J].min(),ys[J].max()),(zs[Kk].min(),zs[Kk].max())]
    return best, dict(box=box, n=int(m.sum()), cost_min=float(C.min()), pts=np.c_[xs[I],ys[J],zs[Kk]]), (xs,ys,zs,C)
def per_stroke(traj, D):
    out=[]; names=['wrist','elbow','shoulder']
    for s in traj['strokes']:
        sl=slice(s['i0'],s['i1']); c=D['contrib'][sl].sum(0)*traj['dt']
        out.append(dict(i=s['i'],L=s['L'],T=s['T'],lead=names[int(c.argmax())],share=(c/max(c.sum(),1e-9)).round(3).tolist(),
                        w_peak_deg_s=[float(np.degrees(D[k][sl].max())) for k in ('w_wr','w_el','w_sh')],work_mJ=float(D['power_pos'][sl].sum()*traj['dt']*1000)))
    return out

# ---------------- 4. MOTION SIGNAL for the heartbeat model ----------------
def motion_signal(traj, D, fs=10.0):
    """Evenly sampled movement intensity. See README_motion_signal.md for every field."""
    t=traj['t']; dt=traj['dt']; te=np.arange(0,t[-1],1/fs); sm=lambda x: np.interp(te,t,gaussian_filter1d(x.astype(float),0.5/fs/dt,mode='nearest'))
    v=np.r_[0,np.linalg.norm(np.diff(traj['xyz'],axis=0),axis=1)/dt]
    P=sm(D['power_pos']); u_dyn=P/MUSCLE_EFF/WALK_NET_W
    sp=sm(v); rel=sp/max(np.percentile(sp,95),1e-9)
    return dict(t=te, hand_speed_cm_s=sp, wrist_acc_m_s2=sm(D['wrist_acc']), mech_power_W=P, motion_walk_units_dynamic=u_dyn,
                intensity_rel=np.clip(rel,0,3), on_canvas=np.interp(te,t,traj['on'].astype(float))>0.5, pause=np.interp(te,t,traj['pause'].astype(float))>0.5)

# ---------------- 5. the PRINTABLE object ----------------
def _tube(Q, r, sides=8):
    Q=np.asarray(Q,float); n=len(Q); T=_unit(np.gradient(Q,axis=0)); N=np.zeros((n,3)); a=np.array([0,0,1.]) if abs(T[0,2])<0.9 else np.array([1.,0,0])
    N[0]=_unit(np.cross(T[0],a)[None])[0]
    for i in range(1,n):                                           # parallel transport: no twisting of the tube skin
        v=N[i-1]-(N[i-1]@T[i])*T[i]; N[i]=v/max(np.linalg.norm(v),1e-9)
    B=np.cross(T,N); ang=np.arange(sides)*2*np.pi/sides
    V=(Q[:,None,:]+r[:,None,None]*(np.cos(ang)[None,:,None]*N[:,None,:]+np.sin(ang)[None,:,None]*B[:,None,:])).reshape(-1,3)
    i=np.arange(n-1)[:,None]*sides; j=np.arange(sides)[None,:]; j2=(j+1)%sides
    a_=i+j; b_=i+j2; c_=i+sides+j2; d_=i+sides+j
    F=np.r_[np.c_[a_.ravel(),b_.ravel(),c_.ravel()],np.c_[a_.ravel(),c_.ravel(),d_.ravel()]]
    c0=len(V); c1=c0+1; V=np.r_[V,Q[:1],Q[-1:]]; jj=np.arange(sides); j3=(jj+1)%sides
    F=np.r_[F,np.c_[np.full(sides,c0),j3,jj],np.c_[np.full(sides,c1),(n-1)*sides+jj,(n-1)*sides+j3]]
    return V,F
def _box(x0,x1,y0,y1,z0,z1):
    V=np.array([[x0,y0,z0],[x1,y0,z0],[x1,y1,z0],[x0,y1,z0],[x0,y0,z1],[x1,y0,z1],[x1,y1,z1],[x0,y1,z1]],float)
    F=np.array([[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],[1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]]); return V,F
def mesh_check(V,F):
    e=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],axis=1); _,cnt=np.unique(e,axis=0,return_counts=True)
    de=np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]; key=set(map(tuple,de.tolist())); twin=all((b,a) in key for a,b in key)
    vol=float(np.einsum('ij,ij->i',V[F[:,0]],np.cross(V[F[:,1]],V[F[:,2]])).sum()/6)
    return dict(verts=int(len(V)),faces=int(len(F)),every_edge_shared_by_2=bool((cnt==2).all()),edges_bad=int((cnt!=2).sum()),consistent_winding=bool(twin),signed_volume_mm3=vol)
def write_stl(path,V,F):
    n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); n=n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)
    rec=np.zeros(len(F),dtype=[('n','<f4',3),('v','<f4',(3,3)),('a','<u2')]); rec['n']=n; rec['v']=V[F]
    with open(path,'wb') as f: f.write(b'hand path'.ljust(80,b' ')); f.write(np.uint32(len(F)).tobytes()); f.write(rec.tobytes())
def write_obj(path,groups):
    with open(path,'w') as f:
        off=1
        for name,V,F in groups:
            f.write('o %s\n'%name); f.write(''.join('v %.3f %.3f %.3f\n'%tuple(v) for v in V)); f.write(''.join('f %d %d %d\n'%tuple(t+off) for t in F)); off+=len(V)
def hand_path_mesh(traj, scale=0.25, region=None, z_exag=1.0, r_can=(0.8,2.0), r_air=0.5, step_mm=0.6, plate_mm=2.0, sides=8):
    """Tube along the whole hand path. Units of the mesh: millimetres at print size (scale 0.25 = 1:4).
    On the canvas the tube is THICK WHERE THE HAND WAS SLOW (radius r_can[0]..r_can[1] mm); in the air it is a thin wire (r_air mm).
    region=(x0,y0,x1,y1) in canvas cm sets the base plate; default = whole canvas. Returns dict of (V,F) shells + checks."""
    xyz=traj['xyz'].copy(); on=traj['on']; dt=traj['dt']; v=np.r_[0,np.linalg.norm(np.diff(xyz,axis=0),axis=1)/dt]; v=gaussian_filter1d(v,3)
    v95=np.percentile(v[on],95); slow=1-np.clip(v/v95,0,1)
    x0,y0,x1,y1=region if region is not None else (0,0,CANVAS_W,CANVAS_H); k=10*scale
    M=np.c_[(xyz[:,0]-x0)*k,(y1-xyz[:,1])*k,xyz[:,2]*k*z_exag]         # mm; y up on the plate
    rad=np.where(on,r_can[0]+(r_can[1]-r_can[0])*slow,r_air); rad=gaussian_filter1d(rad,2); M[:,2]+=np.where(on,rad,np.maximum(rad,0))  # tubes sit on the plate
    M[:,2]=gaussian_filter1d(M[:,2],1.5)
    d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(M,axis=0),axis=1))]; keep=d[-1]>0; s=np.arange(0,d[-1],step_mm)
    Q=np.c_[[np.interp(s,d,M[:,j]) for j in range(3)]].T; R=np.interp(s,d,rad); O=np.interp(s,d,on.astype(float))>0.5
    shells={}; shells['path_all']=_tube(Q,R,sides)
    def pieces(mask):
        Vs=[];Fs=[];off=0; idx=np.nonzero(np.diff(np.r_[0,mask.astype(int),0]))[0].reshape(-1,2)
        for a,b in idx:
            a2=max(a-1,0); b2=min(b+1,len(Q))
            if b2-a2<3: continue
            V,F=_tube(Q[a2:b2],R[a2:b2],sides); Vs.append(V); Fs.append(F+off); off+=len(V)
        return (np.concatenate(Vs),np.concatenate(Fs)) if Vs else (np.zeros((0,3)),np.zeros((0,3),int))
    shells['path_canvas']=pieces(O); shells['path_air']=pieces(~O)
    shells['plate']=_box(0,(x1-x0)*k,0,(y1-y0)*k,-plate_mm,0.15)       # top face 0.15 mm into the tubes so they fuse
    info=dict(scale=scale, plate_mm=[(x1-x0)*k,(y1-y0)*k,plate_mm], path_length_mm=float(d[-1]), z_exag=z_exag,
              min_diameter_mm=dict(on_canvas=2*r_can[0], in_air=2*r_air), max_height_mm=float(Q[:,2].max()),
              checks={n:mesh_check(*sh) for n,sh in shells.items()})
    return shells, info

# ---------------- synthetic test strokes ----------------
def synthetic(seed=3):
    """Three kinds of marks: short parallel dashes, concentric swirl arcs, long sweeps. NOT the painting."""
    rng=np.random.default_rng(seed); S=[]
    for row in range(6):                                            # dashes, lower left, in rows (worked back and forth)
        xs=np.arange(6,40,2.2); xs=xs if row%2==0 else xs[::-1]
        for x in xs:
            L=rng.uniform(1.4,2.8); a=np.radians(-35+rng.normal(0,6)); c=np.array([x+rng.normal(0,.2),52+row*3.2+rng.normal(0,.2)])
            d=np.array([np.cos(a),np.sin(a)])*L/2; S.append(dict(pts=np.linspace(c-d,c+d,12),width_mm=4,kind='dash'))
    c=np.array([52.,28.])                                           # swirl arcs around one centre
    for ring,R in enumerate(np.arange(3.5,14.1,1.5)):
        th=rng.uniform(0,2*np.pi); n=int(2*np.pi*R/6.5)
        for _ in range(n):
            arc=rng.uniform(3.5,7.5)/R; a=np.linspace(th,th+arc,24); S.append(dict(pts=c+R*np.c_[np.cos(a),np.sin(a)],width_mm=5,kind='arc')); th+=arc+rng.uniform(0.6,1.4)/R
    for i in range(10):                                             # long wavy sweeps across the top
        x=np.linspace(8+rng.uniform(0,6),8+rng.uniform(22,34),40)+i*4.5; y=9+i*1.1+2.2*np.sin((x-x[0])/9.+i)
        S.append(dict(pts=np.c_[x,y],width_mm=6,kind='sweep'))
    for i,s in enumerate(S): s.update(id=i,order=i,directed=True)
    return S
