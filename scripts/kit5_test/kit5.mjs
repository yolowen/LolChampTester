// Throwaway test of the two-part kit. Nothing here is in the game.
const B='file:///C:/Users/you/Champ%20Tester/web/src/',I=p=>import(B+p);
const [H,{along,dist,dirTo,clamp},{DATA:J0}]=await Promise.all([I('champions/hadal/index.js'),I('engine/math.js'),I('champions/hadal/data.js')]);
export const N=JSON.parse(process.env.N??'{}'),D={window:4,
 Q:{cd:[6,5.5,5,4.5,4],windup:.2,rest:.15,length:475,width:65,dmg:[55,80,105,130,155],ad:.6, d2:[30,45,60,75,90],ad2:.25,range:800,speed:1500,w2:90},
 W:{cd:[12,11,10,9,8],windup:.3,rest:.15,length:600,width:[60,130],speed:1400,dmg:[50,75,100,125,150],ad:.4,blind:[.9,1,1.1,1.2,1.3], d2:[60,90,120,150,180],ad2:.4,r:270,swell:.4,blind2:[.7,.8,.9,1,1.1]},
 E:{cd:[14,13,12,11,10],length:350,speed:1500,width:70,dmg:[45,70,95,120,145],ad:.4, d2:[45,70,95,120,145],ad2:.4,r:300,swell:.25,pull:160},
 R:{cd:[100,85,70],early:.75}, mark:{for:4,base:25,lv:8,ad:.3,heal:.8,minion:0}};for(const x in N)Object.assign(D[x],N[x]);
if(process.env.KIT==='5'){J0.jelly.reach=1200;J0.jelly.snap=160;J0.jelly.dark=8;}
export class H5 extends H.Hadal{
 constructor(...a){super(...a);this.wait2={Q:-9,W:-9,E:-9};this.tally={first:0,second:0,burst:0};}
 get depth(){return 0;} get trailing(){return null;} lingers(){return 0;} minding(){}
 can2(k){return this.pet?.lit&&this.now<this.wait2[k];}
 open(k){this.wait2[k]=this.now+D.window;}
 half(t,n,label,mine){const w=this.world,dealt=w.damage(this,t,n,'physical',label);if(t.isMinion||!dealt)return;const m=t.halves??={dark:-9,light:-9},my=mine?'dark':'light',ot=mine?'light':'dark',mk=D.mark;
  if(this.now-m[ot]<mk.for){m[ot]=-9;m[my]=-9;const b=w.damage(this,t,mk.base+mk.lv*this.level+mk.ad*this.bonusAd,'physical','Both halves');this.heal(b*mk.heal);this.tally.burst++;}else m[my]=this.now;}
 strike(t,n,label){return this.half(t,n,label,true);}
 pw(k,s=''){return this.at(k,D[k][s?'d2':'dmg'])+D[k][s?'ad2':'ad']*this.bonusAd;}
 *q1({dir}){const q=D.Q;this.face(dir);this.open('Q');yield*this.wait(q.windup);for(const t of this.world.onSegment(this,this.pos,along(this.pos,dir,q.length),q.width))this.half(t,this.pw('Q'),'Q1',true);yield*this.wait(q.rest);}
 q2({dir,dist:far}){const q=D.Q,j=this.pet,to=this.world.arena.nearestOpen(along(this.pos,dir,Math.min(far,q.range))),st=new Set();this.wait2.Q=-9;j.send(to,q.speed,(a,b)=>{for(const t of this.world.onSegment(this,a,b,q.w2))if(!st.has(t)){st.add(t);this.half(t,this.pw('Q',2),'Q2',false);}});}
 *w1(a){this.open('W');const e=D.W,w=this.world,dir=a.dir;this.face(dir);yield*this.wait(e.windup);const from={...this.pos},st=new Set(),p={pos:{...from},gone:0,dead:false,update:dt=>{const x0=p.gone,b=p.gone=Math.min(e.length,x0+e.speed*dt);p.dead=b>=e.length;for(const t of w.enemies(this)){if(st.has(t))continue;const x=t.pos.x-from.x,z=t.pos.z-from.z,ah=x*dir.x+z*dir.z,off=Math.abs(x*dir.z-z*dir.x),wide=e.width[0]+(e.width[1]-e.width[0])*clamp(ah/e.length,0,1);if(ah<x0-t.radius||ah>b+t.radius||off>wide+t.radius)continue;st.add(t);this.half(t,this.pw('W'),'W1',true);if(t.alive)t.blind(this.at('W',e.blind));}}};w.projectiles.push(p);yield*this.wait(e.rest);}
 later(s,f){let left=s;const p={pos:{...this.pos},dead:false,update:dt=>{left-=dt;if(left<=0){p.dead=true;f();}}};this.world.projectiles.push(p);}
 w2(){const e=D.W;this.wait2.W=-9;this.later(e.swell,()=>{for(const t of this.world.inRadius(this,this.pet.pos,e.r)){this.half(t,this.pw('W',2),'W2',false);if(t.alive)t.blind(this.at('W',e.blind2));}});}
 *e1({dir}){this.open('E');const q=D.E,w=this.world,from={...this.pos},far=w.arena.sweep(from,dir,q.length,45),to=along(from,dir,far),T=Math.max(.12,far/q.speed),st=new Set();this.face(dir);yield*this.dash(to,{duration:T,onStep:(a,b)=>{for(const t of w.onSegment(this,a,b,q.width))if(!st.has(t)){st.add(t);this.half(t,this.pw('E'),'E1',true);}}});}
 e2(){const e=D.E;this.wait2.E=-9;this.later(e.swell,()=>{for(const t of this.world.inRadius(this,this.pet.pos,e.r)){this.half(t,this.pw('E',2),'E2',false);const d=dirTo(t.pos,this.pet.pos);if(t.alive&&d)t.push(d,Math.min(e.pull,dist(t.pos,this.pet.pos)),.25);}});}
 r2(){const r=J0.R,z=this.zone,n=Math.round(r.lasts/r.tick);let left=0;for(let i=z.beats+1;i<=n;i++)left+=i;const dmg=this.power('R',r.crush,r.ad)*left/(n*(n+1)/2)*D.R.early;for(const t of this.world.inRadius(this,z.pos,z.r))this.half(t,dmg,'R2',false);z.until=this.now;this.zone=null;}
 pick(foe){const d=dist(this.pos,foe.pos),jd=dist(this.pet.pos,foe.pos),at=foe.pos,c=k=>this.canCast(k),r=k=>this.can2(k)&&c(k),o1=k=>!this.can2(k)&&c(k);
  if(r('Q')&&(jd>60||foe.isDummy))return'Q';if(r('E')&&jd<D.E.r)return'E';if(r('W')&&jd<D.W.r-40)return'W';if(this.zone&&this.zone.beats>=2&&dist(foe.pos,this.zone.pos)<J0.R.radius&&c('R'))return'R';
  if(!this.zone&&jd<200&&c('R'))return'R';if(o1('Q')&&d<D.Q.length)return'Q';if(o1('W')&&d<520)return'W';if(o1('E')&&d<D.E.length&&d>60)return'E';return null;}
 plan(foe,mood){const k=this.pick(foe);if(!k)return null;const need=this.can2(k)?.15:{Q:.2,W:.3,E:.5,R:.65}[k];return mood>need?{key:k,at:foe.pos}:null;}
}
const A=H.default.abilities,mk=(k,one,two)=>({...A[k],cooldown:D[k].cd,ready:()=>true,recast:c=>c.can2(k),cast(a,re){return re?this[two](a):this[one](a);}});
export const def5={...H.default,Class:H5,abilities:{Q:mk('Q','q1','q2'),W:mk('W','w1','w2'),E:mk('E','e1','e2'),R:{...A.R,cooldown:D.R.cd,ready:()=>true,recast:c=>!!c.zone,cast(a,re){return re?this.r2():this.plunge();}}}};
