"""sound_page_hadal.py - listening page for Hadal's first sounds: basic attacks, Q (both presses), the little jelly. Each move is timed and mixed as in the game. Everything is packed inside.
  node scripts/sfx_hadal.mjs, then python scripts/sound_page_hadal.py     reads review/sounds_hadal/takes.json, writes review/sounds_hadal/listen.html"""
import base64, json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); DIR = os.path.join(ROOT, "review", "sounds_hadal")
PICK = {"attack": "Half and half", "q": "Implosion", "jelly": "Shell and sand"}   # the PM's suggestion: marked when the page opens
def pack(p): return "data:audio/wav;base64," + base64.b64encode(open(p, "rb").read()).decode()
moves = json.load(open(os.path.join(DIR, "takes.json"), encoding="utf-8")); files = {}
for m in moves:
    m["pick"] = [t["name"] for t in m["takes"]].index(PICK[m["id"]])
    for t in m["takes"]:
        for fs in t["files"].values():
            for f in fs: files[f] = pack(os.path.join(DIR, f))
HTML = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Hadal: sounds, second round</title><style>
body{margin:0;background:#120d1c;color:#f1eaf2;font:17px/1.5 system-ui,sans-serif}main{max-width:720px;margin:auto;padding:28px 18px 60px}h1{font-size:25px;margin:0 0 6px}h2{font-size:20px;margin:0}p{margin:4px 0 14px;color:#b9abc4}
section{background:#1e1630;border-radius:14px;padding:18px;margin:18px 0}.take{display:block;width:100%;box-sizing:border-box;text-align:left;margin:10px 0 0}.take small{display:block;font-size:15px;color:#b9abc4;font-weight:400}.take .tag{color:#ffd9a0;font-size:14px;font-weight:400}
button{font:inherit;font-weight:600;color:inherit;background:#2d2145;border:2px solid transparent;border-radius:11px;padding:12px 16px;cursor:pointer}button:hover{background:#3a2b59}button:focus-visible{outline:3px solid #ffd9a0;outline-offset:2px}.take.on{border-color:#ff3f6e}
.row{display:flex;flex-wrap:wrap;gap:10px}canvas{width:100%;height:56px;margin-top:14px;display:block}#say{min-height:1.5em;margin:12px 0 0}</style>
<main><h1>Hadal: sounds, second round</h1><p>No musical notes: only pressure, stone, coral and black sand. Headphones help, because a phone speaker swallows the deep part.</p><p>Every button plays the whole move, timed and as loud as in the game. The red border marks your choice in each group: it starts on my suggestion and moves to the last one you tap. The fight at the bottom uses your three choices.</p><div id="list"></div>
<section><h2>Your three choices together</h2><p>A short fight, and ten basic attacks in a row to find out whether they get on your nerves.</p><div class="row"><button id="fight">Short fight</button><button id="ten">Ten attacks in a row</button><button id="stop">Stop</button></div><p id="say" aria-live="polite"></p></section></main>
<script>const MOVES=__MOVES__,FILES=__FILES__,ctx=new AudioContext(),buf={},pick={},$=i=>document.getElementById(i),list=$('list');let live=[],turn=0;
const load=async f=>buf[f]??=await ctx.decodeAudioData(await(await fetch(FILES[f])).arrayBuffer());
const steps=(m,t,demo=m.demo,from=0)=>demo.map(([part,at,n])=>{const p=m.parts[part],fs=t.files[part];return[fs[n%fs.length],from+at,p.beat,p.db+1]});   // [file, moment it must land, its loudest point, gain in dB]
async function schedule(c,out,t0,st){for(const[f,at,beat,db]of st){const b=await load(f),s=c.createBufferSource(),g=c.createGain(),start=t0+at-beat;s.buffer=b;g.gain.value=.7*10**(db/20);s.connect(g).connect(out);s.start(Math.max(0,start),Math.max(0,-start));if(c===ctx)live.push(s)}}
window.mix=async(st,sec)=>{const o=new OfflineAudioContext(2,Math.ceil(48000*sec),48000);await schedule(o,o.destination,0,st);return o.startRendering()};
function stop(){turn++;live.forEach(s=>{try{s.stop()}catch{}});live=[];$('say').textContent=''}
async function play(st){stop();const me=turn;await ctx.resume();await Promise.all(st.map(s=>load(s[0])));if(me!==turn)return 0;const t0=ctx.currentTime+.12;await schedule(ctx,ctx.destination,t0,st);return t0}
const span=m=>Math.max(...m.demo.map(d=>d[1]))+1.1;
function draw(c,b){const w=c.width=c.clientWidth*devicePixelRatio,h=c.height=56*devicePixelRatio,g=c.getContext('2d'),d=b.getChannelData(0),n=Math.floor(d.length/w)||1;g.fillStyle='#ff3f6e';for(let x=0;x<w;x++){let m=0;for(let i=x*n;i<(x+1)*n;i++)m=Math.max(m,Math.abs(d[i]||0));m=Math.min(1,m*2.2);g.fillRect(x,h/2-m*h/2,1,Math.max(1,m*h))}}
for(const m of MOVES){const box=document.createElement('section'),h=document.createElement('h2'),p=document.createElement('p'),cv=document.createElement('canvas');h.textContent=m.title;p.textContent=m.text;box.append(h,p);
m.takes.forEach((t,i)=>{const b=document.createElement('button'),s=document.createElement('small');b.className='take';b.textContent=t.name;if(i===m.pick){const g=document.createElement('span');g.className='tag';g.textContent='  my suggestion';b.append(g);b.classList.add('on');pick[m.id]=t}s.textContent=t.text;b.append(s);b.onclick=async()=>{pick[m.id]=t;box.querySelectorAll('.take').forEach(x=>x.classList.toggle('on',x===b));const st=steps(m,t);await play(st);draw(cv,await mix(st,span(m)))};box.append(b)});box.append(cv);list.append(box)}
const by=Object.fromEntries(MOVES.map(m=>[m.id,m])),S=(id,demo,from=0)=>steps(by[id],pick[id],demo,from);
window.fight=()=>[...S('attack',[['swing',.37,0],['hit',.4,0],['thrust',1.58,0],['hit',1.6,1]]),...S('q',[['gather',2.8,0],['strike',2.8,0],['pierce',2.81,0]]),...S('jelly',[['perch',2.86,0]]),...S('q',[['ray',3.9,0],['touch',4.15,0]]),...S('jelly',[['wake',4.17,0],['home',5,0]]),...S('attack',[['swing',5.77,0],['hit',5.8,2],['thrust',6.98,0],['hit',7,0]])];
window.ten=()=>Array.from({length:10},(_,i)=>S('attack',[[i%2?'thrust':'swing',.37+i*1.2,0],['hit',.4+i*1.2,i]])).flat();
const SAY=[[0,'Two basic attacks.'],[2.6,'Q: the lance strikes. The little jelly settles over the enemy.'],[3.8,'Q again: the ray. The little jelly wakes and swims home.'],[5.5,'Two more attacks.'],[8,'']];
$('fight').onclick=async()=>{const t0=await play(fight()),me=turn;if(!t0)return;const tick=()=>{if(me!==turn)return;const t=ctx.currentTime-t0;$('say').textContent=SAY.filter(x=>x[0]<=Math.max(0,t)).at(-1)[1];if(t<8)setTimeout(tick,100)};tick()};$('ten').onclick=()=>play(ten());$('stop').onclick=stop;</script></html>"""
out = os.path.join(DIR, "listen.html"); open(out, "w", encoding="utf-8").write(HTML.replace("__MOVES__", json.dumps(moves)).replace("__FILES__", json.dumps(files))); print(out, len(files), "files", os.path.getsize(out) // 1024, "KB")
