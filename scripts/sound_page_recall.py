"""sound_page_recall.py - listening page for Kit's recall: three styles, each played with a film of the game, whole or one moment at a time. Everything is packed inside.
  node scripts/sfx_recall.mjs, then python scripts/sound_page_recall.py     writes review/sounds_recall/listen.html
  film.jpg (scripts/recall_film_scene.js): 120 pictures of the game in rows of 12, 12 a second; picture i shows (i - 5) / 12 seconds after B."""
import base64, json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); DIR = os.path.join(ROOT, "review", "sounds_recall"); PICK = "A day in eight seconds"   # the PM's suggestion
def pack(n, kind): return f"data:{kind};base64," + base64.b64encode(open(os.path.join(DIR, n), "rb").read()).decode()
m = json.load(open(os.path.join(DIR, "takes.json"), encoding="utf-8")); m["pick"] = [t["name"] for t in m["takes"]].index(PICK); files = {f: pack(f, "audio/wav") for t in m["takes"] for f in t["files"].values()}
HTML = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Kit's recall: sounds</title><style>
body{margin:0;background:#101a24;color:#e8f0f4;font:16px/1.5 system-ui,sans-serif}main{max-width:640px;margin:auto;padding:24px 18px}h1{font-size:24px;margin:0 0 4px}p{margin:2px 0 14px;color:#a9bcc8}
canvas{width:100%;max-width:460px;aspect-ratio:1;border-radius:12px;display:block;margin:0 auto 16px;background:#182633}.row{display:flex;flex-wrap:wrap;gap:10px;justify-content:center;margin:0 0 12px}
button{font:inherit;color:inherit;background:#24394a;border:2px solid transparent;border-radius:9px;padding:10px 16px;cursor:pointer}button:hover{background:#2f4b61}button:focus-visible{outline:3px solid #12b4ff}button.on{border-color:#1fe873}#note{text-align:center;min-height:3em}</style>
<main><h1>Kit's recall</h1><p>Press a style to see and hear it. The green border starts on my pick and moves to the last one you play.</p><canvas id="film" width="720" height="720" role="img" aria-label="Kit's recall in the game"></canvas>
<div class="row" id="takes"></div><p id="note" aria-live="polite"></p><p style="text-align:center">Only one moment, in the green style:</p><div class="row" id="moments"></div></main>
<script>const M=__MOVE__,FILES=__FILES__,FILM=__FILM__,END=9.5,$=i=>document.getElementById(i),ctx=new AudioContext(),buf={},img=new Image(),g=$('film').getContext('2d');let live=[],turn=0,take=M.takes[M.pick];
const load=async(c,f)=>buf[f]??=await c.decodeAudioData(await(await fetch(FILES[f])).arrayBuffer()),show=i=>{const s=img.width/12;g.drawImage(img,(i%12)*s,Math.floor(i/12)*s,s,s,0,0,720,720)};
/** Second 0 of the recall falls on t0; only `from` to `to` is heard. */
async function schedule(c,t0,from,to){const all=c.createGain(),out=[];all.connect(c.destination);if(from>0){all.gain.setValueAtTime(0,t0+from);all.gain.linearRampToValueAtTime(1,t0+from+.06)}if(to<END){all.gain.setValueAtTime(1,t0+to-.15);all.gain.linearRampToValueAtTime(0,t0+to)}
for(const[part,p]of Object.entries(M.parts)){const b=await load(c,take.files[part]),at=p.at-p.beat,skip=Math.max(0,from-at);if(at>=to||skip>=b.duration)continue;const s=c.createBufferSource(),v=c.createGain();s.buffer=b;v.gain.value=.7*10**((p.db+1)/20);s.connect(v).connect(all);s.start(t0+at+skip,skip);out.push(s)}return out}
function stop(){turn++;for(const s of live)try{s.stop()}catch{}live=[]}
async function play(from=0,to=END){stop();const me=turn;$('note').textContent=take.text;await ctx.resume();await Promise.all(Object.values(take.files).map(f=>load(ctx,f)));if(me!==turn)return;const t0=ctx.currentTime+.3-from,l=await schedule(ctx,t0,from,to);if(me!==turn){for(const s of l)s.stop();return}live=l;
const step=()=>{if(me!==turn)return;const t=Math.max(from-.3,ctx.currentTime-(ctx.outputLatency||0)-t0);show(Math.max(0,Math.min(119,Math.floor(t*12+5))));if(t<to)requestAnimationFrame(step)};step()}
M.takes.forEach((t,i)=>{const b=document.createElement('button');b.textContent=t.name;b.onclick=()=>{take=t;[...$('takes').children].forEach(x=>x.classList.toggle('on',x===b));play()};if(i===M.pick)b.classList.add('on');$('takes').append(b)});
for(const[n,a,z]of[['Silk winds',0,2.1],['Inside the cocoon',1.9,5.4],['The hatch',5.4,7.6],['Leap and landing',7.45,END]]){const b=document.createElement('button');b.textContent=n;b.onclick=()=>play(a,z);$('moments').append(b)}
const q=document.createElement('button');q.textContent='Stop';q.onclick=stop;$('moments').append(q);$('note').textContent=take.text;img.src=FILM;img.decode().then(()=>show(0));</script></html>"""
out = os.path.join(DIR, "listen.html"); open(out, "w", encoding="utf-8").write(HTML.replace("__MOVE__", json.dumps(m)).replace("__FILES__", json.dumps(files)).replace("__FILM__", json.dumps(pack("film.jpg", "image/jpeg")))); print(out, os.path.getsize(out) // 1024, "KB")
