"""sound_page_lane.py - listening page for minions and towers: six groups with three styles each, plus two simulated scenes mixed with Kit's own sounds. Everything is packed inside.
  scripts/sfx_lane.mjs (each group), node scripts/lane_mix.mjs, then python scripts/sound_page_lane.py     writes review/sounds_lane/listen.html"""
import base64, json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); DIR = os.path.join(ROOT, "review", "sounds_lane"); SFX = os.path.join(ROOT, "web", "public", "champions", "kit", "sfx")
PICK = {"hammer": "Stone on stone", "monk": "Soft flame", "turtle": "Mortar", "crumble": "Rockfall", "tower": "Angry crystal", "fall": "Slow collapse"}   # the PM's suggestion: green when the page opens
def pack(p): return "data:audio/wav;base64," + base64.b64encode(open(p, "rb").read()).decode()
def read(n): return json.load(open(os.path.join(DIR, n), encoding="utf-8"))
moves = [read(f"takes_{g}.json") for g in PICK]; game = read("scenes.json"); files = {t[0]: pack(os.path.join(SFX, t[0])) for k in game["kit"].values() for t in k["takes"]}
for m in moves:
    m["pick"] = [t["name"] for t in m["takes"]].index(PICK[m["id"]])
    for t in m["takes"]:
        for fs in t["files"].values():
            for f in fs: files[f] = pack(os.path.join(DIR, f))
HTML = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Lane sounds: minions and towers</title><style>
body{margin:0;background:#101a24;color:#e8f0f4;font:16px/1.5 system-ui,sans-serif}main{max-width:760px;margin:auto;padding:28px 18px}h1{font-size:24px;margin:0 0 4px}h2{font-size:18px;margin:0}p{margin:2px 0 12px;color:#a9bcc8}
section{background:#182633;border-radius:12px;padding:16px;margin:16px 0}.row{display:flex;flex-wrap:wrap;gap:10px}button{font:inherit;color:inherit;background:#24394a;border:2px solid transparent;border-radius:9px;padding:10px 18px;cursor:pointer;min-width:84px}
button:hover{background:#2f4b61}button:focus-visible{outline:3px solid #12b4ff}button.on{border-color:#1fe873}canvas{width:100%;height:56px;margin-top:12px;display:block}.note{margin:4px 0 0;min-height:1.5em}
#game{padding:12px 16px;position:sticky;bottom:10px;box-shadow:0 0 0 1px #2f4b61,0 8px 30px #0009}#game .note{margin:4px 0 0;font-size:14px}</style>
<main><h1>Lane sounds: minions and towers</h1><p>Pick one style per group. Green borders start on my picks, and the last one you play in each group becomes green. Here they play louder than in the game, so you can compare them. The bar at the bottom plays a real fight with the green ones at game volume, mixed with Kit's own sounds.</p><div id="list"></div>
<section id="game" aria-label="In the game"><div class="row"><button id="fight">A fight in the lane</button><button id="tower">Diving the tower</button><button id="stop">Stop</button></div><p class="note" id="say" aria-live="polite">Plays the styles with a green border.</p></section></main>
<script>const MOVES=__MOVES__,GAME=__GAME__,FILES=__FILES__,ctx=new AudioContext(),buf={},pick={},list=document.getElementById('list');let live=[],turn=0;
const load=async f=>buf[f]??=await ctx.decodeAudioData(await(await fetch(FILES[f])).arrayBuffer());
const steps=(m,t)=>m.demo.map(([part,at,n])=>{const p=m.parts[part],fs=t.files[part];return{f:fs[n%fs.length],at,beat:p.beat,db:p.db+1+boost(m),rate:1,pan:0}});const boost=m=>Math.max(0,-7-Math.max(...Object.values(m.parts).map(p=>p.db)));   // file, the moment it must land, its loudest point, gain in dB
function scene(k){const n={};return GAME.scenes[k].due.map(e=>{if(e.kit){const s=GAME.kit[e.kit],i=n[e.kit]=(n[e.kit]??-1)+1,[f,beat,db]=s.takes[i%s.takes.length];return{f,at:e.t,beat,db:s.db-db,rate:e.rate||1,pan:0,cut:e.cut}}
const m=MOVES.find(x=>x.id===e.group),p=m.parts[e.part],fs=pick[m.id].files[e.part],q=e.group+e.part,i=n[q]=(n[q]??-1)+1;return{f:fs[i%fs.length],at:e.t,beat:p.beat,db:p.db+1+e.db,rate:e.rate||1,pan:e.pan}})}
async function schedule(c,out,t0,st){for(const x of st){const b=await load(x.f),s=c.createBufferSource(),g=c.createGain(),p=c.createStereoPanner(),start=t0+x.at-x.beat/x.rate;s.buffer=b;s.playbackRate.value=x.rate;p.pan.value=x.pan;g.gain.value=.7*10**(x.db/20);s.connect(g).connect(p).connect(out);s.start(Math.max(0,start),Math.max(0,t0>0?0:-start)*x.rate);if(x.cut!=null){g.gain.setTargetAtTime(0,t0+x.cut,.027);s.stop(t0+x.cut+.16)}live.push(s)}}
async function mix(st,sec){const o=new OfflineAudioContext(2,Math.ceil(48000*sec),48000),was=live;live=[];await schedule(o,o.destination,0,st);live=was;return o.startRendering()}
function stop(){turn++;live.forEach(s=>{try{s.stop()}catch{}});live=[]}
async function play(st){stop();const me=turn;await ctx.resume();await Promise.all(st.map(x=>load(x.f)));if(me!==turn)return;await schedule(ctx,ctx.destination,ctx.currentTime+.15,st)}
const span=(m,t)=>Math.max(...steps(m,t).map(x=>x.at-x.beat+buf[x.f].duration));
function draw(c,b){const w=c.width=c.clientWidth*devicePixelRatio,h=c.height=56*devicePixelRatio,g=c.getContext('2d'),d=b.getChannelData(0),n=Math.floor(d.length/w)||1;let top=.05;for(const v of d)top=Math.max(top,Math.abs(v));g.fillStyle='#12b4ff';for(let x=0;x<w;x++){let m=0;for(let i=x*n;i<(x+1)*n;i++)m=Math.max(m,Math.abs(d[i]||0));m/=top;g.fillRect(x,h/2-m*h/2,1,Math.max(1,m*h))}}
for(const m of MOVES){const box=document.createElement('section');box.innerHTML='<h2></h2><p></p><div class="row"></div><canvas></canvas><p class="note" aria-live="polite"></p>';box.children[0].textContent=m.title;box.children[1].textContent=m.text;const row=box.children[2],cv=box.children[3],note=box.children[4];
m.takes.forEach((t,i)=>{const b=document.createElement('button');b.textContent=t.name;b.onclick=async()=>{pick[m.id]=t;row.querySelectorAll('button').forEach(x=>x.classList.toggle('on',x===b));note.textContent=t.text;const st=steps(m,t);await play(st);draw(cv,await mix(st,span(m,t)))};row.append(b);if(i===m.pick){pick[m.id]=t;b.classList.add('on')}});list.append(box)}
const SAY={fight:'13 seconds of two waves clashing. Kit claws, casts Mantle and throws feathers.',tower:'The tower shoots two soldiers, turns on Kit, and falls to the claws.'};
for(const k in SAY)document.getElementById(k).onclick=()=>{document.getElementById('say').textContent=SAY[k];play(scene(k))};document.getElementById('stop').onclick=()=>{stop();document.getElementById('say').textContent='Plays the styles with a green border.'};</script></html>"""
out = os.path.join(DIR, "listen.html"); open(out, "w", encoding="utf-8").write(HTML.replace("__MOVES__", json.dumps(moves)).replace("__GAME__", json.dumps(game)).replace("__FILES__", json.dumps(files))); print(out, len(files), "files", os.path.getsize(out) // 1024, "KB")
