"""Offline walk test for abg_safehouse (no game needed).

A 1.80 m dummy (cylinder, radius 0.30 m) is moved along the full route in 5 cm
steps against the exported collision files. At every step it checks:
  - there is a floor under the feet and the step up/down is small,
  - nothing (our walls OR vanilla terrain) intersects the body.
It runs twice: with the ORIGINAL vanilla terrain file and with the CUT one, so
the effect of the terrain hole is visible.

    blender -b --python verify_walk.py -- <stream dir> <original cs4_07_0.ybn> [more vanilla ybn ...]
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import layout as L  # noqa: E402
from szio.gta5 import AssetBoundGeometry, BoundPrimitiveType, try_load_asset  # noqa: E402

# STEP_UP: obstacles lower than this above the feet count as a step, not a wall (same limit as the floor step check)
RADIUS, HEIGHT, STEP_UP, STEP = 0.30, 1.80, 0.45, 0.05
INFO = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "build_info.json")))
FLOOR_Z = INFO["floor_z"]


def tris_of(path, world):
    a = try_load_asset(path)
    out = []
    for k in a.children:
        if not isinstance(k, AssetBoundGeometry):
            continue
        V = np.array([tuple(v.co) for v in k.geometry_vertices], dtype=np.float64)
        if world:
            c, s = np.cos(np.radians(L.HEADING_DEG)), np.sin(np.radians(L.HEADING_DEG))
            d = V - np.array([L.WORLD_X, L.WORLD_Y, FLOOR_Z])
            V = np.stack([c * d[:, 0] + s * d[:, 1], -s * d[:, 0] + c * d[:, 1], d[:, 2]], 1)
        T = np.array([pr.vertices for pr in k.geometry_primitives if pr.primitive_type == BoundPrimitiveType.TRIANGLE], dtype=int)
        if len(T):
            P = V[T]
            if world:
                m = (np.abs(P[:, :, 0]).min(1) < 25) & (np.abs(P[:, :, 1]).min(1) < 25)
                P = P[m]
            out.append(P)
    return np.concatenate(out) if out else np.zeros((0, 3, 3))


def clip_z(poly, z, keep_less):
    out = []
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        ina = a[2] <= z if keep_less else a[2] >= z
        inb = b[2] <= z if keep_less else b[2] >= z
        if ina:
            out.append(a)
        if ina != inb:
            out.append(a + (z - a[2]) / (b[2] - a[2]) * (b - a))
    return out


def dist2d(poly, p):
    pts = np.array([q[:2] for q in poly])
    n = len(pts)
    inside = True
    sign = 0
    best = 1e9
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        e = b - a
        w = p - a
        cr = e[0] * w[1] - e[1] * w[0]
        if abs(cr) > 1e-12:
            sg = 1 if cr > 0 else -1
            if sign == 0:
                sign = sg
            elif sg != sign:
                inside = False
        l2 = float(e @ e)
        t = 0.0 if l2 < 1e-12 else min(1.0, max(0.0, float(w @ e) / l2))
        best = min(best, float(np.linalg.norm(p - (a + t * e))))
    return 0.0 if inside and n >= 3 else best


class World:
    def __init__(self, tris):
        self.T = tris
        self.lo = tris.min(1)
        self.hi = tris.max(1)

    def near(self, x, y, r):
        m = (self.hi[:, 0] > x - r) & (self.lo[:, 0] < x + r) & (self.hi[:, 1] > y - r) & (self.lo[:, 1] < y + r)
        return self.T[m]

    def ground(self, x, y, z_from):
        best = None
        for t in self.near(x, y, 0.01):
            v0, v1 = t[1, :2] - t[0, :2], t[2, :2] - t[0, :2]
            den = v0[0] * v1[1] - v0[1] * v1[0]
            if abs(den) < 1e-12:
                continue
            px, py = x - t[0, 0], y - t[0, 1]
            u = (px * v1[1] - py * v1[0]) / den
            v = (v0[0] * py - v0[1] * px) / den
            if u < -1e-9 or v < -1e-9 or u + v > 1 + 1e-9:
                continue
            z = t[0, 2] + u * (t[1, 2] - t[0, 2]) + v * (t[2, 2] - t[0, 2])
            if z <= z_from and (best is None or z > best):
                best = z
        return best

    def blocked(self, x, y, feet):
        z0, z1 = feet + STEP_UP, feet + HEIGHT
        hits = []
        for t in self.near(x, y, RADIUS):
            if t[:, 2].max() < z0 or t[:, 2].min() > z1:
                continue
            poly = clip_z(clip_z(list(t), z0, False), z1, True)
            if len(poly) < 2:
                continue
            if dist2d(poly, np.array([x, y])) < RADIUS:
                hits.append((float(t[:, 2].min()), float(t[:, 2].max())))
        return hits


def route():
    lx = (L.LAND_X0 + L.LAND_X1) / 2
    sy = (L.OPEN_Y0 + L.OPEN_Y1) / 2
    dx = (L.SDOOR_X0 + L.SDOOR_X1) / 2
    m = 0.35
    pts = [
        ("street side", (-4.0, -6.5)), ("front door", (-4.0, -3.9)), ("living room", (-4.0, -1.0)),
        ("bedroom door", (1.2, -1.0)), ("bedroom", (4.75, -1.0)), ("foot of bed", (4.75, sy)),
        ("stair top", (L.STAIR_TOP_X, sy)), ("stair bottom", (L.STAIR_BOT_X, sy)), ("landing", (lx, sy)),
        ("landing NW", (L.LAND_X0 + m, L.LAND_Y1 - m)), ("landing SW", (L.LAND_X0 + m, L.LAND_Y0 + m)),
        ("secret door", (dx, L.LAND_Y0 + m)), ("inside room", (dx, L.ROOM_Y1 - m)),
        # a loop through the furnished room: door -> east aisle -> south aisle -> desk side -> back
        ("room north", (dx, -0.5)), ("east aisle N", (0.3, -0.5)), ("east aisle S", (0.3, -3.1)),
        ("south aisle", (-3.2, -3.0)), ("desk side", (-3.2, -0.9)), ("room north", (dx, -0.5)),
        ("inside room", (dx, L.ROOM_Y1 - m)), ("secret door", (dx, L.LAND_Y0 + m)), ("landing", (lx, sy)),
        ("stair bottom", (L.STAIR_BOT_X, sy)), ("stair top", (L.STAIR_TOP_X, sy)), ("foot of bed", (4.75, sy)),
        ("bedroom", (4.75, -1.0)), ("bedroom door", (1.2, -1.0)), ("living room", (-4.0, -1.0)),
        ("front door", (-4.0, -3.9)), ("street side", (-4.0, -6.5)),
    ]
    return pts


def walk(world, label):
    pts = route()
    x, y = pts[0][1]
    feet = world.ground(x, y, 5.0)
    problems, nsteps, min_head = [], 0, 9.0
    for (name, (tx, ty)) in pts[1:]:
        d = np.hypot(tx - x, ty - y)
        n = max(1, int(np.ceil(d / STEP)))
        sx, sy = x, y
        for i in range(1, n + 1):
            x, y = sx + (tx - sx) * i / n, sy + (ty - sy) * i / n
            g = world.ground(x, y, feet + 0.5)
            nsteps += 1
            if g is None or abs(g - feet) > 0.45:
                problems.append(("NO FLOOR / BIG STEP", name, round(x, 2), round(y, 2), None if g is None else round(g - feet, 2)))
                if g is None:
                    continue
            feet = g
            hits = world.blocked(x, y, feet)
            if hits:
                problems.append(("BLOCKED", name, round(x, 2), round(y, 2), round(feet, 2), [(round(a - feet, 2), round(b - feet, 2)) for a, b in hits][:3]))
            # free height above the head (to the first surface above)
            up = [t for t in world.near(x, y, 0.01)]
            top = None
            for t in up:
                v0, v1 = t[1, :2] - t[0, :2], t[2, :2] - t[0, :2]
                den = v0[0] * v1[1] - v0[1] * v1[0]
                if abs(den) < 1e-12:
                    continue
                px, py = x - t[0, 0], y - t[0, 1]
                u = (px * v1[1] - py * v1[0]) / den
                v = (v0[0] * py - v0[1] * px) / den
                if u < 0 or v < 0 or u + v > 1:
                    continue
                z = t[0, 2] + u * (t[1, 2] - t[0, 2]) + v * (t[2, 2] - t[0, 2])
                if z > feet + 0.5 and (top is None or z < top):
                    top = z
            if top is not None:
                min_head = min(min_head, top - feet)
    print(f"WALK [{label}] steps={nsteps} problems={len(problems)} lowest_ceiling_above_feet={min_head:.2f} m")
    seen = set()
    for p in problems:
        key = (p[0], p[1])
        if key in seen:
            continue
        seen.add(key)
        print("   ", p)
    return len(problems)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    stream, vanilla = argv[0], argv[1:]
    mine = tris_of(os.path.join(stream, "abg_safehouse.ybn"), world=False)
    others = [tris_of(v, world=True) for v in vanilla[1:]]
    orig = tris_of(vanilla[0], world=True)
    cut = tris_of(os.path.join(stream, L.VANILLA_YBN + ".ybn"), world=True)
    print(f"TRIS mine={len(mine)} terrain_orig_near={len(orig)} terrain_cut_near={len(cut)} other_near={sum(len(o) for o in others)}")
    a = walk(World(np.concatenate([mine, orig] + others)), "ORIGINAL terrain")
    b = walk(World(np.concatenate([mine, cut] + others)), "CUT terrain")
    print("RESULT", "PASS" if (b == 0 and a > 0) else "CHECK", f"original={a} cut={b}")


main()
