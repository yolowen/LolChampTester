"""sound_page_hadal_fall.py - listening page for Hadal's defeat, with the film of it running along; one more button plays it right out of a fight. Everything is packed inside.
  node scripts/sfx_hadal_fall.mjs, bash scripts/hadal_pair_film.sh review/sounds_hadal_fall FALL, then python scripts/sound_page_hadal_fall.py     writes review/sounds_hadal_fall/listen_defeat.html"""
import base64, json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); DIR = os.path.join(ROOT, "review", "sounds_hadal_fall"); GAME = os.path.join(ROOT, "web", "public", "champions", "hadal", "sfx")
PICK = {"fall": "The lamp goes out"}   # the PM's suggestion: marked when the page opens
FILM = {"fall": ("fall", 86, 15, .3)}   # file, pictures, pictures a second, seconds before the fall
# what the game plays already: file, loudest moment, level (sfx in champions/hadal/index.js)
OLD = {"sweep": ("Attack_sweep", .1, -12), "thrust": ("Attack_thrust", .08, -12), "hit1": ("Attack_hit_1", .01, -8.5), "hit2": ("Attack_hit_2", .01, -8.5), "gather": ("Lance_gather", .19, -8), "strike": ("Lance_strike", .012, -6), "pierce": ("Lance_pierce", .01, -8.5), "ray": ("Ray_shoot", .04, -6), "touch": ("Ray_touch", .01, -8), "perch": ("Little_perch", .05, -13), "wake": ("Little_wake", .05, -12), "scoop": ("Sand_scoop", .285, -10), "throw": ("Sand_throw", .012, -5), "catch": ("Sand_catch", .012, -9), "home": ("Little_home", .05, -11)}
def pack(p, kind="audio/wav"): return f"data:{kind};base64," + base64.b64encode(open(p, "rb").read()).decode()
moves = json.load(open(os.path.join(DIR, "takes.json"), encoding="utf-8")); files = {}
for m in moves:
    m["pick"] = [t["name"] for t in m["takes"]].index(PICK[m["id"]])
    for t in m["takes"]:
        for fs in t["files"].values():
            for f in fs: files[f] = pack(os.path.join(DIR, f))
for k, (f, *_) in OLD.items(): files["old_" + k] = pack(os.path.join(GAME, f + ".wav"))
films = {k: {"src": pack(os.path.join(DIR, f"film_{f}.webp"), "image/webp"), "n": n, "fps": fps, "lead": lead} for k, (f, n, fps, lead) in FILM.items()}
HTML = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Hadal: sounds for __NAME__</title><style>
body{margin:0;background:#120d1c;color:#f1eaf2;font:17px/1.5 system-ui,sans-serif}main{max-width:720px;margin:auto;padding:28px 18px 60px}h1{font-size:25px;margin:0 0 6px}h2{font-size:20px;margin:0}p{margin:4px 0 14px;color:#b9abc4}
section{background:#1e1630;border-radius:14px;padding:18px;margin:18px 0}.take{display:block;width:100%;box-sizing:border-box;text-align:left;margin:10px 0 0}.take small{display:block;font-size:15px;color:#b9abc4;font-weight:400}.take .tag{color:#ffd9a0;font-size:14px;font-weight:400}
button{font:inherit;font-weight:600;color:inherit;background:#2d2145;border:2px solid transparent;border-radius:11px;padding:12px 16px;cursor:pointer}button:hover{background:#3a2b59}button:focus-visible{outline:3px solid #ffd9a0;outline-offset:2px}.take.on{border-color:#ff3f6e}
.row{display:flex;flex-wrap:wrap;gap:10px}canvas{width:100%;aspect-ratio:16/9;border-radius:10px;display:block;background:#2d2145}#say{min-height:1.5em;margin:12px 0 0}</style>
<main><h1>Hadal: sounds for __NAME__</h1><p>No musical notes. Headphones help, because a phone speaker swallows the deep part.</p><p>Tap a name: it plays with the game, as loud as it would be there. The red border marks your choice; it starts on my suggestion and moves to the last one you tap.</p><div id="list"></div>
</main>
<script>const MOVES=__MOVES__,FILMS=__FILMS__,FILES=__FILES__,OLD=__OLD__,ctx=new AudioContext(),buf={},pick={},$=i=>document.getElementById(i),list=$('list');let live=[],turn=0;
const load=async f=>buf[f]??=await ctx.decodeAudioData(await(await fetch(FILES[f])).arrayBuffer());
const steps=(m,t,demo=m.demo,from=0)=>demo.map(([part,at,n])=>{const p=m.parts[part],fs=t.files[part];return[fs[n%fs.length],from+at,p.beat,p.db+1]}),old=(k,at)=>['old_'+k,at,OLD[k][1],OLD[k][2]+1];   // [file, moment it must land, its loudest point, gain in dB]
async function schedule(c,out,t0,st){for(const[f,at,beat,db]of st){const b=await load(f),s=c.createBufferSource(),g=c.createGain(),start=t0+at-beat;s.buffer=b;g.gain.value=.7*10**(db/20);s.connect(g).connect(out);s.start(Math.max(0,start),Math.max(0,-start));if(c===ctx)live.push(s)}}
window.mix=async(st,sec)=>{const o=new OfflineAudioContext(2,Math.ceil(48000*sec),48000);await schedule(o,o.destination,.1,st);return o.startRendering()};
function stop(){turn++;live.forEach(s=>{try{s.stop()}catch{}});live=[];if($('say'))$('say').textContent=''}
async function play(st){stop();const me=turn;await ctx.resume();await Promise.all(st.map(s=>load(s[0])));if(me!==turn)return 0;const t0=ctx.currentTime+.35;await schedule(ctx,ctx.destination,t0,st);return t0}
const ALONG={fall:()=>[]};
const whole=(m,t)=>[...steps(m,t),...ALONG[m.id]()],full=t=>[old('gather',-2.4),old('strike',-2.4),old('pierce',-2.39),old('perch',-2.34),old('sweep',-1.6),old('hit1',-1.57),old('scoop',-.75),old('throw',-.75),old('catch',-.6),...steps(MOVES[0],t)].map(([f,at,...x])=>[f,at+2.7,...x]);window.whole=whole;window.full=full;
for(const m of MOVES){const box=document.createElement('section'),h=document.createElement('h2'),p=document.createElement('p'),cv=document.createElement('canvas'),g=cv.getContext('2d'),img={};cv.width=640;cv.height=360;cv.setAttribute('role','img');cv.setAttribute('aria-label',m.title+' in the game');
for(const k of [m.id]){img[k]=new Image();img[k].src=FILMS[k].src}const show=(k,i)=>g.drawImage(img[k],(i%12)*640,Math.floor(i/12)*360,640,360,0,0,640,360);img[m.id].decode().then(()=>show(m.id,0));h.textContent=m.title;p.textContent=m.text;box.append(h,p,cv);
const run=async(k,st,wait=0)=>{const F=FILMS[k];await img[k].decode();const t0=await play(st),me=turn;if(!t0)return;const step=()=>{if(me!==turn)return;const q=ctx.currentTime-(ctx.outputLatency||0)-t0-wait;show(k,Math.max(0,Math.min(F.n-1,Math.floor((q+F.lead)*F.fps))));if(q<F.n/F.fps)requestAnimationFrame(step)};step()};
m.takes.forEach((t,i)=>{const b=document.createElement('button'),s=document.createElement('small');b.className='take';b.textContent=t.name;if(i===m.pick){const g=document.createElement('span');g.className='tag';g.textContent='  my suggestion';b.append(g);b.classList.add('on');pick[m.id]=t}s.textContent=t.text;b.append(s);b.onclick=()=>{pick[m.id]=t;box.querySelectorAll('.take').forEach(x=>x.classList.toggle('on',x===b));run(m.id,whole(m,t))};box.append(b)});
{const d=document.createElement('div'),b=document.createElement('button');d.className='row';d.style.marginTop='14px';b.id='full';b.textContent='Your choice right after a fight';b.onclick=()=>run('fall',full(pick.fall),2.7);d.append(b);box.append(d)}list.append(box)}
</script></html>"""
html = HTML.replace("__NAME__", "the defeat").replace("__MOVES__", json.dumps(moves)).replace("__FILMS__", json.dumps(films)).replace("__FILES__", json.dumps(files)).replace("__OLD__", json.dumps(OLD))
out = os.path.join(DIR, "listen_defeat.html"); open(out, "w", encoding="utf-8").write(html); print(out, len(files), "files", os.path.getsize(out) // 1024, "KB")
