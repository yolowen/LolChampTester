"""sound_page_defeat.py - listening page for Kit's defeat: three styles, each played with a small film of the game, on the ground or shot out of the air. Everything is packed inside.
  node scripts/sfx_defeat.mjs, then python scripts/sound_page_defeat.py     writes review/sounds_defeat/listen.html
  film_ground.jpg / film_air.jpg: 90 pictures of the game in rows of 10, 15 a second; Kit dies between picture 8 and 9."""
import base64, json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); DIR = os.path.join(ROOT, "review", "sounds_defeat"); PICK = "Last cry"   # the PM's suggestion
def pack(n, kind): return f"data:{kind};base64," + base64.b64encode(open(os.path.join(DIR, n), "rb").read()).decode()
m = json.load(open(os.path.join(DIR, "takes.json"), encoding="utf-8"))[0]; m["pick"] = [t["name"] for t in m["takes"]].index(PICK)
files = {f: pack(f, "audio/wav") for t in m["takes"] for f in t["files"].values()}; films = {k: pack(f"film_{k}.jpg", "image/jpeg") for k in ("ground", "air")}
HTML = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Kit's defeat: sounds</title><style>
body{margin:0;background:#101a24;color:#e8f0f4;font:16px/1.5 system-ui,sans-serif}main{max-width:620px;margin:auto;padding:24px 18px}h1{font-size:24px;margin:0 0 4px}p{margin:2px 0 14px;color:#a9bcc8}
canvas{width:100%;max-width:460px;aspect-ratio:1;border-radius:12px;display:block;margin:0 auto 16px;background:#182633}.row{display:flex;flex-wrap:wrap;gap:10px;justify-content:center;margin:0 0 10px}
button{font:inherit;color:inherit;background:#24394a;border:2px solid transparent;border-radius:9px;padding:10px 18px;cursor:pointer}button:hover{background:#2f4b61}button:focus-visible{outline:3px solid #12b4ff}button.on{border-color:#1fe873}#note{text-align:center;min-height:3em}</style>
<main><h1>Kit's defeat</h1><p>Press a style to see and hear it. The green border starts on my pick and moves to the last one you play.</p><canvas id="film" width="720" height="720" role="img" aria-label="Kit's defeat in the game"></canvas>
<div class="row" id="takes"></div><div class="row"><button id="ground" class="on">On the ground</button><button id="air">Shot out of the air</button></div><p id="note" aria-live="polite"></p></main>
<script>const M=__MOVE__,FILES=__FILES__,FILMS=__FILMS__,LAND={ground:.8,air:.6},$=i=>document.getElementById(i),ctx=new AudioContext(),buf={},img={},g=$('film').getContext('2d');let live=[],turn=0,where='ground',take=M.takes[M.pick];
const load=async f=>buf[f]??=await ctx.decodeAudioData(await(await fetch(FILES[f])).arrayBuffer());for(const k in FILMS){img[k]=new Image();img[k].src=FILMS[k]}const show=i=>{const s=img[where].width/10;g.drawImage(img[where],(i%10)*s,Math.floor(i/10)*s,s,s,0,0,720,720)};
function stop(){turn++;for(const s of live)try{s.stop()}catch{}live=[]}
async function play(){stop();const me=turn,land=LAND[where];await ctx.resume();await Promise.all(Object.values(take.files).map(load));if(me!==turn)return;const t0=ctx.currentTime+.62;$('note').textContent=take.text;
for(const[part,at]of[['blow',0],['down',land],['fade',1.3]]){const p=M.parts[part],s=ctx.createBufferSource(),v=ctx.createGain();s.buffer=buf[take.files[part]];v.gain.value=.7*10**((p.db+1)/20);s.connect(v).connect(ctx.destination);s.start(t0+at-p.beat);if(part==='blow'){v.gain.setTargetAtTime(0,t0+land+.02,.03);s.stop(t0+land+.3)}live.push(s)}
const step=()=>{if(me!==turn)return;const i=Math.floor((ctx.currentTime-(ctx.outputLatency||0)-t0)*15+8);show(Math.max(0,Math.min(89,i)));if(i<89)requestAnimationFrame(step)};step()}
M.takes.forEach((t,i)=>{const b=document.createElement('button');b.textContent=t.name;b.onclick=()=>{take=t;[...$('takes').children].forEach(x=>x.classList.toggle('on',x===b));play()};if(i===M.pick)b.classList.add('on');$('takes').append(b)});
for(const k of['ground','air'])$(k).onclick=()=>{where=k;for(const q of['ground','air'])$(q).classList.toggle('on',q===k);play()};$('note').textContent=take.text;img.ground.decode().then(()=>show(0));</script></html>"""
out = os.path.join(DIR, "listen.html"); open(out, "w", encoding="utf-8").write(HTML.replace("__MOVE__", json.dumps(m)).replace("__FILES__", json.dumps(files)).replace("__FILMS__", json.dumps(films))); print(out, os.path.getsize(out) // 1024, "KB")
