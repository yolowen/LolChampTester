# where along a clip the skirt cuts through the lance: triangles crossing at each moment, whole lance
import sys; sys.path.insert(0, r"C:\Champ Tester\scripts"); NAMES=sys.argv[sys.argv.index('--')+1].split(','); STEP=int(sys.argv[-1]); sys.argv=["x"]
import bpy, hadal_jelly as J, hadal_idea_poses as I
from hadal_jelly import *
p=I.start()
g=T.groups(p.o); print('GROUPS',{k:len(v) for k,v in g.items()} if isinstance(g,dict) else g)
for n in NAMES:
    R=J.clipdata(p,n); out=[]
    for i in range(0,len(R),STEP):
        J.load(p,R,i/FPS); X=p.mesh(); a=p.tree('rock',P=X); b=p.tree('skirt',P=X); c=len(a.overlap(b)); out.append((i/FPS,c))
    print('SKL',n,'moments with contact',sum(c>0 for _,c in out),'of',len(out),' '.join(f'{t:.1f}:{c}' for t,c in out if c))
