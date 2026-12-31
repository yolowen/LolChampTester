"""phone_pictures.py - cuts one wide picture into tall ones that read well on a phone (yolowen sometimes follows from there: "can you resend the photos in a mobile friendly format?", 2026-12-29).
  blender -b -t 3 --python scripts/phone_pictures.py -- <wide.jpg> <folder> name1,name2      writes <folder>/phone_<name>.jpg, one per row
The wide picture: every row is a title strip 84 high over four pictures of 1066 x 720, 1072 apart (I, T, Y below). In the tall one the title is on top and the four stand under each other. Use full paths."""
import bpy,numpy as np,sys
src,dst,names=sys.argv[-3:]; i=bpy.data.images.load(src); w,h=i.size; p=np.empty(w*h*4,np.float32); i.pixels.foreach_get(p); p=p.reshape(h,w,4)[::-1]; I,T,Y=1072,84,720; print('SIZE',w,h)
for r,n in enumerate(names.split(',')):
    y=r*(Y+T); parts=[p[y:y+T,:I-6]]
    for c in range(4): parts.append(p[y+T:y+T+720,c*I:c*I+I-6]); parts.append(np.tile(np.array([.07,.075,.1,1],np.float32),(8,I-6,1)))
    A=np.concatenate(parts,0)[::-1]; o=bpy.data.images.new(n,A.shape[1],A.shape[0]); o.pixels.foreach_set(np.ascontiguousarray(A).ravel()); o.filepath_raw=f'{dst}/phone_{n}.jpg'; o.file_format='JPEG'; o.save(); print(n,A.shape)
