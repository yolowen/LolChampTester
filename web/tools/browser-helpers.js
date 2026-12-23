// Pasted into the page during browser checks: step the game by hand and build contact sheets. Not part of the game.
globalThis.T = {
  run(s) { lab.manual = true; for (let i = 0; i < Math.round(s * 60); i++) lab.frame(1 / 60); },
  sheet(shots, { w = 380, h = 260, cols = 4, crop = 0.32 } = {}) {   // shots: [label, seconds to advance before the picture]
    document.getElementById('sheet')?.remove(); const c = document.createElement('canvas'); c.id = 'sheet'; c.width = w * cols; c.height = h * Math.ceil(shots.length / cols);
    c.style.cssText = 'position:fixed;inset:0;z-index:99;width:100vw;height:100vh;object-fit:contain;background:#111'; const x = c.getContext('2d'), g = lab.stage.renderer.domElement;
    shots.forEach(([label, dt, before], i) => { before?.(); this.run(dt); const ch = g.height * crop, cw = ch * w / h, X = i % cols * w, Y = Math.floor(i / cols) * h; const p = lab.stage.project(lab.champion.pos.x, 60, lab.champion.pos.z), k = g.width / lab.stage.size.w; x.drawImage(g, p.x * k - cw / 2, p.y * k - ch / 2, cw, ch, X, Y, w - 3, h - 3); x.fillStyle = '#000a'; x.fillRect(X, Y, w - 3, 20); x.fillStyle = '#fff'; x.font = '14px sans-serif'; x.fillText(label, X + 6, Y + 15); });
    document.body.append(c);
  },
  close() { document.getElementById('sheet')?.remove(); },
};
