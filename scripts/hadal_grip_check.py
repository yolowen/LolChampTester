import sys; sys.path.insert(0, r"C:\Champ Tester\scripts"); sys.argv=['x']
import bpy, hadal_jelly as J, hadal_idea_poses as I
from hadal_jelly import *
p=I.start(); H_=J.H.GRIP
def off(): q=V3(p.F('hand_R')@V3(H_)); m=p.M['trident']; return (q-m.to_translation()).cross((m.to_3x3()@Vector((0,1,0))).normalized()).length
for n in ('plant','bell','watch','listen'):
    c=J.CL[n]; p.sgn={}; p.tw={}; r=[]
    for t in np.arange(0,min(c['length'],1.1 if n=='bell' else 9),.04 if n in('plant','bell') else .2): J.body(p,c,t); r.append(off())
    print('GRIP',n,'worst %.2f'%max(r),' '.join('%.0f'%(x*100) for x in r),flush=True)
