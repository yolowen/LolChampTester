"""sound_page_world.py - listening page for the sounds of the world and of the match: 16 groups, plus 20 seconds in the lane mixed with approved sounds. Everything is packed inside.
  scripts/sfx_world.mjs (each group, then measure), then python scripts/sound_page_world.py     reads review/sounds_world/takes.json, writes review/sounds_world/listen.html"""
import base64, json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); DIR = os.path.join(ROOT, "review", "sounds_world")
PICK = {"ambience": "Morning garden", "water": "Splashing pool", "steps": "Padded claws", "horn": "Ram's horn", "begin": "Two horns answer", "gold": "Coin on stone", "level": "Rising wind", "ready": "Soft knock", "slain": "Drum and war horn", "broken": "Three rising horns", "lost": "Falling horn", "victory": "All horns", "defeat": "Last horn", "low": "Soft heart", "ping": "Stone and horn", "guardian": "Walking temple"}   # the PM's suggestion
HEAD = {"ambience": "The world", "horn": "The match", "guardian": "Your opponent"}
def pack(p): return "data:audio/wav;base64," + base64.b64encode(open(p, "rb").read()).decode()
data = json.load(open(os.path.join(DIR, "takes.json"), encoding="utf-8")); files = {}
for m in data["groups"]:
    m["pick"] = [t["name"] for t in m["takes"]].index(PICK[m["id"]]); m["head"] = HEAD.get(m["id"])
    for t in m["takes"]:
        for fs in t["files"].values():
            for f in fs: files[f] = pack(os.path.join(DIR, f))
for e in data["scene"]["events"]:
    if e.get("file"): files[e["file"]] = files.get(e["file"]) or pack(os.path.join(ROOT, e["file"]))
HTML = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>World and match sounds</title><style>
body{margin:0;background:#101a24;color:#e8f0f4;font:16px/1.5 system-ui,sans-serif}main{max-width:760px;margin:auto;padding:28px 18px}h1{font-size:24px;margin:0 0 4px}h2{font-size:20px;margin:30px 0 0}h3{font-size:18px;margin:0}p{margin:2px 0 12px;color:#a9bcc8}
section{background:#182633;border-radius:12px;padding:16px;margin:14px 0}.row{display:flex;flex-wrap:wrap;gap:10px}button{font:inherit;color:inherit;background:#24394a;border:2px solid transparent;border-radius:9px;padding:10px 18px;cursor:pointer;min-width:84px}
button:hover{background:#2f4b61}button:focus-visible{outline:3px solid #12b4ff}button.on{border-color:#1fe873}.note{margin:10px 0 0;min-height:1.5em}
#game{padding:12px 16px;position:sticky;bottom:10px;box-shadow:0 0 0 1px #2f4b61,0 8px 30px #0009}#game .note{margin:6px 0 0;font-size:14px}</style>
<main><h1>World and match sounds</h1><p>Green borders start on my picks, and the last one you play in each group becomes green. Here they play louder than in the game, so you can compare them. The bar at the bottom plays 20 seconds in the lane with the green ones at game volume, together with sounds you already approved.</p><div id="list"></div>
<section id="game" aria-label="In the game"><div class="row"><button id="all">All together</button><button id="stop">Stop</button></div><p class="note" id="say" aria-live="polite">Plays the styles with a green border.</p></section></main>
<script>const DATA=__DATA__,FILES=__FILES__,ctx=new AudioContext({sampleRate:48000}),buf={},pick={},$=i=>document.getElementById(i);let live=[],turn=0;
const load=async f=>buf[f]??=await ctx.decodeAudioData(await(await fetch(FILES[f])).arrayBuffer());
/** One entry: file, the moment it must land, its loudest point, gain in dB, side, endless or not. */
function steps(m,t){const loud=Math.max(...Object.values(m.parts).map(p=>p.db)),up=Math.max(0,(m.demo?-7:-12)-loud);if(!m.demo)return Object.entries(m.parts).map(([k,p])=>({f:t.files[k][0],at:0,beat:0,db:p.db+1+up,pan:0,loop:1}));return m.demo.map(([k,at,n])=>{const p=m.parts[k],fs=t.files[k];return{f:fs[n%fs.length],at,beat:p.beat,db:p.db+1+up,pan:0}})}
function scene(){const n={};return DATA.scene.events.map(e=>{if(e.file)return{f:e.file,at:e.at,beat:e.beat,db:e.db+1,pan:e.pan};const[g,k]=e.what.split('.'),p=DATA.groups.find(m=>m.id===g).parts[k],fs=pick[g].files[k],i=n[e.what]=(n[e.what]??-1)+1;return{f:fs[i%fs.length],at:e.at,beat:p.beat,db:p.db+1+e.more,pan:e.pan,loop:!!p.loop,end:p.loop?DATA.scene.sec:0}})}
async function schedule(c,out,t0,st){const l=[];for(const x of st){const b=await load(x.f),s=c.createBufferSource(),g=c.createGain(),p=c.createStereoPanner(),v=.7*10**(x.db/20),start=t0+x.at-x.beat;s.buffer=b;s.loop=!!x.loop;p.pan.value=x.pan;g.gain.value=v;if(x.loop){g.gain.setValueAtTime(0,t0);g.gain.linearRampToValueAtTime(v,t0+.8)}s.connect(g).connect(p).connect(out);s.start(Math.max(0,start),Math.max(0,-start));if(x.end){g.gain.setValueAtTime(v,t0+x.end-1.5);g.gain.linearRampToValueAtTime(0,t0+x.end);s.stop(t0+x.end)}l.push([s,g])}return l}
function stop(){turn++;const t=ctx.currentTime;for(const[s,g]of live){try{g.gain.cancelScheduledValues(t);g.gain.setTargetAtTime(0,t,.03);s.stop(t+.2)}catch{}}live=[];$('say').textContent='Plays the styles with a green border.'}
async function play(st){stop();const me=turn;await ctx.resume();await Promise.all(st.map(x=>load(x.f)));if(me!==turn)return 0;const t0=ctx.currentTime+.15,l=await schedule(ctx,ctx.destination,t0,st);if(me!==turn){for(const[s]of l)s.stop();return 0}live=l;return t0}
for(const m of DATA.groups){if(m.head){const h=document.createElement('h2');h.textContent=m.head;$('list').append(h)}const box=document.createElement('section');box.innerHTML='<h3></h3><p></p><div class="row"></div><p class="note" aria-live="polite"></p>';box.children[0].textContent=m.title;box.children[1].textContent=m.text;const row=box.children[2],note=box.children[3];
m.takes.forEach((t,i)=>{const b=document.createElement('button');b.textContent=t.name;b.onclick=()=>{pick[m.id]=t;row.querySelectorAll('button').forEach(x=>x.classList.toggle('on',x===b));note.textContent=t.text+(m.demo?'.':'. Plays until you press Stop.');play(steps(m,t))};row.append(b);if(i===m.pick){pick[m.id]=t;b.classList.add('on')}});$('list').append(box)}
const SAY=[[0,'The garden, the waterfall far off, a wave leaves.'],[1.5,'Kit walks over stone, then grass.'],[6,'The waves clash. Two last hits: gold.'],[10,'Level up.'],[11.7,'Danger! The guardian walks in.'],[14.1,'Its ground slam. Kit is low, then an ability is ready.'],[16.5,'Updraft, and the enemy tower falls.']];
$('all').onclick=async()=>{const t0=await play(scene()),me=turn;if(!t0)return;const tick=()=>{if(me!==turn)return;const t=ctx.currentTime-t0;if(t>DATA.scene.sec){$('say').textContent='Plays the styles with a green border.';return}$('say').textContent=SAY.filter(x=>x[0]<=Math.max(0,t)).at(-1)[1];setTimeout(tick,100)};tick()};$('stop').onclick=stop;</script></html>"""
out = os.path.join(DIR, "listen.html"); open(out, "w", encoding="utf-8").write(HTML.replace("__DATA__", json.dumps(data)).replace("__FILES__", json.dumps(files))); print(out, len(files), "files", os.path.getsize(out) // 1024, "KB")
