"""sound_page_updraft.py - listening page for W, Updraft: the wingbeat and the dust shake, alone and together, timed and mixed as in the game. Everything is packed inside.
  node scripts/sfx_updraft.mjs, then python scripts/sound_page_updraft.py     reads review/sounds_updraft/takes.json, writes review/sounds_updraft/listen.html"""
import base64, json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); DIR = os.path.join(ROOT, "review", "sounds_updraft"); SFX = os.path.join(ROOT, "web", "public", "champions", "kit", "sfx")
PICK = {"beat": "Deep breath", "dust": "Gold dust"}   # the PM's suggestion: green when the page opens
def pack(p): return "data:audio/wav;base64," + base64.b64encode(open(p, "rb").read()).decode()
moves = json.load(open(os.path.join(DIR, "takes.json"), encoding="utf-8")); files = {f: pack(os.path.join(SFX, f)) for f in ("Takeoff_light.wav", "Mantle_slam.wav", "Dive_climb.wav", "Dive_fall.wav", "Dive_crash.wav")}
for m in moves:
    m["pick"] = [t["name"] for t in m["takes"]].index(PICK[m["id"]])
    for t in m["takes"]:
        for fs in t["files"].values():
            for f in fs: files[f] = pack(os.path.join(DIR, f))
HTML = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Kit: Updraft sounds</title><style>
body{margin:0;background:#101a24;color:#e8f0f4;font:16px/1.5 system-ui,sans-serif}main{max-width:760px;margin:auto;padding:28px 18px}h1{font-size:24px;margin:0 0 4px}h2{font-size:18px;margin:0}p{margin:2px 0 12px;color:#a9bcc8}
section{background:#182633;border-radius:12px;padding:16px;margin:16px 0}.row{display:flex;flex-wrap:wrap;gap:10px}button{font:inherit;color:inherit;background:#24394a;border:2px solid transparent;border-radius:9px;padding:10px 18px;cursor:pointer;min-width:84px}
button:hover{background:#2f4b61}button:focus-visible{outline:3px solid #12b4ff}button.on{border-color:#1fe873}.old{color:#a9bcc8}canvas{width:100%;height:56px;margin-top:12px;display:block}.note{margin:4px 0 0;min-height:1.5em}</style>
<main><h1>Kit: Updraft (W)</h1><p>Pick one wingbeat and one dust sound. Green borders start on my picks. The last one you play in each group becomes green, and the buttons at the bottom play the green ones together, timed like the game.</p><div id="list"></div>
<section><h2>In the game</h2><p>Uses the takes with a green border.</p><div class="row"><button id="w">W</button><button id="wq">W, then Nosedive</button><button id="old" class="old">W as it is now</button><button id="stop">Stop</button></div><p class="note" id="say" aria-live="polite"></p></section></main>
<script>const MOVES=__MOVES__,FILES=__FILES__,ctx=new AudioContext(),buf={},pick={},list=document.getElementById('list');let live=[];
const load=async f=>buf[f]??=await ctx.decodeAudioData(await(await fetch(FILES[f])).arrayBuffer());
const steps=(m,t)=>t?m.demo.map(([part,at,n])=>{const p=m.parts[part],fs=t.files[part];return[fs[n%fs.length],at,p.beat,p.db+1]}):m.now;   // [file, moment it must land, its loudest point, gain in dB]
async function schedule(c,out,t0,st){for(const[f,at,beat,db,rate=1]of st){const b=await load(f),s=c.createBufferSource(),g=c.createGain(),start=t0+at-beat/rate;s.buffer=b;s.playbackRate.value=rate;g.gain.value=.7*10**(db/20);s.connect(g).connect(out);s.start(Math.max(0,start),Math.max(0,t0>0?0:-start));live.push(s)}}
async function mix(st,sec){const o=new OfflineAudioContext(2,Math.ceil(48000*sec),48000);await schedule(o,o.destination,0,st);return o.startRendering()}
function stop(){live.forEach(s=>{try{s.stop()}catch{}});live=[]}
async function play(st){await ctx.resume();await Promise.all(st.map(s=>load(s[0])));stop();await schedule(ctx,ctx.destination,ctx.currentTime+.12,st)}
const span=m=>Math.max(...m.demo.map(d=>d[1]))+1.4;
function draw(c,b){const w=c.width=c.clientWidth*devicePixelRatio,h=c.height=56*devicePixelRatio,g=c.getContext('2d'),d=b.getChannelData(0),n=Math.floor(d.length/w)||1;g.fillStyle='#12b4ff';for(let x=0;x<w;x++){let m=0;for(let i=x*n;i<(x+1)*n;i++)m=Math.max(m,Math.abs(d[i]||0));g.fillRect(x,h/2-m*h/2,1,Math.max(1,m*h))}}
for(const m of MOVES){const box=document.createElement('section');box.innerHTML='<h2></h2><p></p><div class="row"></div><canvas></canvas><p class="note" aria-live="polite"></p>';box.children[0].textContent=m.title;box.children[1].textContent=m.text;const row=box.children[2],cv=box.children[3],note=box.children[4];
const add=(label,t)=>{const b=document.createElement('button');b.textContent=label;if(!t)b.className='old';b.onclick=async()=>{if(t){pick[m.id]=t;row.querySelectorAll('button').forEach(x=>x.classList.toggle('on',x===b))}note.textContent=t?t.text:'The sound in the game today, for comparison.';const st=steps(m,t);await play(st);draw(cv,await mix(st,span(m)))};row.append(b);return b};
m.takes.forEach((t,i)=>{const b=add(t.name,t);if(i===m.pick){pick[m.id]=t;b.classList.add('on')}});list.append(box)}
const [BEAT,DUST]=MOVES,beat=()=>steps(BEAT,pick.beat),shake=()=>steps(DUST,pick.dust).map(([f,at,b,db])=>[f,0.56+at,b,db]);   // the wings start to shiver 0.56 s after W
window.DEMO={w:()=>[...beat(),...shake()],wq:()=>[...beat(),['Dive_climb.wav',0.63,0.23,-8],['Dive_fall.wav',1.02,0.39,-6],['Dive_crash.wav',1.03,0.02,-2]],old:()=>[['Takeoff_light.wav',0.2,0.2,-2],['Mantle_slam.wav',0.2,0.02,-3,0.85]]};
const SAY={w:'The whole move.',wq:'Q right after the beat. The dive cuts the shake short, so there is no dust sound.',old:'The borrowed takeoff and Mantle slam, for comparison.'};
for(const k in DEMO)document.getElementById(k).onclick=()=>{document.getElementById('say').textContent=SAY[k];play(DEMO[k]())};document.getElementById('stop').onclick=stop;</script></html>"""
out = os.path.join(DIR, "listen.html"); open(out, "w", encoding="utf-8").write(HTML.replace("__MOVES__", json.dumps(moves)).replace("__FILES__", json.dumps(files))); print(out, len(files), "files", os.path.getsize(out) // 1024, "KB")
