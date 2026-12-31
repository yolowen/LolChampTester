// Adds up files of long.mjs: node sum.mjs folder now new ...
import fs from 'node:fs';const [dir,...tags]=process.argv.slice(2);
for(const t of tags){const r=fs.readdirSync(dir).filter(f=>f.startsWith(t+'_')).flatMap(f=>fs.readFileSync(dir+'/'+f,'utf8').trim().split('\n').filter(Boolean).map(JSON.parse)),S=f=>r.reduce((n,x)=>n+f(x),0),m=S(x=>x.min);
 console.log(t.padEnd(6),`${r.length} matches | won ${r.filter(x=>x.win==='blue').length} | ${(m/r.length).toFixed(1)} min | kills ${S(x=>x.k)}:${S(x=>x.d)} | nearly dead ${S(x=>x.scares)}, got away ${S(x=>x.away)} (${(100*S(x=>x.away)/S(x=>x.scares)).toFixed(0)} %) | per minute: dealt ${Math.round(S(x=>x.early[0]+x.late[0])/m)}, taken ${Math.round(S(x=>x.early[1]+x.late[1])/m)}, healed ${Math.round(S(x=>x.healed)/m)}`);}
