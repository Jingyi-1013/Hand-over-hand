import sys; sys.path.insert(0,'../校准'); from cal import *
tag=sys.argv[1]; B=pickle.load(open(f'bench/{tag}.pkl','rb')); img,idm=render(B['strokes'],242.0,(10.,10.,19.,19.),mess=1.0); Image.fromarray(img).save(f'work/{tag}_p242.png'); np.save(f'work/{tag}_p242_id.npy',idm); print(tag,'ok')
