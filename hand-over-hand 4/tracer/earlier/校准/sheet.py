import sys; sys.path.insert(0,'../校准'); from cal import *
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from PIL import ImageDraw, ImageFont
R=json.load(open('out/bench_scores.json')); cal=json.load(open('out/calibration.json')); F=json.load(open('out/final_numbers.json')); sn=cal['starry_night']
W=1800
# ---------- calibration plots
fig,ax=plt.subplots(1,2,figsize=(18,8.6),dpi=100); cols={1:'#1f77b4',2:'#ff7f0e',4:'#d62728'}; lab_={1:'painted once',2:'painted over, 2 layers',4:'painted over, 4 layers'}
for c in (1,2,4):
    rr=[r for r in R if r['cover']==c]; ax[0].plot([r['laid_med'] for r in rr],[r['cap6']['med_main'] for r in rr],'o-',color=cols[c],ms=11,lw=3,label=lab_[c])
ax[0].plot([0.5,16],[0.5,16],'k--',lw=1.5); ax[0].text(9.2,11.2,'a correct method\nwould sit on this line',fontsize=15,rotation=38); ax[0].axhspan(1.9-0.05,1.9+0.05,color='#7a3cff',alpha=0.9); ax[0].text(0.6,2.25,'what it read on The Starry Night: 1.9 cm',fontsize=16,color='#7a3cff')
ax[0].set_xlim(0.5,16); ax[0].set_ylim(0,16); ax[0].set_xlabel('TRUE median stroke length on the test canvas (cm)',fontsize=17); ax[0].set_ylabel('what the OLD method reads (cm)',fontsize=17); ax[0].set_title('OLD method (12/1 regions): reads 1.6–4 cm\nwhatever was painted (0.8–13.5 cm)',fontsize=21,loc='left'); ax[0].legend(fontsize=15,loc='upper left'); ax[0].tick_params(labelsize=15); ax[0].grid(alpha=0.3)
for c in (1,2,4):
    rr=[r for r in R if r['cover']==c]; ax[1].plot([r['seed_vis'][1] for r in rr],[r['k0.5']['q'][1] for r in rr],'o',color=cols[c],ms=12,label=lab_[c])
x=np.linspace(0.4,13,50); ax[1].plot(x,x,'k--',lw=1.5); f=cal['calibration_colour_k0.5']['q50']['factor95']; ax[1].fill_between(x,x/f,x*f,color='k',alpha=0.08); ax[1].axhline(sn['raw_k0.5_q25_50_75_90'][1],color='#7a3cff',lw=4); ax[1].text(4.2,sn['raw_k0.5_q25_50_75_90'][1]*0.62,'reading on The Starry Night: 1.8 cm',fontsize=16,color='#7a3cff')
ax[1].set_xscale('log'); ax[1].set_yscale('log'); ax[1].set_xticks([0.5,1,2,5,10]); ax[1].set_xticklabels(['0.5','1','2','5','10']); ax[1].set_yticks([0.5,1,2,5,10]); ax[1].set_yticklabels(['0.5','1','2','5','10'])
ax[1].set_xlabel('TRUE visible stretch on the test canvas (cm, median)',fontsize=17); ax[1].set_ylabel('what the NEW method reads (cm)',fontsize=17); ax[1].set_title('NEW method (follow the colour until it jumps):\ntracks what is visible, within a factor of about %.1f'%f,fontsize=21,loc='left'); ax[1].legend(fontsize=15,loc='upper left'); ax[1].tick_params(labelsize=15); ax[1].grid(alpha=0.3,which='both')
plt.tight_layout(); fig.savefig('work/_cal.png',dpi=100); plt.close(fig)
# ---------- text blocks
def font(sz,b=False):
    for p in (('/System/Library/Fonts/Supplemental/Arial Bold.ttf' if b else '/System/Library/Fonts/Supplemental/Arial.ttf'),'/System/Library/Fonts/Helvetica.ttc'):
        try: return ImageFont.truetype(p,sz)
        except Exception: pass
def wrap(d,t,f,w):
    out=[]
    for para in t.split('\n'):
        line=''
        for word in para.split(' '):
            if d.textlength((line+' '+word).strip(),font=f)<=w: line=(line+' '+word).strip()
            else: out.append(line); line=word
        out.append(line)
    return out
def block(lines,pad=40,bg=(255,255,255)):
    """lines: list of (text, size, bold, colour)"""
    im=Image.new('RGB',(W,4000),bg); d=ImageDraw.Draw(im); y=pad
    for t,sz,b,colr in lines:
        f=font(sz,b)
        for ln in wrap(d,t,f,W-2*pad): d.text((pad,y),ln,font=f,fill=colr); y+=int(sz*1.32)
        y+=int(sz*0.35)
    return im.crop((0,0,W,y+pad//2))
K=(20,20,20); G=(90,90,90)
head=block([('Calibration: how long are the strokes, and which of today\'s numbers change',50,True,K),
 ('2 Dec 2026 · The Starry Night · the stroke-measuring method was tested on 15 test canvases where every stroke is known',27,False,G),
 ('The old method cannot tell short strokes from long ones. Its "1.9 cm" and "7,736 marks" describe the method, not the painting. A second method that passes the test says: what is VISIBLE of a mark runs on for about 1–3 cm in the sky. How long the hand actually travelled per stroke cannot be read from a photograph if he painted over his own marks.',33,False,K)])
rk=F['ranges']; f95=cal['calibration_colour_k0.5']['q50']['factor95']
STAT={'STANDS':(20,120,60),'CHANGES':(190,110,0),'WITHDRAWN':(180,30,30),'HYPOTHESIS':(60,60,160)}
rows=[('7,736 marks','WITHDRAWN','Not a count. The method gave 0.85–1.38 pieces per cm² on every test canvas, while the true number was 0.2–8.4. New range: about %s–%s strokes laid; %s–%s pieces visible.'%tuple('{:,}'.format(int(round(v,-2))) for v in (rk['laid'][0],rk['laid'][1],rk['pieces'][0],rk['pieces'][1]))),
 ('median mark 1.9 cm','CHANGES','VISIBLE stretch: about %.1f–%.1f cm (median by area; reading %.1f cm, error factor %.1f). Outside the dark areas: quarter under 0.7, half under 1.5, 90%% under 5 cm. LAID stroke: equal to that where he painted once, 2–7 times longer where he painted over his own marks. Range 1.5–13.5 cm.'%(sn['visible_q50_cm'][0],sn['visible_q50_cm'][2],sn['raw_k0.5_q25_50_75_90'][1],f95)),
 ('136 m of brush path','CHANGES','Visible paint path about 65–155 m. Path the brush really travelled on canvas: at least that, up to about 550 m if he painted over his own marks.'),
 ('71% finger-scale, nothing at forearm scale','WITHDRAWN','The old method could not have seen a long stroke. What we can say: %d%% of the painted area is in visible stretches up to 3 cm, %d%% in 3–10 cm, %d%% over 10 cm. %d%% of the long ones are in the dark cypress and hills, where colour cannot show where one stroke ends. In the sky: %d%% over 10 cm.'%(round(100*sn['raw_share_of_painted_area_by_visible_stretch']['<=3']),round(100*sn['raw_share_of_painted_area_by_visible_stretch']['3-10']),round(100*sn['raw_share_gt10']),round(100*F['share_of_all_gt10_that_is_dark']),round(100*F['share_gt10_not_dark']))),
 ('0.3 s per mark','WITHDRAWN','An assumed tempo multiplied by a method-bound length.'),
 ('42 min on canvas, 83 min in all','WITHDRAWN','Scales with the path (65 to 550 m) and with the tempo, which is still a free number.'),
 ('about 150 m in the air; "more than half of the hand\'s journey never touched the canvas"','WITHDRAWN','Depends on the number of marks, on their order (evidence for 6%) and on assumed lift heights.'),
 ('40% of marks in parallel runs','STANDS','As a share: 40% (old pieces), 31–37% (pieces without the size cap), against 10–21% for randomly placed marks. Test canvases painted lane by lane give 38–50%. The counts (309 runs, 4 marks per run, 4.6 mm apart) are method-bound: indicative only.'),
 ('"one mark is shorter than a heartbeat"','WITHDRAWN','Rested on 0.3 s per mark.'),
 ('"one run is about one breath"','HYPOTHESIS','Never a measurement. No number supports it now. It is what the living-painter test can check.')]
# table image
im=Image.new('RGB',(W,6000),(255,255,255)); d=ImageDraw.Draw(im); y=30; d.text((40,y),'What happens to each number already given',font=font(44,True),fill=K); y+=80
c1,c2=40,620; w1,w2=540,W-c2-40
for a,s,why in rows:
    f1=font(34,True); f2=font(30); fs=font(34,True); l1=wrap(d,a,f1,w1); l2=wrap(d,why,f2,w2); y0=y
    for ln in l1: d.text((c1,y),ln,font=f1,fill=K); y+=44
    y1=y; y=y0; d.text((c2,y),s,font=fs,fill=STAT[s]); y+=48
    for ln in l2: d.text((c2,y),ln,font=f2,fill=K); y+=40
    y=max(y,y1)+26; d.line((40,y-12,W-40,y-12),fill=(200,200,200),width=2)
table=im.crop((0,0,W,y+20))
P=json.load(open('out/patches_bristle.json')); meds=sorted(v['bristle_q25_50_75_90'][1] for v in P.values())
note=block([('How to read the two pictures above and the six pairs below',36,True,K),
 ('Test canvases: 15, painted by program with known strokes (median 0.8 to 13.5 cm), once, twice or four times over, in colours sampled from the painting, with bristle streaks and paint running out.',28,False,K),
 ('A third method, at full scan resolution on ten 9 × 9 cm patches, asks how far the pattern of bristle tracks continues. It reads %.1f–%.1f cm (median). On the test canvases it reads low when paint is layered, so it is a lower guide, not a measurement.'%(meds[0],meds[-1]),28,False,K),
 ('Real-hand check on van Gogh\'s own pen drawing of the same picture (2,386 separate pen dashes, true median 0.82 cm, 1.35 cm weighted by length): the old method reads 1.7–1.8 cm, the new one 1.0 cm.',28,False,K),
 ('Not settled by any of this: how much he painted over his own marks; where each stroke starts; the order. A height map of the paint would show the crossings.',28,False,K)])
crops=Image.open('out/crops_old_vs_new.jpg'); calim=Image.open('work/_cal.png').convert('RGB'); calim=calim.resize((W,int(calim.height*W/calim.width)),Image.LANCZOS); crops=crops.resize((W,int(crops.height*W/crops.width)),Image.LANCZOS)
parts=[head,calim,table,note,crops]; Hh=sum(p.height for p in parts); S=Image.new('RGB',(W,Hh),(255,255,255)); y=0
for p in parts: S.paste(p,(0,y)); y+=p.height
S.save('校准 — 笔触到底多长，哪些数要改 (2026-12-02).jpg',quality=88); print(S.size); json.dump([dict(number=a,status=s,reason=w) for a,s,w in rows],open('out/consequences.json','w'),indent=1,ensure_ascii=False)
for i,(a,b) in enumerate(((0,1500),(1500,3300),(3300,4700))): S.crop((0,a,W,min(b,Hh))).resize((1200,int((min(b,Hh)-a)*1200/W))).save(f'work/_s{i}.jpg',quality=80)
