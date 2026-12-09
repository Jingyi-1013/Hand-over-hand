# Does the stroke measurement return the true mark size, or its own scale?  Paint two fake canvases with KNOWN marks and measure them with pipe.py.
#   A: marks 3 cm x 4.5 mm (Starry-Night-like)      B: marks 20 cm x 10 mm (long sweeps)     both gently curved, overlapping, with bristle streaks and colour drift along the mark
import sys; sys.path.append('.')
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
PX=25.2242; S=60.0; W=int(S*PX); rng=np.random.default_rng(5)
def canvas(Lcm,wcm,n,name,drift):
    A=np.full((W,W,3),120,np.float32); pal=np.array([[40,60,120],[70,100,160],[200,190,90],[60,110,90],[150,170,200],[30,40,70],[220,210,150]],float)
    for i in range(n):
        x,y=rng.uniform(-5,S+5,2); a=rng.uniform(0,np.pi); curv=rng.normal(0,1/(4*Lcm)); t=np.linspace(-Lcm/2,Lcm/2,int(Lcm*PX)); th=a+curv*t
        px=(x+np.cumsum(np.cos(th))*(t[1]-t[0]))*PX; py=(y+np.cumsum(np.sin(th))*(t[1]-t[0]))*PX
        m=Image.new('L',(W,W),0); d=ImageDraw.Draw(m); d.line(list(zip(px,py)),fill=255,width=max(2,int(wcm*PX))); M=np.asarray(m)>0
        if not M.any(): continue
        c=pal[rng.integers(len(pal))]+rng.normal(0,12,3)
        yy,xx=np.nonzero(M); u=(xx-x*PX)*np.cos(a)+(yy-y*PX)*np.sin(a); v=-(xx-x*PX)*np.sin(a)+(yy-y*PX)*np.cos(a)
        streak=6*np.sin(v/PX*2*np.pi/0.08+rng.uniform(0,6))+rng.normal(0,3,len(u))                    # bristle streaks every 0.8 mm across the mark
        A[yy,xx]=c[None]+(drift*u/(Lcm*PX))[:,None]+streak[:,None]
    A=ndi.gaussian_filter(A,(0.6,0.6,0)); Image.fromarray(np.clip(A,0,255).astype(np.uint8)).save(f'synth/{name}.png')
canvas(3.0,0.45,9000,'A_3cm',drift=float(sys.argv[1]) if len(sys.argv)>1 else 20)
canvas(20.0,1.0,900,'B_20cm',drift=float(sys.argv[1]) if len(sys.argv)>1 else 20)
