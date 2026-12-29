"""The outer body, wheels and engine bay, built from sizes measured on two phone scans of the truck (exterior and engine bay).

The scans stay off GitHub: only the numbers read from them are here. Exterior scaled to the published 122.9 in wheelbase and the P205/75R15
tire; the bay scan was then fitted to the exterior (median distance 7 mm). The passenger side mirrors the driver side, which scanned better.
Units and axes as in sonoma_model.py: 1 = 10 cm, x to the driver's side, y up, z forward, 0 at the front axle on the ground.
"""
import math


# ---- Curves ----

def curve(*pts):
    """Smooth, never overshooting curve through (t, value) points (monotone cubic)."""
    pts = sorted(pts)
    t, v = [p[0] for p in pts], [p[1] for p in pts]
    n = len(t)
    d = [(v[i + 1] - v[i]) / (t[i + 1] - t[i]) for i in range(n - 1)]
    s = [d[0]] + [0.0 if a * b <= 0 else 2 * a * b / (a + b) for a, b in zip(d, d[1:])] + [d[-1]]

    def f(q):
        if q <= t[0]:
            return v[0]
        if q >= t[-1]:
            return v[-1]
        i = max(k for k in range(n - 1) if t[k] <= q)
        h = t[i + 1] - t[i]
        u = (q - t[i]) / h
        return (v[i] * (1 + 2 * u) * (1 - u) ** 2 + s[i] * h * u * (1 - u) ** 2
                + v[i + 1] * u * u * (3 - 2 * u) + s[i + 1] * h * u * u * (u - 1))
    return f


def span(a, b, step):
    n = max(1, math.ceil(abs(b - a) / step - 1e-9))
    return [a + (b - a) * i / n for i in range(n + 1)]


def bez(a, b, c, t):
    return tuple(a[i] * (1 - t) ** 2 + 2 * b[i] * t * (1 - t) + c[i] * t * t for i in range(3))


def mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


# Half width of the body by height, and what the plan view takes off it toward the ends
LOWER = curve((3.4, 8.02), (3.9, 8.14), (4.6, 8.28), (5.12, 8.38), (5.24, 8.48), (5.86, 8.48), (6.0, 8.35), (6.5, 8.34), (7.2, 8.42),
              (7.9, 8.48), (8.8, 8.45), (9.5, 8.33), (10.0, 8.14), (10.3, 7.95))
UPPER = curve((10.3, 7.93), (11.5, 7.54), (12.4, 7.20), (13.3, 6.87), (14.2, 6.52), (15.0, 6.18), (16.4, 5.58))
PLAN = curve((-42, -.50), (-40.6, -.42), (-37, -.34), (-30, -.08), (-25, 0), (0, 0), (3, -.08), (4, -.20), (5.2, -.48))
ARCH_F, ARCH_R = (-.05, 3.5, 4.0, 4.1), (-31.25, 3.5, 4.15, 3.55)              # middle z and y, half length, height of the wheel openings
HOOD_C = curve((-4.6, 11.1), (-2.6, 11.05), (-1.2, 10.98), (.4, 10.77), (2, 10.42), (3.6, 10.02), (5.2, 9.65), (6.8, 9.28), (7.3, 9.12), (7.8, 8.95))
HOOD_E = curve((-4.8, 10.62), (-2.8, 10.60), (-1, 10.42), (.4, 10.26), (2, 10.08), (3.6, 9.78), (4.8, 9.50), (5.6, 9.22), (6.3, 8.98), (7.8, 8.95))
HEAD_Z = curve((0, 7.80), (2, 7.66), (4, 7.32), (6, 6.75), (7, 6.26), (7.6, 5.76), (8.0, 5.2))   # front of the lamp panel, by x
BUMP = [(0, 8.75), (2, 8.68), (4, 8.38), (6, 7.86), (7.2, 7.30), (7.9, 6.50), (8.22, 5.40), (8.32, 4.20)]
CAB_BACK, BED_FRONT, BED_BACK = -21.86, -21.98, -41.45
SHORT = 3.7                                                                     # difference in wheelbase to the regular cab, 122.9 - 108.3 in
CANOPY = curve((-41, 16.88), (-39.4, 16.88), (-35, 16.68), (-31, 16.36), (-27, 16.10), (-25, 15.96), (-23, 15.76), (-21.9, 15.55))


def lip(z, y):
    """The raised edge around a wheel opening."""
    out = 0.0
    for zc, yc, rz, ry in (ARCH_F, ARCH_R):
        r = ((abs((z - zc) / rz) ** 2.4 + abs((y - yc) / ry) ** 2.4) ** (1 / 2.4) - 1) * 4
        if y > yc and r < 1.0:
            ease = lambda t: (lambda t: t * t * (3 - 2 * t))(min(1.0, max(0.0, t)))
            out = max(out, .16 * ease((1.0 - r) / .55) * ease((y - 5.2) / 1.6))
    return out


def side(z, y):
    return ((LOWER(y) if y < 10.3 else UPPER(y)) + PLAN(z) + lip(z, y), y, z)


def arch(z, floor):
    for zc, yc, rz, ry in (ARCH_F, ARCH_R):
        q = (z - zc) / rz
        if abs(q) < 1:
            return max(floor, yc + ry * (1 - abs(q) ** 2.4) ** (1 / 2.4))
    return floor


def hood_y(x, z):
    return HOOD_E(z) + (HOOD_C(z) - HOOD_E(z)) * (1 - min(1, abs(x) / 7.0) ** 2.2)


# ---- Surfaces ----

def sheet(part, us, lo, hi, rows, f, mat, inner=None, thick=.12, out=None, rim=None):
    """A curved panel: columns `us`, each from lo(u) to hi(u) in `rows` steps on the surface f(u, v). With `inner` it gets a back side and edges."""
    out = out or (lambda p: (p[0], p[1] - 7.0, p[2] - min(3.0, max(-40.0, p[2]))))
    lo, hi = (g if callable(g) else (lambda u, g=g: g) for g in (lo, hi))
    grid = [[(u, lo(u) + (hi(u) - lo(u)) * j / rows) for j in range(rows + 1)] for u in us]
    e, P, N = 1e-3, [], []
    for col in grid:
        pc, nc = [], []
        for u, v in col:
            p, a, b = f(u, v), [], []
            for q, w in ((a, (f(u + e, v), f(u - e, v))), (b, (f(u, v + e), f(u, v - e)))):
                q.extend((w[0][i] - w[1][i]) / (2 * e) for i in range(3))
            n = (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
            ln = math.sqrt(sum(c * c for c in n)) or 1.0
            o = out(p)
            sg = 1 if sum(n[i] * o[i] for i in range(3)) >= 0 else -1
            pc.append(p)
            nc.append(tuple(sg * c / ln for c in n))
        P.append(pc)
        N.append(nc)

    def lay(P, N, mat):
        pos, nor, idx = part._buf(mat)
        base, m = len(pos) // 3, rows + 1
        for pc, nc in zip(P, N):
            for p, n in zip(pc, nc):
                pos.extend(p)
                nor.extend(n)
        for i in range(len(P) - 1):
            for j in range(rows):
                for tri in (((i, j), (i + 1, j), (i + 1, j + 1)), ((i, j), (i + 1, j + 1), (i, j + 1))):
                    a, b, c = (P[k][l] for k, l in tri)
                    ab, ac, n = [b[t] - a[t] for t in range(3)], [c[t] - a[t] for t in range(3)], [sum(N[k][l][t] for k, l in tri) for t in range(3)]
                    g = (ab[1] * ac[2] - ab[2] * ac[1], ab[2] * ac[0] - ab[0] * ac[2], ab[0] * ac[1] - ab[1] * ac[0])
                    if sum(c * c for c in g) < 1e-14:
                        continue
                    ids = [base + k * m + l for k, l in tri]
                    idx.extend(ids if sum(g[t] * n[t] for t in range(3)) >= 0 else ids[::-1])
    lay(P, N, mat)
    if inner is None:
        return
    B = [[tuple(p[t] - n[t] * thick for t in range(3)) for p, n in zip(pc, nc)] for pc, nc in zip(P, N)]
    lay(B, [[tuple(-c for c in n) for n in nc] for nc in N], inner)
    n, m = len(P), rows + 1
    ring = [(i, 0) for i in range(n)] + [(n - 1, j) for j in range(1, m)] + [(i, m - 1) for i in range(n - 2, -1, -1)] + [(0, j) for j in range(m - 2, 0, -1)]
    mid = [sum(P[i][j][t] for i, j in ring) / len(ring) for t in range(3)]
    for (i, j), (k, l) in zip(ring, ring[1:] + ring[:1]):
        a, b, c, d = P[i][j], P[k][l], B[k][l], B[i][j]
        g = [b[t] - a[t] for t in range(3)], [d[t] - a[t] for t in range(3)]
        w = (g[0][1] * g[1][2] - g[0][2] * g[1][1], g[0][2] * g[1][0] - g[0][0] * g[1][2], g[0][0] * g[1][1] - g[0][1] * g[1][0])
        if sum(c * c for c in w) < 1e-12:
            continue
        q = (a, b, c, d) if sum(w[t] * (a[t] - mid[t]) for t in range(3)) >= 0 else (d, c, b, a)
        part.quad(*q, rim if rim is not None else mat)


def flip(f):
    return lambda u, v: (lambda p: (-p[0], p[1], p[2]))(f(u, v))


def pane(z0, z1, y0, y1, r=.45):
    """Lower and upper edge of a window with round corners."""
    def bow(u):
        d = max(0.0, r - min(u - z0, z1 - u))
        return r - math.sqrt(max(0.0, r * r - d * d))
    top = y1 if callable(y1) else (lambda u: y1)
    return (lambda u: y0 + bow(u)), (lambda u: top(u) - bow(u))


def windowed(part, u0, u1, lo, hi, wins, f, m, paint, step=.4, inner=None, glass='tint', out=None, pane_of=None):
    """A panel with windows in it: the strips around them, the glass and a black rubber edge."""
    at = u0
    lo, hi = (g if callable(g) else (lambda u, g=g: g) for g in (lo, hi))
    for a, b, y0, y1, r in wins:
        if a - at > .02:
            sheet(part, span(at, a, step), lo, hi, 14, f, paint, inner, out=out)
        us = sorted(set(span(a, b, step) + [a + r * k for k in (0, .06, .2, .45, .75, 1)] + [b - r * k for k in (0, .06, .2, .45, .75, 1)]))
        bot, top = pane(a, b, y0, y1, r)
        sheet(part, us, lo, bot, 5, f, paint, inner, out=out)
        sheet(part, us, top, hi, 5, f, paint, inner, out=out)
        glazing(pane_of or part, us, bot, top, f, m, glass, out)
        at = b
    if u1 - at > .02:
        sheet(part, span(at, u1, step), lo, hi, 14, f, paint, inner, out=out)


def glazing(part, us, bot, top, f, m, glass, out=None, r=.07):
    sheet(part, us, bot, top, 6, f, m[glass], out=out)
    ring = [f(u, bot(u)) for u in us] + [f(u, top(u)) for u in reversed(us)]
    part.tube(ring + ring[:1], r, m['trim'], segs=6)


STROKES = {
    'G': [(1, .8, .8, 1), (.8, 1, .2, 1), (.2, 1, 0, .8), (0, .8, 0, .2), (0, .2, .2, 0), (.2, 0, .8, 0), (.8, 0, 1, .2), (1, .2, 1, .5), (1, .5, .55, .5)],
    'M': [(0, 0, 0, 1), (0, 1, .5, .4), (.5, .4, 1, 1), (1, 1, 1, 0)], 'C': [(1, .8, .8, 1), (.8, 1, .2, 1), (.2, 1, 0, .8), (0, .8, 0, .2), (0, .2, .2, 0), (.2, 0, .8, 0), (.8, 0, 1, .2)],
    'U': [(0, 1, 0, .2), (0, .2, .2, 0), (.2, 0, .8, 0), (.8, 0, 1, .2), (1, .2, 1, 1)], 'T': [(0, 1, 1, 1), (.5, 1, .5, 0)], 'I': [(.5, 0, .5, 1)],
    'F': [(0, 0, 0, 1), (0, 1, 1, 1), (0, .55, .75, .55)], '-': [(.2, .5, .8, .5)],
    'S': [(1, .85, .8, 1), (.8, 1, .2, 1), (.2, 1, 0, .75), (0, .75, 1, .25), (1, .25, .8, 0), (.8, 0, .2, 0), (.2, 0, 0, .15)],
    'O': [(0, .2, .2, 0), (.2, 0, .8, 0), (.8, 0, 1, .2), (1, .2, 1, .8), (1, .8, .8, 1), (.8, 1, .2, 1), (.2, 1, 0, .8), (0, .8, 0, .2)],
    'N': [(0, 0, 0, 1), (0, 1, 1, 0), (1, 0, 1, 1)], 'A': [(0, 0, .5, 1), (.5, 1, 1, 0), (.2, .4, .8, .4)],
}


def letters(part, text, x, y, w, h, r, z, way, mat, on=lambda x, y, z: (x, y, z)):
    """Raised letters. `way`: 1 when read from behind the truck looking forward (left is +x reversed), -1 from the front."""
    for k, c in enumerate(text):
        for a, b, p, q in STROKES[c]:
            part.tube([on(x + way * (k * w * 1.3 + a * w), y + b * h, z), on(x + way * (k * w * 1.3 + p * w), y + q * h, z)], r, mat, segs=6)


# ---- Outer body ----

def body(sc, m, variant='ext'):
    short = variant == 'reg'                                                    # regular cab: the same truck, SHORT less cab behind the doors
    cab_back = CAB_BACK + (SHORT if short else 0)
    paint, trim, inside = m['paint'], m['trim'], m['interior']
    stripe = m['stripe'] = sc.mat('stripe', (.30, .31, .33, 1.0), rough=.7)

    # Hood, up to the lamp panel in front and the wiper cowl behind
    hood = sc.part('hood')
    rear = lambda x: -2.55 - .042 * x * x
    front = lambda x: HEAD_Z(abs(x)) - .10

    def skin(x, t):
        z = rear(x) + (front(x) - rear(x)) * t
        return x, hood_y(x, z), z
    up = lambda p: (0, 1, 0)
    sheet(hood, span(-7.0, 7.0, .35), 0, 1, 34, skin, paint, trim, .16, up)

    # Front fender: side, wheel opening and the round top edge in to the hood
    fend = sc.part('fender_front')
    deep = curve((-4.8, 1.15), (2, 1.0), (5.2, .42))

    def fender(z, v):
        lo, ys, e = arch(z, 3.6 if z < 0 else 6.50), HOOD_E(z) - deep(z), HOOD_E(z)
        if v <= 3:
            return side(z, lo + (ys - lo) * v / 3)
        a = side(z, ys)
        return bez(a, (a[0] - .22, e - .06, z), (7.05, e, z), v - 3)
    zs = sorted(set(span(-4.75, 5.18, .14) + [ARCH_F[0] + s * ARCH_F[2] * q for s in (-1, 1) for q in (.9, .96, .99, .9999, 1.0001)]))
    sheet(fend, zs, 0, 4, 40, fender, paint, trim, .10)
    liner(fend, ARCH_F, m, 5.9)
    sheet(fend, span(-3.5, 5.3, .8), 5.4, lambda z: HOOD_E(z) - .30, 4, lambda z, y: (6.88, y, z), trim, trim, .08, lambda p: (-1, 0, 0))
    sheet(fend, span(-4.75, -4.1, .3), 5.30, 5.55, 1, off(side, .035), stripe)
    sc.mirror(fend)

    # Lamp panel: one painted molding round the grille and both lamps
    gr = sc.part('grille')
    lean = curve((6.5, -.10), (7.3, 0), (8.2, 0), (8.95, -.12))

    def face(x, y, back=0.0):
        s = max(0.0, (abs(x) - 6.0) / 2.0)
        return x * (1 + (LOWER(y) / 8.48 - 1) * s), y, HEAD_Z(abs(x)) + lean(y) - back
    fwd = lambda p: (p[0] * .15, 0, 1)
    ends = [8.0 - q for q in (0, .1, .25, .45)]
    GRILLE, LAMP = (-3.95, 3.95, 6.76, 8.42, .40), (4.46, 7.44, 7.00, 8.36, .24)
    sheet(gr, sorted(span(-7.6, 7.6, .35) + ends[:3] + [-q for q in ends[:3]]), 8.60, 8.95, 3, face, paint, trim, out=fwd)
    framed(gr, (-4.2, 4.2, 6.32, 8.60), GRILLE, face, paint, trim, .62, fwd)
    for sx in (1, -1):
        way = (lambda u, v, b=0.0: face(-u, v, b)) if sx < 0 else face
        framed(gr, (4.2, 7.66, 6.55, 8.60), LAMP, way, paint, trim, .10, fwd)
        sheet(gr, [sx * q for q in reversed(ends[:3] + [7.66])], 6.55, 8.60, 6, face, paint, trim, out=fwd)

        def corner(t, v, sx=sx):                                               # round top corner between lamp panel, hood and fender
            x = 7.0 + t
            a, z = face(x, 8.95), 6.16 - .98 * t
            e = (7.05, HOOD_E(z), z)
            p = bez(a, (a[0] - .15, e[1] - .04, a[2] - (a[2] - z) * .3), e, v)
            return sx * p[0], p[1], p[2]
        sheet(gr, span(0, 1, .125), 0, 1, 6, corner, paint, trim, .08, up)
    filled(gr, GRILLE, face, trim, .62, .02, fwd)
    lip, angles = rounded(*GRILLE)
    gr.tube([face(*lip(a), .03) for a in angles], .07, trim, segs=8)            # dark edge of the deep opening
    for k in range(6):                                                          # louvres
        y = 6.98 + k * .245
        w = 3.92 - .40 * (1 - (1 - max(0, abs(y - 7.59) - .43) ** 2 / .16) ** .5)
        sheet(gr, span(-w, w, .4), 0, 1, 2, lambda x, t, y=y: (lambda p: (p[0], p[1], p[2]))(face(x, y - .05 + .10 * t, .30 + .16 * t)), trim, trim, .03, fwd)
    letters(gr, 'GMC', -1.40, 7.36, .78, .54, .065, 7.72, 1, m['red_badge'])

    lens = sc.mat('lens', (.86, .90, .94, .20), .1, .05, 'BLEND')
    bowl = sc.mat('bowl', (.50, .51, .52, 1.0), .75, .28)
    lamp = sc.part('headlight')
    split = lambda y: 6.84 + .16 * (y - 7.0) / 1.36                             # slanted border of the turn signal
    edge, angles = rounded(*LAMP)
    right = lambda y: LAMP[1] - (LAMP[4] - math.sqrt(max(0, LAMP[4] ** 2 - max(0, abs(y - 7.68) - .68 + LAMP[4]) ** 2)))
    left = lambda y: LAMP[0] + LAMP[1] - right(y)
    sheet(lamp, span(0, 1, .1), 7.01, 8.35, 14, lambda q, y: face(left(y) + (split(y) - left(y)) * q, y, .20 + .34 * (1 - (2 * q - 1) ** 2) * (1 - ((y - 7.68) / .72) ** 2)), bowl, out=fwd)
    lamp.cyl(face(5.68, 7.68, .52), face(5.68, 7.68, .22), .20, .24, m['chrome'], segs=20)
    lamp.cyl(face(5.68, 7.68, .21), face(5.68, 7.68, .16), .25, .20, m['headlight'], segs=20)
    for x in span(4.75, 6.6, .23):                                              # flutes in the lens
        lamp.tube([face(x, 7.08, .06), face(x, 8.28, .06)], .014, m['headlight'], segs=5)
    sheet(lamp, span(0, 1, .2), 7.01, 8.35, 14, lambda q, y: face(split(y) + .02 + (right(y) - split(y) - .02) * q, y, .03), m['amber'], trim, .10, fwd)
    lamp.tube([face(split(y), y, .02) for y in (7.02, 7.68, 8.34)], .03, trim, segs=6)
    filled(lamp, LAMP, face, lens, 0, 0, fwd)
    lamp.tube([face(*edge(a), -.005) for a in angles], .045, trim, segs=6)       # rubber around it
    sc.mirror(lamp)

    # Front bumper
    fb = sc.part('bumper_front')
    bx, bz = curve(*[(i, p[0]) for i, p in enumerate(BUMP)]), curve(*[(i, p[1]) for i, p in enumerate(BUMP)])
    prof = curve((3.5, -1.0), (3.9, -.50), (4.5, -.14), (5.2, 0), (5.60, .02), (5.64, -.10), (5.94, -.10), (5.98, .02), (6.25, -.02), (6.42, -.10), (6.5, -.28))

    crest = curve((0, 6.40), (3.45, 6.41), (3.95, 6.67), (8.3, 6.67))

    def bump(q, y, push=0.0):
        s = 1 if q >= 0 else -1
        a, d = abs(q), prof(y) + push
        w = min(1.0, max(0.0, (a - 3) / 3.5))
        if y > 6.2:                                                             # the top edge steps down below the grille
            y = 6.2 + (y - 6.2) * (crest(bx(a)) - 6.2) / .3
        return s * (bx(a) + d * w * .55), y, bz(a) + d * (1 - w) ** .5
    sheet(fb, span(-7, 7, .25), 3.5, 6.5, 30, bump, paint, trim, out=lambda p: (p[0] * .25, 0, 1.2))
    at = lambda x: min((abs(bx(k / 40) - abs(x)), k / 40) for k in range(281))[1] * (1 if x >= 0 else -1)   # noqa: E731
    for s in (1, -1):                                                           # one long opening and three short ones on each side
        for a, b in ((4.72, 6.45), (3.92, 4.36), (3.36, 3.80), (2.80, 3.24)):
            slot = (*sorted((at(s * a), at(s * b))), 5.60, 5.92, .07)
            put = lambda q, y, back=0.0: bump(q, y, .07 - back)                 # noqa: E731
            filled(fb, slot, put, trim, 0, 0, fwd)
    fb.bevel_box(-2.1, 4.2, 8.55, 2.1, 6.0, 8.98, .10, trim)                    # empty license plate holder
    sheet(fb, span(-7.2, 7.2, .6), 2.95, 3.75, 2, lambda x, y: (x, y, HEAD_Z(abs(x)) - .35), trim, trim, out=fwd)
    sheet(fb, span(-7.6, 7.6, .2), 0, 1, 2, lambda x, t: (x, crest(abs(x)) - .05 - .04 * t, HEAD_Z(abs(x)) + .75 - 1.15 * t), trim, out=up)

    # Cab: rocker, extended cab quarter with its window, pillars, roof, back wall
    cab = sc.part('cab_shell')
    leave = lambda y: cab_back + max(0, y - 10.3) * .16
    edge = 14.95

    # Floor pan with its tunnel, ribs, toe board and two cross sills. Heights are estimates
    def floor(x, z):
        a = abs(x)
        t = max(0.0, min(1.0, (z + 11.8) / 6.0))
        w, h = .85 + 1.25 * t, .5 + 1.95 * t
        q = max(0.0, min(1.0, (w + .45 - a) / .45))
        rib = .07 * max(0.0, math.cos(2 * math.pi * a / .9)) ** 4 if 2.4 < a < 6.0 and z < -7.6 else 0
        toe = max(0.0, -z * -1 + 7.0) ** 1.3 * 1.1 if z > -7.0 else 0
        drop = .5 * max(0.0, min(1.0, (a - 6.2) / .3))
        return x, 4.75 - rib - drop + max(h * q * q * (3 - 2 * q), toe), z
    pan = sc.mat('undercoat', (.075, .075, .078, 1.0), 0, .85)
    sheet(cab, sorted(set(span(-6.5, 6.5, .15))), cab_back + .15, -5.6, 26, floor, m['interior'], pan, .06, out=up)
    for z in (-13.2, cab_back + 1.9):
        for sx in (1, -1):
            cab.bevel_box(sx * 1.45, 4.45, z - .3, sx * 6.3, 4.72, z + .3, .06, pan)

    def roof(z, q):
        s, a = (1 if q >= 0 else -1), abs(q)
        if a > .8:
            p = bez((UPPER(edge), edge, z), (5.96, 15.34, z), (5.2, 15.38, z), (1 - a) / .2)
        else:
            p = (a / .8 * 5.2, 15.50 - .12 * (a / .8) ** 2, z)
        return s * p[0], p[1], p[2]
    qs = [s * a for s, r in ((-1, (1, .97, .94, .9, .86, .82, .8)), (1, (0,))) for a in r] + span(-.7, .7, .1)
    qs = sorted(set(round(q, 4) for q in qs + [-q for q in qs]))
    head = lambda q: -9.95 - .85 * q * q
    sheet(cab, qs, 0, 1, 14, lambda q, t: roof(head(q) + (leave(15.2) - head(q)) * t, q), paint, inside, .14, up)
    for sx in (1, -1):
        way = (lambda f: f) if sx > 0 else flip
        cab.bevel_box(sx * 6.3, 3.45, cab_back, sx * 7.85, 4.3, -4.9, .10, paint)
        sheet(cab, span(cab_back, -16.53, .4), 3.6, 10.3, 24, way(side), paint, inside, .5)
        rearward = lambda u, v: (lambda w: (UPPER(v), v, w))(u + (max(0, v - 10.3) * .16 * max(0, (cab_back + 1.26 - u) / 1.26)))
        windowed(cab, cab_back, -16.02, 10.3, edge, [] if short else [(-20.45, -16.62, 10.42, 14.72, .38)], way(rearward), m, paint, inner=inside)
        sheet(cab, span(cab_back + .1, -16.6, .5), 5.30, 5.55, 1, way(off(side, .035)), stripe)
        sheet(cab, span(-16.02, -10.9, .4), 14.86, edge, 1, way(lambda z, y: (UPPER(y), y, z)), paint, inside)

        def pillar(t, w, sx=sx):                                                # windshield post, from the cowl to the roof
            y = 10.30 + (edge - 10.30) * t
            a = (7.42 + (5.98 - 7.42) * t, 10.52 + (15.02 - 10.52) * t, -5.12 - 5.42 * t)
            p = bez(a, (a[0] + .42, a[1] + .02, a[2] - .30), (UPPER(y), y, -6.05 - 4.85 * t), w)
            return sx * p[0], p[1], p[2]
        sheet(cab, span(0, 1, .08), 0, 1, 6, pillar, paint, inside, .16, lambda p: (p[0], 2, 4))

        def gusset(t, w, sx=sx):                                                # between hood, fender, door and post
            a, b = (7.05, 10.60, -4.62 - .55 * t), (side(-4.80, 10.25)[0], 10.27, -4.80 - 1.25 * t)
            p = bez(a, (a[0] + .55, 10.60, (a[2] + b[2]) / 2), b, w)
            return sx * p[0], p[1], p[2]
        sheet(cab, span(0, 1, .25), 0, 1, 6, gusset, paint, trim, .1, up)

    sheet(cab, span(-7.3, 7.3, .5), 0, 1, 2, lambda x, t: (x, (hood_y(x, rear(x)) - .16) * (1 - t) + 10.92 * t - .008 * x * x * t, rear(x) - .06 - .45 * t), trim, trim, .12, up)
    for x in span(-6.4, 6.4, .8):                                               # air intake slots in the cowl
        for t in (.30, .48, .66):
            p, q = [(u, (hood_y(u, rear(u)) - .16) * (1 - t) + 10.92 * t - .008 * u * u * t + .008, rear(u) - .06 - .45 * t) for u in (x + .06, x + .68)]
            sheet(cab, [0, 1], -.022, .022, 1, lambda w, d, p=p, q=q: (p[0] + (q[0] - p[0]) * w, p[1] + (q[1] - p[1]) * w, p[2] + (q[2] - p[2]) * w + d), m['tire'], out=up)
    back = lambda q, y: (q * (UPPER(y) if y > 10.3 else LOWER(y) - .1), y, leave(y) + .02)
    aft = lambda p: (0, 0, -1)
    windowed(cab, -1, 1, 3.6, edge + .1, [(-.86, .86, 10.95, 14.6, .06)], back, m, paint, .1, inside, out=aft, pane_of=sc.part('rear_window'))

    ws = sc.part('windshield')

    def shield(q, t):
        a, b = (7.36 * q, 10.94 - .42 * q * q, -3.05 - 2.12 * q * q), (5.92 * q, 15.30 - .28 * q * q, -9.86 - .72 * q * q)
        p = mix(a, b, t)
        return p[0], p[1] + .22 * math.sin(math.pi * t), p[2] + .10 * math.sin(math.pi * t)
    qs = span(-1, 1, .08)
    glazing(ws, qs, lambda q: 0, lambda q: 1, shield, m, 'glass', lambda p: (0, 1, 1), .09)
    for x0, x1 in ((.40, -.12), (-.10, -.62)):
        ws.tube([shield(x0 + (x1 - x0) * t, .02 + .10 * t) for t in (0, .25, .5, .75, 1)], .06, trim, segs=6)

    seam = sc.part('rear_cab_seam')                                            # the leak: passenger side rear corner, below the back glass
    seam.tube([back(q, 10.62) for q in (-.70, -.8, -.9, -.985)] + [flip(side)(cab_back + .30, 10.42)], .10, m['red'], segs=8)

    door = sc.part('door')
    sheet(door, span(-16.45, -4.83, .4), 3.6, 10.27, 24, side, paint, inside, .55)
    sheet(door, span(-16.40, -4.90, .6), 5.30, 5.55, 1, off(side, .035), stripe)
    sheet(door, [-16.32, -16.2, -15.5, -14.8, -14.68], 8.62, 9.36, 2, off(side, .03), trim)
    sheet(door, span(-16.15, -14.85, .3), 8.80, 9.12, 2, off(side, .12), m['molding'], trim, .06)
    door.tube([side(z, 10.29) for z in span(-15.98, -6.1, .6)], .07, trim, segs=6)
    sc.mirror(door)
    letters(door, 'SONOMA', -5.8, 5.33, .34, .19, .022, 0, -1, m['plastic_w'], lambda u, y, _: off(side, .05)(u, y))
    letters(sc.parts[-1], 'SONOMA', -8.4, 5.33, .34, .19, .022, 0, 1, m['plastic_w'], lambda u, y, _: flip(off(side, .05))(u, y))

    dg = sc.part('door_glass')
    slope = lambda u: min(14.84, 10.40 + (-6.25 - u) * .945)
    us = sorted(set(span(-15.95, -11, .5) + span(-11, -6.3, .3)))
    glazing(dg, us, lambda u: 10.33, slope, lambda z, y: (UPPER(y) - .03, y, z), m, 'glass', r=.10)
    sc.mirror(dg)

    mir = sc.part('mirror')
    mir.bevel_box(7.55, 10.35, -7.6, 8.25, 11.15, -6.6, .12, trim)
    mir.bevel_box(8.1, 10.55, -8.1, 8.8, 10.95, -7.4, .12, trim)
    mir.bevel_box(8.45, 10.50, -8.65, 10.15, 11.90, -7.75, .28, trim)
    mir.box(8.62, 10.66, -8.70, 9.98, 11.74, -8.62, m['reflector'])
    sc.mirror(mir)

    # Bed with the fuel door, liner and wheel tubs
    bed = sc.part('bed_outer')
    zs = sorted(set(span(BED_BACK, BED_FRONT, .16) + [ARCH_R[0] + s * ARCH_R[2] * q for s in (-1, 1) for q in (.9, .96, .99, .9999, 1.0001)]))
    for sx in (1, -1):
        way = (lambda f: f) if sx > 0 else flip

        def wall(z, v):
            lo = arch(z, 3.65)
            if v <= 3:
                return side(z, lo + (10.0 - lo) * v / 3)
            a = side(z, 10.0)
            return bez(a, (a[0] - .1, 10.27, z), (7.15, 10.28, z), v - 3)
        sheet(bed, zs, 0, 4, 40, way(wall), paint, m['bedliner'], .12)
        bed.box(sx * 7.0, 6.2, BED_BACK + .1, sx * 7.2, 10.25, BED_FRONT - .05, m['bedliner'])
        for a, b in ((BED_BACK + .05, ARCH_R[0] - 4.45), (ARCH_R[0] + 4.45, BED_FRONT - .05)):
            sheet(bed, span(a, b, .5), 5.30, 5.55, 1, way(off(side, .035)), stripe)
        liner(bed, ARCH_R, m, 5.6, sx)
        w = side(BED_BACK, 7)[0]
        sheet(bed, [sx * 6.98, sx * 7.4, sx * (w - .02)], 5.7, 10.2, 6, lambda x, y: (x, y, BED_BACK - .04), paint, trim, out=aft)
    bed.box(-7.1, 6.0, BED_BACK + .1, 7.1, 6.2, BED_FRONT - .05, m['bedliner'])
    for i in range(6):                                                          # cross sills under the floor
        z = BED_BACK + 1.2 + (BED_FRONT - BED_BACK - 2.4) * i / 5
        bed.bevel_box(-6.9, 5.72, z - .32, 6.9, 6.02, z + .32, .07, pan)
    bed.box(-7.1, 6.0, BED_FRONT - .25, 7.1, 10.25, BED_FRONT - .05, paint)
    for x in range(-6, 7):
        bed.box(x - .18, 6.2, BED_BACK + .3, x + .18, 6.32, BED_FRONT - .4, m['bedliner'])
    bed.tube([off(side, .015)(-24.05 + .84 * math.cos(a * math.pi / 14), 7.15 + .84 * math.sin(a * math.pi / 14)) for a in range(29)], .03, trim, segs=5)

    gate = sc.part('tailgate')
    sheet(gate, span(-6.9, 6.9, .5), 5.72, 10.12, 10, lambda x, y: (x, y, BED_BACK - .09 + .22 * max(0, 6.9 - y) ** 2 * .3), paint, trim, .35, aft)
    gate.bevel_box(-.82, 8.22, BED_BACK - .20, .82, 9.02, BED_BACK - .02, .08, trim)
    letters(gate, 'SONOMA', 6.55, 5.98, .42, .30, .035, BED_BACK - .13, -1, trim)
    letters(gate, 'GMC', -3.35, 5.98, .44, .30, .045, BED_BACK - .13, -1, m['red_badge'])

    tail = sc.part('taillight')
    w = side(BED_BACK, 8.4)[0] + .08

    def wrap(u, y, back=0.0):                                                   # u: 0 at the tailgate, 1 at the corner, 2 forward on the side
        t = min(1.0, max(0.0, (u - .72) / .56))
        a, b = (7.02 + (w - 7.02) * min(1, u), BED_BACK - .13), (w, BED_BACK - .13 + 1.65 * max(0.0, u - 1))
        k = .05 * math.sin(math.pi * t)
        p = a if u <= 1 else b
        return p[0] - k * .5 - back * min(1, u) + (side(p[1], y)[0] - side(BED_BACK, 8.4)[0]) * min(1, u), y, p[1] + k * .5 + back
    LAMP_T = (.04, 1.94, 7.44, 9.50, .16)
    out_t = lambda p: (.6, 0, -1) if p[2] < BED_BACK + .02 else (1, 0, 0)
    us = sorted(set(span(.04, 1.94, .08)))
    edge_t = lambda u: .16 - math.sqrt(max(0, .16 ** 2 - max(0, abs(u - .99) - .79) ** 2))
    sheet(tail, us, lambda u: 7.44 + edge_t(u), lambda u: 9.50 - edge_t(u), 10, wrap, m['taillight'], trim, .06, out_t)
    ring_t = [wrap(u, 7.44 + edge_t(u), .01) for u in us] + [wrap(u, 9.50 - edge_t(u), .01) for u in reversed(us)]
    tail.tube(ring_t + ring_t[:1], .035, trim, segs=6)
    sheet(tail, span(.12, .92, .1), 7.60, 8.10, 2, lambda u, y: wrap(u, y, -.03), m['headlight'], out=out_t)     # reverse light
    tail.tube([wrap(u, 8.16, -.02) for u in span(.06, 1.92, .1)], .02, trim, segs=5)
    sc.mirror(tail)

    # Rear step bumper
    rb = sc.part('bumper_rear')
    pts = [(0, -42.72), (3, -42.70), (6, -42.62), (7.3, -42.30), (7.95, -41.45), (8.12, -39.75)]
    rx, rz = curve(*[(i, p[0]) for i, p in enumerate(pts)]), curve(*[(i, p[1]) for i, p in enumerate(pts)])
    rp = curve((3.6, .55), (3.9, .15), (4.4, 0), (5.2, 0), (5.45, .10), (5.55, .30))

    def step(q, y, push=0.0):
        s, a = (1 if q >= 0 else -1), abs(q)
        return s * (rx(a) - (rp(y) * .4 - push) * min(1, a / 5)), y, rz(a) + (rp(y) - push) * (1 - min(1, a / 5))
    outward = lambda p: (p[0] * .3, 0, -1.6 if p[2] < -41 else -.1)
    sheet(rb, span(-5, 5, .2), 3.6, 5.55, 14, step, paint, trim, out=outward)
    sheet(rb, span(-3.95, 3.95, .25), 0, 1, 3, lambda q, t: mix(step(q, 5.55), (step(q, 5.55)[0], 5.58, BED_BACK - .12), t), paint, trim, out=up)
    for s in (1, -1):
        sheet(rb, span(s * 1.0, s * 2.35, .3), .12, .88, 2, lambda q, t: mix(step(q, 5.60), (step(q, 5.6)[0], 5.63, BED_BACK - .2), t), stripe, out=up)
        sheet(rb, span(s * 1.25, s * 2.6, .25), 4.35, 4.56, 1, lambda q, y: step(q, y, .03), stripe, out=outward)
    rb.bevel_box(-1.65, 3.72, -42.80, 1.65, 5.02, -42.55, .06, trim)            # empty license plate pocket

    if short:                                                                   # bed, lamps and bumper move up behind the shorter cab; no cap
        for p in sc.parts:
            if p.name.removesuffix('_r') in ('bed_outer', 'tailgate', 'taillight', 'bumper_rear'):
                shift(p, SHORT)
        return

    # Cap: fiberglass, rises to the rear, two windows a side, slanted glass at the back
    can = sc.part('leer_canopy')
    white = m['canopy']
    slant = lambda y: BED_BACK + .10 + (y - 10.3) * .266

    def shell(z, v):                                                          # v: 0 at the rail to 1 at the roof edge
        y = 10.32 + (CANOPY(z) - .50 - 10.32) * v
        w = max(0.0, min(1.0, (-39.0 - z) / 2.4))
        z += (slant(y) - BED_BACK) * w
        return UPPER(y) + PLAN(z) * .8, y, z
    part_v = lambda z, y: (y - 10.32) / (CANOPY(z) - .50 - 10.32)
    wins = [(-39.05, -34.95, 11.2, 15.55, .5), (-34.45, -23.65, 11.3, 14.4, .55)]
    for sx in (1, -1):
        f = lambda z, y: shell(z, part_v(z, y))
        windowed(can, BED_BACK, BED_FRONT, 10.32, lambda z: CANOPY(z) - .50, wins, f if sx > 0 else flip(f), m, white, inner=inside)
        can.tube([(lambda p: (sx * p[0], p[1], p[2]))(f(-29.05, y)) for y in span(11.35, 14.35, .75)], .07, trim, segs=6)

    def lid(z, q):
        s, a = (1 if q >= 0 else -1), abs(q)
        e = shell(z, 1)
        c = CANOPY(z)
        flat = (e[0] - .95, c - .10, e[2])
        p = bez(e, (e[0] - .20, c - .13, e[2]), flat, (1 - a) / .2) if a > .8 else (a / .8 * flat[0], c - .10 * (a / .8) ** 2, e[2])
        return s * p[0], p[1], p[2]
    qs = sorted(set([s * a for s in (-1, 1) for a in (1, .97, .94, .9, .86, .82, .8)] + span(-.7, .7, .1)))
    sheet(can, span(BED_BACK, BED_FRONT, .5), -1, 1, 40, lid, white, inside, .12, up)
    rim = lambda y: UPPER(y) + PLAN(-41) * .8
    behind = lambda q, y: (q * rim(y), y, slant(y) - .01)
    windowed(can, -1, 1, 10.32, 16.42, [(-.93, .93, 10.45, 16.12, .06)], behind, m, white, .1, inside, out=aft)
    can.tube([behind(q, 10.72) for q in (-.9, 0, .9)], .16, trim, segs=8)       # bottom bar of the glass, with its latch
    can.bevel_box(-6.5, 10.6, slant(10.7) - .32, -5.9, 11.1, slant(10.7) - .1, .05, m['chrome'])
    windowed(can, -1, 1, 10.32, 15.05, [(-.8, .8, 11.0, 14.4, .06)], lambda q, y: (q * UPPER(y), y, BED_FRONT - .02), m, white, .1, inside, out=lambda p: (0, 0, 1))


def rounded(u0, u1, v0, v1, r):
    """Outline of a rectangle with round corners: a -> (u, v), once around for a from 0 to 2 pi. Also the angles worth a corner."""
    cu, cv, hu, hv = (u0 + u1) / 2, (v0 + v1) / 2, (u1 - u0) / 2, (v1 - v0) / 2

    def f(a):
        c, s = math.cos(a), math.sin(a)
        k = min(hu / max(1e-9, abs(c)), hv / max(1e-9, abs(s)))                 # ray from the middle to the edge
        x, y = abs(c * k), abs(s * k)
        dx, dy = x - (hu - r), y - (hv - r)
        if dx > 0 and dy > 0:
            d = math.hypot(dx, dy)
            x, y = hu - r + r * dx / d, hv - r + r * dy / d
        return cu + math.copysign(x, c), cv + math.copysign(y, s)
    t = math.atan2(hv, hu)
    fine = [q * math.pi + s * t + d for q, s in ((0, 1), (1, -1), (1, 1), (2, -1)) for d in span(-.22, .22, .02)]
    return f, sorted(set(span(0, 2 * math.pi, .06) + fine))


def framed(part, outer, hole, f, mat, wall=None, depth=0.0, out=None):
    """The panel on f(u, v) between the rectangle `outer` (u0, u1, v0, v1) and the round-cornered `hole` (u0, u1, v0, v1, r). f(u, v, back) for its walls."""
    edge, angles = rounded(*hole)
    rim = rounded(*outer, 1e-6)[0]
    hu, hv = (hole[0] + hole[1]) / 2, (hole[2] + hole[3]) / 2
    ou, ov = (outer[0] + outer[1]) / 2, (outer[2] + outer[3]) / 2
    sq = lambda a: math.atan2(math.sin(a) * (hole[1] - hole[0]) and math.sin(a) * (outer[3] - outer[2]) / (hole[3] - hole[2]), math.cos(a) * (outer[1] - outer[0]) / (hole[1] - hole[0]))

    def ring(a, w):
        p, q = edge(a), rim(sq(a))
        return f(p[0] + (q[0] - p[0]) * w, p[1] + (q[1] - p[1]) * w, 0)
    sheet(part, angles, 0, 1, 3, ring, mat, out=out)
    if wall is not None:
        middle = f(hu, hv, depth / 2)
        sheet(part, angles, 0, 1, 3, lambda a, w: f(*edge(a), depth * w), wall, out=lambda p: tuple(middle[i] - p[i] for i in range(3)))


def filled(part, hole, f, mat, back=0.0, grow=0.0, out=None):
    """The same round-cornered shape as a closed face."""
    edge, angles = rounded(hole[0] - grow, hole[1] + grow, hole[2] - grow, hole[3] + grow, hole[4] + grow)
    cu, cv = (hole[0] + hole[1]) / 2, (hole[2] + hole[3]) / 2
    sheet(part, angles, .01, 1, 6, lambda a, w: f(cu + (edge(a)[0] - cu) * w, cv + (edge(a)[1] - cv) * w, back), mat, out=out)


def shift(part, dz, start=None, end=None):
    """Moves a part forward. With `start` and `end` only what is behind `end`, fading out toward `start`."""
    for pos, _, _ in part.prims.values():
        for i in range(2, len(pos), 3):
            pos[i] += dz if start is None else dz * min(1.0, max(0.0, (start - pos[i]) / (start - end)))


def off(f, d):
    return lambda u, v: (lambda p: (p[0] + d, p[1], p[2]))(f(u, v))


def liner(part, a, m, x0, sx=1):
    """The dark wheelhouse above a tire."""
    zc, yc, rz, ry = a

    def f(t, x):
        c, s = math.cos(t), math.sin(t)
        q = (abs(c) ** 2.4 + abs(s) ** 2.4) ** (-1 / 2.4)
        return sx * x, yc + (ry + .03) * q * s, zc + (rz + .03) * q * c
    down = lambda p: (0, yc - p[1], zc - p[2])
    sheet(part, span(0, math.pi, math.pi / 24), x0, 8.2, 3, f, m['trim'], m['trim'], .06, down)


# ---- Wheels ----

def wheel(w, z, m):
    """15 in steel rally wheel with a dark center cap, as on the truck; P205/75R15."""
    y, n = 3.40, 48
    ring = lambda prof, mat, k=n: w.smooth_grid([[(x, y + r * math.cos(2 * math.pi * i / k), z + r * math.sin(2 * math.pi * i / k)) for i in range(k)] for x, r in prof], mat, closed_v=True, flip=True)
    ring([(6.05, 1.95), (6.0, 2.2), (5.98, 2.75), (6.15, 3.2), (6.4, 3.37), (7.0, 3.42), (7.6, 3.37), (7.86, 3.2), (8.04, 2.75), (8.02, 2.25), (7.9, 1.98)], m['tire'])
    for x in (6.55, 6.85, 7.15, 7.45):
        ring([(x - .04, 3.43), (x, 3.40), (x + .04, 3.43)], m['trim'], 36)
    ring([(6.2, 1.9), (7.86, 1.9), (7.92, 2.03), (7.94, 1.98), (7.86, 1.84), (7.62, 1.74), (7.45, 1.66)], m['alum'])
    ring([(7.45, 1.66), (7.40, 1.55), (7.50, 1.30), (7.52, 1.05), (7.46, .86), (7.44, 0.01)], m['steel_wheel'])
    for i in range(8):                                                          # hand holes, wider than high
        a = 2 * math.pi * (i + .5) / 8

        def hole(b, t, a=a):
            u, v = .27 * t * math.cos(b), 1.43 + .17 * t * math.sin(b)
            return 7.515 - .05 * (1 - t), y + v * math.cos(a) - u * math.sin(a), z + v * math.sin(a) + u * math.cos(a)
        sheet(w, span(0, 2 * math.pi, .3), .01, 1, 2, hole, m['trim'], out=lambda p: (1, 0, 0))
    inside = lambda prof, mat: w.smooth_grid([[(x, y + r * math.cos(2 * math.pi * i / n), z + r * math.sin(2 * math.pi * i / n)) for i in range(n)] for x, r in prof], mat, closed_v=True)
    inside([(6.05, 1.97), (6.2, 1.86), (6.5, 1.80), (7.40, 1.74), (7.40, .5)], m['steel_wheel'])
    ring([(7.42, .92), (7.58, .90), (7.66, .80)], m['chrome'])
    ring([(7.60, .84), (7.70, .72), (7.72, .40), (7.80, .34), (7.80, .01)], m['trim'])
    w.box(7.79, y - .07, z - .26, 7.83, y + .07, z + .26, m['red_badge'])


# ---- Engine bay ----

# Where things were in sonoma_model.py and where the scan shows them. Wires near an old place move along.
MOVED = [
    ((-4.65, 7.55, 2.7), (-4.55, 8.35, 3.18)), ((-4.65, 7.55, 3.8), (-5.75, 8.35, 3.18)), ((2.45, 8.2, 1.5), (2.0, 9.0, 1.05)),
    ((6.5, 8.5, -3.5), (6.3, 9.55, -1.9)), ((5.25, 7.8, -2.4), (5.9, 9.3, .35)), ((-5.6, 7.6, -4.9), (-5.75, 9.0, -1.9)), ((-2.45, 8.2, 1.55), (-2.2, 9.5, .55)),
    ((-4.15, 8.85, -4.55), (-4.2, 10.0, .60)), ((3.5, 8.1, -3.7), (3.8, 8.7, -1.9)), ((0.0, 8.45, -.6), (0.0, 9.1, -.6)), ((0.0, 8.5, -3.65), (.2, 9.0, -2.6)),
    ((6.55, 8.0, 6.4), (5.75, 7.70, 6.0)), ((-6.55, 8.0, 6.4), (-5.75, 7.70, 6.0)), ((1.3, 9.2, -5.3), (1.3, 9.75, -3.2)),
]


def warp(p):
    """Takes a point of the shared wiring to its place on this truck."""
    x, y, z = p
    near, d = min(((b, math.dist(p, a)) for a, b in MOVED), key=lambda q: q[1])
    if d < .55:
        return near
    if y > 11 and abs(x) > UPPER(y) - .45:                                       # pillars and roof lean in more than the old cab
        x = math.copysign(UPPER(y) - .45, x)
    if z > -6 and y > 6.3 and z < -1:                                            # firewall is further forward, up under the cowl
        z = -1 + (z + 1) * .54 if z > -5.95 else z
    if z > -4 and y > 8 and abs(x) > 6.4:                                        # along the inner fender, below the hood
        x, y = math.copysign(6.72, x), min(y + .55, HOOD_E(z) - .55)
    elif z > 5 and y > 8.6:
        y = 8.95
    return x, y, z


def bay(sc, m, variant='ext'):
    """Replaces the shared engine-bay parts by ones shaped and placed as on the scan. Heights are good to 2-3 cm."""
    import engine                                                               # it uses the shapes above
    rust = sc.mat('rust', (.17, .065, .038, 1.0), .1, .85)
    beige = sc.mat('tank', (.60, .48, .27, 1.0), 0, .6)
    grey = sc.mat('shroud', (.035, .037, .04, 1.0), 0, .65)
    m['steel_wheel'] = sc.mat('steel_wheel', (.60, .61, .62, 1.0), .55, .45)
    parts = {p.name: p for p in sc.parts}

    def new(name):
        parts[name].prims.clear()
        return parts[name]

    def both(name):
        p = parts[name + '_r']
        p.prims = parts[name].mirrored_copy(name + '_r').prims

    for name, z in (('wheel_front', 0.0), ('wheel_rear', -31.2 + (SHORT if variant == 'reg' else 0))):
        wheel(new(name), z, m)
        both(name)

    # Core support, latch panel, firewall and cowl join the frame
    fr = parts['frame_rails']
    fr.quad((-6.8, 6.3, -3.55), (6.8, 6.3, -3.55), (6.8, 10.3, -3.55), (-6.8, 10.3, -3.55), m['frame'])
    fr.quad((-6.8, 4.0, -5.65), (6.8, 4.0, -5.65), (6.8, 6.3, -3.55), (-6.8, 6.3, -3.55), m['frame'])
    fr.bevel_box(-6.75, 8.75, 5.15, 6.75, 9.20, 5.75, .08, m['frame'])
    fr.bevel_box(-6.75, 6.2, 5.25, -4.3, 8.8, 5.45, .05, m['frame'])
    fr.bevel_box(4.3, 6.2, 5.25, 6.75, 8.8, 5.45, .05, m['frame'])
    sheet(fr, span(-4.1, 4.1, .5), 0, 1, 2, lambda x, t: (x, 8.62 - .12 * t, 5.75 + (HEAD_Z(abs(x)) - .75 - 5.75) * t), grey, out=lambda p: (0, 1, 0))
    fr.bevel_box(-6.6, 6.2, 3.2, -3.5, 7.2, 5.2, .06, m['frame'])                # battery tray

    if 'ac_condenser' in parts:
        cond = new('ac_condenser')
        cond.box(-4.0, 4.3, 5.78, 4.0, 8.4, 5.98, m['alum'])

    stick = new('oil_dipstick')
    stick.tube([(-2.6, 5.2, .3), (-2.95, 7.2, 1.5), (-3.05, 8.75, 1.95)], .07, m['frame'], segs=8)
    stick.tube([(-3.05 + .17 * math.sin(a * math.pi / 8), 8.93 - .19 * math.cos(a * math.pi / 8), 1.95) for a in range(17)], .055, m['yellow'], segs=8)

    sc.part('belt_tensioner')
    parts['belt_tensioner'] = sc.parts[-1]
    engine.fit(sc, m, new)

    if 'ac_compressor' in parts:                                                # two-prong socket of the clutch coil, nothing plugged in on the scan
        plug = sc.part('ac_clutch_socket')
        plug.bevel_box(-2.72, 9.86, 1.02, -2.36, 10.02, 1.36, .05, m['plastic_w'])
        for z in (1.38, 1.52):
            plug.box(-2.58, 10.02, z - .28, -2.50, 10.10, z - .24, m['copper'])

    if variant == 'ext':
        fuse = sc.part('battery_added_fuse')                                        # not factory: battery + through an inline fuse, over the tank to the fender
        fuse.tube([(-4.55, 8.42, 3.02), (-4.18, 8.55, 2.86), (-4.25, 8.80, 2.72), (-4.66, 9.20, 2.62), (-5.0, 9.28, 2.30)], .045, m['red'], segs=8)
        fuse.cyl((-5.0, 9.28, 2.30), (-5.72, 9.12, 2.0), .15, .15, m['trim'], segs=14)
        fuse.tube([(-5.72, 9.12, 2.0), (-6.25, 8.85, 2.0), (-6.72, 8.3, 2.1), (-6.78, 7.5, 2.2)], .035, m['trim'], segs=8)

    # Hood latch on the panel behind the grille; its cable route is an estimate
    latch = sc.part('hood_latch')
    latch.bevel_box(-.35, 8.52, 6.35, 1.75, 8.64, 6.95, .04, rust)
    latch.bevel_box(.45, 8.64, 6.5, .60, 9.0, 6.85, .03, rust)
    latch.bevel_box(.95, 8.64, 6.5, 1.10, 9.0, 6.85, .03, rust)
    latch.tube([(.2, 8.72, 6.6), (.55, 8.86, 6.68), (.85, 8.80, 6.68), (.95, 8.70, 6.62)], .06, m['steel'], segs=8)
    for x in (-.15, 1.5):
        latch.cyl((x, 8.64, 6.65), (x, 8.74, 6.65), .11, .11, m['steel'], segs=6)
    pull = sc.part('hood_release_cable')
    pull.tube([(1.4, 8.66, 6.6), (3.6, 8.62, 6.0), (6.3, 8.55, 5.0), (6.72, 9.1, 3.4), (6.72, 9.35, -1.2), (6.5, 8.9, -3.5), (6.75, 7.4, -6.6), (6.75, 6.9, -7.6)], .05, m['trim'], segs=8)
    pull.bevel_box(6.45, 6.75, -8.05, 6.95, 7.0, -7.55, .05, m['trim'])

    # Parking brake cables: order and connections from Haynes 9-14 and 9-15 (1995 and later), exact path between them estimated
    front = sc.part('parking_brake_front_cable')
    front.tube([(6.5, 7.0, -7.9), (6.4, 5.4, -7.6), (5.7, 4.5, -8.3), (4.7, 4.0, -9.6), (4.1, 3.6, -11.0), (3.98, 3.1, -13.0), (3.98, 3.1, -15.0)], .07, m['steel'], segs=10)
    eq = sc.part('parking_brake_equalizer')
    eq.bevel_box(3.80, 2.95, -15.35, 4.16, 3.25, -15.0, .05, m['steel'])
    eq.cyl((3.98, 3.1, -15.75), (3.98, 3.1, -17.4), .17, .17, m['alum'], segs=16)
    eq.tube([(3.98, 3.1, -15.35), (3.98, 3.1, -15.75)], .05, m['steel'], segs=8)
    eq.cyl((3.98, 3.1, -17.4), (3.98, 3.1, -17.6), .13, .13, m['chrome'], segs=6)
    left = sc.part('parking_brake_left_cable')
    left.tube([(4.03, 3.16, -17.4), (4.03, 3.1, -21.0), (3.88, 3.1, -24.5), (3.95, 3.55, -27.5), (4.5, 3.95, -29.6), (5.15, 3.95, -30.4), (5.45, 3.8, -30.75)], .07, m['tire'], segs=10)
    right = sc.part('parking_brake_right_cable')
    right.tube([(3.93, 3.02, -17.6), (3.93, 2.95, -20.5), (3.75, 3.2, -25.0), (3.4, 4.9, -28.2), (1.2, 5.1, -30.2), (0, 4.95, -31.0), (-2.6, 4.5, -31.0), (-4.9, 4.0, -30.7), (-5.5, 3.7, -30.75)], .07, m['tire'], segs=10)
    right.bevel_box(-.15, 4.78, -31.12, .15, 5.06, -30.88, .03, m['steel'])
    if variant == 'reg':
        for p in (front, eq, left, right):
            shift(p, SHORT, -9.0, -15.0)

    neg = new('battery_neg_cable')
    neg.cyl((-5.75, 8.35, 3.16), (-5.75, 8.35, 3.0), .17, .17, m['steel'], segs=10)
    neg.tube([(-5.75, 8.35, 3.08), (-4.9, 8.75, 3.06), (-3.7, 8.2, 2.9), (-2.7, 6.0, 1.8)], .11, m['tire'], segs=10)
    pos = new('battery_pos_cable')
    pos.cyl((-4.55, 8.35, 3.16), (-4.55, 8.35, 3.0), .17, .17, m['red'], segs=10)
    pos.tube([(-4.55, 8.35, 3.08), (-3.9, 8.0, 2.7), (-3.1, 6.2, .6), (-2.45, 4.9, -2.0)], .12, m['red'], segs=10)
    hold = new('battery_hold_down')
    hold.bevel_box(-3.98, 7.18, 3.9, -3.6, 7.5, 4.6, .05, m['steel'])                # place of the wedge is an estimate
    hold.cyl((-3.78, 7.5, 4.25), (-3.78, 7.8, 4.25), .09, .09, m['chrome'], segs=6)

    jb = new('junction_block')
    jb.bevel_box(6.0, 8.9, -2.5, 6.65, 9.5, -1.4, .08, m['trim'])
    jb.cyl((6.3, 9.5, -1.9), (6.3, 9.68, -1.9), .12, .12, m['red'], segs=8)
    wm = new('wiper_motor')
    wm.bevel_box(1.0, 9.35, -3.5, 2.3, 10.05, -2.75, .10, m['trim'])
    wm.cyl((1.0, 9.7, -3.1), (.3, 9.7, -3.1), .32, .32, m['iron'], segs=16)
    dist = new('distributor')
    dist.cyl((.2, 7.6, -2.65), (.2, 8.95, -2.65), .46, .50, m['trim'], segs=24)
    for i in range(6):
        a = math.pi * i / 3
        dist.cyl((.2 + .3 * math.cos(a), 8.95, -2.65 + .3 * math.sin(a)), (.2 + .3 * math.cos(a), 9.15, -2.65 + .3 * math.sin(a)), .08, .08, m['trim'], segs=8)
    plugs = new('spark_plugs')
    for sx in (1, -1):
        for i, z in enumerate((.9, -.8, -2.5)):
            plugs.cyl((sx * 2.5, 6.7, z), (sx * 3.05, 6.95, z), .10, .08, m['plastic_w'], segs=8)
            plugs.tube([(sx * 3.05, 6.95, z), (sx * 3.0, 8.0, z - .2), (sx * 2.2, 8.75, min(z, -1.2) - .4 - .1 * i), (.2 + sx * .3, 9.12, -2.65 + (i - 1) * .2)], .055, m['trim'], segs=8)
    for name, z in (('ground_g108', 5.80), ):
        g = new(name)
        g.cyl((6.1, 8.2, 5.42), (6.1, 8.2, 5.62), .14, .14, m['copper'], segs=8)
    horn = new('horn')
    horn.cyl((5.6, 7.0, 5.55), (5.6, 7.0, 5.95), .45, .45, m['trim'], segs=20)
    both('horn')
    for name, x in (('ground_g117', -2.0),):
        g = new(name)
        g.cyl((x, 7.3, -3.05), (x, 7.3, -3.30), .14, .14, m['copper'], segs=8)
    dip = new('trans_dipstick')
    dip.tube([(-1.4, 4.5, -6.0), (-2.0, 6.4, -3.7), (-1.9, 8.75, -2.85)], .08, m['frame'], segs=8)
    dip.cyl((-1.9, 8.75, -2.85), (-1.9, 9.0, -2.85), .18, .18, m['red'], segs=12)

    # The cab's upper parts, moved in to the real pillars, and a dash top that reaches the glass
    belt = new('seatbelt_upper_anchor')
    belt.bevel_box(6.20, 12.6, -16.55, 6.62, 13.7, -15.95, .08, m['steel'])
    belt.cyl((6.05, 13.25, -16.25), (6.45, 13.25, -16.25), .16, .16, m['chrome'], segs=8)
    both('seatbelt_upper_anchor')
    dash = parts['dashboard']
    sheet(dash, span(-7.0, 7.0, .7), 0, 1, 3, lambda x, t: (x, 10.55 + .05 * t - .003 * x * x, -6.1 + (2.7 - .045 * x * x) * t), m['trim'], out=lambda p: (0, 1, 0))
    if variant == 'reg':                                                        # no dash speakers or jump seats; rear speakers stay behind the seat
        return
    dspk = new('dash_speaker')                                                  # an add-on: 4x6 in the dash corner; exact place is an estimate
    oval(dspk, lambda a, b, h: (6.0 + a, 10.62 + h, -7.6 + b), .76, .51, m, (0, 1, 0))
    both('dash_speaker')
    seat = new('jump_seat')
    seat.bevel_box(4.9, 6.0, -20.9, 6.7, 10.2, -17.9, .25, m['seat'])
    both('jump_seat')
    spk = new('rear_speaker')                                                   # 4x10 upright in the rear pillar, between side and back window, above the jump seat
    oval(spk, lambda a, b, h: (UPPER(12.25 + b) - .22 - h, 12.25 + b, -21.0 + a + b * .10), .49, 1.25, m, (-1, 0, 0))
    both('rear_speaker')


def oval(part, at, ra, rb, m, way):
    """Oval speaker grille: `at(a, b, height)` lays it on its panel, `way` is where it faces."""
    out, around = (lambda p: way), span(0, 2 * math.pi, math.pi / 20)
    lay = lambda h: lambda t, r: at(ra * r * math.cos(t), rb * r * math.sin(t), h(r))
    sheet(part, around, .84, 1, 2, lay(lambda r: .12 - .10 * max(0, r - .92) / .08), m['trim'], out=out)
    sheet(part, around, .001, .84, 5, lay(lambda r: .07 + .04 * (1 - r)), m['frame'], out=out)
    for k in range(-4, 5):                                                      # slots of the grille
        b = k * .18
        a = .80 * (1 - (b / .84) ** 2) ** .5 if abs(b) < .84 else 0
        part.tube([at(ra * -a, rb * b, .12), at(ra * a, rb * b, .12)], .02, m['steel'], segs=5)


def wiring(sc, m):
    """The electrical parts of the wiring file that sit in the bay."""
    parts = {p.name: p for p in sc.parts}

    def new(name):
        parts[name].prims.clear()
        return parts[name]
    import engine
    k = engine.paints(sc)
    engine.brake_unit(new('abs_bpmv'), m, k)
    engine.heater_box(new('hvac_blower'), m, k)
    c = new('conn_c100')
    c.bevel_box(5.4, 8.7, -3.5, 6.2, 9.4, -2.9, .06, m['trim'])
    for name, x in (('ground_g114', 2.0),):
        new(name).cyl((x, 7.3, -3.05), (x, 7.3, -3.30), .14, .14, m['copper'], segs=8)
    new('ground_g109').cyl((-6.1, 8.2, 5.42), (-6.1, 8.2, 5.62), .14, .14, m['copper'], segs=8)
