import sys; sys.path.append('.')
import numpy as np, json, pickle
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
J=lambda f: json.load(open(f))
REACH=81.4
def cover(w,h,r,step=10.0):
    gx,gy=np.meshgrid(np.arange(2.5,w,5),np.arange(2.5,h,5)); pts=np.c_[gx.ravel(),gy.ravel()]; cx,cy=np.meshgrid(np.arange(0,w+step,step),np.arange(0,h+step,step)); C=np.c_[cx.ravel(),cy.ravel()]
    D=np.hypot(pts[:,None,0]-C[None,:,0],pts[:,None,1]-C[None,:,1])<=r; left=np.ones(len(pts),bool); n=0
    while left.any(): j=int(np.argmax((D&left[:,None]).sum(0))); left&=~D[:,j]; n+=1
    return n
r90=float(np.sqrt((0.9*REACH)**2-40**2)); POS={k:cover(w,h,r90) for k,(w,h) in dict(sn=(92.1,73.7),ag=(178.4,198.2),wl=(424.8,200.),trip=(1276.,200.)).items()}
F={k:J(f'work/{k}_flow.json') for k in ('sn25','monet25','sn10','ag10','wl10','synA','synB')}
S={k:J(f'work/{k}_stats.json') for k in ('sn25_cap6','monet25_cap6','sn10_cap6','ag10_cap6','wl10_cap6','synA_cap6','synB_cap6','sn25_cap400','monet25_cap400','synB_cap400')}
res=dict(body_positions_at_90pct_reach_40cm_standoff=POS,reach_on_canvas_cm=round(r90,1),flow=F,strokes=S,extra=J('work/extra.json'))
json.dump(res,open('results.json','w'),indent=1,ensure_ascii=False)
CV,CM,CW='#1f3a93','#2e8b57','#b5651d'
import textwrap
def cap(x,y,t,w=58,fs=11.5): fig.text(x,y,textwrap.fill(t,w),fontsize=fs,va='top',color='#222',linespacing=1.35)
fig=plt.figure(figsize=(12,22),dpi=150); fig.patch.set_facecolor('#f4f2ee')
fig.text(0.04,0.982,'Two paintings, two bodies?',fontsize=31,weight='bold',va='top')
fig.text(0.04,0.960,'The same measurements on van Gogh\'s Starry Night and on two late Monet canvases at MoMA.\nFirst pass, 2 Dec 2026.',fontsize=13.5,va='top',color='#333',linespacing=1.35)
# ---- row 1: same physical scale ----
fig.text(0.04,0.928,'ALL DRAWN AT ONE SCALE',fontsize=11,color='#777',va='top',weight='bold')
ax=fig.add_axes([0.04,0.772,0.92,0.150]); ax.set_facecolor('#f4f2ee')
def put(img,x,y,w,h):
    im=Image.open(img).convert('RGB'); im.thumbnail((1400,1400)); ax.imshow(np.asarray(im),extent=(x,x+w,y+h,y),aspect='equal',zorder=2); ax.add_patch(Rectangle((x,y),w,h,fill=False,lw=1.2,ec='k',zorder=3))
put('../星夜/work/starry_r8.png',0,200-73.7,92.1,73.7); put('src_monet_agapanthus/Claude_Monet_-_Agapanthus.jpg',170,200-198.2,178.4,198.2)
x0=425
for i in range(3):
    if i==0: put('src_monet_triptych/Claude_Monet_-_Reflections_of_Clouds_on_the_Water-Lily_Pond.jpg',x0,0,424.8,200)
    else: ax.add_patch(Rectangle((x0+i*425.6,0),424.8,200,fill=True,fc='#e3e0d8',lw=1.2,ec='k',zorder=2)); ax.text(x0+i*425.6+212,100,'panel not\nmeasured',ha='center',va='center',fontsize=11,color='#666')
ax.plot([0,100],[95,95],lw=5,color='k',solid_capstyle='butt'); ax.text(0,72,'1 metre',va='center',fontsize=13,weight='bold')
ax.text(0,212,'Starry Night\n1889, age 36\n74 x 92 cm',fontsize=10.5,va='top',color=CV,weight='bold',linespacing=1.3)
ax.text(170,212,'Monet, Agapanthus\n1914-26, age 73-86\n198 x 178 cm',fontsize=10.5,va='top',color=CM,weight='bold',linespacing=1.3)
ax.text(x0,212,'Monet, Water Lilies (triptych), 1914-26 · 200 x 1276 cm\nthree panels of 200 x 425 cm · one panel measured',fontsize=10.5,va='top',color=CW,weight='bold',linespacing=1.3)
ax.set_xlim(-5,x0+3*425.6+5); ax.set_ylim(300,-5); ax.axis('off')
# ---- row 2 left ----
def geomL(tag):
    G=pickle.load(open(f'work/{tag}_geom.pkl','rb')); L=np.array([r['L'] for r in G['rec']]); a=np.array([r['area'] for r in G['rec']]); return L[a>=0.25]
ax=fig.add_axes([0.075,0.575,0.40,0.165]); bins=np.logspace(np.log10(0.5),np.log10(40),40); mx=0
for tag,c,lab,ls in (('sn25_cap6',CV,'Starry Night','-'),('monet25_cap6',CM,'Agapanthus','-'),('wl10_cap6',CW,'Water Lilies panel','-'),('synB_cap6','#c0392b','TEST: 20 cm marks','--')):
    h,_=np.histogram(geomL(tag),bins); h=h/h.sum(); mx=max(mx,h.max()); ax.plot(np.sqrt(bins[1:]*bins[:-1]),h,color=c,lw=2.6,ls=ls,label=f'{lab}: median {np.median(geomL(tag)):.1f} cm')
ax.set_ylim(0,mx*1.75); ax.set_xscale('log'); ax.set_xticks([0.5,1,2,5,10,20,40]); ax.set_xticklabels(['0.5','1','2','5','10','20','40'],fontsize=12); ax.set_yticks([]); ax.set_xlabel('length of one mark, cm',fontsize=13); ax.legend(fontsize=10.5,frameon=False,loc='upper right')
ax.set_title('A. Yesterday\'s stroke method',fontsize=15,weight='bold',loc='left'); [ax.spines[s].set_visible(False) for s in ('top','right','left')]
cap(0.075,0.542,'It reads about 2 cm on all three paintings, and also on a test canvas we painted with 20 cm marks. So this number belongs to the method (it cuts a mark wherever another mark crosses it), not to the painter.')
# ---- row 2 right ----
ax=fig.add_axes([0.555,0.575,0.40,0.165]); bins=np.logspace(np.log10(0.3),np.log10(60),36); mx=0
for k,c,lab,ls in (('sn25',CV,'Starry Night','-'),('monet25',CM,'Agapanthus','-'),('wl10',CW,'Water Lilies panel','-'),('synB','#c0392b','TEST: 20 cm marks','--'),('synA','#888','TEST: 3 cm marks','--')):
    run=np.load(f'work/{k}_flow.npz')['run']; h,_=np.histogram(run,bins); h=h/h.sum(); mx=max(mx,h.max()); ax.plot(np.sqrt(bins[1:]*bins[:-1]),h,color=c,lw=2.6,ls=ls,label=f'{lab}: median {np.median(run):.1f} cm')
ax.set_ylim(0,mx*1.95); ax.set_xscale('log'); ax.set_xticks([0.5,1,2,5,10,20,50]); ax.set_xticklabels(['0.5','1','2','5','10','20','50'],fontsize=12); ax.set_yticks([]); ax.set_xlabel('how far the colour stays the same along the paint, cm',fontsize=12.5); ax.legend(fontsize=10.5,frameon=False,loc='upper right')
ax.set_title('B. A second measure (no outlines)',fontsize=15,weight='bold',loc='left'); [ax.spines[s].set_visible(False) for s in ('top','right','left')]
cap(0.555,0.542,'This one does tell the two test canvases apart. On the real paintings Monet\'s visible runs come out SHORTER than van Gogh\'s: his marks are layered over each other, so no single one stays visible for long.')
# ---- row 3 left ----
ax=fig.add_axes([0.075,0.305,0.40,0.150]); names=['fingers\n≤3 cm','wrist\n3–10 cm','forearm\n10–30 cm','whole arm\n>30 cm']; x=np.arange(4); wb=0.26
for i,(k,c,lab) in enumerate((('sn25',CV,'Starry Night'),('monet25',CM,'Agapanthus'),('wl10',CW,'Water Lilies panel'))):
    v=list(F[k]['band_share_of_painted_area'].values()); ax.bar(x+(i-1)*wb,np.array(v)*100,wb,color=c,label=lab)
    for xi,vi in zip(x,v): ax.text(xi+(i-1)*wb,vi*100+1.5,f'{vi*100:.0f}',ha='center',fontsize=10)
ax.set_xticks(x); ax.set_xticklabels(names,fontsize=11.5); ax.set_ylabel('% of painted surface',fontsize=12); ax.set_ylim(0,88); ax.legend(fontsize=11,frameon=False); [ax.spines[s].set_visible(False) for s in ('top','right')]
ax.set_title('C. Which joint the visible marks need',fontsize=15,weight='bold',loc='left')
cap(0.075,0.262,'By the size of the marks you can see (measure B), all three are finger-and-wrist paintings. The marks alone do not show a bigger arm in Monet. The joint bands are typical ranges, an inference, not a measurement of either painter.')
# ---- row 3 right ----
ax=fig.add_axes([0.555,0.292,0.41,0.168]); ax.axis('off'); ax.set_title('D. What does differ',fontsize=15,weight='bold',loc='left')
rows=[('','Starry\nNight','Agapan-\nthus','W. Lilies\npanel'),
      ('canvas area, m²','0.68','3.54','8.50'),
      ('places the body must stand *',str(POS['sn']),str(POS['ag']),str(POS['wl'])),
      ('mark width, mm (B)',f"{F['sn25']['width_star_mm']}",f"{F['monet25']['width_star_mm']}",f"{F['wl10']['width_star_mm']}"),
      ('marks in parallel runs (A)',f"{S['sn25_cap6']['strokes(>=1cm)_in_runs_of_3+']*100:.0f}%",f"{S['monet25_cap6']['strokes(>=1cm)_in_runs_of_3+']*100:.0f}%",f"{S['wl10_cap6']['strokes(>=1cm)_in_runs_of_3+']*100:.0f}%"),
      ('colour contrast, ΔE (B)',f"{F['sn25']['plateau_dE']:.0f}",f"{F['monet25']['plateau_dE']:.0f}",f"{F['wl10']['plateau_dE']:.0f}"),
      ('image used, px per cm','25','25','10.6')]
for i,r in enumerate(rows):
    y=0.90-i*0.135
    for j,(t,xx) in enumerate(zip(r,(0.0,0.60,0.74,0.88))): ax.text(xx,y,t,fontsize=11.8 if i else 10.8,weight='bold' if (i==0 or j==0) else 'normal',color=('k',CV,CM,CW)[j] if i==0 else 'k',transform=ax.transAxes,va='center',linespacing=1.15)
    if i: ax.plot([0,1],[y+0.068,y+0.068],color='#ccc',lw=0.8,transform=ax.transAxes)
cap(0.555,0.262,f'* Geometry, not a reading of the paint: an arm of 81 cm to the brush tip, used at 90%, 40 cm from the canvas, reaches a circle of {r90:.0f} cm radius. The whole triptych needs {POS["trip"]} such places. Longer brushes would lower the Monet counts. On a random test canvas 17–21% of marks fall in "runs", so only van Gogh is above chance there.')
# ---- bottom ----
ax=fig.add_axes([0.04,0.030,0.92,0.150]); ax.axis('off'); ax.add_patch(Rectangle((0,0),1,1,transform=ax.transAxes,fc='white',ec='#bbb',lw=1))
ax.text(0.02,0.90,'THE BODY EACH PAINTING REQUIRED',fontsize=12,weight='bold',color='#777',transform=ax.transAxes,va='center')
ax.text(0.02,0.73,'The Starry Night',fontsize=15,weight='bold',color=CV,transform=ax.transAxes,va='center')
ax.text(0.02,0.61,'One place to sit or stand. Fingers and wrist. Marks kept apart, side by side, in runs that keep a beat.',fontsize=12.8,transform=ax.transAxes,va='center')
ax.text(0.02,0.45,'The Monet canvases',fontsize=15,weight='bold',color=CM,transform=ax.transAxes,va='center')
ax.text(0.02,0.33,'Marks of the same small size on a surface 5 to 37 times larger: a body that has to move, up, down and along the wall.',fontsize=12.8,transform=ax.transAxes,va='center')
ax.text(0.02,0.12,'So far the two bodies show in the SIZE OF THE CANVAS and in HOW THE MARKS ARE LAID (apart vs. layered), not in the size\nof a single mark. Whatever long sweeps Monet made are hidden under later layers; this image analysis could not recover them.',fontsize=11.6,transform=ax.transAxes,va='center',color='#222',linespacing=1.35)
fig.text(0.04,0.012,'Images: Wikimedia Commons, public domain (Starry Night: Google Arts & Culture scan; Monet: MoMA digital images). Sizes: moma.org collection records.',fontsize=8.5,color='#666')
out='两幅画，两个身体 — 第一版 (2026-12-02).jpg'
fig.savefig('work/sheet.png',facecolor=fig.get_facecolor()); Image.open('work/sheet.png').convert('RGB').save(out,quality=90); print('saved',out,POS,r90)
