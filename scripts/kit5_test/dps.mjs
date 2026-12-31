const B=process.env.SRC??'file:///C:/Users/you/Champ%20Tester/web/src/',I=p=>import(B+p);
const [{World},{Arena},{Dummy},t,h,k,g]=await Promise.all([I('engine/world.js'),I('engine/arena.js'),I('engine/unit.js'),I('maps/testlane.js'),I('champions/hadal/index.js'),I('champions/kit/index.js'),I('champions/guardian/index.js')]);
const {def5}=await import('./kit5.mjs');const k5={default:def5};
// level -> ranks [Q,W,E,R], bonus AD about what gold allows
const ST={3:[[1,1,1,0],12],6:[[3,1,1,1],40],11:[[5,3,1,2],82]};
const run=(def,lv,spells,sec)=>{const w=new World({arena:new Arena(t.default),random:()=>.5}),c=w.add(new def.default.Class(def.default,{x:0,z:0}));c.home={x:0,z:1500};const d=w.add(new Dummy({name:'D',pos:{x:0,z:-150}}));d.maxHp=d.hp=1e6;const A={3:52,6:67,11:92}[lv];d.armor=A;
 const [r,ad]=ST[lv];c.level=lv;c.baseBonusAd=ad;['Q','W','E','R'].forEach((x,i)=>{c.slots[x].rank=r[i];});c.refresh();c.hp=c.maxHp;for(let i=0;i<60;i++)w.advance(1/60);const n0=w.events.length;const t0=w.time;const cum={};let nx=0;
 for(let i=0;i<sec*60;i++){c.cursor={x:d.pos.x,z:d.pos.z};if(spells&&w.time>nx&&!c.action&&c.atk.stage!==1){const key=c.tally?c.pick(Object.assign(d,{isDummy:true})):['R','E','W','Q'].find(x=>c.slots[x].rank&&c.canCast(x));if(key){c.press(key);nx=w.time+.15;}}
  if(!c.action&&c.order?.target!==d)c.orderAttack(d);w.advance(1/60);}
 const ev=w.events.slice(n0).filter(e=>e.type==='damage'&&e.target==='D'||e.type==='damage'&&e.source===c.name);let tot=0;for(const e of ev){tot+=e.dealt;cum[e.label]=(cum[e.label]||0)+e.dealt;}const at=s=>Math.round(ev.filter(e=>(e.time??e.t)-t0<=s).reduce((a,e)=>a+e.dealt,0));
 return {burst4:at(4),ten:at(10),all:Math.round(tot),per:Object.fromEntries(Object.entries(cum).map(([a,b])=>[a,Math.round(b)])),hp:Math.round(c.maxHp),ad:Math.round(c.ad),as:c.attackSpeed.toFixed(2)};};
for(const lv of [3,6,11])for(const [n,d] of (process.env.KIT==='5'?[['two-part',k5]]:[['hadal',h],['borea',k],['stone',g]])){const a=run(d,lv,true,20);console.log(lv,n.padEnd(6),`4s ${a.burst4} | 10s ${a.ten} | 20s ${a.all} | hp ${a.hp} ad ${a.ad} as ${a.as}`,JSON.stringify(a.per));}
