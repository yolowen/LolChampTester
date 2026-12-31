// Long matches, to the end: who wins, when, and how often the Stone Guardian gets away nearly dead. node long.mjs who seeds minutes ; SRC=file:///.../src/ picks another copy of the game.
const B=process.env.SRC??'file:///C:/Users/you/Champ%20Tester/web/src/',I=p=>import(B+p);
const [{World},{Arena},{Lane},{Match},{Rival},m,h,k,g]=await Promise.all([I('engine/world.js'),I('engine/arena.js'),I('engine/lane.js'),I('engine/match.js'),I('engine/rival.js'),I('maps/garden.js'),I('champions/hadal/index.js'),I('champions/kit/index.js'),I('champions/guardian/index.js')]);
const garden=m.default,who={hadal:h.default,borea:k.default}[process.argv[2]],seeds=process.argv[3].split(',').map(Number),MIN=+(process.argv[4]??40);
for(const seed of seeds){let s=seed*7919+11;const random=()=>(s=s*16807%2147483647)/2147483647,w=new World({arena:new Arena(garden),random}),lane=new Lane(w,garden,{rebuild:false}),add=(d,t,hm)=>{const c=w.add(new d.Class(d,hm,t));c.home={...hm};return c;},a=add(who,'blue',garden.base),b=add(g.default,'red',garden.foeBase),M=new Match(w,lane,[a,b]);{const r=new Rival(w,a,'fair');r.s={...r.s,gap:.35};}new Rival(w,b,'fair');
 const half={early:[0,0],late:[0,0]},spell={};let healed=0,late=0;const od=w.damage;w.damage=function(src,t,n,ty,label){const r=od.apply(this,arguments),p=w.time<600?'early':'late';if(src===a&&t===b){half[p][0]+=r;spell[label]=(spell[label]||0)+r;}if(src===b&&t===a)half[p][1]+=r;return r;};
 const oh=a.heal.bind(a);a.heal=n=>{const x=a.hp;oh(n);healed+=a.hp-x;};
 let t=0,low=false,scares=0,away=0,kills=0;for(;t<MIN*60&&!M.over;t+=1/30){w.advance(1/30);
  const near=a.alive&&Math.hypot(a.pos.x-b.pos.x,a.pos.z-b.pos.z)<900; if(!low&&b.alive&&b.hp<.25*b.maxHp&&near&&w.time-b.lastHitAt<2){low=true;scares++;} if(low&&!b.alive){low=false;kills++;} if(low&&b.hp>.6*b.maxHp){low=false;away++;} if(w.events.length>300)w.events.length=0;}
 console.log(JSON.stringify({win:M.over?.winner??'-',min:+(t/60).toFixed(1),k:a.kills,d:b.kills,lv:a.level,scares,away,early:half.early.map(Math.round),late:half.late.map(Math.round),healed:Math.round(healed),spell:Object.fromEntries(Object.entries(spell).map(([x,y])=>[x,Math.round(y)]))}));
}
