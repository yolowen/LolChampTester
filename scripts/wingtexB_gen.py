# irregular aurora curtains for WingTexB (UV = 0.3125*xy + (0,0.5) in wing-local space). defines make_tex(N) -> HxWx4 sRGB
def _ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t*t*(3 - 2*t)
def _wv(x, terms):  # smooth pseudo-noise: sum of sines
    return sum(a*np.sin(f*x + p) for a, f, p in terms)
GREEN = np.array([0.30, 1.00, 0.48]); TEAL = np.array([0.22, 0.86, 0.66]); GROUND = np.array([0.25, 0.17, 0.47])
DEEP = np.array([0.14, 0.09, 0.32]); PINK = np.array([0.82, 0.33, 0.68]); MAG = np.array([0.48, 0.17, 0.48]); ROOT = np.array([0.95, 0.96, 0.97])
# curtain: (phi0 deg, width deg, bright, waver amp deg, waver freq, phase, drift deg/unit r, fork_r or 0, fork spread deg, teal mix)
FORE = [(4, 7, 1.00, 3.0, 3.1, 0.3, 1.5, 0, 0, 0.0), (20, 4, 0.6, 4.0, 2.3, 1.9, 6.0, 0, 0, 0.3),
        (38, 9, 0.95, 5.0, 2.7, 4.0, -4.0, 0.9, 8.0, 0.1), (58, 7, 0.75, 3.5, 3.6, 2.2, -7.0, 0, 0, 0.35),
        (66, 6, 0.85, 3.0, 2.9, 5.1, 3.0, 0, 0, 0.0), (85, 6, 0.9, 2.5, 3.3, 0.8, -2.0, 0, 0, 0.2)]
HIND = [(9, 8, 0.95, 4.0, 3.4, 1.1, 3.0, 0.75, 8.0, 0.1), (35, 4, 0.6, 3.0, 2.6, 2.7, -5.0, 0, 0, 0.3),
        (47, 9, 0.9, 4.5, 3.0, 0.4, 4.0, 0, 0, 0.0), (74, 9, 0.85, 3.5, 2.4, 3.9, -3.0, 0, 0, 0.25)]

def _curtains(r, phi, spec, seed):
    C = np.zeros_like(r); T = np.zeros_like(r)
    for i, (p0, w, b, A, f, ph, dr, fr, fs, tm) in enumerate(spec):
        c = p0 + 0.6*A*np.sin(f*r + ph) + 0.6*np.sin(2.3*f*r + ph*1.7) + dr*r
        bright = b*(0.8 + 0.2*np.sin(2.1*r + ph + i))
        centres = [(c, w)]
        if fr:
            d = fs*_ss(fr, fr + 0.45, r); centres = [(c - d, w*(1 - 0.35*_ss(fr, fr+0.45, r))), (c + d, w*(1 - 0.45*_ss(fr, fr+0.45, r)))]
        for cc, ww in centres:
            e = np.degrees(0.025/np.maximum(r, 0.2))          # crisp edge ~2.5 cm wide in wing space
            hw = ww*0.8
            prof = 1 - _ss(hw - e, hw + e, np.abs(phi - cc))
            k = prof*bright; T = np.maximum(T, k*tm); C = np.maximum(C, k)
    return np.clip(C, 0, 1), np.clip(T, 0, 1)

def _wing(r, phi, spec, pink0, seed):
    C, T = _curtains(r, phi, spec, seed)
    g = _wv(phi*0.07 + r*1.3, [(0.5, 1.7, seed), (0.3, 3.1, seed*2)])
    col = GROUND[None]*(1 - _ss(-0.6, 0.8, g))[..., None] + DEEP[None]*_ss(-0.6, 0.8, g)[..., None]
    curt = GREEN[None]*(1 - T[..., None]) + TEAL[None]*T[..., None]
    pe = pink0 + 0.18*np.sin(phi*0.09 + seed) + 0.08*np.sin(phi*0.31 + 2*seed)
    col = col*(1 - 0.3*_ss(0.7, pe - 0.1, r))[..., None]        # ground darkens toward the outer edge
    C = C*(1 - 0.45*_ss(pe - 0.55, pe - 0.05, r))                # soft fade only at the curtain fringes
    col = col*(1 - C[..., None]) + curt*C[..., None]
    pk = _ss(pe - 0.12, pe + 0.15, r)
    pinkcol = MAG[None]*(1 - C[..., None]) + PINK[None]*C[..., None]
    col = col*(1 - pk[..., None]) + pinkcol*pk[..., None]
    glow = 1 - _ss(0.12, 0.42, r + 0.03*np.sin(phi*0.2))
    return col*(1 - glow[..., None]) + ROOT[None]*glow[..., None]

def make_tex(N, veins):
    v, u = np.mgrid[0:N, 0:N]; u = (u + 0.5)/N; v = (v + 0.5)/N   # row 0 = bottom (blender pixel order)
    x = u/0.3125; yF = (v - 0.5)/0.3125; yW = (v + 0.5)/0.3125; yH = yF
    out = np.zeros((N, N, 3))
    fore = v >= 0.5; wrap = v < 0.103; hind = ~fore & ~wrap
    for mask, y, spec, pk, sd, sgn in [(fore, yF, FORE, 2.45, 1.3, 1), (wrap, yW, FORE, 2.45, 1.3, 1), (hind, yH, HIND, 1.6, 2.9, -1)]:
        r = np.hypot(x[mask], y[mask]); phi = np.degrees(np.arctan2(sgn*y[mask], x[mask]))
        out[mask] = _wing(r, phi, spec, pk, sd)
    vm = np.clip((veins - 0.5)*2, 0, 1)
    out *= (1 - 0.16*vm)[..., None]
    return np.concatenate([np.clip(out, 0, 1), np.ones((N, N, 1))], -1).astype(np.float32)
