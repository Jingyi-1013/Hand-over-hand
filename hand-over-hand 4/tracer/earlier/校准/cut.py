# cut six more 9x9 cm patches (4356 px at 483.9 px/cm) from the original scan; save each at half resolution (242 px/cm) for the bristle-track tracer.  Also half-res copies of the four patches cut by ../起伏.
import sys; sys.path.insert(0,'../校准'); from cal import *
S=4356; NEW={'moon':(37700,1900),'sky_upper_left':(2400,1500),'sky_right':(30000,14500),'hills':(29000,21800),'sky_upper_mid':(19400,1500),'foreground':(13500,29000)}
OLD={"swirl":(20544,10168),"star":(13416,16520),"cypress":(8072,23224),"village":(22776,26048)}
t=time.time(); im=Image.open('../星夜/src/starry_original_44567x35291.jpg'); im.load(); print('decoded',im.size,round(time.time()-t),'s',flush=True)
for k,(x,y) in {**NEW,**OLD}.items():
    c=im.crop((x,y,x+S,y+S)).convert('RGB'); c.resize((S//2,S//2),Image.LANCZOS).save(f'work/patch_{k}_242.png'); c.resize((726,726),Image.LANCZOS).save(f'work/patch_{k}_view.jpg',quality=88); print(k,flush=True)
json.dump({k:[v[0],v[1]] for k,v in {**NEW,**OLD}.items()},open('out/patch_origins_px.json','w'))
