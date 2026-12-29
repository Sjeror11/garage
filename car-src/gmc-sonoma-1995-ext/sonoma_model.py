"""Realistic parametric 3D model builder for 1995 GMC Sonoma 2WD (GMT325, 4.3L VIN Z TBI, 4L60-E).

Pure Python stdlib (no Blender or third-party packages required).
Features smooth lofted body panels with tumblehome, curved semicircular wheel arches,
1994-97 GMC Sonoma dual-bar grille & composite lamps, 5-spoke open wheels,
true 90-degree V6 engine geometry with fan shroud and plug wires, and contoured interior.

App coordinate convention (1 unit = 10 cm):
  +x = driver's side (left)
  +y = up from ground (y = 0)
  +z = forward from the front axle centerline (z = 0)
"""
import json
import math
import os
import struct

import chassis
import bodywork  # the measured body and bay


# ---- Vector helpers ----

def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _scale(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def _cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _norm(v):
    l = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    return (v[0] / l, v[1] / l, v[2] / l) if l > 1e-9 else (0.0, 1.0, 0.0)


def _rot_x(p, pivot, deg):
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    dy, dz = p[1] - pivot[1], p[2] - pivot[2]
    return (p[0], pivot[1] + dy * c - dz * s, pivot[2] + dy * s + dz * c)


def _rot_z(p, pivot, deg):
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    dx, dy = p[0] - pivot[0], p[1] - pivot[1]
    return (pivot[0] + dx * c - dy * s, pivot[1] + dx * s + dy * c, p[2])


# ---- Mesh & glTF 2.0 binary builder ----

class MeshPart:
    """Collects smooth or flat triangles grouped by material index for one named glTF node."""

    def __init__(self, name):
        self.name = name
        self.prims = {}  # mat_idx -> (pos[], nor[], idx[])
        self.outward = False  # sides of bevel_box face out; they face in on the trucks not rebuilt since
        self.warp = None  # moves the points of tubes, for a truck whose parts sit elsewhere

    def _buf(self, mat):
        if mat not in self.prims:
            self.prims[mat] = ([], [], [])
        return self.prims[mat]

    def tri(self, a, b, c, mat, n=None):
        pos, nor, idx = self._buf(mat)
        if n is None:
            n = _norm(_cross(_sub(b, a), _sub(c, a)))
        base = len(pos) // 3
        for p in (a, b, c):
            pos.extend(p)
            nor.extend(n)
        idx.extend((base, base + 1, base + 2))

    def quad(self, a, b, c, d, mat, n=None):
        pos, nor, idx = self._buf(mat)
        if n is None:
            n = _norm(_cross(_sub(b, a), _sub(c, a)))
        base = len(pos) // 3
        for p in (a, b, c, d):
            pos.extend(p)
            nor.extend(n)
        idx.extend((base, base + 1, base + 2, base, base + 2, base + 3))

    def smooth_grid(self, grid, mat, closed_u=False, closed_v=False, flip=False):
        """Emit a smooth-shaded surface from a 2D list of points grid[u][v]."""
        nu = len(grid)
        nv = len(grid[0])
        if nu < 2 or nv < 2:
            return
        pos, nor, idx = self._buf(mat)
        base = len(pos) // 3
        acc = [[0.0, 0.0, 0.0] for _ in range(nu * nv)]

        def vid(i, j):
            return (i % nu) * nv + (j % nv)

        u_end = nu if closed_u else nu - 1
        v_end = nv if closed_v else nv - 1
        quads = []
        for i in range(u_end):
            i1 = (i + 1) % nu
            for j in range(v_end):
                j1 = (j + 1) % nv
                a, b, c, d = grid[i][j], grid[i1][j], grid[i1][j1], grid[i][j1]
                if flip:
                    a, b, c, d = a, d, c, b
                    q = (vid(i, j), vid(i, j1), vid(i1, j1), vid(i1, j))
                else:
                    q = (vid(i, j), vid(i1, j), vid(i1, j1), vid(i, j1))
                n1 = _cross(_sub(b, a), _sub(c, a))
                n2 = _cross(_sub(c, a), _sub(d, a))
                fn = (n1[0] + n2[0], n1[1] + n2[1], n1[2] + n2[2])
                for k in q:
                    acc[k][0] += fn[0]
                    acc[k][1] += fn[1]
                    acc[k][2] += fn[2]
                quads.append(q)

        for i in range(nu):
            for j in range(nv):
                pos.extend(grid[i][j])
                nn = _norm(acc[i * nv + j])
                nor.extend(nn)
        for q0, q1, q2, q3 in quads:
            idx.extend((base + q0, base + q1, base + q2, base + q0, base + q2, base + q3))

    def box(self, x0, y0, z0, x1, y1, z1, mat):
        if x0 > x1:
            x0, x1 = x1, x0
        if y0 > y1:
            y0, y1 = y1, y0
        if z0 > z1:
            z0, z1 = z1, z0
        self.quad((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1), mat, (1, 0, 0))
        self.quad((x0, y0, z1), (x0, y1, z1), (x0, y1, z0), (x0, y0, z0), mat, (-1, 0, 0))
        self.quad((x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0), mat, (0, 1, 0))
        self.quad((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), mat, (0, -1, 0))
        self.quad((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), mat, (0, 0, 1))
        self.quad((x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0), mat, (0, 0, -1))

    def bevel_box(self, x0, y0, z0, x1, y1, z1, r, mat):
        """Chamfered box with rounded-looking 45-degree beveled edges."""
        if x0 > x1:
            x0, x1 = x1, x0
        if y0 > y1:
            y0, y1 = y1, y0
        if z0 > z1:
            z0, z1 = z1, z0
        r = min(r, (x1 - x0) * 0.35, (y1 - y0) * 0.35, (z1 - z0) * 0.35)
        if r < 1e-4:
            return self.box(x0, y0, z0, x1, y1, z1, mat)
        # Loft 4 rings along z with chamfered cross-section
        zs = [z0, z0 + r, z1 - r, z1]
        insets = [r, 0.0, 0.0, r]
        rings = []
        for z, d in zip(zs, insets):
            xa, xb = x0 + d, x1 - d
            ya, yb = y0 + d, y1 - d
            b = max(r * 0.65, 0.01) if d == 0 else max(r * 0.25, 0.005)
            rings.append([
                (xa + b, ya, z),
                (xb - b, ya, z),
                (xb, ya + b, z),
                (xb, yb - b, z),
                (xb - b, yb, z),
                (xa + b, yb, z),
                (xa, yb - b, z),
                (xa, ya + b, z),
            ])
        self.smooth_grid(rings, mat, closed_u=False, closed_v=True, flip=self.outward)
        # End caps
        c0 = ((x0 + x1) * 0.5, (y0 + y1) * 0.5, z0)
        c1 = ((x0 + x1) * 0.5, (y0 + y1) * 0.5, z1)
        r0, r1 = rings[0], rings[-1]
        for i in range(len(r0)):
            j = (i + 1) % len(r0)
            self.tri(c0, r0[j], r0[i], mat, (0, 0, -1))
            self.tri(c1, r1[i], r1[j], mat, (0, 0, 1))

    def prism_x(self, yz_pts, x0, x1, mat):
        """Extrude a 2D polygon in (y, z) along x from x0 to x1."""
        if x0 > x1:
            x0, x1 = x1, x0
        area = 0.0
        n = len(yz_pts)
        for i in range(n):
            y1, z1 = yz_pts[i]
            y2, z2 = yz_pts[(i + 1) % n]
            area += (y1 * z2 - y2 * z1)
        pts = list(yz_pts) if area > 0 else list(reversed(yz_pts))
        for i in range(n):
            ya, za = pts[i]
            yb, zb = pts[(i + 1) % n]
            self.quad((x0, ya, za), (x1, ya, za), (x1, yb, zb), (x0, yb, zb), mat)
        cy = sum(p[0] for p in pts) / n
        cz = sum(p[1] for p in pts) / n
        for i in range(n):
            ya, za = pts[i]
            yb, zb = pts[(i + 1) % n]
            self.tri((x1, cy, cz), (x1, ya, za), (x1, yb, zb), mat, (1, 0, 0))
            self.tri((x0, cy, cz), (x0, yb, zb), (x0, ya, za), mat, (-1, 0, 0))

    def panel_with_arch(self, x_inner, x_outer, z_back, z_front, y_bot, y_top_back, y_top_front,
                        arch_z, arch_y, arch_r, mat, flare_mat=None, segs=18, side=1.0):
        """Build a sculpted body side panel (fender or bed side) with a smooth semicircular wheel arch."""
        # Profile along z from z_back -> arch back -> around arc -> arch front -> z_front
        z_a0 = max(z_back + 0.15, arch_z - arch_r)
        z_a1 = min(z_front - 0.15, arch_z + arch_r)

        def top_y(z):
            t = (z - z_back) / max(z_front - z_back, 1e-6)
            return y_top_back + (y_top_front - y_top_back) * t

        # Subtle upper tumblehome & lower rocker tuck for realism
        def x_at(y, z, outer=True):
            if not outer:
                return x_inner
            yt = top_y(z)
            # Slight inward taper near very front of nose (for fenders)
            taper = 0.0
            if z > 4.0:
                taper = ((z - 4.0) / 3.5) ** 1.6 * 0.42
            # Subtle rocker tuck below y=5.0 and upper shoulder curve near top
            tuck = 0.0
            if y < 5.0:
                tuck = ((5.0 - y) / 2.2) ** 1.4 * 0.35
            crown = 0.0
            if y > yt - 1.2:
                crown = ((y - (yt - 1.2)) / 1.2) ** 2 * 0.28
            return side * (abs(x_outer) - taper - tuck - crown)

        # Build strip slices: each slice has (z, y_low, y_high)
        slices = []
        # Rear leg (z_back to z_a0)
        for k in range(5):
            z = z_back + (z_a0 - z_back) * (k / 4.0)
            slices.append((z, y_bot, top_y(z)))
        # Curved wheel arch (z_a0 to z_a1)
        for k in range(1, segs):
            ang = math.pi * (1.0 - k / float(segs))  # pi (rear) -> 0 (front)
            z = arch_z + arch_r * math.cos(ang)
            y_arc = max(y_bot, arch_y + arch_r * math.sin(ang))
            slices.append((z, y_arc, top_y(z)))
        # Front leg (z_a1 to z_front)
        for k in range(5):
            z = z_a1 + (z_front - z_a1) * (k / 4.0)
            slices.append((z, y_bot, top_y(z)))

        # Outer smooth surface with 5 vertical rows for soft side curvature + body crease
        rows = 5
        outer_grid = []
        inner_grid = []
        for z, yl, yh in slices:
            col_out = []
            col_in = []
            for r in range(rows):
                f = r / float(rows - 1)
                y = yl + (yh - yl) * f
                # Subtle GMT325 character crease at beltline/mid-door
                bulge = 0.14 * math.sin(f * math.pi)
                xo = x_at(y, z, outer=True) + side * bulge
                col_out.append((xo, y, z))
                col_in.append((x_inner, y, z))
            outer_grid.append(col_out)
            inner_grid.append(col_in)

        self.smooth_grid(outer_grid, mat, flip=(side < 0))
        self.smooth_grid(inner_grid, mat, flip=(side > 0))

        # Stitch top, bottom (wheel arch lip!), front and back edges
        ns = len(slices)
        for i in range(ns - 1):
            # Top flange
            o0, o1 = outer_grid[i][-1], outer_grid[i + 1][-1]
            n0, n1 = inner_grid[i][-1], inner_grid[i + 1][-1]
            if side > 0:
                self.quad(o0, o1, n1, n0, mat)
            else:
                self.quad(o0, n0, n1, o1, mat)
            # Bottom / arch lip
            bo0, bo1 = outer_grid[i][0], outer_grid[i + 1][0]
            bn0, bn1 = inner_grid[i][0], inner_grid[i + 1][0]
            if side > 0:
                self.quad(bo0, bn0, bn1, bo1, mat)
            else:
                self.quad(bo0, bo1, bn1, bn0, mat)
        # End caps (rear & front)
        for r in range(rows - 1):
            if side > 0:
                self.quad(outer_grid[0][r], inner_grid[0][r], inner_grid[0][r + 1], outer_grid[0][r + 1], mat)
                self.quad(outer_grid[-1][r], outer_grid[-1][r + 1], inner_grid[-1][r + 1], inner_grid[-1][r], mat)
            else:
                self.quad(outer_grid[0][r], outer_grid[0][r + 1], inner_grid[0][r + 1], inner_grid[0][r], mat)
                self.quad(outer_grid[-1][r], inner_grid[-1][r], inner_grid[-1][r + 1], outer_grid[-1][r + 1], mat)

        # Subtle dark wheel-arch lip trim ring
        if flare_mat is not None:
            lip_pts = []
            for k in range(segs + 1):
                ang = math.pi * (1.0 - k / float(segs))
                z = arch_z + (arch_r + 0.08) * math.cos(ang)
                y = max(y_bot, arch_y + (arch_r + 0.08) * math.sin(ang))
                lip_pts.append((x_at(y, z, outer=True) + side * 0.12, y, z))
            self.tube(lip_pts, 0.13, flare_mat, segs=8)

    def cyl(self, p0, p1, r0, r1=None, mat=0, segs=20, cap=True):
        if r1 is None:
            r1 = r0
        axis = _sub(p1, p0)
        ln = math.sqrt(axis[0] ** 2 + axis[1] ** 2 + axis[2] ** 2)
        if ln < 1e-6:
            return
        w = (axis[0] / ln, axis[1] / ln, axis[2] / ln)
        ref = (1, 0, 0) if abs(w[0]) < 0.85 else (0, 1, 0)
        u = _norm(_cross(w, ref))
        v = _cross(w, u)
        ring0, ring1, norms = [], [], []
        for i in range(segs):
            th = 2.0 * math.pi * i / segs
            ct, st = math.cos(th), math.sin(th)
            d = (u[0] * ct + v[0] * st, u[1] * ct + v[1] * st, u[2] * ct + v[2] * st)
            norms.append(d)
            ring0.append(_add(p0, _scale(d, r0)))
            ring1.append(_add(p1, _scale(d, r1)))
        pos, nor, idx = self._buf(mat)
        for i in range(segs):
            j = (i + 1) % segs
            base = len(pos) // 3
            for p, nn in ((ring0[i], norms[i]), (ring0[j], norms[j]), (ring1[j], norms[j]), (ring1[i], norms[i])):
                pos.extend(p)
                nor.extend(nn)
            idx.extend((base, base + 1, base + 2, base, base + 2, base + 3))
        if cap:
            nw = (-w[0], -w[1], -w[2])
            for i in range(segs):
                j = (i + 1) % segs
                self.tri(p0, ring0[j], ring0[i], mat, nw)
                self.tri(p1, ring1[i], ring1[j], mat, w)

    def tube(self, pts, r, mat, segs=12):
        if self.warp:
            pts = [self.warp(p) for p in pts]
        for i in range(len(pts) - 1):
            self.cyl(pts[i], pts[i + 1], r, r, mat, segs=segs, cap=(i == 0 or i == len(pts) - 2))

    def helix(self, cx, y0, y1, cz, coil_r, wire_r, turns, mat):
        steps = turns * 16
        pts = []
        for i in range(steps + 1):
            t = i / steps
            ang = 2.0 * math.pi * turns * t
            pts.append((cx + coil_r * math.cos(ang), y0 + (y1 - y0) * t, cz + coil_r * math.sin(ang)))
        self.tube(pts, wire_r, mat, segs=8)

    def wheel(self, cx, cy, cz, r, w, tire_mat, rim_mat, lug_mat, dark_mat):
        """Realistic P205/75R15 tire + 5-spoke recessed GMC Sonoma wheel with center cap & 5 lugs."""
        side = 1.0 if cx >= 0 else -1.0
        x_out = cx + side * (w * 0.5)
        x_in = cx - side * (w * 0.5)
        rim_r = r * 0.56
        # Smooth rounded tire sidewall + tread profile (10 points)
        prof = [
            (rim_r * 0.96, x_out - side * w * 0.14),
            (rim_r * 1.04, x_out - side * w * 0.04),
            (r * 0.78, x_out + side * w * 0.02),
            (r * 0.92, x_out),
            (r * 0.985, x_out - side * w * 0.08),
            (r, x_out - side * w * 0.18),
            (r, x_in + side * w * 0.18),
            (r * 0.985, x_in + side * w * 0.08),
            (r * 0.92, x_in),
            (r * 0.78, x_in - side * w * 0.02),
            (rim_r * 1.04, x_in + side * w * 0.04),
            (rim_r * 0.96, x_in + side * w * 0.14),
        ]
        segs = 36
        grid = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ca, sa = math.cos(a), math.sin(a)
            grid.append([(xp, cy + rp * sa, cz + rp * ca) for rp, xp in prof])
        self.smooth_grid(grid, tire_mat, closed_u=True, closed_v=False, flip=(side < 0))

        # Outer & inner rim lip + barrel (hollow so spokes show depth!)
        lip_prof = [
            (rim_r * 0.86, x_out - side * w * 0.34),
            (rim_r * 0.96, x_out - side * w * 0.14),
            (rim_r * 1.01, x_out - side * w * 0.08),
            (rim_r * 0.98, x_out - side * w * 0.14),
            (rim_r * 0.88, x_in + side * w * 0.14),
            (rim_r * 0.98, x_in + side * w * 0.10),
        ]
        rgrid = []
        for i in range(32):
            a = 2.0 * math.pi * i / 32
            ca, sa = math.cos(a), math.sin(a)
            rgrid.append([(xp, cy + rp * sa, cz + rp * ca) for rp, xp in lip_prof])
        self.smooth_grid(rgrid, rim_mat, closed_u=True, closed_v=False, flip=(side < 0))

        # Inner dark backing behind spokes
        self.cyl((x_in + side * w * 0.25, cy, cz), (x_out - side * w * 0.42, cy, cz), rim_r * 0.85, rim_r * 0.85, dark_mat, segs=24)

        # 5 sculptural GMC Sonoma alloy spokes + lug hub
        hub_x = x_out - side * w * 0.22
        self.cyl((x_out - side * w * 0.36, cy, cz), (hub_x, cy, cz), rim_r * 0.46, rim_r * 0.42, rim_mat, segs=20)
        for k in range(5):
            ang = 2.0 * math.pi * k / 5.0
            ca, sa = math.cos(ang), math.sin(ang)
            p_in = (hub_x - side * 0.06, cy + rim_r * 0.32 * sa, cz + rim_r * 0.32 * ca)
            p_out = (x_out - side * w * 0.17, cy + rim_r * 0.90 * sa, cz + rim_r * 0.90 * ca)
            self.cyl(p_in, p_out, 0.22, 0.18, rim_mat, segs=8)

        # Chrome center hub cap + 5 lug nuts (5x4.75" pattern)
        self.cyl((hub_x, cy, cz), (x_out - side * w * 0.06, cy, cz), rim_r * 0.24, rim_r * 0.20, lug_mat, segs=18)
        lug_bc = rim_r * 0.33
        for k in range(5):
            ang = 2.0 * math.pi * k / 5.0 + math.pi / 5.0
            ly = cy + lug_bc * math.sin(ang)
            lz = cz + lug_bc * math.cos(ang)
            self.cyl((hub_x - side * 0.04, ly, lz), (x_out - side * w * 0.11, ly, lz), 0.09, 0.08, lug_mat, segs=6)

    def mirrored_copy(self, new_name):
        m = MeshPart(new_name)
        for mat, (pos, nor, idx) in self.prims.items():
            mp, mn, mi = m._buf(mat)
            for i in range(0, len(pos), 3):
                mp.extend((-pos[i], pos[i + 1], pos[i + 2]))
                mn.extend((-nor[i], nor[i + 1], nor[i + 2]))
            for i in range(0, len(idx), 3):
                mi.extend((idx[i], idx[i + 2], idx[i + 1]))
        return m


class GlbScene:
    def __init__(self):
        self.fine = False
        self.materials = []
        self.parts = []
        self.outward = False
        self.warp = None

    def mat(self, name, rgba, metal=0.0, rough=0.6, alpha=None):
        m = {
            'name': name,
            'pbrMetallicRoughness': {
                'baseColorFactor': list(rgba),
                'metallicFactor': metal,
                'roughnessFactor': rough,
            },
        }
        if alpha:
            m['alphaMode'] = alpha
            m['doubleSided'] = True
        self.materials.append(m)
        return len(self.materials) - 1

    def part(self, name):
        p = MeshPart(name)
        p.warp, p.outward = self.warp, self.outward
        self.parts.append(p)
        return p

    def mirror(self, part_obj, suffix='_r'):
        m = part_obj.mirrored_copy(part_obj.name + suffix)
        self.parts.append(m)
        return m

    def export_glb(self, path):
        buf = bytearray()
        buffer_views = []
        accessors = []
        meshes = []
        nodes = []

        def push_bytes(data, target=None):
            while len(buf) % 4:
                buf.append(0)
            offset = len(buf)
            buf.extend(data)
            bv = {'buffer': 0, 'byteOffset': offset, 'byteLength': len(data)}
            if target is not None:
                bv['target'] = target
            buffer_views.append(bv)
            return len(buffer_views) - 1

        for part in self.parts:
            prims_json = []
            for mat_idx, (pos, nor, idx) in part.prims.items():
                if not idx:
                    continue
                n_verts = len(pos) // 3
                p_bytes = struct.pack(f'<{len(pos)}f', *pos)
                # Normals as small whole numbers: a third off the file. Shiny body panels get the finer kind.
                top, code, kind = (32767, 'h', 5122) if self.fine else (127, 'b', 5120)
                n_bytes = b''.join(struct.pack(f'<4{code}', *(round(max(-1.0, min(1.0, c)) * top) for c in nor[q:q + 3]), 0) for q in range(0, len(nor), 3))
                use_u32 = n_verts > 65535
                i_fmt = 'I' if use_u32 else 'H'
                i_ctype = 5125 if use_u32 else 5123
                i_bytes = struct.pack(f'<{len(idx)}{i_fmt}', *idx)

                bv_p = push_bytes(p_bytes, 34962)
                bv_n = push_bytes(n_bytes, 34962)
                buffer_views[bv_n]['byteStride'] = 8 if self.fine else 4
                bv_i = push_bytes(i_bytes, 34963)

                mins = [min(pos[k::3]) for k in range(3)]
                maxs = [max(pos[k::3]) for k in range(3)]

                acc_p = len(accessors)
                accessors.append({'bufferView': bv_p, 'componentType': 5126, 'count': n_verts, 'type': 'VEC3', 'min': mins, 'max': maxs})
                acc_n = len(accessors)
                accessors.append({'bufferView': bv_n, 'componentType': kind, 'normalized': True, 'count': n_verts, 'type': 'VEC3'})
                acc_i = len(accessors)
                accessors.append({'bufferView': bv_i, 'componentType': i_ctype, 'count': len(idx), 'type': 'SCALAR'})

                prims_json.append({'attributes': {'POSITION': acc_p, 'NORMAL': acc_n}, 'indices': acc_i, 'material': mat_idx})

            if not prims_json:
                continue
            mesh_idx = len(meshes)
            meshes.append({'name': part.name, 'primitives': prims_json})
            nodes.append({'name': part.name, 'mesh': mesh_idx})

        while len(buf) % 4:
            buf.append(0)

        doc = {
            'asset': {'version': '2.0', 'generator': 'garage-sonoma-builder'},
            'extensionsUsed': ['KHR_mesh_quantization'],
            'extensionsRequired': ['KHR_mesh_quantization'],
            'scene': 0,
            'scenes': [{'nodes': list(range(len(nodes)))}],
            'nodes': nodes,
            'meshes': meshes,
            'materials': self.materials,
            'buffers': [{'byteLength': len(buf)}],
            'bufferViews': buffer_views,
            'accessors': accessors,
        }
        json_bytes = json.dumps(doc, separators=(',', ':')).encode('utf-8')
        while len(json_bytes) % 4:
            json_bytes += b' '

        total = 12 + 8 + len(json_bytes) + 8 + len(buf)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as f:
            f.write(struct.pack('<4sII', b'glTF', 2, total))
            f.write(struct.pack('<I4s', len(json_bytes), b'JSON'))
            f.write(json_bytes)
            f.write(struct.pack('<I4s', len(buf), b'BIN\x00'))
            f.write(buf)


# ---- 1995 GMC Sonoma 2WD (Summit White) specs ----

SPECS = {
    'ext': {
        'wheelbase': 31.2,      # 122.9 in = 312 cm
        'length': 51.7,         # 203.7 in = 517 cm
        'cab_rear': -21.9,      # these four measured on the scan
        'bed_front': -22.0,
        'bed_rear': -41.45,     # 6 ft Fleetside box
        'rear_bumper': -42.7,
        'paint': (0.90, 0.91, 0.92, 1.0),   # GM Summit White
        'has_jump_seats': True,
        'has_canopy': True,
    },
    'reg': {
        'wheelbase': 27.5,      # 108.3 in = 275 cm
        'length': 48.0,         # 189.0 in = 480 cm
        'cab_rear': -18.2,      # the scan, less the 3.7 the cab is shorter
        'bed_front': -18.3,
        'bed_rear': -37.75,     # 6 ft Fleetside box
        'rear_bumper': -39.0,
        'paint': (0.89, 0.90, 0.91, 1.0),   # GM Summit White
        'has_jump_seats': False,
        'has_canopy': False,
    },
}


def _make_materials(sc, paint_rgba):
    return {
        'paint': sc.mat('paint', paint_rgba, metal=0.08, rough=0.26),
        'canopy': sc.mat('canopy', (0.86, 0.87, 0.88, 1.0), metal=0.05, rough=0.30),
        'trim': sc.mat('trim', (0.09, 0.10, 0.11, 1.0), metal=0.0, rough=0.72),
        'molding': sc.mat('molding', (0.14, 0.15, 0.16, 1.0), metal=0.05, rough=0.55),
        'chrome': sc.mat('chrome', (0.84, 0.86, 0.89, 1.0), metal=0.92, rough=0.16),
        'glass': sc.mat('glass', (0.10, 0.17, 0.22, 0.52), metal=0.15, rough=0.06, alpha='BLEND'),
        'tint': sc.mat('tint', (0.06, 0.09, 0.12, 0.68), metal=0.12, rough=0.08, alpha='BLEND'),
        'headlight': sc.mat('headlight', (0.94, 0.96, 1.0, 0.86), metal=0.20, rough=0.10, alpha='BLEND'),
        'reflector': sc.mat('reflector', (0.86, 0.88, 0.92, 1.0), metal=0.88, rough=0.14),
        'amber': sc.mat('amber', (0.92, 0.46, 0.04, 0.94), metal=0.08, rough=0.20),
        'taillight': sc.mat('taillight', (0.78, 0.05, 0.04, 0.94), metal=0.08, rough=0.20),
        'red_badge': sc.mat('red_badge', (0.78, 0.06, 0.05, 1.0), metal=0.12, rough=0.30),
        'frame': sc.mat('frame', (0.12, 0.13, 0.14, 1.0), metal=0.38, rough=0.62),
        'iron': sc.mat('iron', (0.22, 0.23, 0.25, 1.0), metal=0.58, rough=0.52),
        'alum': sc.mat('alum', (0.68, 0.70, 0.73, 1.0), metal=0.78, rough=0.34),
        'steel': sc.mat('steel', (0.50, 0.52, 0.56, 1.0), metal=0.72, rough=0.38),
        'tire': sc.mat('tire', (0.06, 0.06, 0.07, 1.0), metal=0.0, rough=0.90),
        'exhaust': sc.mat('exhaust', (0.48, 0.43, 0.39, 1.0), metal=0.62, rough=0.50),
        'red': sc.mat('red', (0.78, 0.10, 0.08, 1.0), metal=0.0, rough=0.46),
        'blue': sc.mat('blue', (0.12, 0.34, 0.68, 1.0), metal=0.0, rough=0.45),
        'yellow': sc.mat('yellow', (0.90, 0.74, 0.06, 1.0), metal=0.0, rough=0.42),
        'copper': sc.mat('copper', (0.80, 0.48, 0.20, 1.0), metal=0.82, rough=0.32),
        'plastic_w': sc.mat('plastic_w', (0.87, 0.86, 0.80, 1.0), metal=0.0, rough=0.52),
        'interior': sc.mat('interior', (0.24, 0.25, 0.28, 1.0), metal=0.0, rough=0.82),
        'seat': sc.mat('seat', (0.32, 0.34, 0.38, 1.0), metal=0.0, rough=0.88),
        'shock': sc.mat('shock', (0.14, 0.32, 0.60, 1.0), metal=0.38, rough=0.38),
        'oil_filter': sc.mat('oil_filter', (0.08, 0.26, 0.68, 1.0), metal=0.22, rough=0.36),
        'bedliner': sc.mat('bedliner', (0.10, 0.10, 0.11, 1.0), metal=0.0, rough=0.88),
    }


def build_base(variant, out_path):
    cfg = SPECS[variant]
    wb = cfg['wheelbase']
    rear_z = -wb
    sc = GlbScene()
    sc.outward = True
    m = _make_materials(sc, cfg['paint'])

    chassis.build(sc, m, cfg)                                                   # everything under the truck

    # ---- Detailed 5-spoke GMC Sonoma Wheels (P205/75R15) ----
    wf = sc.part('wheel_front')
    wf.wheel(7.0, 3.44, 0.0, 3.44, 2.05, m['tire'], m['alum'], m['chrome'], m['trim'])
    sc.mirror(wf)

    wr = sc.part('wheel_rear')
    wr.wheel(7.0, 3.44, rear_z, 3.44, 2.05, m['tire'], m['alum'], m['chrome'], m['trim'])
    sc.mirror(wr)

    # ---- 4.3L 90-degree VIN Z TBI V6 Engine ----
    eng = sc.part('engine_block')
    eng.bevel_box(-1.55, 4.7, -3.7, 1.55, 6.8, 2.1, 0.16, m['iron'])
    # Angled 90-degree V cylinder banks (prism along z)
    for sx in (1, -1):
        # Cylinder head bank
        eng.bevel_box(sx * 1.15, 6.1, -3.6, sx * 2.65, 7.6, 1.9, 0.15, m['iron'])
        # 3-port cast exhaust manifold
        eng.tube([(sx * 2.75, 6.3, 1.2), (sx * 2.95, 6.3, -0.8), (sx * 2.85, 6.2, -2.8)], 0.28, m['exhaust'], segs=10)
    # Front timing cover, harmonic balancer, water pump pulley & cooling fan
    eng.bevel_box(-1.4, 4.8, 2.0, 1.4, 7.2, 2.35, 0.14, m['iron'])
    eng.cyl((0.0, 5.2, 2.1), (0.0, 5.2, 2.68), 0.78, 0.78, m['frame'], segs=22)
    eng.cyl((0.0, 6.8, 2.1), (0.0, 6.8, 2.72), 0.58, 0.58, m['frame'], segs=20)
    vc = sc.part('valve_cover')
    vc.bevel_box(1.30, 7.52, -3.45, 2.68, 8.42, 1.72, 0.18, m['frame'])
    # Center-bolt valve cover bosses
    for bz in (-2.5, -0.85, 0.85):
        vc.cyl((1.98, 8.40, bz), (1.98, 8.54, bz), 0.10, 0.10, m['chrome'], segs=6)
    sc.mirror(vc)

    im = sc.part('intake_manifold')
    im.bevel_box(-1.35, 7.0, -3.2, 1.35, 8.15, 1.4, 0.16, m['alum'])

    tbi = sc.part('tbi_unit')
    tbi.bevel_box(-0.78, 8.1, -1.25, 0.78, 8.95, 0.25, 0.12, m['alum'])
    tbi.cyl((-0.32, 8.9, -0.5), (-0.32, 9.08, -0.5), 0.24, 0.24, m['iron'], segs=14)
    tbi.cyl((0.32, 8.9, -0.5), (0.32, 9.08, -0.5), 0.24, 0.24, m['iron'], segs=14)

    air = sc.part('air_cleaner')
    air.cyl((0.0, 8.90, -0.5), (0.0, 9.58, -0.5), 1.98, 1.90, m['trim'], segs=32)
    air.cyl((0.0, 9.58, -0.5), (0.0, 9.72, -0.5), 1.75, 1.25, m['trim'], segs=32)
    # Seen on the engine bay scan: corrugated intake snorkel sweeps to DRIVER side (+X) toward core support!
    air.tube([(1.2, 9.25, -0.1), (3.5, 9.0, 1.6), (4.6, 8.65, 4.1)], 0.36, m['trim'], segs=14)
    air.cyl((0.0, 9.72, -0.5), (0.0, 9.90, -0.5), 0.15, 0.12, m['chrome'], segs=8)

    dplug = sc.part('oil_drain_plug')
    dplug.cyl((0.0, 2.95, -2.7), (0.0, 3.15, -2.7), 0.14, 0.14, m['steel'], segs=6)

    ocap = sc.part('oil_fill_cap')
    ocap.cyl((2.0, 8.4, 0.9), (2.0, 8.8, 0.9), 0.28, 0.32, m['trim'], segs=16)

    odip = sc.part('oil_dipstick')
    odip.tube([(2.0, 5.2, -1.1), (2.8, 7.6, -0.9), (2.9, 8.75, -0.8)], 0.07, m['frame'], segs=8)
    odip.cyl((2.9, 8.75, -0.8), (2.9, 9.0, -0.8), 0.17, 0.17, m['yellow'], segs=12)

    dist = sc.part('distributor')
    dist.cyl((0.0, 7.8, -3.65), (0.0, 9.15, -3.65), 0.48, 0.52, m['trim'], segs=20)

    plugs = sc.part('spark_plugs')
    for sx in (1, -1):
        for pz in (0.9, -0.8, -2.5):
            plugs.cyl((sx * 2.5, 6.7, pz), (sx * 3.05, 6.95, pz), 0.10, 0.08, m['plastic_w'], segs=8)
            # Spark plug wire arching back to rear distributor
            plugs.tube([(sx * 3.05, 6.95, pz), (sx * 2.75, 8.15, pz - 0.5), (sx * 0.45, 9.0, -3.65)], 0.055, m['trim'], segs=6)

    # Seen on the engine bay scan: Alternator is UPPER DRIVER SIDE (+X), P/S pump LOWER DRIVER SIDE (+X), A/C is UPPER PASSENGER SIDE (-X)!
    alt = sc.part('alternator')
    alt.cyl((2.45, 8.15, 1.35), (2.45, 8.15, 2.40), 0.68, 0.68, m['alum'], segs=20)
    alt.cyl((2.45, 8.15, 2.40), (2.45, 8.15, 2.70), 0.32, 0.32, m['steel'], segs=14)

    psp = sc.part('power_steering_pump')
    psp.cyl((2.55, 6.50, 1.35), (2.55, 6.50, 2.40), 0.60, 0.60, m['trim'], segs=18)
    psp.cyl((2.55, 7.10, 1.80), (2.55, 7.50, 1.80), 0.24, 0.26, m['trim'], segs=14)

    if variant == 'ext':
        # verified from the bay scan: rusted unbelted A/C compressor & missing bracket on PASSENGER side (-X), right ahead of firewall accumulator
        acc = sc.part('ac_compressor')
        acc.cyl((-2.45, 8.15, 0.60), (-2.45, 8.15, 2.15), 0.64, 0.64, m['exhaust'], segs=20)
        acc.cyl((-2.45, 8.15, 2.15), (-2.45, 8.15, 2.55), 0.56, 0.56, m['iron'], segs=18)

        acacc = sc.part('ac_accumulator')
        acacc.cyl((-4.15, 7.35, -4.55), (-4.15, 8.85, -4.55), 0.44, 0.44, m['alum'], segs=18)
        acacc.tube([(-4.15, 8.75, -4.55), (-4.4, 8.75, -1.5), (-4.4, 8.2, 4.9)], 0.08, m['alum'], segs=8)

        accon = sc.part('ac_condenser')
        accon.box(-4.0, 4.3, 5.55, 4.0, 8.7, 5.80, m['alum'])

    belt = sc.part('serpentine_belt')
    belt.tube([
        (0.0, 4.5, 2.55),
        (2.8, 6.4, 2.55),
        (2.8, 8.4, 2.60),
        (0.0, 7.3, 2.55),
        (-1.6, 7.6, 2.55),
        (0.0, 4.5, 2.55),
    ], 0.085, m['tire'], segs=8)

    # ---- Cooling (radiator + fan shroud + scan-verified upper hose to DRIVER side) & Washer ----
    rad = sc.part('radiator')
    rad.box(-4.2, 4.0, 4.85, 4.2, 8.9, 5.45, m['alum'])
    rad.bevel_box(-4.55, 3.9, 4.75, -4.1, 9.0, 5.55, 0.08, m['trim'])
    rad.bevel_box(4.1, 3.9, 4.75, 4.55, 9.0, 5.55, 0.08, m['trim'])
    # Molded fan shroud framing the fan
    rad.box(-4.1, 8.3, 3.7, 4.1, 8.9, 4.85, m['trim'])
    rad.box(-4.1, 4.0, 3.7, 4.1, 4.6, 4.85, m['trim'])
    rad.box(-4.1, 4.6, 3.7, -2.4, 8.3, 4.85, m['trim'])
    rad.box(2.4, 4.6, 3.7, 4.1, 8.3, 4.85, m['trim'])
    # Upper hose sweeps from center thermostat -> DRIVER side (+X) of radiator (verified on scan!)
    rad.tube([(0.0, 7.8, 1.5), (1.3, 8.35, 3.5), (3.3, 8.35, 4.85)], 0.24, m['tire'], segs=12)
    rad.tube([(-0.8, 5.4, 2.1), (-2.4, 4.7, 3.6), (-3.4, 4.6, 4.85)], 0.24, m['tire'], segs=12)

    rcap = sc.part('radiator_cap')
    rcap.cyl((-3.7, 9.0, 5.15), (-3.7, 9.25, 5.15), 0.30, 0.30, m['chrome'], segs=16)

    cres = sc.part('coolant_reservoir')
    cres.bevel_box(-7.2, 6.4, -0.3, -5.2, 8.3, 1.6, 0.20, m['plastic_w'])
    cres.cyl((-6.2, 8.3, 0.65), (-6.2, 8.55, 0.65), 0.25, 0.25, m['yellow'], segs=12)

    wres = sc.part('washer_reservoir')
    wres.bevel_box(5.2, 6.4, 1.8, 7.2, 8.3, 4.0, 0.20, m['plastic_w'])
    wres.cyl((6.2, 8.3, 2.9), (6.2, 8.55, 2.9), 0.22, 0.22, m['blue'], segs=12)

    # ---- 4L60-E Automatic Transmission ----
    tdip = sc.part('trans_dipstick')
    tdip.tube([(-1.4, 4.5, -6.4), (-2.3, 6.8, -4.8), (-2.6, 8.75, -4.2)], 0.08, m['frame'], segs=8)
    tdip.cyl((-2.6, 8.75, -4.2), (-2.6, 9.0, -4.2), 0.18, 0.18, m['red'], segs=12)

    # ---- Brakes & Electrical ----
    bst = sc.part('brake_booster')
    bst.cyl((3.5, 8.1, -5.6), (3.5, 8.1, -4.5), 1.18, 1.18, m['trim'], segs=22)

    mc = sc.part('master_cylinder')
    mc.cyl((3.5, 8.1, -4.5), (3.5, 8.1, -3.1), 0.38, 0.35, m['alum'], segs=16)
    mc.bevel_box(3.05, 8.45, -4.3, 3.95, 9.25, -3.2, 0.10, m['plastic_w'])
    mc.bevel_box(3.0, 9.20, -4.35, 4.0, 9.38, -3.15, 0.06, m['trim'])

    bat = sc.part('battery')
    bat.bevel_box(-7.2, 6.2, 2.0, -4.8, 8.1, 4.5, 0.10, m['trim'])
    bat.cyl((-4.85, 7.55, 2.7), (-4.65, 7.55, 2.7), 0.14, 0.14, m['red'], segs=10)
    bat.cyl((-4.85, 7.55, 3.8), (-4.65, 7.55, 3.8), 0.14, 0.14, m['steel'], segs=10)

    bneg = sc.part('battery_neg_cable')
    bneg.tube([(-4.65, 7.55, 3.8), (-4.2, 7.4, 3.9), (-3.8, 6.2, 2.4), (-2.6, 6.0, 1.6)], 0.11, m['tire'], segs=8)

    bpos = sc.part('battery_pos_cable')
    bpos.tube([(-4.65, 7.55, 2.7), (-4.1, 7.3, 2.2), (-2.5, 5.2, -1.8)], 0.12, m['red'], segs=8)

    bhold = sc.part('battery_hold_down')
    bhold.bevel_box(-6.2, 6.05, 4.5, -5.6, 6.45, 4.85, 0.06, m['steel'])
    bhold.cyl((-5.9, 6.45, 4.68), (-5.9, 6.85, 4.68), 0.09, 0.09, m['chrome'], segs=6)

    jb = sc.part('junction_block')
    jb.bevel_box(6.1, 7.9, -4.2, 6.9, 8.7, -2.7, 0.08, m['trim'])
    jb.cyl((6.5, 8.7, -3.5), (6.5, 8.9, -3.5), 0.12, 0.12, m['red'], segs=8)

    wmot = sc.part('wiper_motor')
    wmot.bevel_box(0.5, 8.8, -5.8, 2.1, 9.7, -4.9, 0.10, m['trim'])
    wmot.cyl((0.5, 9.25, -5.35), (-0.4, 9.25, -5.35), 0.36, 0.36, m['iron'], segs=16)

    horn = sc.part('horn')
    horn.cyl((5.5, 7.4, 6.1), (5.5, 7.4, 6.6), 0.45, 0.45, m['trim'], segs=16)
    sc.mirror(horn)

    g108 = sc.part('ground_g108')
    g108.cyl((6.1, 8.2, 5.95), (6.1, 8.2, 6.25), 0.14, 0.14, m['copper'], segs=8)

    g117 = sc.part('ground_g117')
    g117.cyl((-2.0, 7.3, -3.7), (-2.0, 7.3, -4.05), 0.14, 0.14, m['copper'], segs=8)

    # ---- Sculpted Interior & Dash ----
    dash = sc.part('dashboard')
    dash.bevel_box(-7.5, 7.4, -9.6, 7.5, 10.3, -6.0, 0.25, m['interior'])
    dash.bevel_box(-7.5, 10.1, -9.4, 7.5, 10.65, -6.0, 0.22, m['trim'])

    clust = sc.part('instrument_cluster')
    clust.bevel_box(1.9, 8.8, -9.78, 5.5, 10.25, -9.1, 0.14, m['trim'])

    scol = sc.part('steering_column')
    scol.cyl((3.7, 7.8, -6.0), (3.7, 9.5, -11.5), 0.42, 0.46, m['trim'], segs=16)

    cpa = sc.part('airbag_cpa_connector')
    cpa.bevel_box(3.35, 7.05, -7.8, 4.05, 7.45, -7.1, 0.06, m['yellow'])

    sjoint = sc.part('column_shaft_joint')
    sjoint.cyl((4.1, 6.2, -3.5), (3.7, 7.8, -6.0), 0.18, 0.18, m['steel'], segs=12)
    sjoint.bevel_box(3.85, 5.95, -3.75, 4.35, 6.45, -3.25, 0.06, m['chrome'])

    swh = sc.part('steering_wheel')
    swh.bevel_box(3.0, 9.1, -12.15, 4.4, 10.0, -11.55, 0.18, m['trim'])  # 1995 airbag center pad
    rim_pts = []
    for i in range(25):
        ang = 2.0 * math.pi * i / 24
        rim_pts.append((3.7 + 1.75 * math.cos(ang), 9.65 + 1.65 * math.sin(ang), -12.0 + 0.35 * math.sin(ang)))
    swh.tube(rim_pts, 0.16, m['trim'], segs=10)
    # 4-spoke 1995 GM steering wheel spokes
    swh.tube([(2.05, 9.55, -12.0), (3.1, 9.55, -11.9)], 0.14, m['trim'], segs=8)
    swh.tube([(4.3, 9.55, -11.9), (5.35, 9.55, -12.0)], 0.14, m['trim'], segs=8)
    swh.tube([(3.1, 9.2, -11.9), (2.7, 8.2, -12.15)], 0.13, m['trim'], segs=8)
    swh.tube([(4.3, 9.2, -11.9), (4.7, 8.2, -12.15)], 0.13, m['trim'], segs=8)

    mfsw = sc.part('multifunction_switch')
    mfsw.tube([(4.0, 9.45, -11.1), (5.5, 9.6, -11.2)], 0.11, m['trim'], segs=8)
    mfsw.bevel_box(3.85, 9.2, -11.3, 4.35, 9.7, -10.8, 0.08, m['yellow'])

    fblk = sc.part('fuse_block')
    fblk.bevel_box(6.9, 7.7, -9.3, 7.6, 9.1, -7.8, 0.08, m['trim'])
    fblk.box(7.1, 8.1, -9.1, 7.65, 8.9, -8.0, m['red'])

    rcen = sc.part('relay_center')
    rcen.bevel_box(-5.6, 7.9, -8.3, -4.0, 8.8, -7.4, 0.08, m['trim'])
    for rx in (-5.3, -4.8, -4.3):
        rcen.box(rx - 0.18, 8.05, -8.5, rx + 0.18, 8.65, -8.25, m['yellow'])

    ccen = sc.part('convenience_center')
    ccen.bevel_box(-0.4, 7.2, -8.4, 1.0, 8.0, -7.4, 0.08, m['trim'])
    ccen.cyl((0.3, 7.4, -8.55), (0.3, 7.4, -8.3), 0.24, 0.24, m['chrome'], segs=14)

    dlc = sc.part('aldl_dlc')
    dlc.bevel_box(4.8, 6.45, -9.45, 5.7, 6.85, -8.95, 0.05, m['trim'])
    dlc.box(4.9, 6.50, -9.50, 5.6, 6.80, -9.40, m['blue'])

    pbrk = sc.part('parking_brake_pedal')
    pbrk.tube([(6.5, 7.1, -7.7), (6.5, 5.3, -8.7)], 0.12, m['steel'], segs=8)
    pbrk.bevel_box(6.1, 5.0, -9.0, 6.9, 5.5, -8.5, 0.06, m['tire'])

    rad_u = sc.part('radio_unit')
    rad_u.bevel_box(-1.2, 8.2, -9.75, 1.0, 9.4, -8.5, 0.08, m['trim'])
    rad_u.box(-1.05, 8.35, -9.80, 0.85, 9.25, -9.72, m['blue'])

    rhar = sc.part('radio_harness')
    rhar.bevel_box(-0.7, 8.45, -8.5, 0.5, 9.05, -7.75, 0.06, m['yellow'])

    if variant == 'ext':
        dspk = sc.part('dash_speaker')
        dspk.cyl((6.1, 10.25, -7.6), (6.1, 10.55, -7.6), 0.55, 0.55, m['trim'], segs=16)
        sc.mirror(dspk)

    drspk = sc.part('door_speaker')
    drspk.cyl((7.55, 6.2, -10.2), (7.85, 6.2, -10.2), 0.72, 0.72, m['trim'], segs=18)
    sc.mirror(drspk)

    sbu = sc.part('seatbelt_upper_anchor')
    b_z = -17.9 if variant == 'ext' else cfg['cab_rear'] + 1.0
    sbu.bevel_box(7.05, 12.6, b_z - 0.35, 7.60, 13.7, b_z + 0.35, 0.08, m['steel'])
    sbu.cyl((6.92, 13.25, b_z), (7.35, 13.25, b_z), 0.16, 0.16, m['chrome'], segs=8)
    sc.mirror(sbu)

    rcp = sc.part('rear_cab_panel')
    rcp.bevel_box(-7.4, 4.7, cfg['cab_rear'] + 0.85, 7.4, 10.6, cfg['cab_rear'] + 1.35, 0.14, m['interior'])

    # Contoured front seats with bolsters
    seat = sc.part('seat_front')
    seat.bevel_box(0.85, 5.1, -16.1, 6.15, 6.55, -11.8, 0.32, m['seat'])     # cushion
    seat.bevel_box(0.80, 6.3, -15.9, 1.55, 6.85, -12.0, 0.22, m['seat'])     # inner bolster
    seat.bevel_box(5.45, 6.3, -15.9, 6.20, 6.85, -12.0, 0.22, m['seat'])     # outer bolster
    seat.bevel_box(0.95, 6.4, -17.15, 6.05, 11.75, -15.55, 0.34, m['seat'])  # backrest
    seat.bevel_box(2.35, 11.85, -17.0, 4.65, 13.45, -15.95, 0.30, m['seat']) # headrest
    sc.mirror(seat)

    # Overhead sun visors (illuminated vanity mirrors) & center rearview mirror
    sv = sc.part('sun_visor')
    sv.bevel_box(1.15, 14.15, -11.35, 5.85, 14.48, -10.35, 0.08, m['interior'])
    sv.cyl((5.65, 14.48, -10.45), (5.65, 14.88, -10.45), 0.11, 0.11, m['trim'], segs=8)  # pivot mount
    sc.mirror(sv)

    rvm = sc.part('rearview_mirror')
    rvm.bevel_box(-1.15, 13.35, -10.45, 1.15, 14.05, -10.05, 0.10, m['trim'])
    rvm.cyl((0.0, 14.05, -10.2), (0.0, 14.82, -10.25), 0.10, 0.10, m['trim'], segs=8)  # windshield mount arm

    if cfg['has_jump_seats']:
        js = sc.part('jump_seat')
        js.bevel_box(5.0, 6.0, -21.8, 6.8, 10.6, -18.5, 0.25, m['seat'])
        sc.mirror(js)

    # Rear cab speakers: extended-cab rear pillars or regular-cab behind-seat corners
    rspk_z = -21.2 if cfg['has_jump_seats'] else cfg['cab_rear'] + 1.4
    rspk_y = 9.4 if cfg['has_jump_seats'] else 8.8
    rspk = sc.part('rear_speaker')
    rspk.cyl((6.95, rspk_y, rspk_z), (7.35, rspk_y, rspk_z), 0.65, 0.65, m['trim'], segs=18)
    sc.mirror(rspk)

    bodywork.bay(sc, m, variant)
    sc.export_glb(out_path)


def build_body(variant, out_path):
    cfg = SPECS[variant]
    sc = GlbScene()
    sc.fine = True
    sc.outward = True
    m = _make_materials(sc, cfg['paint'])

    bodywork.body(sc, m, variant)
    sc.export_glb(out_path)


def build_wiring(variant, out_path):
    """Build realistic bundled 3D automotive wiring looms, connectors, modules & color-coded wires.

    Locations & circuits verified against Mitchell 1995 GMC Sonoma System Wiring Diagrams (Figs. 5-64)
    and 1995 S-Series Electrical Component Locator (4.3L VIN Z, 4L60-E).
    Loom jacket nodes contain `_loom_` so garage's viewer automatically fades the black corrugated tape
    when inspecting circuits, revealing slim parallel-routed factory wire colors inside every trunk.
    """
    cfg = SPECS[variant]
    rear_z = -cfg['wheelbase']
    bed_r = cfg['bed_rear']
    cab_r = cfg['cab_rear']
    sc = GlbScene()
    sc.outward = True
    m = _make_materials(sc, cfg['paint'])

    # Corrugated black automotive split-loom & wire jacket materials
    m_loom = sc.mat('w_loom', (0.08, 0.085, 0.095, 1.0), metal=0.05, rough=0.82)
    m_clip = sc.mat('w_clip', (0.18, 0.19, 0.21, 1.0), metal=0.0, rough=0.65)
    w_org = sc.mat('w_org', (0.92, 0.45, 0.06, 1.0), metal=0.0, rough=0.45)
    w_pnk = sc.mat('w_pnk', (0.92, 0.48, 0.64, 1.0), metal=0.0, rough=0.45)
    w_ppl = sc.mat('w_ppl', (0.48, 0.24, 0.68, 1.0), metal=0.0, rough=0.45)
    w_grn = sc.mat('w_grn', (0.10, 0.56, 0.22, 1.0), metal=0.0, rough=0.45)
    w_lgn = sc.mat('w_lgn', (0.46, 0.78, 0.24, 1.0), metal=0.0, rough=0.45)
    w_tan = sc.mat('w_tan', (0.82, 0.74, 0.58, 1.0), metal=0.0, rough=0.45)
    w_gry = sc.mat('w_gry', (0.58, 0.60, 0.63, 1.0), metal=0.0, rough=0.45)
    w_brn = sc.mat('w_brn', (0.46, 0.28, 0.14, 1.0), metal=0.0, rough=0.45)
    w_wht = sc.mat('w_wht', (0.94, 0.94, 0.91, 1.0), metal=0.0, rough=0.45)
    w_blk = sc.mat('w_blk', (0.12, 0.12, 0.13, 1.0), metal=0.0, rough=0.55)

    def offset_pts(pts, dx=0.0, dy=0.0, dz=0.0):
        return [(x + dx, y + dy, z + dz) for (x, y, z) in pts]

    sc.warp = bodywork.warp

    # ---- Electrical modules, sensors & major multi-pin connectors ----
    pcm = sc.part('pcm_module')
    pcm.bevel_box(-6.8, 6.7, -8.0, -5.2, 8.1, -6.4, 0.08, m['alum'])
    pcm.box(-6.6, 6.9, -8.1, -5.4, 7.9, -7.95, m['blue'])

    diode = sc.part('diode_module')
    diode.bevel_box(6.2, 9.2, -8.8, 7.1, 9.7, -8.0, 0.05, m['trim'])

    drl = sc.part('drl_module')
    drl.bevel_box(5.2, 9.2, -8.8, 6.1, 9.8, -8.0, 0.05, m['blue'])

    fprel = sc.part('fuel_pump_relay')
    fprel.bevel_box(-4.6, 8.85, -8.3, -3.9, 9.45, -7.6, 0.05, m['red'])

    st = sc.part('starter_motor')
    st.cyl((-2.2, 4.4, -3.4), (-2.2, 4.4, -1.6), 0.48, 0.48, m['iron'], segs=16)
    st.cyl((-2.45, 4.9, -3.1), (-2.45, 4.9, -2.0), 0.26, 0.26, m['trim'], segs=12)

    bpmv = sc.part('abs_bpmv')
    bpmv.bevel_box(4.6, 6.7, -3.1, 5.9, 7.9, -1.7, 0.10, m['alum'])
    bpmv.cyl((5.25, 7.9, -2.4), (5.25, 8.3, -2.4), 0.35, 0.35, m['trim'], segs=12)

    abs_wss = sc.part('abs_wheel_sensor')
    abs_wss.cyl((5.55, 3.8, 0.35), (5.75, 3.8, 0.35), 0.11, 0.11, m['trim'], segs=10)
    sc.mirror(abs_wss)

    hvac = sc.part('hvac_blower')
    hvac.cyl((-5.6, 7.6, -5.4), (-5.6, 7.6, -4.3), 0.72, 0.68, m['trim'], segs=18)
    hvac.bevel_box(-4.5, 8.2, -5.6, -3.6, 8.8, -4.9, 0.05, m['alum'])  # resistor pack

    hsw = sc.part('headlamp_switch')
    hsw.bevel_box(5.7, 8.9, -9.6, 6.5, 9.6, -8.9, 0.06, m['trim'])

    derm = sc.part('sir_derm')
    derm.bevel_box(-0.9, 4.5, -13.5, 0.9, 5.3, -11.9, 0.08, m['yellow'])

    dome = sc.part('dome_lamp')
    dome.bevel_box(-0.9, 14.75, -15.4, 0.9, 15.10, -14.2, 0.12, m['plastic_w'])

    c100 = sc.part('conn_c100')
    c100.bevel_box(5.4, 8.3, -5.9, 6.2, 9.0, -5.2, 0.06, m['trim'])

    c200 = sc.part('conn_c200')
    c200.bevel_box(-6.6, 7.9, -8.6, -5.8, 8.6, -7.8, 0.06, m['trim'])

    c206 = sc.part('conn_c206')
    c206.bevel_box(3.3, 7.5, -8.7, 4.1, 8.1, -8.0, 0.06, m['trim'])

    c208 = sc.part('conn_c208')
    c208.bevel_box(7.0, 9.8, -7.3, 7.6, 10.4, -6.7, 0.05, w_wht)

    c209 = sc.part('conn_c209')
    c209.cyl((7.3, 6.7, -6.5), (8.0, 6.7, -6.5), 0.24, 0.22, m['tire'], segs=10)
    sc.mirror(c209)

    g109 = sc.part('ground_g109')
    g109.cyl((-6.1, 8.2, 5.95), (-6.1, 8.2, 6.25), 0.14, 0.14, m['copper'], segs=8)

    g114 = sc.part('ground_g114')
    g114.cyl((2.0, 7.3, -3.7), (2.0, 7.3, -4.05), 0.14, 0.14, m['copper'], segs=8)

    g119 = sc.part('ground_g119')
    g119.cyl((-2.5, 5.4, 1.5), (-2.85, 5.4, 1.5), 0.14, 0.14, m['copper'], segs=8)

    g402 = sc.part('ground_g402')
    g402.cyl((3.84, 4.65, rear_z + 3.0), (4.0, 4.65, rear_z + 3.0), 0.14, 0.14, m['copper'], segs=8)

    # ---- Canonical orthogonal chassis loom corridors (hug sheet metal & frame!) ----
    spine_fw = [(6.4, 8.95, -5.5), (5.8, 8.95, -5.5), (1.3, 9.0, -5.5), (-3.8, 8.95, -5.5), (-6.0, 8.6, -5.5)]
    spine_fend_l = [(5.8, 8.75, -5.5), (6.55, 8.65, -3.5), (6.55, 8.65, 1.5), (6.55, 8.75, 5.85)]
    spine_core = [(6.55, 8.75, 5.85), (5.5, 8.75, 5.85), (0.0, 8.80, 5.85), (-5.5, 8.75, 5.85), (-6.55, 8.75, 5.85)]
    spine_dash = [(7.1, 8.45, -7.5), (6.0, 8.45, -7.5), (3.7, 8.45, -7.5), (0.0, 8.45, -7.5), (-4.4, 8.45, -7.5), (-6.2, 8.3, -7.5)]
    spine_apillar_l = [(7.2, 8.5, -7.5), (7.25, 10.1, -7.0), (7.05, 12.4, -8.55), (6.6, 14.9, -10.55), (6.5, 14.95, -14.8), (0.0, 14.92, -14.8)]
    spine_frame_l = [(5.8, 8.5, -5.5), (5.8, 4.2, -5.5), (4.12, 3.45, -7.2), (4.12, 3.45, -12.0), (4.12, 3.45, rear_z + 9.0), (3.86, 3.6, rear_z + 6.4), (3.86, 5.2, rear_z + 1.0), (3.86, 5.2, rear_z - 1.5), (3.86, 4.5, bed_r + 1.0)]
    spine_rear_x = [(3.86, 4.5, bed_r + 1.0), (7.6, 4.5, bed_r + 1.0), (7.6, 7.2, bed_r + 0.4)]
    spine_rear_xr = [(3.86, 4.5, bed_r + 1.0), (-7.6, 4.5, bed_r + 1.0), (-7.6, 7.2, bed_r + 0.4)]
    spine_sill_l = [(7.15, 8.3, -7.5), (7.25, 4.7, -7.3), (7.25, 4.7, cab_r + 1.6)]
    spine_sill_r = [(-6.2, 8.2, -7.5), (-7.25, 4.7, -7.3), (-7.25, 4.7, cab_r + 1.6)]

    # ---- Black corrugated automotive split-loom trunks (`_loom_` auto-fades in Wiring mode!) ----
    lf = sc.part('wire_loom_forward')
    lf.tube(spine_fend_l, 0.11, m_loom, segs=10)
    lf.tube(spine_core, 0.10, m_loom, segs=10)
    lf.tube([(-6.55, 8.75, 5.85), (-6.55, 8.3, 3.0), (-6.55, 8.4, -2.0), (-6.0, 8.6, -5.5)], 0.095, m_loom, segs=10)
    # Drops to headlights, horns & grounds
    for sx in (1, -1):
        lf.tube([(sx * 6.55, 8.75, 5.85), (sx * 6.55, 8.0, 6.4)], 0.075, m_loom, segs=8)
        lf.tube([(sx * 5.5, 8.75, 5.85), (sx * 5.5, 7.4, 6.2)], 0.065, m_loom, segs=8)

    lfw = sc.part('wire_loom_firewall')
    lfw.tube(spine_fw, 0.12, m_loom, segs=10)
    lfw.tube([(6.4, 8.95, -5.5), (6.5, 8.5, -3.5)], 0.09, m_loom, segs=8)
    lfw.tube([(5.8, 8.95, -5.5), (5.25, 7.8, -2.4)], 0.08, m_loom, segs=8)
    lfw.tube([(-5.6, 8.75, -5.5), (-5.6, 7.6, -4.9)], 0.08, m_loom, segs=8)
    # Molded rubber firewall grommets & harness clips
    lfw.cyl((5.8, 8.65, -6.05), (5.8, 8.65, -5.55), 0.32, 0.28, m['tire'], segs=14)
    lfw.cyl((-5.9, 8.45, -6.05), (-5.9, 8.45, -5.55), 0.30, 0.26, m['tire'], segs=14)
    for cx in (-4.5, -1.5, 1.5, 4.2):
        lfw.cyl((cx, 8.95, -5.55), (cx, 8.95, -5.45), 0.15, 0.15, m_clip, segs=8)

    leng = sc.part('wire_loom_engine')
    leng.tube([(-5.8, 8.5, -5.5), (-3.5, 8.4, -4.5), (-0.8, 8.4, -3.7), (0.0, 8.4, -0.8)], 0.10, m_loom, segs=10)
    leng.tube([(-3.5, 8.4, -4.5), (-3.0, 8.1, 1.6)], 0.085, m_loom, segs=8)
    leng.tube([(-3.5, 8.4, -4.5), (-2.2, 5.6, -5.2), (-1.45, 5.0, -7.5)], 0.09, m_loom, segs=8)
    leng.tube([(-2.2, 5.6, -5.2), (-2.45, 4.9, -2.5)], 0.08, m_loom, segs=8)

    ldash = sc.part('wire_loom_dash')
    ldash.tube(spine_dash, 0.135, m_loom, segs=12)
    ldash.tube([(3.7, 8.45, -7.5), (3.7, 7.9, -8.4), (3.7, 9.3, -11.0)], 0.09, m_loom, segs=8)
    ldash.tube([(3.7, 8.45, -7.5), (3.7, 9.4, -9.2)], 0.085, m_loom, segs=8)
    ldash.tube([(0.0, 8.45, -7.5), (0.0, 8.7, -8.4)], 0.09, m_loom, segs=8)
    ldash.tube([(-4.4, 8.45, -7.5), (-4.6, 8.4, -8.0)], 0.09, m_loom, segs=8)
    ldash.tube([(-6.2, 8.3, -7.5), (-6.0, 7.4, -7.2)], 0.10, m_loom, segs=8)
    for cx in (-5.0, -2.2, 0.8, 2.8, 5.2):
        ldash.cyl((cx, 8.45, -7.55), (cx, 8.45, -7.45), 0.16, 0.16, m_clip, segs=8)

    lcab = sc.part('wire_loom_cab_body')
    lcab.tube(spine_apillar_l, 0.075, m_loom, segs=8)
    lcab.tube([(6.6, 14.9, -10.55), (5.65, 14.88, -10.45), (0.0, 14.88, -10.35), (-5.65, 14.88, -10.45)], 0.068, m_loom, segs=8)
    lcab.tube(spine_sill_l, 0.085, m_loom, segs=8)
    lcab.tube(spine_sill_r, 0.085, m_loom, segs=8)
    for sx in (1, -1):
        lcab.tube([(sx * 7.25, 6.7, -7.3), (sx * 7.9, 6.7, -6.5), (sx * 7.9, 6.2, -10.2)], 0.07, m_loom, segs=8)
    rspk_z = -20.95 if variant == 'ext' else cab_r + 1.4
    rspk_y = 11.05 if variant == 'ext' else 8.8
    for sx in (1, -1):
        lcab.tube([(sx * 7.25, 4.7, cab_r + 1.6), (sx * 7.15, rspk_y, rspk_z)], 0.065, m_loom, segs=8)

    lrear = sc.part('wire_loom_chassis_rear')
    lrear.tube(spine_frame_l, 0.105, m_loom, segs=10)
    lrear.tube(spine_rear_x, 0.08, m_loom, segs=8)
    lrear.tube(spine_rear_xr, 0.08, m_loom, segs=8)
    lrear.tube([(4.12, 3.45, rear_z + 9.0), (2.2, 5.2, rear_z + 9.0)], 0.075, m_loom, segs=8)
    for cz in (-9.0, -16.0, -24.0, rear_z + 5.0):
        lrear.cyl((4.12, 3.45, cz), (4.12, 3.45, cz + 0.12), 0.13, 0.13, m_clip, segs=8)

    # ---- Slim, parallel-offset color-coded wires INSIDE every loom (r_w = 0.028!) ----
    r_w = 0.028

    # 1. Power distribution & fusible links (Fig. 43 — alternator verified on DRIVER side +X!)
    w = sc.part('wire_bat_to_alt')
    w.tube([(-4.65, 7.55, 2.7), (-5.8, 8.5, 2.7), (-5.8, 8.75, 5.82), (2.45, 8.75, 5.82), (2.45, 8.3, 1.5)], 0.044, m['red'], segs=8)

    w = sc.part('wire_alt_to_jb')
    w.tube([(2.45, 8.2, 1.5), (3.6, 8.6, -4.6), (5.8, 8.98, -5.45), (6.45, 8.92, -5.45), (6.5, 8.5, -3.5)], 0.040, m['blue'], segs=8)

    w = sc.part('wire_bat_to_starter')
    w.tube([(-4.65, 7.55, 2.7), (-4.2, 6.8, 1.8), (-3.2, 5.1, -1.2), (-2.45, 4.9, -2.1)], 0.055, w_blk, segs=8)

    w = sc.part('wire_jb_to_fuse')
    w.tube([(6.5, 8.5, -3.5), (6.4, 8.92, -5.5), (5.8, 8.70, -5.5), (5.8, 8.52, -7.45), (7.1, 8.48, -7.48), (7.2, 8.4, -8.5)], 0.036, m['red'], segs=8)

    w = sc.part('wire_jb_to_ign')
    w.tube([(6.5, 8.44, -3.5), (6.36, 8.86, -5.5), (5.76, 8.64, -5.5), (5.76, 8.42, -7.52), (3.7, 8.42, -7.52), (3.7, 7.9, -8.4)], 0.034, m['red'], segs=8)

    # 2. Starting & charging (Figs. 54-55)
    w = sc.part('wire_start_pnp')
    w.tube([(3.7, 7.9, -8.4), (3.7, 8.40, -7.55), (5.75, 8.40, -7.55), (5.75, 8.60, -5.5), (-3.5, 8.42, -4.5), (-2.2, 5.6, -5.2), (-1.45, 5.0, -7.0)], r_w, m['yellow'], segs=6)
    w.tube([(-1.45, 5.0, -7.0), (-2.2, 5.55, -5.2), (-2.45, 4.9, -2.5)], r_w, w_ppl, segs=6)

    w = sc.part('wire_charge_lamp')
    w.tube([(7.1, 8.52, -7.5), (3.7, 8.52, -7.5), (3.7, 9.4, -9.2)], r_w, w_pnk, segs=6)
    w.tube([(3.7, 9.35, -9.2), (3.7, 8.54, -7.46), (5.8, 8.54, -7.46), (5.8, 8.95, -5.45), (3.6, 8.95, -5.45), (2.45, 8.25, 1.5)], r_w, w_brn, segs=6)

    # 3. Horn circuit (Fig. 38)
    w = sc.part('wire_horn_feed')
    w.tube(offset_pts(spine_dash, 0.0, 0.04, 0.04)[:-1] + [(-4.8, 8.3, -7.8)], r_w, w_org, segs=6)

    w = sc.part('wire_horn_trigger')
    w.tube([(-4.8, 8.25, -7.9), (-6.1, 8.25, -8.2), (-6.1, 8.38, -7.54), (3.7, 8.38, -7.54), (3.7, 7.8, -8.4), (3.7, 9.5, -11.5)], r_w, w_blk, segs=6)

    w = sc.part('wire_horn_out')
    w.tube([(-4.8, 8.4, -7.9), (-6.1, 8.4, -8.2), (-6.1, 8.48, -7.46), (5.8, 8.48, -7.46), (5.8, 8.75, -5.5)]
           + offset_pts(spine_fend_l[1:], -0.04, -0.02, 0.0)
           + [(5.5, 8.73, 5.85), (5.5, 7.4, 6.2)], r_w, w_grn, segs=6)
    w.tube([(5.5, 8.73, 5.85), (-5.5, 8.73, 5.85), (-5.5, 7.4, 6.2)], r_w, w_grn, segs=6)

    # 4. Headlights & DRL (Figs. 35-37)
    w = sc.part('wire_headlights')
    w.tube([(6.1, 9.2, -9.2), (6.0, 8.54, -7.5), (5.8, 8.78, -5.5)]
           + offset_pts(spine_fend_l[1:], 0.04, 0.03, 0.0)
           + [(6.55, 8.0, 6.4)], r_w, w_tan, segs=6)
    w.tube([(6.55, 8.78, 5.85), (-6.55, 8.78, 5.85), (-6.55, 8.0, 6.4)], r_w, w_lgn, segs=6)

    # 5. Turn signals (Fig. 30) & Wipers (Fig. 64)
    w = sc.part('wire_turn_flash')
    w.tube([(7.1, 8.38, -7.55), (0.3, 8.38, -7.55), (0.3, 7.6, -7.9)], r_w, w_pnk, segs=6)
    w.tube([(0.3, 7.6, -7.9), (0.3, 8.36, -7.46), (3.7, 8.36, -7.46), (3.7, 7.8, -8.4), (4.1, 9.4, -11.0)], r_w, w_ppl, segs=6)

    w = sc.part('wire_wiper_feed')
    w.tube([(7.1, 8.35, -7.52), (3.7, 8.35, -7.52), (4.1, 9.3, -10.9)], r_w, m['yellow'], segs=6)
    w.tube([(3.7, 8.50, -7.45), (5.8, 8.50, -7.45), (5.8, 9.0, -5.5), (1.3, 9.0, -5.5), (1.3, 9.2, -5.3)], r_w, w_ppl, segs=6)

    # 6. Courtesy / Dome, Sun Visor Vanity Mirrors & Inside Rearview Mirror (Mitchell Fig. 41!)
    w = sc.part('wire_dome_power')
    w.tube(offset_pts(spine_apillar_l, 0.02, 0.02, 0.0), r_w, w_org, segs=6)
    w.tube(offset_pts(spine_apillar_l, -0.02, -0.02, 0.0), r_w, w_wht, segs=6)

    # Left & Right Sun Visor Vanity Mirror wires (Pin A ORG Fuse 2 + Pin B BLK shared ground -> G112)
    spine_visor = [(7.2, 8.5, -7.5), (7.25, 10.1, -7.0), (7.05, 12.4, -8.55), (6.6, 14.9, -10.55), (5.65, 14.88, -10.45), (-5.65, 14.88, -10.45)]
    w = sc.part('wire_sun_visor')
    w.tube(offset_pts(spine_visor, 0.0, 0.02, 0.02) + [(-5.65, 14.48, -10.45)], r_w, w_org, segs=6)
    w.tube([(5.65, 14.90, -10.43), (5.65, 14.48, -10.45)], r_w, w_org, segs=6)
    w.tube(offset_pts(spine_visor, 0.0, -0.02, -0.02) + [(-5.65, 14.48, -10.47)], r_w, w_blk, segs=6)
    w.tube([(5.65, 14.86, -10.47), (5.65, 14.48, -10.47)], r_w, w_blk, segs=6)

    # Inside Rearview Mirror wires (Pin C ORG Fuse 2, Pin D YEL Fuse 11 auto-dim, Pin A WHT courtesy, Pin B BLK ground)
    spine_rvm = [(7.2, 8.5, -7.5), (7.25, 10.1, -7.0), (7.05, 12.4, -8.55), (6.6, 14.9, -10.55), (0.0, 14.88, -10.35), (0.0, 14.0, -10.2)]
    w = sc.part('wire_rearview_mirror')
    w.tube(offset_pts(spine_rvm, 0.02, 0.02, 0.0), r_w, m['yellow'], segs=6)
    w.tube(offset_pts(spine_rvm, -0.02, 0.02, 0.0), r_w, w_org, segs=6)
    w.tube(offset_pts(spine_rvm, 0.02, -0.02, 0.0), r_w, w_wht, segs=6)
    w.tube(offset_pts(spine_rvm, -0.02, -0.02, 0.0), r_w, w_blk, segs=6)

    # 7. Red BRAKE warning lamp (Fig. 39) & 4WAL ABS (Fig. 11)
    w = sc.part('wire_brake_warn')
    w.tube([(3.7, 9.4, -9.3), (3.7, 8.50, -7.52), (6.6, 8.50, -7.52), (6.6, 9.4, -8.4)], r_w, w_tan, segs=6)
    w.tube([(6.6, 9.4, -8.4), (7.1, 8.45, -7.52), (6.5, 6.5, -8.1)], r_w, w_tan, segs=6)
    w.tube([(6.6, 9.4, -8.4), (5.8, 8.8, -5.5), (5.25, 7.8, -2.4), (3.5, 8.1, -3.7)], r_w, w_tan, segs=6)

    w = sc.part('wire_abs_sensors')
    w.tube([(5.25, 7.8, -2.4), (6.5, 8.6, -2.4), (6.5, 8.6, 0.35), (5.65, 3.8, 0.35)], r_w, w_brn, segs=6)
    w.tube([(5.25, 7.8, -2.4), (5.8, 8.92, -5.45), (-6.0, 8.6, -5.45), (-6.5, 8.4, 0.35), (-5.65, 3.8, 0.35)], r_w, w_lgn, segs=6)

    # 8. HVAC Blower Motor, Resistor & A/C Clutch (Figs. 5 & 7 — A/C verified on PASSENGER side -X!)
    w = sc.part('wire_hvac_blower')
    w.tube([(7.1, 8.42, -7.45), (0.0, 8.42, -7.45), (-5.8, 8.42, -7.45), (-5.9, 8.5, -5.5), (-5.6, 7.6, -4.9)], r_w, w_org, segs=6)
    if variant == 'ext':
        w.tube([(-5.6, 7.6, -4.9), (-4.15, 8.85, -4.55), (-3.5, 8.4, -2.5), (-2.45, 8.25, 1.6)], r_w, w_lgn, segs=6)
    else:
        w.tube([(-5.6, 7.6, -4.9), (-4.0, 8.5, -5.2), (-3.5, 8.4, -4.5), (-2.45, 8.1, 1.5)], r_w, w_lgn, segs=6)

    # 9. SIR Driver Airbag & DERM Yellow Conduit (Fig. 56)
    w = sc.part('wire_sir_airbag')
    w.tube([(0.0, 4.9, -12.7), (0.0, 4.8, -8.0), (3.7, 7.25, -7.45), (3.7, 7.9, -8.4), (3.7, 9.4, -11.4)], 0.042, m['yellow'], segs=8)

    # 10. Instrument Cluster & Dash Illumination (Figs. 40 & 42)
    w = sc.part('wire_cluster_illum')
    w.tube([(6.1, 9.2, -9.2), (6.1, 8.56, -7.52), (3.7, 8.56, -7.52), (3.7, 9.45, -9.3)], r_w, w_gry, segs=6)
    w.tube([(3.7, 8.56, -7.52), (0.0, 8.56, -7.52), (0.0, 8.75, -8.5)], r_w, w_gry, segs=6)

    # 11. 4.3L VIN Z TBI Fuel, Spark & PCM (Figs. 26-27)
    w = sc.part('wire_fuel_pump')
    w.tube([(7.1, 8.38, -7.48), (-4.4, 8.38, -7.48), (-4.2, 9.1, -7.9)], r_w, w_org, segs=6)
    w.tube([(-4.2, 9.1, -7.9), (-6.0, 8.3, -7.5), (-5.8, 7.6, -7.2)], r_w, w_grn, segs=6)
    w.tube([(-4.2, 9.0, -7.9), (-4.2, 8.46, -7.5), (5.8, 8.46, -7.5)]
           + offset_pts(spine_frame_l[:5], 0.04, 0.02, 0.0)
           + [(4.16, 3.47, rear_z + 9.0), (2.2, 5.2, rear_z + 9.0)], r_w, w_gry, segs=6)

    w = sc.part('wire_tbi_pcm')
    w.tube([(-5.8, 7.4, -7.2), (-5.9, 8.45, -5.5), (-3.5, 8.42, -4.5), (-0.8, 8.42, -3.7), (0.0, 8.45, -0.5)], r_w, m['red'], segs=6)
    w.tube([(-5.8, 7.5, -7.2), (-5.9, 8.50, -5.5), (-3.5, 8.48, -4.5), (0.0, 8.52, -3.65)], r_w, w_ppl, segs=6)

    # 12. 4L60-E Transmission (Fig. 61)
    w = sc.part('wire_trans_4l60e')
    w.tube([(7.1, 8.36, -7.48), (-6.0, 8.36, -7.48), (-5.8, 7.3, -7.2), (-5.9, 8.40, -5.5), (-3.5, 8.36, -4.5), (-2.2, 5.6, -5.2), (-1.45, 5.0, -7.5)], r_w, w_pnk, segs=6)

    # 13. ALDL 16-pin DLC (A217)
    w = sc.part('wire_aldl_data')
    w.tube([(7.1, 8.34, -7.54), (5.3, 8.34, -7.54), (5.3, 6.7, -9.2)], r_w, w_org, segs=6)
    w.tube([(5.3, 6.7, -9.2), (5.3, 8.34, -7.50), (-6.0, 8.34, -7.50), (-5.8, 7.3, -7.2)], r_w, w_tan, segs=6)

    # 14. Radio & 6-Speaker Audio (Fig. 53 + Kenwood)
    w = sc.part('wire_radio_power')
    w.tube([(7.1, 8.46, -7.56), (0.0, 8.46, -7.56), (0.0, 8.7, -8.4)], r_w, m['yellow'], segs=6)

    w = sc.part('wire_audio_front')
    w.tube([(0.0, 8.65, -8.4), (0.0, 8.40, -7.58), (7.2, 8.40, -7.58), (7.25, 6.7, -7.3), (7.9, 6.7, -6.5), (7.9, 6.2, -10.2)], r_w, w_gry, segs=6)
    w.tube([(0.0, 8.65, -8.4), (0.0, 8.40, -7.58), (-6.2, 8.40, -7.58), (-7.25, 6.7, -7.3), (-7.9, 6.7, -6.5), (-7.9, 6.2, -10.2)], r_w, w_grn, segs=6)
    if variant == 'ext':
        # Dash corner speakers are an add-on, so their wires are a part of their own
        w = sc.part('wire_audio_dash')
        w.tube([(0.0, 8.52, -7.55), (6.1, 8.52, -7.55), (6.1, 10.3, -7.6)], r_w, w_tan, segs=6)
        w.tube([(0.0, 8.52, -7.55), (-6.1, 8.52, -7.55), (-6.1, 10.3, -7.6)], r_w, w_lgn, segs=6)

    # Dedicated rear speaker wires (Mitchell Fig. 53: LH YEL/BRN, RH LT BLU/DK BLU)
    w = sc.part('wire_audio_rear')
    w.tube([(0.0, 8.60, -8.4), (0.0, 8.38, -7.58), (7.2, 8.38, -7.58)] + offset_pts(spine_sill_l[1:], -0.02, 0.02, 0.0) + [(7.15, rspk_y, rspk_z)], r_w, m['yellow'], segs=6)
    w.tube([(0.0, 8.56, -8.4), (0.0, 8.34, -7.58), (7.2, 8.34, -7.58)] + offset_pts(spine_sill_l[1:], 0.02, -0.02, 0.0) + [(7.18, rspk_y, rspk_z)], r_w, w_brn, segs=6)
    w.tube([(0.0, 8.60, -8.4), (0.0, 8.38, -7.58), (-6.2, 8.38, -7.58)] + offset_pts(spine_sill_r[1:], 0.02, 0.02, 0.0) + [(-7.15, rspk_y, rspk_z)], r_w, m['blue'], segs=6)
    w.tube([(0.0, 8.56, -8.4), (0.0, 8.34, -7.58), (-6.2, 8.34, -7.58)] + offset_pts(spine_sill_r[1:], -0.02, -0.02, 0.0) + [(-7.18, rspk_y, rspk_z)], r_w, w_wht, segs=6)

    # 15. Master Ground Bus (G117, G114, G119, G108/G109)
    w = sc.part('wire_ground_bus')
    w.tube([(7.1, 8.32, -7.50), (5.8, 8.32, -7.50), (5.8, 8.90, -5.5), (-2.0, 8.90, -5.5), (-2.0, 7.3, -3.9)], r_w * 1.15, w_blk, segs=6)
    w.tube([(-5.8, 7.2, -7.2), (-5.9, 8.55, -5.5), (-2.0, 8.90, -5.5)], r_w, w_blk, segs=6)
    w.tube([(2.0, 8.90, -5.5), (2.0, 7.3, -3.9)], r_w, w_blk, segs=6)
    w.tube([(5.5, 7.4, 6.2), (6.1, 8.2, 6.0)], r_w, w_blk, segs=6)
    w.tube([(-5.5, 7.4, 6.2), (-6.1, 8.2, 6.0)], r_w, w_blk, segs=6)

    # 16. Rear Frame Rail Lighting & G402 Harness (orthogonal inside frame + rear crossmember!)
    w = sc.part('wire_rear_frame')
    w.tube(offset_pts(spine_frame_l, -0.03, -0.02, 0.0) + offset_pts(spine_rear_x[1:], 0.0, 0.02, 0.0), r_w, w_brn, segs=6)
    w.tube(offset_pts(spine_rear_xr, 0.0, -0.02, 0.0), r_w, w_grn, segs=6)

    sc.warp = None
    for p in sc.parts:
        p.warp = None
    bodywork.wiring(sc, m)
    sc.export_glb(out_path)


def build_truck(variant, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    base_glb = os.path.join(out_dir, 'base.glb')
    body_glb = os.path.join(out_dir, 'body.glb')
    wiring_glb = os.path.join(out_dir, 'wiring.glb')
    build_base(variant, base_glb)
    build_body(variant, body_glb)
    build_wiring(variant, wiring_glb)
    return base_glb, body_glb, wiring_glb
