"""sound_picture.py - draws every take of a listening page as a picture (time to the right, deep to high upward, 100 / 1,000 / 10,000 Hz dotted), and prints the loudest point and whether the end is silent.
  python scripts/sound_picture.py review/sounds_hadal out.png      reads takes.json there; one row per group, one column per take
A musical note is a bright level line, a hit a bright upright one, sand and air a cloud. `sound_tones.py` says the same in numbers."""
import sys,json,struct,zlib,wave,numpy as np
D=sys.argv[1].rstrip('/')+'/'; data=json.load(open(D+'takes.json',encoding='utf8')); SR=48000; W,H=620,250; rows=[]
def rd(f):
    w=wave.open(D+f); a=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2)/32768; return a
fr=np.geomspace(40,14000,H)[::-1]
for m in data:
    row=[]
    for t in m['takes']:
        T=max(d[1] for d in m['demo'])+1.0; mix=np.zeros((int(T*SR)+SR*2,2))
        for part,at,n in m['demo']:
            p=m['parts'][part]; fs=t['files'][part]; a=rd(fs[n%len(fs)]); i=int((at-p['beat'])*SR); mix[i:i+len(a)]+=a*0.7*10**((p['db']+1)/20)
        mix=mix[:int(T*SR)]; d=np.abs(np.diff(mix.mean(1))).max(); print(m['id'],t['name'],'peak %.2f'%np.abs(mix).max(),'end %.4f'%np.abs(mix[-1]).max())
        x=mix.mean(1); N=2048; hop=len(x)/W; w=np.hanning(N); xp=np.pad(x,(N//2,N)); S=np.stack([np.abs(np.fft.rfft(xp[int(k*hop):int(k*hop)+N]*w)) for k in range(W)],1)
        idx=np.clip((fr/SR*N),1,N//2-1); lo=idx.astype(int); im=S[lo]*(1-(idx-lo))[:,None]+S[np.minimum(lo+1,N//2)]*(idx-lo)[:,None]; db=np.clip((20*np.log10(im+1e-6)+45)/65,0,1)
        rgb=np.stack([db**0.8*255,db**1.8*255,(db*(1-db)*2.5+db**4)*200],2).clip(0,255); 
        for f in (100,1000,10000): rgb[np.abs(np.log(fr/f)).argmin(),::6]=[90,90,110]
        rgb[:,-3:]=60; row.append(rgb)
    rows+= [np.concatenate(row,1), np.full((6,W*3,3),60)]
im=np.concatenate(rows,0).astype(np.uint8); h,w,_=im.shape; raw=b''.join(b'\0'+im[y].tobytes() for y in range(h)); c=lambda k,d: struct.pack('>I',len(d))+k+d+struct.pack('>I',zlib.crc32(k+d))
open(sys.argv[2],'wb').write(b'\x89PNG\r\n\x1a\n'+c(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+c(b'IDAT',zlib.compress(raw))+c(b'IEND',b''))
