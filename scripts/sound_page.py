"""sound_page.py - one self-contained page to listen to sound takes side by side (the files are packed inside, so it works anywhere).
  python scripts/sound_page.py            reads review/sounds_q_e/takes.json (written by sfx_synth.mjs), writes review/sounds_q_e/listen.html
Keys and texts are in SOUNDS below; `now` is the sound the game plays today, for comparison."""
import base64, json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); DIR = os.path.join(ROOT, "review", "sounds_q_e"); SFX = os.path.join(ROOT, "web", "public", "champions", "kit", "sfx")
SOUNDS = [("pounce", "Mantle (Q): the pounce", "A fast, heavy rush of wings as Kit leaps.", "Q_tailflip_1"), ("slam", "Mantle (Q): the slam", "The wings crash down. This should be the biggest of the four.", None),
          ("throw", "Feather Fan (E): the throw", "Five feathers cut the air.", "E_icicle_feathers_1"), ("pickup", "Feather pickup", "Heard once per feather. The five-in-a-row button climbs in pitch, like in the game.", None)]
def pack(p): return "data:audio/%s;base64," % ("wav" if p.endswith(".wav") else "mpeg") + base64.b64encode(open(p, "rb").read()).decode()
data = []; TAKES = json.load(open(os.path.join(DIR, "takes.json"), encoding="utf-8"))
for key, title, text, now in SOUNDS:
    takes = [dict(t, src=pack(os.path.join(DIR, t["file"]))) for t in TAKES[key]]
    data.append({"key": key, "title": title, "text": text, "takes": takes, "now": pack(os.path.join(SFX, now + ".mp3")) if now else None})
HTML = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Q and E sounds</title><style>
body{margin:0;background:#101a24;color:#e8f0f4;font:16px/1.5 system-ui,sans-serif}main{max-width:760px;margin:auto;padding:28px 18px}h1{font-size:24px;margin:0 0 4px}h2{font-size:18px;margin:0}p{margin:2px 0 12px;color:#a9bcc8}
section{background:#182633;border-radius:12px;padding:16px;margin:16px 0}.row{display:flex;flex-wrap:wrap;gap:10px}button{font:inherit;color:inherit;background:#24394a;border:2px solid transparent;border-radius:9px;padding:10px 18px;cursor:pointer;min-width:84px}
button:hover{background:#2f4b61}button:focus-visible{outline:3px solid #12b4ff}button.on{border-color:#1fe873}.old{color:#a9bcc8}canvas{width:100%;height:56px;margin-top:12px;display:block}</style>
<main><h1>Q and E sounds</h1><p>Click to listen. The last one you play in each group is used by the two buttons at the bottom.</p><div id="list"></div>
<section><h2>Together, timed like the game</h2><p>Uses the takes with a green border.</p><div class="row"><button id="q">Mantle</button><button id="all">E, then Mantle, then five feathers</button></div></section></main>
<script>const DATA=__DATA__;const BEAT=Object.fromEntries(DATA.flatMap(s=>s.takes.map(t=>[t.src,t.beat])));const ctx=new AudioContext(),buf={},pick={};
const load=async s=>buf[s]??=await ctx.decodeAudioData(await(await fetch(s)).arrayBuffer());
const measure=b=>{let m=0,at=0;for(let c=0;c<b.numberOfChannels;c++){const d=b.getChannelData(c);for(let i=0;i<d.length;i++){const v=Math.abs(d[i]);if(v>m){m=v;at=i}}}return{peak:at/b.sampleRate,db:20*Math.log10(m||1e-6)}};
// `beat`: the moment the loudest point should land; every take is played at the same loudness, as the game does
async function play(src,{beat=null,rate=1,gain=1}={}){await ctx.resume();const b=await load(src),m=measure(b),s=ctx.createBufferSource(),g=ctx.createGain();s.buffer=b;s.playbackRate.value=rate;g.gain.value=gain*Math.min(4,10**((-4-m.db)/20));s.connect(g).connect(ctx.destination);
const start=beat===null?ctx.currentTime:beat-(BEAT[src]??m.peak)/rate;s.start(Math.max(ctx.currentTime,start),Math.max(0,(ctx.currentTime-start)*rate));return b}
function draw(c,b){const w=c.width=c.clientWidth*devicePixelRatio,h=c.height=56*devicePixelRatio,g=c.getContext('2d'),d=b.getChannelData(0),n=Math.floor(d.length/w)||1;g.fillStyle='#12b4ff';for(let x=0;x<w;x++){let m=0;for(let i=x*n;i<(x+1)*n;i++)m=Math.max(m,Math.abs(d[i]||0));g.fillRect(x,h/2-m*h/2,1,Math.max(1,m*h))}}
const scale=[1,1.122,1.26,1.498,1.682];
for(const s of DATA){const box=document.createElement('section');box.innerHTML='<h2></h2><p></p><div class="row"></div><canvas></canvas><p class="note" aria-live="polite"></p>';box.children[0].textContent=s.title;box.children[1].textContent=s.text;const row=box.children[2],cv=box.children[3],note=box.children[4];
const add=(label,src,old)=>{const b=document.createElement('button');b.textContent=label;if(old)b.className='old';b.onclick=async()=>{if(!old){pick[s.key]=src;row.querySelectorAll('button').forEach(x=>x.classList.toggle('on',x===b))}note.textContent=old?'The old sound, for comparison.':s.takes.find(t=>t.src===src).text;draw(cv,await play(src))};row.append(b);return b};
s.takes.forEach((t,i)=>{const b=add(t.name,t.src);if(!i){pick[s.key]=t.src;b.classList.add('on')}});if(s.now)add('In the game now',s.now,true);
if(s.key==='pickup'&&s.takes.length){const b=document.createElement('button');b.textContent='Five in a row';b.onclick=()=>five(ctx.currentTime+.1);row.append(b)}list.append(box)}
function five(t){scale.forEach((r,i)=>play(pick.pickup,{beat:t+.12+i*.09,rate:r,gain:.6}))}
function mantle(t){play(pick.pounce,{beat:t+.16,gain:.8});play(pick.slam,{beat:t+.225})}
document.getElementById('q').onclick=async()=>{await ctx.resume();mantle(ctx.currentTime+.3)};document.getElementById('all').onclick=async()=>{await ctx.resume();const t=ctx.currentTime+.3;play(pick.throw,{beat:t+.12});mantle(t+1);five(t+1.3)};
window.report=async()=>Promise.all(DATA.flatMap(s=>s.takes.map(async t=>{const b=await load(t.src),m=measure(b);return[s.key,t.name,+b.duration.toFixed(2),+m.peak.toFixed(3),+m.db.toFixed(1)]})));</script></html>"""
out = os.path.join(DIR, "listen.html"); open(out, "w", encoding="utf-8").write(HTML.replace("__DATA__", json.dumps(data))); print(out, {d["key"]: len(d["takes"]) for d in data}, os.path.getsize(out))
