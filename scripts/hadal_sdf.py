"""hadal_sdf.py - the sculpt of Hadal's body as a distance field (numpy): torso, neck, head, arms. Metres, faces -Y, his left is +X.
The low-poly mesh is wrapped onto it (hadal_parts.py) and its fine shape is painted into the texture (hadal_paint.py)."""
import numpy as np
A = np.array
def unit(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
def euler(rx, ry, rz):
    rx, ry, rz = np.radians([rx, ry, rz]); cx, sx, cy, sy, cz, sz = np.cos(rx), np.sin(rx), np.cos(ry), np.sin(ry), np.cos(rz), np.sin(rz)
    return A([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ A([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ A([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
def ell(p, c, r, rot=None):
    q = p - A(c)
    if rot is not None: q = q @ euler(*rot)
    r = A(r, float); k0 = np.linalg.norm(q / r, axis=-1); k1 = np.linalg.norm(q / (r * r), axis=-1); return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)
def cap(p, a, b, ra, rb=None):
    a, b = A(a, float), A(b, float); rb = ra if rb is None else rb; ab = b - a; t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1); return np.linalg.norm(p - a - t[..., None] * ab, axis=-1) - (ra + (rb - ra) * t)
def su(a, b, k): h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)      # smooth union
def ss(a, b, k): h = np.clip(0.5 - 0.5 * (a + b) / k, 0, 1); return a + (-b - a) * h + k * h * (1 - h)      # a without b

# joints (his left; mirror x for the right)
SH = A([.288, .012, 1.476]); EL = SH + .305 * unit([.62, .02, -.785]); WR = EL + .285 * unit([.50, -.34, -.80]); HAND = unit([.42, -.36, -.83])
def arm(p):
    """A swimmer's arm (build 1, 2026-12-29: about 30 % thicker): cap of the shoulder, biceps and triceps with a groove between, a full forearm that narrows to the wrist."""
    u, f = unit(EL - SH), unit(WR - EL); out = unit(np.cross(u, [0, 1, 0]) * -1)      # out: away from the body
    if out[0] < 0: out = -out
    d = su(cap(p, SH + u * .05, EL, .060, .048), ell(p, SH + u * .185 + A([-.008, -.044, 0]), (.052, .052, .088), (0, -38, 0)), .016)      # biceps
    d = su(d, ell(p, SH + u * .165 + A([.016, .044, 0]), (.054, .052, .108), (0, -38, 0)), .018)                 # triceps
    d = su(d, ell(p, SH + u * .225 + out * .030 + A([0, .004, 0]), (.034, .040, .070), (0, -38, 0)), .016)        # the muscle between them, seen from above
    d = su(d, ell(p, SH + u * .046 + out * .016, (.096, .098, .128), (0, -38, 0)), .018)                          # shoulder cap, ends in a clear edge on the upper arm
    d = su(d, cap(p, EL, WR, .050, .035), .025)
    d = su(d, ell(p, EL + f * .078 + out * .016 + A([0, -.012, .004]), (.050, .052, .108), (18, -31, 0)), .018)   # forearm, outer
    d = su(d, ell(p, EL + f * .088 - out * .018 + A([0, .014, 0]), (.042, .044, .100), (18, -31, 0)), .016)       # forearm, inner
    return su(d, ell(p, EL + A([.004, .032, 0]), (.024, .026, .028)), .026)
def torso(p):
    """Chest and stomach of a fighter: two plates of the chest with a clear lower edge, four rows of stomach, grooves down the middle and the sides. The light is painted from this shape."""
    p = p.copy(); p[..., 0] = np.abs(p[..., 0])
    d = ell(p, (0, .010, 1.310), (.192, .130, .210)); d = su(d, ell(p, (0, .012, 1.085), (.140, .098, .16)), .06); d = su(d, ell(p, (0, .012, .925), (.146, .110, .13)), .06)
    d = su(d, ell(p, (.155, .015, 1.440), (.146, .092, .084), (0, 8, 0)), .05)                                      # shoulder girdle
    d = su(d, cap(p, (.03, .035, 1.590), (.255, .020, 1.516), .052, .046), .04)                                      # trapezius
    d = su(d, ell(p, (.170, .036, 1.325), (.064, .088, .165), (0, 11, 0)), .035)                                     # lats
    d = su(d, ell(p, (.100, .088, 1.410), (.092, .046, .092), (0, -14, 0)), .030)                                    # shoulder blade
    d = su(d, ell(p, (.042, .088, 1.13), (.034, .034, .17)), .03)                                                   # lower back
    d = su(d, ell(p, (.100, -.020, 1.075), (.052, .072, .095), (0, -8, 0)), .04)                                     # flank
    d = su(d, ell(p, (.030, -.052, 1.190), (.056, .068, .150)), .022); d = su(d, ell(p, (.022, -.046, 1.060), (.060, .056, .100)), .03)      # stomach: a long plate on each side
    for z in (1.262, 1.200, 1.138): d = ss(d, cap(p, (.0, -.1290, z), (.070, -.1080, z + .012), .0005), .032)                       # cut across into four rows
    d = su(d, ell(p, (.100, -.062, 1.405), (.128, .064, .088), (0, 14, 0)), .020)                                    # chest plate
    d = ss(d, cap(p, (.014, -.146, 1.338), (.120, -.128, 1.316), .003), .016); d = ss(d, cap(p, (.120, -.128, 1.316), (.205, -.070, 1.352), .003), .016)      # its lower edge
    d = ss(d, cap(p, (0, -.150, 1.445), (0, -.140, 1.33), .005, .007), .018); d = ss(d, cap(p, (0, -.134, 1.31), (0, -.110, 1.02), .005, .004), .012); d = ss(d, cap(p, (0, .146, 1.50), (0, .126, 1.0), .013), .02)
    d = ss(d, cap(p, (.092, -.122, 1.295), (.074, -.104, 1.130), .002, .003), .020); d = ss(d, cap(p, (.112, -.076, 1.095), (.040, -.100, .985), .003), .020)      # down the side of the stomach, then the line of the hip
    d = su(d, cap(p, (.018, -.074, 1.484), (.235, -.020, 1.516), .0125), .020)                                       # collarbone
    d = ss(d, ell(p, (.09, -.082, 1.542), (.06, .03, .020)), .02); return ss(d, ell(p, (0, -.112, 1.108), (.005, .010, .008)), .008)      # hollow above it, navel
def neck(p):
    p = p.copy(); p[..., 0] = np.abs(p[..., 0]); d = cap(p, (0, .030, 1.49), (0, .010, 1.67), .083, .066)
    d = su(d, cap(p, (.058, .010, 1.675), (.018, -.062, 1.494), .017, .012), .022); d = su(d, ell(p, (0, -.044, 1.572), (.011, .011, .015)), .020)
    return d
HC = A([0., -.012, 1.722])                                                                                      # middle of the head: the mesh is wrapped from here
def head(p):
    p = p.copy(); p[..., 0] = np.abs(p[..., 0])
    d = ell(p, (0, .024, 1.768), (.076, .098, .086)); d = su(d, ell(p, (0, -.022, 1.780), (.066, .076, .058)), .035); d = su(d, ell(p, (0, -.036, 1.706), (.0610, .061, .086)), .035)
    d = su(d, cap(p, (.050, .010, 1.700), (.0510, -.006, 1.666), .0150), .026); d = su(d, cap(p, (.0510, -.008, 1.664), (.015, -.085, 1.6260), .0145, .0145), .020)      # jaw: strong, a clear edge
    d = su(d, ell(p, (0, -.0895, 1.6275), (.0195, .0155, .0165)), .014)                                             # chin
    d = su(d, ell(p, (.033, -.056, 1.686), (.021, .028, .032)), .03)                                                # cheek
    d = su(d, ell(p, (.046, -.056, 1.7125), (.019, .024, .0105), (0, -20, 22)), .020)                                  # cheekbone
    d = ss(d, ell(p, (.0305, -.1130, 1.7318), (.0205, .021, .0108), (0, -8, 0)), .015)                               # eye socket: soft
    d = su(d, ell(p, (.0305, -.0820, 1.7310), (.0160, .0165, .0130)), .006)                                         # eyeball under the lids
    d = su(d, cap(p, (.010, -.0915, 1.7485), (.052, -.064, 1.7610), .0112, .0074), .013)                             # brow
    d = su(d, cap(p, (0, -.091, 1.757), (0, -.1160, 1.7045), .0072, .0084), .011); d = su(d, ell(p, (.0080, -.1045, 1.7015), (.0062, .0095, .0054)), .010)      # nose
    d = su(d, ell(p, (0, -.080, 1.668), (.030, .025, .026)), .020)
    d = ss(d, ell(p, (0, -.1115, 1.6880), (.0045, .008, .0070)), .006)                                              # groove under the nose
    d = su(d, ell(p, (0, -.0990, 1.6780), (.0225, .0085, .0050), (8, 0, 0)), .006); d = su(d, ell(p, (0, -.0985, 1.6668), (.0180, .0098, .0062)), .007)      # lips
    d = ss(d, cap(p, (0, -.1105, 1.6726), (.0225, -.0975, 1.6728), .0016), .0035); return ss(d, ell(p, (0, -.110, 1.6535), (.016, .008, .0045)), .012)
def right(f): return lambda p: f(p * A([-1., 1., 1.]))
def body(p, arms=True, k=.028):
    d = su(torso(p), neck(p), .03); d = su(d, head(p), .012)
    if arms: q = p.copy(); q[..., 0] = np.abs(q[..., 0]); d = su(d, arm(q), k)
    return d
def grad(f, p, h=1.5e-3):
    g = np.stack([f(p + h * e) - f(p - h * e) for e in np.eye(3)], -1); return g / np.maximum(np.linalg.norm(g, axis=-1, keepdims=True), 1e-9)
def march(f, o, d, far, steps=60):
    """From far out along o + t d inward to the outermost skin."""
    t = np.full(o.shape[:-1], far, float)
    for _ in range(steps): t = np.maximum(t - .85 * f(o + t[..., None] * d), 0)
    return o + t[..., None] * d
def pull(f, p, n=3, most=.03):
    for _ in range(n): s = f(p); q = p - (np.clip(s, -most, most)[..., None]) * grad(f, p); p = np.where((np.abs(s) < most)[..., None], q, p)
    return p
