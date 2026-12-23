// Saves pictures posted by the page during browser checks into ../review. Local only; not part of the game.
// node tools/shot-server.mjs   then in the page: await fetch('http://127.0.0.1:5199/name', { method: 'POST', body: blob })
import { createServer } from 'node:http'; import { writeFile } from 'node:fs/promises';
const out = new URL('../../review/', import.meta.url);
createServer(async (q, r) => {
  r.setHeader('Access-Control-Allow-Origin', 'http://localhost:5173');
  const name = q.url.slice(1); if (q.method !== 'POST' || !/^[a-z0-9_]+$/.test(name)) return r.writeHead(400).end();
  const parts = []; for await (const p of q) parts.push(p); await writeFile(new URL(name + '.png', out), Buffer.concat(parts)); r.end('saved');
}).listen(5199, '127.0.0.1');
