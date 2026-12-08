"""The whole safehouse, modelled with mk.py in house-local metres (see layout.py).

Groups become drawables:
    ext    exterior shell            (MLO room 0)
    house  house shell               (room 1)        hfurn  house furniture (room 1)
    base   stairwell + landing       (room 2)        vault  secret room     (room 2)
    p_*    moving / swappable props, each in its own local frame
"""
import math

import layout as L
import mats
import mk
from mk import box as B, cyl as C, sphere as S

H = L.CEIL
BF, BC = L.BASE_FLOOR, L.BASE_CEIL
PX = L.PANEL_X
PZ0 = L.PANEL_POS[2]


# ----------------------------------------------------------------------------- small helpers
def wedge(x0, x1, y0, y1, zb0, zb1, zt0, zt1, mat, g):
    v = [(x0, y0, zb0), (x1, y0, zb1), (x1, y1, zb1), (x0, y1, zb0), (x0, y0, zt0), (x1, y0, zt1), (x1, y1, zt1), (x0, y1, zt0)]
    mk.poly(v, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat, g)


def legs4(x0, x1, y0, y1, z0, z1, t, mat, g, inset=0.0):
    for (x, y) in ((x0 + inset, y0 + inset), (x1 - inset - t, y0 + inset), (x0 + inset, y1 - inset - t), (x1 - inset - t, y1 - inset - t)):
        B(x, x + t, y, y + t, z0, z1, mat, g)


def fronts(axis, face, a0, a1, z0, z1, n, mat, g, handle="brass", rows=1, depth=0.02, hz="top"):
    """Row(s) of door / drawer fronts on a cabinet face. axis 'x': fronts run along X, face = y of the front plane and
    they stick out toward -Y if depth > 0 is applied as face-depth..face (use sign of depth for direction)."""
    w = (a1 - a0) / n
    hgt = (z1 - z0) / rows
    for r in range(rows):
        for i in range(n):
            u0, u1 = a0 + i * w + 0.004, a0 + (i + 1) * w - 0.004
            za, zb = z0 + r * hgt + 0.004, z0 + (r + 1) * hgt - 0.004
            um = (u0 + u1) / 2
            zh = zb - 0.07 if hz == "top" else (za + zb) / 2
            d0, d1 = sorted((face, face - depth))
            hd0, hd1 = sorted((face - depth, face - depth - math.copysign(0.022, depth)))
            if axis == "x":
                B(u0, u1, d0, d1, za, zb, mat, g, bevel=0.003)
                if handle:
                    if rows > 1 or hz == "top":
                        B(um - 0.07, um + 0.07, hd0, hd1, zh - 0.006, zh + 0.006, handle, g, bevel=0.003)
                    else:
                        B(u1 - 0.05, u1 - 0.038, hd0, hd1, zh - 0.25, zh + 0.25, handle, g, bevel=0.003)
            else:
                B(d0, d1, u0, u1, za, zb, mat, g, bevel=0.003)
                if handle:
                    if rows > 1 or hz == "top":
                        B(hd0, hd1, um - 0.07, um + 0.07, zh - 0.006, zh + 0.006, handle, g, bevel=0.003)
                    else:
                        B(hd0, hd1, u1 - 0.05, u1 - 0.038, zh - 0.25, zh + 0.25, handle, g, bevel=0.003)


def blade(base, direction, length, width, lift, droop, mat, g):
    """Pointed two-sided leaf from 'base' going out along 'direction' (xy), rising 'lift' then drooping."""
    dx, dy = direction
    n = math.hypot(dx, dy)
    dx, dy = dx / n, dy / n
    px, py = -dy, dx
    bx, by, bz = base
    pts = []
    for t, wf in ((0.0, 0.55), (0.45, 1.0), (0.8, 0.55), (1.0, 0.0)):
        z = bz + lift * math.sin(t * math.pi * 0.6) * 1.2 - droop * t * t
        cx, cy = bx + dx * length * t, by + dy * length * t
        ww = width * wf / 2
        pts.append(((cx + px * ww, cy + py * ww, z), (cx - px * ww, cy - py * ww, z), (cx, cy, z - width * 0.18 * wf)))
    v, f = [], []
    for a, b, c in pts:
        v += [a, c, b]
    for i in range(3):
        o = i * 3
        f += [(o, o + 1, o + 4, o + 3), (o + 1, o + 2, o + 5, o + 4)]
        f += [(o + 3, o + 4, o + 1, o), (o + 4, o + 5, o + 2, o + 1)]
    mk.poly(v, f, mat, g, smooth=70.0)


def agave(x, y, z, r, g, mat="agave", n=14, seed=0):
    for k in range(n):
        a = k * 2.399963 + seed
        ring = k / n
        blade((x, y, z), (math.cos(a), math.sin(a)), r * (1.0 - 0.45 * ring), r * 0.2, r * (0.25 + 0.7 * ring), r * (0.25 - 0.2 * ring), mat, g)


def potplant(x, y, z, g, r=0.2, h=0.38, leaf_r=0.6, n=9, pot="terra", seed=0):
    C(x, y, z, z + h, r * 0.8, pot, g, r2=r, segs=20, bevel=0.01)
    C(x, y, z + h - 0.03, z + h - 0.02, r * 0.9, "blk", g, segs=20)
    for k in range(n):
        a = k * 2.399963 + seed
        blade((x, y, z + h - 0.02), (math.cos(a), math.sin(a)), leaf_r * (0.6 + 0.4 * ((k * 7) % 5) / 4), leaf_r * 0.3,
              leaf_r * (0.9 - 0.05 * k), leaf_r * 0.5, "leaf", g)


def picture(axis, at, u0, u1, z0, z1, mat, g, sign, frame="oak", fw=0.03, uv=((0, 0), (1, 0), (1, 1), (0, 1))):
    """Framed picture on a wall. axis 'x': wall plane is x = at, picture faces +X if sign > 0. u runs along Y (axis 'x') or X (axis 'y')."""
    d = 0.025 * sign
    e = 0.006 * sign
    if axis == "x":
        a0, a1 = sorted((at, at + d))
        for (ya, yb, za, zb) in ((u0 - fw, u1 + fw, z1, z1 + fw), (u0 - fw, u1 + fw, z0 - fw, z0), (u0 - fw, u0, z0, z1), (u1, u1 + fw, z0, z1)):
            B(a0, a1, ya, yb, za, zb, frame, g, bevel=0.004)
        left, right = (u0, u1) if sign > 0 else (u1, u0)       # viewer's left / right as they face the picture
        mk.quadn([(at + e, left, z1), (at + e, right, z1), (at + e, right, z0), (at + e, left, z0)], mat, g, (sign, 0, 0), uv=uv)
    else:
        a0, a1 = sorted((at, at + d))
        for (xa, xb, za, zb) in ((u0 - fw, u1 + fw, z1, z1 + fw), (u0 - fw, u1 + fw, z0 - fw, z0), (u0 - fw, u0, z0, z1), (u1, u1 + fw, z0, z1)):
            B(xa, xb, a0, a1, za, zb, frame, g, bevel=0.004)
        left, right = (u1, u0) if sign > 0 else (u0, u1)
        mk.quadn([(left, at + e, z1), (right, at + e, z1), (right, at + e, z0), (left, at + e, z0)], mat, g, (0, sign, 0), uv=uv)


def curtain(x0, x1, y, z0, z1, g, waves=5, amp=0.035):
    n = waves * 8
    v, f = [], []
    for i in range(n + 1):
        t = i / n
        x = x0 + (x1 - x0) * t
        yy = y + amp * math.sin(t * waves * 2 * math.pi)
        v += [(x, yy, z0), (x, yy, z1)]
    for i in range(n):
        o = i * 2
        f += [(o, o + 2, o + 3, o + 1), (o + 1, o + 3, o + 2, o)]
    mk.poly(v, f, "curtain", g, smooth=80.0)


def rodcurtains(x0, x1, g):
    y = -3.70
    mk.tube([(x0 - 0.32, y, 2.34), (x1 + 0.32, y, 2.34)], 0.012, "metal", g)
    for x in (x0 - 0.2, x1 + 0.2):
        B(x - 0.01, x + 0.01, -3.80, y, 2.33, 2.35, "metal", g)
    curtain(x0 - 0.30, x0 + 0.22, y, 0.04, 2.325, g)
    curtain(x1 - 0.22, x1 + 0.30, y, 0.04, 2.325, g)


def ceiling_light(x, y, g, power=3.2, fall=8.5, shadows=True):
    C(x, y, H - 0.015, H, 0.25, "metal", g, segs=28)
    C(x, y, H - 0.10, H - 0.015, 0.215, "em_soft", g, segs=28, bevel=0.01)
    mk.light(g, (x, y, H - 0.32), (255, 214, 170), power, fall, shadows=shadows)


def chair(x, y, facing, g):
    """Simple dining chair; facing = +1 looks toward +X, -1 toward -X."""
    s = 0.21
    B(x - s, x + s, y - s, y + s, 0.44, 0.475, "oak", g, bevel=0.01)
    for (dx, dy) in ((-s + 0.02, -s + 0.02), (s - 0.02, -s + 0.02), (-s + 0.02, s - 0.02), (s - 0.02, s - 0.02)):
        C(x + dx, y + dy, 0.0, 0.44, 0.014, "metal", g, segs=10)
    bx = x - facing * (s - 0.015)
    for dy in (-s + 0.03, s - 0.03):
        C(bx, y + dy, 0.44, 0.86, 0.014, "metal", g, segs=10)
    B(bx - 0.012, bx + 0.012, y - s + 0.01, y + s - 0.01, 0.66, 0.84, "oak", g, bevel=0.008)
    mk.colbox(x - s, x + s, y - s, y + s, 0, 0.86, 1)


def window(x0, x1):
    g = "ext"
    z0, z1, f, m = L.WIN_Z0, L.WIN_Z1, 0.05, 0.024
    ya, yb = -3.955, -3.895
    B(x0, x0 + f, ya, yb, z0, z1, "metal", g)
    B(x1 - f, x1, ya, yb, z0, z1, "metal", g)
    B(x0 + f, x1 - f, ya, yb, z0, z0 + f, "metal", g)
    B(x0 + f, x1 - f, ya, yb, z1 - f, z1, "metal", g)
    cols, rows = 4, 3
    for i in range(1, cols):
        x = x0 + f + (x1 - x0 - 2 * f) * i / cols
        B(x - m / 2, x + m / 2, ya + 0.006, yb - 0.006, z0 + f, z1 - f, "metal", g)
    for j in range(1, rows):
        z = z0 + f + (z1 - z0 - 2 * f) * j / rows
        B(x0 + f, x1 - f, ya + 0.006, yb - 0.006, z - m / 2, z + m / 2, "metal", g)
    B(x0 + f, x1 - f, -3.928, -3.922, z0 + f, z1 - f, "glass", g)
    B(x0 - 0.07, x1 + 0.07, -4.075, -3.955, z0 - 0.05, z0, "trim", g, bevel=0.008)        # outside sill
    B(x0 - 0.05, x1 + 0.05, -3.895, -3.66, z0 - 0.035, z0, "oak", "house", bevel=0.006)    # inside sill


# ----------------------------------------------------------------------------- exterior
def ext():
    g = "ext"
    holes = [(L.DOOR_X0, L.DOOR_X1, 0, L.DOOR_H), (L.WIN1_X0, L.WIN1_X1, L.WIN_Z0, L.WIN_Z1), (L.WIN2_X0, L.WIN2_X1, L.WIN_Z0, L.WIN_Z1)]
    mk.wall("x", -4.0, 0.1, -6, 6, 0, 2.75, holes, "stucco", g)
    mk.wall("x", 3.9, 0.1, -6, 6, 0, 2.75, [], "stucco", g)
    mk.wall("y", -6.0, 0.1, -3.9, 3.9, 0, 2.75, [], "stucco", g)
    mk.wall("y", 5.9, 0.1, -3.9, 3.9, 0, 2.75, [], "stucco", g)
    # plinth band. Nothing of the exterior shell may sit under the house floor: limbo pieces are drawn in every room
    # and would show inside the basement (seen in game: a filler block appeared as a false ceiling in the secret room).
    for (x0, x1, y0, y1) in ((-6.05, 6.05, -4.05, -3.9), (-6.05, 6.05, 3.9, 4.05), (-6.05, -5.9, -3.9, 3.9), (5.9, 6.05, -3.9, 3.9)):
        B(x0, x1, y0, y1, -0.9, 0.0, "conc", g)

    # roof: soffit slab, hip roof, caps, rafter tails
    ex, ey, zs = 6.5, 4.5, 2.75
    B(-ex, ex, -ey, ey, zs, zs + 0.12, "trim", g)
    zr = zs + 0.12 + ey * math.tan(math.radians(23.0))
    zb = zs + 0.12
    A, Bc, Cc, D = (-ex, -ey, zb), (ex, -ey, zb), (ex, ey, zb), (-ex, ey, zb)
    R1, R2 = (-(ex - ey), 0, zr), (ex - ey, 0, zr)
    mk.poly([A, Bc, R2, R1], [(0, 1, 2, 3)], "shingle", g)
    mk.poly([Cc, D, R1, R2], [(0, 1, 2, 3)], "shingle", g)
    mk.poly([Bc, Cc, R2], [(0, 1, 2)], "shingle", g, uvrot=1)
    mk.poly([D, A, R1], [(0, 1, 2)], "shingle", g, uvrot=1)
    up = (0, 0, 0.03)
    for a, b in ((R1, R2), (R1, A), (R1, D), (R2, Bc), (R2, Cc)):
        mk.tube([tuple(p + q for p, q in zip(a, up)), tuple(p + q for p, q in zip(b, up))], 0.055, "shingle", g, segs=8)
    x = -6.1
    while x <= 6.11:
        B(x - 0.04, x + 0.04, -ey + 0.03, -4.0, zs - 0.11, zs, "walnut", g)
        B(x - 0.04, x + 0.04, 4.0, ey - 0.03, zs - 0.11, zs, "walnut", g)
        x += 0.76
    y = -3.42
    while y <= 3.43:
        B(-ex + 0.03, -6.0, y - 0.04, y + 0.04, zs - 0.11, zs, "walnut", g)
        B(6.0, ex - 0.03, y - 0.04, y + 0.04, zs - 0.11, zs, "walnut", g)
        y += 0.76
    # chimney
    B(-4.5, -3.7, 1.5, 2.3, 3.3, 5.1, "brick", g)
    B(-4.58, -3.62, 1.42, 2.38, 5.1, 5.2, "conc", g, bevel=0.012)
    C(-4.28, 1.9, 5.2, 5.46, 0.085, "terra", g, r2=0.07, segs=16)
    C(-3.92, 1.9, 5.2, 5.46, 0.085, "terra", g, r2=0.07, segs=16)

    window(L.WIN1_X0, L.WIN1_X1)
    window(L.WIN2_X0, L.WIN2_X1)

    # front door surround, steps, mat, lantern
    B(L.DOOR_X0 - 0.09, L.DOOR_X0, -4.035, -4.0, 0, L.DOOR_H + 0.09, "walnut", g, bevel=0.005)
    B(L.DOOR_X1, L.DOOR_X1 + 0.09, -4.035, -4.0, 0, L.DOOR_H + 0.09, "walnut", g, bevel=0.005)
    B(L.DOOR_X0, L.DOOR_X1, -4.035, -4.0, L.DOOR_H, L.DOOR_H + 0.09, "walnut", g, bevel=0.005)
    B(L.DOOR_X0, L.DOOR_X1, -4.0, -3.8, -0.004, 0.006, "metal", g)
    B(L.DOOR_X0 - 0.3, L.DOOR_X1 + 0.3, -4.6, -4.0, -0.9, 0.0, "conc", g, bevel=0.012)
    B(L.DOOR_X0 - 0.3, L.DOOR_X1 + 0.3, -5.2, -4.6, -0.9, -0.2, "conc", g, bevel=0.012)
    B(-4.45, -3.55, -4.52, -4.08, 0.0, 0.014, "jute", g, bevel=0.004)
    lx, lz = -3.22, 1.9
    B(lx - 0.07, lx + 0.07, -4.02, -4.0, lz - 0.17, lz + 0.15, "metal", g, bevel=0.004)
    B(lx - 0.015, lx + 0.015, -4.10, -4.02, lz + 0.08, lz + 0.1, "metal", g)
    B(lx - 0.065, lx + 0.065, -4.19, -4.06, lz + 0.08, lz + 0.1, "metal", g, bevel=0.004)
    B(lx - 0.065, lx + 0.065, -4.19, -4.06, lz - 0.14, lz - 0.125, "metal", g, bevel=0.004)
    for (dx, dy) in ((-0.06, -4.185), (0.05, -4.185), (-0.06, -4.075), (0.05, -4.075)):
        B(lx + dx, lx + dx + 0.01, dy, dy + 0.01, lz - 0.125, lz + 0.08, "metal", g)
    B(lx - 0.045, lx + 0.045, -4.17, -4.08, lz - 0.12, lz + 0.075, "em_warm", g)
    mk.light(g, (lx, -4.45, lz - 0.05), (255, 196, 130), 3.0, 6.5, hours="night")

    # planter with agaves and rocks along the front wall
    px0, px1, py0, py1, pt = -3.0, 5.9, -4.78, -4.05, -0.12
    B(px0, px1, py0, py0 + 0.08, -0.9, pt, "conc", g, bevel=0.008)
    B(px0, px0 + 0.08, py0 + 0.08, py1, -0.9, pt, "conc", g, bevel=0.008)
    B(px1 - 0.08, px1, py0 + 0.08, py1, -0.9, pt, "conc", g, bevel=0.008)
    B(px0 + 0.08, px1 - 0.08, py0 + 0.08, py1, -0.9, pt - 0.07, "gravel", g)
    mk.colbox(px0, px1, py0, py1, -0.9, pt, 0)
    zg = pt - 0.07
    for i, (x, r) in enumerate(((-1.9, 0.42), (1.3, 0.5), (4.1, 0.44))):
        agave(x, -4.41, zg, r, g, seed=i * 1.7)
    for i, (x, y, r) in enumerate(((-2.6, -4.3, 0.14), (-0.9, -4.5, 0.18), (-0.3, -4.3, 0.11), (0.4, -4.45, 0.13), (2.3, -4.35, 0.2),
                                   (2.75, -4.55, 0.1), (3.2, -4.3, 0.12), (5.1, -4.4, 0.17), (5.5, -4.25, 0.1))):
        S(x, y, zg + r * 0.35, r, "rock", g, scale=(1.2, 0.9, 0.62), segs=12, rings=8, noise=0.18, seed=i)
    for (x, y) in ((0.0, -4.55), (3.45, -4.5), (-2.3, -4.55)):
        S(x, y, zg + 0.1, 0.13, "agave", g, scale=(1, 1, 0.85), segs=14, rings=8)
    # meter box + conduit on the west wall, vent on the back wall
    B(-6.09, -6.0, 1.0, 1.36, 1.1, 1.62, "metal", g, bevel=0.01)
    C(-6.09, 1.18, 1.34, 1.35, 0.07, "steel", g, axis="x", rot=None, segs=18)
    mk.tube([(-6.045, 1.18, 1.62), (-6.045, 1.18, 2.63)], 0.018, "metal", g)
    mk.tube([(-6.045, 1.18, 1.1), (-6.045, 1.18, 0.02)], 0.018, "metal", g)
    B(-2.0, -1.6, 4.0, 4.02, 2.2, 2.45, "metal", g, bevel=0.004)
    for i in range(5):
        B(-1.97, -1.63, 4.02, 4.035, 2.23 + i * 0.042, 2.25 + i * 0.042, "metal", g)


# ----------------------------------------------------------------------------- house shell
def house():
    g = "house"
    holes = [(L.DOOR_X0, L.DOOR_X1, 0, L.DOOR_H), (L.WIN1_X0, L.WIN1_X1, L.WIN_Z0, L.WIN_Z1), (L.WIN2_X0, L.WIN2_X1, L.WIN_Z0, L.WIN_Z1)]
    mk.wall("x", -3.9, 0.1, -5.9, 5.9, 0, H, holes, "wall", g)
    mk.wall("x", 3.8, 0.1, -5.9, 5.9, 0, H, [], "wall", g)
    mk.wall("y", -5.9, 0.1, -3.8, 3.8, 0, H, [], "wall", g)
    mk.wall("y", 5.8, 0.1, -3.8, 3.8, 0, H, [], "wall", g)
    mk.wall("y", L.PART_X0, 0.2, -3.8, 3.8, 0, H, [(L.PART_DOOR_Y0, L.PART_DOOR_Y1, 0, 2.1)], "wall", g)
    B(-5.9, 5.9, -3.9, 3.9, H, H + 0.05, "ceil", g)
    s = -L.SLAB
    for r in ((-5.9, L.CHAMFER_X0, -3.9, 3.9), (L.OPEN_X1, 5.9, -3.9, 3.9), (L.CHAMFER_X0, L.OPEN_X1, -3.9, L.OPEN_Y0),
              (L.CHAMFER_X0, L.OPEN_X1, L.OPEN_Y1, 3.9)):
        B(*r, -0.02, 0.0, "floor", g)
        B(*r, s, -0.02, "conc", g)
    B(L.CHAMFER_X0, L.NOTCH_X0, L.OPEN_Y0, L.OPEN_Y1, -0.02, 0.0, "floor", g)
    zc1 = min(L.stair_z(L.NOTCH_X0) + L.HEADROOM, -0.03)
    wedge(L.CHAMFER_X0, L.NOTCH_X0, L.OPEN_Y0, L.OPEN_Y1, s, zc1, -0.02, -0.02, "conc", g)

    # baseboards
    t, hb = 0.012, 0.09

    def bx(x0, x1, y, side):
        B(x0, x1, min(y, y + side * t), max(y, y + side * t), 0, hb, "trim", g)

    def by(y0, y1, x, side):
        B(min(x, x + side * t), max(x, x + side * t), y0, y1, 0, hb, "trim", g)

    bx(-5.8, L.DOOR_X0 - 0.08, -3.8, 1)
    bx(L.DOOR_X1 + 0.08, L.PART_X0, -3.8, 1)
    bx(-1.86, -1.7, 3.8, -1)
    bx(0.9, L.PART_X0, 3.8, -1)
    by(-3.8, 3.14, -5.8, 1)
    by(-3.8, L.PART_DOOR_Y0 - 0.08, L.PART_X0, -1)
    by(L.PART_DOOR_Y1 + 0.08, 3.5, L.PART_X0, -1)
    by(-3.8, L.PART_DOOR_Y0 - 0.08, L.PART_X1, 1)
    bx(L.PART_X1, 5.8, -3.8, 1)
    bx(1.88, 5.8, 3.8, -1)
    by(-0.75, 3.8, 5.8, -1)
    # casings: partition doorway (both faces) and the front door inside
    for x, sgn in ((L.PART_X0, -1), (L.PART_X1, 1)):
        a0, a1 = sorted((x, x + sgn * 0.014))
        B(a0, a1, L.PART_DOOR_Y0 - 0.08, L.PART_DOOR_Y0, 0, 2.18, "oak", g, bevel=0.004)
        B(a0, a1, L.PART_DOOR_Y1, L.PART_DOOR_Y1 + 0.08, 0, 2.18, "oak", g, bevel=0.004)
        B(a0, a1, L.PART_DOOR_Y0, L.PART_DOOR_Y1, 2.1, 2.18, "oak", g, bevel=0.004)
    B(L.DOOR_X0 - 0.08, L.DOOR_X0, -3.8, -3.786, 0, 2.18, "oak", g, bevel=0.004)
    B(L.DOOR_X1, L.DOOR_X1 + 0.08, -3.8, -3.786, 0, 2.18, "oak", g, bevel=0.004)
    B(L.DOOR_X0, L.DOOR_X1, -3.8, -3.786, 2.1, 2.18, "oak", g, bevel=0.004)
    # front door leaf, standing open against the west side
    B(-4.546, -4.5, -3.8, -2.84, 0.01, 2.09, "walnut", g, bevel=0.004)
    for (za, zb) in ((0.2, 0.92), (1.06, 1.94)):
        B(-4.5, -4.488, -3.68, -2.96, za, zb, "walnut", g, bevel=0.006)
        B(-4.558, -4.546, -3.68, -2.96, za, zb, "walnut", g, bevel=0.006)
    for xs in ((-4.5, -4.44), (-4.606, -4.546)):
        B(xs[0], xs[1], -2.95, -2.915, 0.985, 1.02, "brass", g, bevel=0.004)
    B(-4.45, -4.43, -3.06, -2.915, 0.992, 1.012, "brass", g, bevel=0.004)
    B(-4.616, -4.596, -3.06, -2.915, 0.992, 1.012, "brass", g, bevel=0.004)
    mk.colbox(-4.56, -4.49, -3.8, -2.84, 0, 2.1, 1)
    ceiling_light(-2.35, -1.7, g)
    ceiling_light(-2.35, 1.5, g, shadows=False)
    ceiling_light(3.55, -0.9, g)


# ----------------------------------------------------------------------------- house furniture
def hfurn():
    g = "hfurn"
    # ---- kitchen run on the north wall
    kx0, kx1, kf, kb = -5.8, -2.6, 3.2, 3.8
    B(kx0, kx1, kf + 0.06, kb, 0, 0.1, "blk", g)
    B(kx0, kx1, kf + 0.02, kb, 0.1, 0.86, "walnut", g)
    fronts("x", kf + 0.02, kx0, kx1, 0.1, 0.86, 5, "walnut", g)
    sx0, sx1, sy0, sy1 = -4.58, -4.02, 3.3, 3.68
    for (x0, x1, y0, y1) in ((kx0, sx0, kf - 0.04, kb), (sx1, kx1 + 0.02, kf - 0.04, kb), (sx0, sx1, kf - 0.04, sy0), (sx0, sx1, sy1, kb)):
        B(x0, x1, y0, y1, 0.86, 0.9, "stone", g)
    B(sx0, sx1, sy0, sy1, 0.70, 0.71, "steel", g)
    B(sx0 - 0.004, sx0 + 0.006, sy0, sy1, 0.70, 0.9, "steel", g)
    B(sx1 - 0.006, sx1 + 0.004, sy0, sy1, 0.70, 0.9, "steel", g)
    B(sx0, sx1, sy0 - 0.004, sy0 + 0.006, 0.70, 0.9, "steel", g)
    B(sx0, sx1, sy1 - 0.006, sy1 + 0.004, 0.70, 0.9, "steel", g)
    C(-4.3, 3.49, 0.71, 0.713, 0.03, "blk", g, segs=14)
    mk.tube([(-4.3, 3.74, 0.9), (-4.3, 3.74, 1.2), (-4.3, 3.58, 1.22), (-4.3, 3.54, 1.14)], 0.012, "steel", g)
    B(-4.2, -4.16, 3.72, 3.76, 0.9, 0.96, "steel", g, bevel=0.006)
    B(-3.62, -2.9, 3.26, 3.72, 0.9, 0.908, "tvoff", g, bevel=0.003)
    for (x, y, r) in ((-3.44, 3.38, 0.085), (-3.08, 3.38, 0.07), (-3.44, 3.6, 0.07), (-3.08, 3.6, 0.085)):
        C(x, y, 0.908, 0.9095, r, "blk", g, segs=24)
    B(kx0, kx1 + 0.02, 3.79, 3.8, 0.9, 1.5, "ceramic", g)
    B(kx0, kx1, 3.45, kb, 1.5, 2.2, "walnut", g)
    fronts("x", 3.45, kx0, kx1, 1.5, 2.2, 5, "walnut", g, hz="bottom_h")
    B(kx0 + 0.1, kx1 - 0.1, 3.5, 3.53, 1.488, 1.5, "em_warm", g)
    mk.light(g, (-5.0, 3.45, 1.38), (255, 206, 150), 1.2, 2.6)
    mk.light(g, (-3.3, 3.45, 1.38), (255, 206, 150), 1.2, 2.6)
    mk.colbox(kx0, kx1, kf - 0.04, kb, 0, 0.9, 1)
    mk.colbox(kx0, kx1, 3.45, kb, 1.5, 2.2, 1)
    # counter things
    C(-5.45, 3.5, 0.9, 1.1, 0.075, "steel", g, r2=0.06, segs=20, bevel=0.008)                 # kettle
    C(-5.45, 3.5, 1.1, 1.12, 0.03, "blk", g, segs=12)
    B(-5.15, -5.11, 3.5, 3.78, 0.9, 1.22, "oak", g, bevel=0.006, rot=[("x", -9)], pivot=(-5.13, 3.78, 0.9))
    C(-2.85, 3.5, 0.9, 0.97, 0.13, "ceramic", g, r2=0.17, segs=22)
    for i, (dx, dy) in enumerate(((0.0, 0.0), (0.07, 0.04), (-0.06, 0.05), (0.01, -0.07))):
        S(-2.85 + dx, 3.5 + dy, 0.99 + (0.02 if i == 0 else 0), 0.045, "terra", g, segs=12, rings=8)
    potplant(-4.85, 3.62, 0.9, g, r=0.07, h=0.12, leaf_r=0.2, n=7, pot="ceramic")
    # fridge
    B(-2.56, -1.86, 3.14, 3.8, 0, 1.82, "steel", g, bevel=0.012)
    B(-2.565, -1.855, 3.132, 3.142, 0.612, 0.624, "blk", g)
    B(-2.5, -2.47, 3.09, 3.14, 0.75, 1.55, "steel", g, bevel=0.008)
    B(-2.5, -2.47, 3.09, 3.14, 0.2, 0.5, "steel", g, bevel=0.008)
    mk.colbox(-2.56, -1.86, 3.14, 3.8, 0, 1.82, 1)
    # ---- bookshelf
    bx0, bx1, bf, bb = -1.7, 0.9, 3.5, 3.8
    B(bx0, bx0 + 0.03, bf, bb, 0, 2.0, "oak", g)
    B(bx1 - 0.03, bx1, bf, bb, 0, 2.0, "oak", g)
    B(bx0 + 0.85, bx0 + 0.88, bf, bb, 0, 2.0, "oak", g)
    B(bx0 + 1.72, bx0 + 1.75, bf, bb, 0, 2.0, "oak", g)
    B(bx0, bx1, bb - 0.012, bb, 0, 2.0, "walnut", g)
    zs = [0.06, 0.46, 0.86, 1.26, 1.66, 1.97]
    for z in zs:
        B(bx0, bx1, bf, bb, z, z + 0.03, "oak", g)
    cells = [(bx0 + 0.03, bx0 + 0.85), (bx0 + 0.88, bx0 + 1.72), (bx0 + 1.75, bx1 - 0.03)]
    k = 0
    for zi, z in enumerate(zs[:-1]):
        for ci, (xa, xb) in enumerate(cells):
            k += 1
            if (k * 7) % 5 == 0:
                if k % 2:
                    C((xa + xb) / 2, 3.65, z + 0.03, z + 0.27, 0.06, "ceramic", g, r2=0.035, segs=16, bevel=0.01)
                else:
                    B(xa + 0.15, xa + 0.5, 3.56, 3.76, z + 0.03, z + 0.17, "linen", g, bevel=0.01)
                continue
            frac = 0.55 + 0.4 * ((k * 3) % 4) / 3
            xe = xa + (xb - xa) * frac
            hgt = 0.24 + 0.05 * ((k * 5) % 3) / 2
            B(xa + 0.005, xe, 3.57, 3.78, z + 0.03, z + 0.03 + hgt, "blk", g)
            u0 = ((k * 0.37) % 1.0)
            mk.quadn([(xa + 0.005, 3.569, z + 0.03 + hgt), (xe, 3.569, z + 0.03 + hgt), (xe, 3.569, z + 0.03), (xa + 0.005, 3.569, z + 0.03)],
                     "books", g, (0, -1, 0), uv=((u0, 0.02), (u0 + (xe - xa) * 1.1, 0.02), (u0 + (xe - xa) * 1.1, 1), (u0, 1)))
    mk.colbox(bx0, bx1, bf, bb, 0, 2.0, 1)
    # ---- dining
    C(-4.4, 1.4, 0.72, 0.755, 0.5, "oak", g, segs=40, bevel=0.008)
    C(-4.4, 1.4, 0.03, 0.72, 0.045, "metal", g, segs=16)
    C(-4.4, 1.4, 0.0, 0.03, 0.27, "metal", g, segs=28, bevel=0.006)
    mk.colbox(-4.75, -4.05, 1.05, 1.75, 0, 0.75, 1)
    chair(-5.2, 1.4, 1, g)
    chair(-3.6, 1.4, -1, g)
    C(-4.4, 1.4, 0.755, 0.98, 0.05, "ceramic", g, r2=0.03, segs=16, bevel=0.008)
    for a in range(5):
        mk.tube([(-4.4, 1.4, 0.97), (-4.4 + 0.1 * math.cos(a * 1.3), 1.4 + 0.1 * math.sin(a * 1.3), 1.32 + 0.03 * a)], 0.004, "oak", g, segs=5)
    # ---- sofa group
    B(-2.95, -2.05, -0.3, 2.1, 0.08, 0.27, "sofa", g, bevel=0.03)
    legs4(-2.95, -2.05, -0.3, 2.1, 0.0, 0.08, 0.05, "oak", g, inset=0.04)
    B(-2.95, -2.70, -0.3, 2.1, 0.26, 0.80, "sofa", g, bevel=0.06)
    B(-2.95, -2.05, -0.3, -0.12, 0.26, 0.62, "sofa", g, bevel=0.05)
    B(-2.95, -2.05, 1.92, 2.1, 0.26, 0.62, "sofa", g, bevel=0.05)
    B(-2.72, -2.02, -0.13, 0.895, 0.26, 0.45, "sofa", g, bevel=0.05)
    B(-2.72, -2.02, 0.905, 1.93, 0.26, 0.45, "sofa", g, bevel=0.05)
    B(-2.74, -2.54, -0.1, 0.88, 0.44, 0.86, "sofa", g, bevel=0.07, rot=[("y", 9)], pivot=(-2.64, 0.4, 0.44))
    B(-2.74, -2.54, 0.92, 1.9, 0.44, 0.86, "sofa", g, bevel=0.07, rot=[("y", 9)], pivot=(-2.64, 1.4, 0.44))
    B(-2.56, -2.42, 0.0, 0.42, 0.45, 0.83, "sage", g, bevel=0.06, rot=[("y", 16), ("z", 8)], pivot=(-2.5, 0.2, 0.45))
    B(-2.56, -2.42, 1.42, 1.84, 0.45, 0.83, "linen", g, bevel=0.06, rot=[("y", 14), ("z", -10)], pivot=(-2.5, 1.63, 0.45))
    B(-2.98, -2.02, 1.9, 2.12, 0.6, 0.64, "wcloth", g, bevel=0.012)
    B(-2.5, -2.02, 1.905, 2.125, 0.3, 0.62, "wcloth", g, bevel=0.012)
    mk.colbox(-2.95, -2.05, -0.3, 2.1, 0, 0.8, 1)
    B(-3.3, 0.2, -0.75, 2.55, 0.0, 0.012, "jute", g, bevel=0.004)
    # coffee table
    B(-1.4, -0.55, 0.3, 1.5, 0.36, 0.40, "walnut", g, bevel=0.008)
    B(-1.36, -0.59, 0.34, 1.46, 0.13, 0.15, "walnut", g, bevel=0.004)
    legs4(-1.4, -0.55, 0.3, 1.5, 0.012, 0.36, 0.03, "metal", g, inset=0.02)
    mk.colbox(-1.4, -0.55, 0.3, 1.5, 0, 0.4, 1)
    B(-1.2, -0.92, 0.5, 0.72, 0.40, 0.425, "linen", g, bevel=0.003, rot=[("z", 8)])
    B(-1.18, -0.94, 0.52, 0.7, 0.425, 0.445, "sage", g, bevel=0.003, rot=[("z", -6)])
    C(-0.85, 1.15, 0.40, 0.46, 0.09, "ceramic", g, r2=0.13, segs=22)
    B(-1.16, -1.11, 1.1, 1.26, 0.40, 0.415, "blk", g, bevel=0.004, rot=[("z", 20)])
    C(-1.0, 0.95, 0.40, 0.47, 0.03, "wcloth", g, segs=14)
    B(-1.3, -0.7, 0.45, 1.3, 0.15, 0.18, "blk", g, bevel=0.004)
    # tv console + tv
    cx0, cx1, cy0, cy1 = 0.62, 1.09, -0.1, 1.9
    B(cx0, cx1, cy0, cy1, 0.12, 0.5, "walnut", g, bevel=0.006)
    legs4(cx0, cx1, cy0, cy1, 0, 0.12, 0.035, "metal", g, inset=0.03)
    fronts("y", cx0, cy0 + 0.01, cy1 - 0.01, 0.135, 0.485, 4, "walnut", g, handle=None, depth=0.012)
    for i in range(4):
        yv = cy0 + 0.25 + i * 0.4975
        B(cx0 - 0.02, cx0 - 0.012, yv - 0.012, yv + 0.012, 0.4, 0.45, "brass", g, bevel=0.003)
    mk.colbox(cx0, cx1, cy0, cy1, 0, 0.5, 1)
    B(1.04, 1.098, 0.28, 1.52, 0.93, 1.67, "blk", g, bevel=0.006)
    B(1.034, 1.04, 0.295, 1.505, 0.945, 1.655, "tvoff", g)
    B(0.86, 0.96, 0.45, 1.35, 0.5, 0.56, "blk", g, bevel=0.012)
    C(0.86, 1.72, 0.5, 0.8, 0.055, "ceramic", g, r2=0.03, segs=16, bevel=0.008)
    for a in range(6):
        mk.tube([(0.86, 1.72, 0.79), (0.86 + 0.1 * math.cos(a * 1.1), 1.72 + 0.1 * math.sin(a * 1.1), 1.2 + 0.04 * a)], 0.004, "oak", g, segs=5)
    B(0.8, 0.98, 0.0, 0.16, 0.5, 0.66, "oak", g, bevel=0.01)
    # arc lamp
    C(-3.15, 2.82, 0.0, 0.035, 0.17, "stone", g, segs=28, bevel=0.008)
    pts = [(-3.15, 2.82, 0.035), (-3.15, 2.82, 1.25)]
    for i in range(1, 11):
        t = i / 10
        pts.append((-3.15 + 1.5 * math.sin(t * math.pi / 2), 2.82 - 1.3 * math.sin(t * math.pi / 2), 1.25 + 0.72 * math.sin(t * math.pi * 0.55)))
    mk.tube(pts, 0.014, "brass", g, segs=8)
    ax, ay, az = pts[-1]
    C(ax, ay, az - 0.2, az - 0.02, 0.21, "brass", g, r2=0.05, segs=28, caps=False)
    C(ax, ay, az - 0.2, az - 0.02, 0.205, "brass", g, r2=0.045, segs=28, caps=False, flip=True)
    C(ax, ay, az - 0.19, az - 0.185, 0.19, "em_warm", g, segs=24)
    mk.light(g, (ax, ay, az - 0.36), (255, 204, 150), 2.4, 5.0, shadows=True)
    # entry bench, hooks, mirror, art
    B(-5.8, -5.42, -2.7, -1.5, 0.42, 0.46, "oak", g, bevel=0.008)
    legs4(-5.8, -5.42, -2.7, -1.5, 0, 0.42, 0.03, "metal", g, inset=0.03)
    B(-5.76, -5.46, -2.62, -1.58, 0.12, 0.14, "oak", g)
    B(-5.72, -5.5, -2.5, -2.2, 0.14, 0.24, "blk", g, bevel=0.03)
    B(-5.72, -5.5, -2.12, -1.82, 0.14, 0.24, "walnut", g, bevel=0.03)
    mk.colbox(-5.8, -5.42, -2.7, -1.5, 0, 0.46, 1)
    B(-5.8, -5.78, -2.65, -1.55, 1.62, 1.7, "oak", g, bevel=0.004)
    for yv in (-2.5, -2.2, -1.9, -1.6):
        C(-5.75, yv, 1.655, 1.665, 0.012, "brass", g, axis="x", segs=10)
        C(-5.72, yv, 1.65, 1.67, 0.018, "brass", g, axis="x", segs=10)
    B(-5.77, -5.68, -2.42, -2.0, 0.86, 1.64, "linen", g, bevel=0.04)
    B(-5.77, -5.7, -1.74, -1.48, 1.2, 1.63, "sage", g, bevel=0.03)
    C(-5.79, -0.6, 1.55, 1.57, 0.4, "brass", g, axis="x", segs=40)
    C(-5.776, -0.6, 1.555, 1.565, 0.375, "steel", g, axis="x", segs=40)
    picture("x", -5.8, 0.5, 1.4, 1.1, 2.0, "art1", g, 1)
    potplant(0.6, -3.3, 0.0, g, r=0.2, h=0.42, leaf_r=0.75, n=10)
    mk.colbox(0.4, 0.8, -3.5, -3.1, 0, 0.9, 1)
    rodcurtains(L.WIN1_X0, L.WIN1_X1, g)
    rodcurtains(L.WIN2_X0, L.WIN2_X1, g)

    # ---- bedroom
    lx0, lx1, ly0, ly1, lh = L.LEDGE
    # body, hollow from below over the stair notch (see layout.NOTCH_X0): the stair head room continues up into it
    nx, nz, oy0, oy1 = L.NOTCH_X0, L.NOTCH_Z, L.OPEN_Y0, L.OPEN_Y1
    for (ya, yb) in ((ly0, oy0), (oy1, ly1)):
        B(lx0, lx1 - 0.04, ya + (0.02 if ya == ly0 else 0.0), yb, 0, 0.08, "blk", g)
        B(lx0, lx1, ya, yb, 0.08, lh - 0.04, "walnut", g)
        mk.colbox(lx0, lx1 + 0.02, ya, yb, 0, lh, 1)
    B(lx0, nx, oy0, oy1, 0, 0.08, "blk", g)
    B(lx0, nx, oy0, oy1, 0.08, lh - 0.04, "walnut", g)
    B(nx, lx1, oy0, oy1, nz, lh - 0.04, "walnut", g)
    mk.colbox(lx0, nx, oy0, oy1, 0, lh, 1)
    mk.colbox(nx, lx1 + 0.02, oy0, oy1, nz, lh, 1)
    B(lx0, lx1 + 0.02, ly0 - 0.02, ly1, lh - 0.04, lh, "oak", g, bevel=0.006)
    n = 4
    for i in range(n):
        ya = ly0 + 0.02 + (ly1 - ly0 - 0.04) * i / n
        yb = ly0 + 0.02 + (ly1 - ly0 - 0.04) * (i + 1) / n
        B(lx1, lx1 + 0.034, ya + 0.008, yb - 0.008, 0.36, lh - 0.07, "linen", g, bevel=0.016)
    B(1.42, 1.62, 2.5, 2.78, lh, lh + 0.03, "sage", g, bevel=0.003, rot=[("z", 5)])
    B(1.43, 1.61, 2.52, 2.76, lh + 0.03, lh + 0.055, "linen", g, bevel=0.003, rot=[("z", -4)])
    B(1.44, 1.6, 2.54, 2.75, lh + 0.055, lh + 0.075, "walnut", g, bevel=0.003, rot=[("z", 9)])
    potplant(1.56, 0.25, lh, g, r=0.085, h=0.14, leaf_r=0.26, n=8, pot="ceramic")
    B(1.34, 1.36, 1.2, 1.5, lh, lh + 0.4, "oak", g, bevel=0.004, rot=[("y", -8)], pivot=(1.35, 1.35, lh))
    C(1.6, 1.9, lh, lh + 0.07, 0.045, "brass", g, segs=16, bevel=0.006)
    C(1.56, 0.9, lh, lh + 0.012, 0.11, "ceramic", g, segs=22)
    picture("x", L.PART_X1, 1.0, 2.8, 1.3, 2.2, "art2", g, 1)
    picture("x", L.PART_X1, -3.2, -2.5, 1.2, 1.9, "art3", g, 1, frame="walnut")
    # wardrobe on the east wall
    wy0, wy1 = -3.75, -0.75
    B(5.22, 5.8, wy0, wy1, 0.06, 2.3, "walnut", g)
    B(5.26, 5.8, wy0 + 0.02, wy1 - 0.02, 0, 0.06, "blk", g)
    fronts("y", 5.22, wy0, wy1, 0.06, 2.3, 6, "walnut", g, hz="mid", depth=0.02)
    mk.colbox(5.2, 5.8, wy0, wy1, 0, 2.3, 1)
    # dresser under the bedroom window
    dx0, dx1 = 2.8, 4.4
    B(dx0, dx1, -3.8, -3.36, 0.1, 0.78, "oak", g, bevel=0.006)
    legs4(dx0, dx1, -3.8, -3.36, 0, 0.1, 0.035, "metal", g, inset=0.03)
    fronts("x", -3.36, dx0 + 0.01, dx1 - 0.01, 0.115, 0.765, 3, "oak", g, rows=2, depth=-0.016)
    mk.colbox(dx0, dx1, -3.8, -3.36, 0, 0.78, 1)
    B(3.0, 3.36, -3.7, -3.48, 0.78, 0.795, "walnut", g, bevel=0.004)
    C(3.1, -3.59, 0.795, 0.9, 0.03, "brass", g, segs=14)
    C(3.24, -3.6, 0.795, 0.86, 0.04, "ceramic", g, segs=14)
    potplant(4.15, -3.58, 0.78, g, r=0.08, h=0.13, leaf_r=0.24, n=7, pot="terra")
    B(2.0, 5.0, -2.95, -0.55, 0.0, 0.012, "jute", g, bevel=0.004)
    C(5.38, 3.38, 0.0, 0.5, 0.2, "jute", g, r2=0.24, segs=22)
    B(5.26, 5.5, 3.26, 3.5, 0.44, 0.52, "wcloth", g, bevel=0.04)
    mk.colbox(5.14, 5.62, 3.14, 3.62, 0, 0.5, 1)


# ----------------------------------------------------------------------------- stairwell + landing
def base():
    g = "base"
    w, s = L.WALL, -L.SLAB
    y0, y1 = L.OPEN_Y0, L.OPEN_Y1
    sb, st = L.STAIR_BOT_X, L.STAIR_TOP_X
    B(sb, st + w, y0 - w, y0, BF - 0.2, s, "trowel", g)
    B(sb, st + w, y1, y1 + w, BF - 0.2, s, "trowel", g)
    B(st, st + w, y0, y1, BF - 0.2, s, "trowel", g)
    B(sb, L.CORR_LOW_X, y0, y1, BC, BC + 0.2, "trowel", g)
    B(L.CORR_LOW_X - 0.05, L.CORR_LOW_X, y0, y1, BC, s, "trowel", g)
    B(L.CORR_LOW_X, L.CHAMFER_X0, y0, y1, s - 0.02, s, "trowel", g)
    zc1 = min(L.stair_z(L.NOTCH_X0) + L.HEADROOM, -0.03)
    mk.poly([(L.CHAMFER_X0, y0, s - 0.02), (L.NOTCH_X0, y0, zc1 - 0.02), (L.NOTCH_X0, y1, zc1 - 0.02), (L.CHAMFER_X0, y1, s - 0.02)],
            [(0, 3, 2, 1)], "trowel", g)
    # steps: oak treads at the top, bare concrete further down
    R, T = L.RISER, L.TREAD
    for j in range(1, L.STEPS):
        xh, xl, top = st - (j - 1) * T, st - j * T, -j * R
        wood = j <= 6
        cap = 0.035
        B(xl, xh, y0, y1, top - R - 0.25, top - cap, "trowel" if wood else "conc", g)
        B(xl - 0.02, xh, y0 + 0.001, y1 - 0.001, top - cap, top, "oak" if wood else "conc", g, bevel=0.006)
    # handrail on the north wall
    hr = [(x, y1 - 0.05, L.stair_z(x) + 0.92) for x in (3.0, sb + 0.35)]       # starts low enough to stay under the closed bed
    mk.tube(hr, 0.02, "metal", g, segs=10)
    for t in (0.06, 0.5, 0.94):
        x = hr[0][0] + (hr[1][0] - hr[0][0]) * t
        z = hr[0][2] + (hr[1][2] - hr[0][2]) * t
        mk.tube([(x, y1 - 0.05, z), (x, y1 - 0.05, z - 0.06), (x, y1, z - 0.06)], 0.008, "metal", g, segs=6)
    # recessed step lights on the south wall
    for j in (2, 5, 8, 11, 14, 17):
        x, z = st - (j - 0.5) * T, -j * R + 0.3
        B(x - 0.075, x + 0.075, y0, y0 + 0.006, z - 0.032, z + 0.032, "metal", g, bevel=0.002)
        B(x - 0.058, x + 0.058, y0 + 0.004, y0 + 0.009, z - 0.018, z + 0.018, "em_step", g)
        mk.light(g, (x, y0 + 0.16, z - 0.05), (255, 186, 120), 1.0, 2.2)
    # landing
    lx0, lx1, ly0, ly1 = L.LAND_X0, L.LAND_X1, L.LAND_Y0, L.LAND_Y1
    B(lx0 - w, lx1 + w, ly0 - w, ly1 + w, BF - 0.2, BF, "conc", g)
    B(lx0 - w, lx1 + w, ly0, ly1 + w, BC, BC + 0.2, "trowel", g)
    B(lx0 - w, lx0, ly0, ly1, BF, BC, "trowel", g)
    B(lx0 - w, lx1 + w, ly1, ly1 + w, BF, BC, "trowel", g)
    B(lx1, lx1 + w, ly0, y0 - w, BF, BC, "trowel", g)
    B(lx1, lx1 + w, y1 + w, ly1, BF, BC, "trowel", g)
    # door wall, landing leaf: flush troweled concrete with the door gap and the keyboard niche
    hl = L.PANEL_SIZE / 2
    mk.wall("x", ly0 - 0.1, 0.1, lx0 - w, lx1 + w, BF, BC,
            [(L.SDOOR_X0, L.SDOOR_X1, BF, BF + L.SDOOR_H), (PX - hl, PX + hl, PZ0, PZ0 + L.PANEL_SIZE)], "trowel_f", g)
    # niche lining, display, plate
    yb = ly0 - L.NICHE_DEPTH
    B(PX - hl, PX + hl, yb - 0.006, yb, PZ0, PZ0 + L.PANEL_SIZE, "metal", g)
    for (xa, xb, za, zb) in ((PX - hl, PX - hl + 0.006, PZ0, PZ0 + L.PANEL_SIZE), (PX + hl - 0.006, PX + hl, PZ0, PZ0 + L.PANEL_SIZE),
                             (PX - hl, PX + hl, PZ0 + L.PANEL_SIZE - 0.006, PZ0 + L.PANEL_SIZE), (PX - hl, PX + hl, PZ0, PZ0 + 0.006)):
        B(xa, xb, yb, ly0 - 0.024, za, zb, "metal", g)
    dz0, dz1 = PZ0 + 0.215, PZ0 + 0.305
    B(PX - 0.158, PX + 0.158, yb, yb + 0.004, dz0 - 0.012, dz1 + 0.012, "blk", g, bevel=0.001)
    u0, v0, u1, v1 = [c / 1024.0 for c in mats.DUI["display"]]
    yd = yb + 0.0046
    mk.quadn([(PX + 0.15, yd, dz1), (PX - 0.15, yd, dz1), (PX - 0.15, yd, dz0), (PX + 0.15, yd, dz0)], "dui", g, (0, 1, 0),
             uv=((u0, v0), (u1, v0), (u1, v1), (u0, v1)))
    B(PX - 0.15, PX + 0.15, yb, yb + 0.005, PZ0 + 0.035, PZ0 + 0.185, "bronze", g, bevel=0.002)
    for (dx, dz) in ((-0.138, 0.045), (0.138, 0.045), (-0.138, 0.175), (0.138, 0.175)):
        C(PX + dx, yb + 0.005, PZ0 + dz - 0.003, PZ0 + dz + 0.003, 0.005, "steel", g, axis="y", segs=8)
    for i in range(7):
        B(PX - 0.09, PX + 0.09, yb + 0.005, yb + 0.006, PZ0 + 0.07 + i * 0.014, PZ0 + 0.076 + i * 0.014, "blk", g)
    C(PX + 0.118, yb + 0.006, PZ0 + 0.107, PZ0 + 0.113, 0.006, "em_red", g, axis="y", segs=10)
    # landing light, conduit, drain
    cx, cy = (lx0 + lx1) / 2, (ly0 + ly1) / 2
    C(cx, cy, BC - 0.012, BC, 0.11, "metal", g, segs=24)
    C(cx, cy, BC - 0.02, BC - 0.012, 0.085, "em_soft", g, segs=24)
    mk.light(g, (cx, cy, BC - 0.3), (255, 220, 180), 2.6, 6.0, shadows=True)
    mk.tube([(cx, cy + 0.11, BC - 0.015), (cx, ly1 - 0.02, BC - 0.015), (cx, ly1 - 0.02, BC - 0.5)], 0.012, "metal", g, segs=8)
    B(cx - 0.05, cx + 0.05, ly1 - 0.05, ly1, BC - 0.62, BC - 0.5, "metal", g, bevel=0.006)
    C(cx - 0.5, cy + 0.3, BF, BF + 0.004, 0.07, "metal", g, segs=18)


# ----------------------------------------------------------------------------- secret room
def monitor(cx, cy, zt, ang, region, g):
    """Monitor on a stand; screen faces +X before the rotation 'ang' (degrees about Z)."""
    piv = (cx, cy, zt)
    r = [("z", ang)]
    C(cx - 0.02, cy, zt, zt + 0.012, 0.11, "blk", g, segs=20, rot=r, pivot=piv)
    B(cx - 0.035, cx - 0.01, cy - 0.025, cy + 0.025, zt + 0.012, zt + 0.22, "blk", g, rot=r, pivot=piv)
    B(cx - 0.012, cx + 0.012, cy - 0.33, cy + 0.33, zt + 0.1, zt + 0.5, "blk", g, bevel=0.005, rot=r, pivot=piv)
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)

    def p(dx, dy, z):
        return (cx + dx * ca - dy * sa, cy + dx * sa + dy * ca, z)

    u0, v0, u1, v1 = [c / 1024.0 for c in mats.DUI[region]]
    # viewer in front (+X side, looking -X): their left is -Y... (looking toward -X, right hand points to +Y) -> left = -Y
    mk.quadn([p(0.0126, -0.316, zt + 0.486), p(0.0126, 0.316, zt + 0.486), p(0.0126, 0.316, zt + 0.114), p(0.0126, -0.316, zt + 0.114)],
             "dui", g, (ca, sa, 0), uv=((u0, v0), (u1, v0), (u1, v1), (u0, v1)))


def rifle(y, z, g, x=L.ROOM_X1 - 0.02, length=0.9, kind="rifle"):
    """Weapon silhouette hung on the east pegboard: lies in the YZ plane, muzzle toward +Y."""
    xa, xb = x - 0.045, x - 0.005
    if kind == "rifle":
        B(xa, xb, y - 0.12, y + 0.16, z - 0.035, z + 0.035, "metal", g, bevel=0.006)          # receiver
        B(xa + 0.004, xb - 0.004, y + 0.16, y + 0.42, z - 0.03, z + 0.03, "walnut", g, bevel=0.01)   # handguard
        C(x - 0.025, y + 0.46, z - 0.012 + 0.008, z + 0.012 + 0.008, 0.011, "metal", g, axis="y", segs=10)
        mk.tube([(x - 0.025, y + 0.4, z + 0.008), (x - 0.025, y + 0.58, z + 0.008)], 0.011, "metal", g, segs=8)
        B(xa + 0.004, xb - 0.004, y - 0.42, y - 0.12, z - 0.05, z + 0.02, "walnut", g, bevel=0.012, rot=[("x", 6)], pivot=(x, y - 0.12, z))
        B(xa + 0.006, xb - 0.006, y - 0.08, y - 0.03, z - 0.14, z - 0.03, "blk", g, bevel=0.008, rot=[("x", 14)], pivot=(x, y - 0.05, z - 0.03))
        B(xa + 0.008, xb - 0.008, y + 0.04, y + 0.1, z - 0.2, z - 0.03, "metal", g, bevel=0.006, rot=[("x", -16)], pivot=(x, y + 0.07, z - 0.03))
        B(xa + 0.012, xb - 0.012, y + 0.02, y + 0.05, z + 0.035, z + 0.06, "metal", g)
        B(xa + 0.012, xb - 0.012, y + 0.5, y + 0.52, z + 0.02, z + 0.06, "metal", g)
    elif kind == "smg":
        B(xa, xb, y - 0.14, y + 0.14, z - 0.035, z + 0.035, "metal", g, bevel=0.006)
        mk.tube([(x - 0.025, y + 0.14, z + 0.005), (x - 0.025, y + 0.27, z + 0.005)], 0.013, "metal", g, segs=8)
        B(xa + 0.006, xb - 0.006, y - 0.07, y - 0.025, z - 0.13, z - 0.03, "blk", g, bevel=0.008, rot=[("x", 12)], pivot=(x, y - 0.05, z - 0.03))
        B(xa + 0.01, xb - 0.01, y + 0.03, y + 0.07, z - 0.21, z - 0.03, "metal", g, bevel=0.004)
        mk.tube([(x - 0.025, y - 0.14, z + 0.02), (x - 0.025, y - 0.34, z + 0.02), (x - 0.025, y - 0.34, z - 0.05)], 0.007, "metal", g, segs=6)
        B(xa + 0.012, xb - 0.012, y - 0.02, y + 0.06, z + 0.035, z + 0.055, "metal", g)
    else:   # pistol
        B(xa + 0.008, xb - 0.004, y - 0.09, y + 0.09, z + 0.0, z + 0.035, "metal", g, bevel=0.005)
        B(xa + 0.01, xb - 0.006, y - 0.085, y - 0.04, z - 0.1, z + 0.005, "blk", g, bevel=0.007, rot=[("x", 12)], pivot=(x, y - 0.06, z))
        B(xa + 0.016, xb - 0.012, y - 0.03, y + 0.0, z - 0.03, z + 0.0, "metal", g)
    for dy in (-0.1, 0.1):
        C(x - 0.02, y + dy, z - 0.045, z - 0.039, 0.006, "steel", g, axis="x", segs=6)


def vault():
    g = "vault"
    w = L.WALL
    rx0, rx1, ry0, ry1 = L.ROOM_X0, L.ROOM_X1, L.ROOM_Y0, L.ROOM_Y1
    B(rx0 - w, rx1 + w, ry0 - w, ry1, BF - 0.2, BF, "fpol", g)
    B(rx0 - w, rx1 + w, ry0 - w, ry1 + 0.1, BC, BC + 0.2, "cdark", g)
    B(rx0 - w, rx0, ry0, ry1, BF, BC, "cdark", g)
    B(rx1, rx1 + w, ry0, ry1, BF, BC, "cdark", g)
    B(rx0 - w, rx1 + w, ry0 - w, ry0, BF, BC, "cdark", g)
    mk.wall("x", ry1, 0.1, rx0 - w, rx1 + w, BF, BC, [(L.SDOOR_X0, L.SDOOR_X1, BF, BF + L.SDOOR_H)], "cdark", g)
    # sliding-door hardware on the room side
    zt = BF + L.SDOOR_H + 0.03
    B(-2.64, -0.42, 0.69, ry1, zt, zt + 0.09, "metal", g, bevel=0.006)
    for x in (-2.55, -1.55, -0.52):
        B(x - 0.03, x + 0.03, 0.80, ry1, zt + 0.09, zt + 0.16, "metal", g)
    B(-2.62, -0.45, 0.70, 0.80, BF, BF + 0.004, "steel", g)
    B(-2.66, -2.6, 0.69, ry1, BF, BF + 0.12, "metal", g, bevel=0.006)
    # alarm light above the door, inside button with conduit
    ax, az = -1.0, zt + 0.2
    C(ax, 0.79, az - 0.03, az + 0.03, 0.05, "metal", g, axis="y", segs=16)
    S(ax, 0.74, az, 0.045, "em_red", g, segs=14, rings=8)
    for k in range(4):
        a = k * math.pi / 4
        mk.tube([(ax + 0.055 * math.cos(a), 0.78, az + 0.055 * math.sin(a)), (ax, 0.685, az), (ax - 0.055 * math.cos(a), 0.78, az - 0.055 * math.sin(a))],
                0.003, "metal", g, segs=5)
    mk.light(g, (ax, 0.55, az - 0.1), (255, 40, 30), 1.2, 2.6)
    bx, by, bz = L.BUTTON_POS
    B(bx - 0.06, bx + 0.06, by - 0.045, by, bz - 0.09, bz + 0.09, "metal", g, bevel=0.008)
    C(bx, by - 0.05, bz + 0.02 - 0.005, bz + 0.02 + 0.005, 0.03, "em_green", g, axis="y", segs=18)
    C(bx, by - 0.047, bz + 0.02 - 0.004, bz + 0.02 + 0.004, 0.038, "steel", g, axis="y", segs=18)
    B(bx - 0.03, bx + 0.03, by - 0.047, by - 0.045, bz - 0.07, bz - 0.04, "em_amber", g)
    mk.tube([(bx, by - 0.02, bz + 0.09), (bx, by - 0.02, BC - 0.02)], 0.011, "metal", g, segs=8)
    # ceiling: L-shaped LED strip, cable tray, pipes
    zc = BC

    def led(x0, x1, y0, y1):
        B(x0, x1, y0, y1, zc - 0.04, zc, "metal", g, bevel=0.004)
        B(x0 + 0.015, x1 - 0.015, y0 + 0.015, y1 - 0.015, zc - 0.046, zc - 0.04, "em_led", g)

    led(-4.5, 0.55, -1.64, -1.56)
    led(0.47, 0.55, -3.6, -1.64)
    for (x, y, sh) in ((-3.7, -1.6, True), (-1.9, -1.6, False), (-0.1, -1.6, True), (0.51, -2.9, False)):
        mk.light(g, (x, y, zc - 0.35), (226, 236, 255), 2.6, 6.5, shadows=sh)
    ty = -4.9
    for dx in (-0.16, 0.16):
        B(ty + dx - 0.01, ty + dx + 0.01, -4.1, 0.6, zc - 0.16, zc - 0.11, "metal", g)
    yy = -4.0
    while yy < 0.6:
        B(ty - 0.16, ty + 0.16, yy - 0.01, yy + 0.01, zc - 0.16, zc - 0.15, "metal", g)
        yy += 0.3
    for hx_ in (-4.1, -1.2):
        for dx in (-0.16, 0.16):
            mk.tube([(ty + dx, hx_ + 1.5, zc - 0.11), (ty + dx, hx_ + 1.5, zc)], 0.005, "metal", g, segs=5)
    for i, dx in enumerate((-0.09, -0.03, 0.04, 0.1)):
        mk.tube([(ty + dx, -4.05, zc - 0.135), (ty + dx, 0.55, zc - 0.135)], 0.014 + 0.003 * (i % 2), "blk", g, segs=6)
    for i, yv in enumerate((-4.02, -3.94)):
        mk.tube([(rx0 + 0.1, yv, zc - 0.08 - 0.07 * i), (rx1 - 0.1, yv, zc - 0.08 - 0.07 * i)], 0.022, "steel", g, segs=10)
    for x in (-4.0, -2.0, 0.0, 1.4):
        B(x - 0.02, x + 0.02, -4.06, -3.9, zc - 0.2, zc, "metal", g)
    # vent grille
    B(1.0, 1.5, -0.3, 0.3, zc - 0.02, zc, "metal", g, bevel=0.004)
    for i in range(8):
        B(1.03, 1.47, -0.27 + i * 0.07, -0.25 + i * 0.07, zc - 0.03, zc - 0.02, "steel", g)

    # ---- desk on the west wall
    dz = BF + 0.74
    B(rx0 + 0.01, rx0 + 0.82, -3.45, -0.25, dz, dz + 0.04, "walnut", g, bevel=0.006)
    for yv in (-3.42, -0.32):
        B(rx0 + 0.04, rx0 + 0.08, yv, yv + 0.04, BF, dz, "metal", g)
        B(rx0 + 0.74, rx0 + 0.78, yv, yv + 0.04, BF, dz, "metal", g)
        B(rx0 + 0.04, rx0 + 0.78, yv, yv + 0.04, BF + 0.1, BF + 0.14, "metal", g)
    B(rx0 + 0.05, rx0 + 0.09, -3.4, -0.3, dz - 0.08, dz - 0.04, "metal", g)
    B(rx0 + 0.1, rx0 + 0.76, -0.95, -0.4, BF + 0.02, dz - 0.03, "metal", g, bevel=0.006)
    fronts("y", rx0 + 0.76, -0.95, -0.4, BF + 0.03, dz - 0.04, 1, "metal", g, handle="steel", rows=3, depth=-0.012)
    B(rx0 + 0.15, rx0 + 0.6, -3.32, -3.1, BF + 0.02, BF + 0.48, "blk", g, bevel=0.01)             # PC tower
    B(rx0 + 0.6, rx0 + 0.604, -3.3, -3.12, BF + 0.06, BF + 0.44, "tvoff", g)
    B(rx0 + 0.603, rx0 + 0.607, -3.28, -3.265, BF + 0.08, BF + 0.42, "em_cyan", g)
    C(rx0 + 0.605, -3.19, BF + 0.3 - 0.002, BF + 0.3 + 0.002, 0.05, "em_cyan", g, axis="x", segs=20)
    mk.colbox(rx0, rx0 + 0.82, -3.45, -0.25, BF, dz + 0.04, 2)
    B(rx0 + 0.75, rx0 + 2.0, -2.7, -0.9, BF, BF + 0.006, "blk", g, bevel=0.002)                   # chair mat
    # pegboard above the desk with gear
    pz0, pz1 = BF + 0.98, BF + 2.3
    B(rx0, rx0 + 0.014, -3.55, -0.15, pz0, pz1, "peg", g)
    for (ya, yb, za, zb) in ((-3.58, -0.12, pz1, pz1 + 0.03), (-3.58, -0.12, pz0 - 0.03, pz0), (-3.58, -3.55, pz0, pz1), (-0.15, -0.12, pz0, pz1)):
        B(rx0, rx0 + 0.022, ya, yb, za, zb, "metal", g)
    B(rx0 + 0.014, rx0 + 0.2, -3.4, -2.6, BF + 1.95, BF + 1.97, "metal", g)                      # shelf
    B(rx0 + 0.04, rx0 + 0.18, -3.3, -3.0, BF + 1.97, BF + 2.03, "blk", g, bevel=0.006)           # router
    for i in range(5):
        B(rx0 + 0.18, rx0 + 0.183, -3.27 + i * 0.05, -3.255 + i * 0.05, BF + 1.99, BF + 2.0, "em_green", g)
    for yv in (-3.26, -3.04):
        mk.tube([(rx0 + 0.06, yv, BF + 2.03), (rx0 + 0.06, yv, BF + 2.2)], 0.004, "blk", g, segs=5)
    B(rx0 + 0.03, rx0 + 0.17, -2.92, -2.66, BF + 1.97, BF + 2.12, "linen", g, bevel=0.004)
    for i in range(3):
        zc_ = BF + 1.72                                   # cable coils
        yv = -2.2 + i * 0.3
        for k in range(10):
            a0, a1 = k * math.pi / 5, (k + 1) * math.pi / 5
            mk.tube([(rx0 + 0.035, yv + 0.09 * math.cos(a0), zc_ + 0.09 * math.sin(a0)), (rx0 + 0.035, yv + 0.09 * math.cos(a1), zc_ + 0.09 * math.sin(a1))],
                    0.009, "blk" if i != 1 else "terra", g, segs=5)
        C(rx0 + 0.03, yv, zc_ + 0.085, zc_ + 0.095, 0.006, "steel", g, axis="x", segs=6)
    for i in range(5):                                                                            # tools
        yv = -1.4 + i * 0.09
        mk.tube([(rx0 + 0.03, yv, BF + 1.55), (rx0 + 0.03, yv, BF + 1.75)], 0.005, "steel", g, segs=5)
        mk.tube([(rx0 + 0.03, yv, BF + 1.75), (rx0 + 0.03, yv, BF + 1.84)], 0.013, "terra" if i % 2 else "blk", g, segs=7)
    for (yv, zv, mat) in ((-0.8, BF + 1.9, "linen"), (-0.62, BF + 1.84, "sage"), (-0.8, BF + 1.66, "wcloth"), (-0.6, BF + 1.62, "linen")):
        B(rx0 + 0.014, rx0 + 0.016, yv - 0.07, yv + 0.07, zv - 0.07, zv + 0.07, mat, g)
    # headphones on a hook
    for k in range(8):
        a0, a1 = k * math.pi / 8, (k + 1) * math.pi / 8
        mk.tube([(rx0 + 0.05, -2.6 + 0.085 * math.cos(a0), BF + 1.45 + 0.085 * math.sin(a0)), (rx0 + 0.05, -2.6 + 0.085 * math.cos(a1), BF + 1.45 + 0.085 * math.sin(a1))],
                0.008, "blk", g, segs=5)
    for sgn in (-1, 1):
        C(rx0 + 0.05, -2.6 + sgn * 0.085, BF + 1.42, BF + 1.47, 0.04, "blk", g, axis="y", segs=12)
    # monitors, keyboard, mouse, lamp, small things
    mt = dz + 0.04
    monitor(rx0 + 0.3, -1.85, mt, 0, "mon2", g)
    monitor(rx0 + 0.34, -2.6, mt, 22, "mon1", g)
    monitor(rx0 + 0.34, -1.1, mt, -22, "mon3", g)
    B(rx0 + 0.52, rx0 + 0.67, -2.07, -1.63, mt, mt + 0.018, "blk", g, bevel=0.005)
    B(rx0 + 0.53, rx0 + 0.66, -2.06, -1.64, mt + 0.018, mt + 0.022, "keycap", g, bevel=0.001)
    B(rx0 + 0.5, rx0 + 0.76, -1.55, -1.25, mt, mt + 0.003, "blk", g)
    S(rx0 + 0.62, -1.4, mt + 0.015, 0.035, "blk", g, scale=(1.5, 0.9, 0.55), segs=12, rings=8)
    C(rx0 + 0.6, -2.3, mt, mt + 0.1, 0.04, "ceramic", g, segs=16, bevel=0.006)
    C(rx0 + 0.62, -0.75, mt, mt + 0.12, 0.033, "steel", g, segs=14)
    C(rx0 + 0.55, -0.68, mt, mt + 0.12, 0.033, "agave", g, segs=14)
    B(rx0 + 0.45, rx0 + 0.7, -3.3, -3.0, mt, mt + 0.02, "linen", g, bevel=0.003, rot=[("z", 12)])
    B(rx0 + 0.47, rx0 + 0.69, -3.28, -3.03, mt + 0.02, mt + 0.035, "blk", g, bevel=0.003, rot=[("z", 4)])
    lx_, ly_ = rx0 + 0.2, -3.25
    C(lx_, ly_, mt, mt + 0.02, 0.08, "metal", g, segs=20, bevel=0.004)
    arm = [(lx_, ly_, mt + 0.02), (lx_ + 0.02, ly_ + 0.1, mt + 0.36), (lx_ + 0.2, ly_ + 0.32, mt + 0.5)]
    mk.tube(arm, 0.009, "metal", g, segs=7)
    hx_, hy_, hz_ = arm[-1]
    C(hx_, hy_, hz_ - 0.09, hz_ + 0.02, 0.075, "metal", g, r2=0.03, segs=18, caps=False)
    C(hx_, hy_, hz_ - 0.09, hz_ + 0.02, 0.07, "em_soft", g, r2=0.026, segs=18, caps=False, flip=True)
    S(hx_, hy_, hz_ - 0.05, 0.028, "em_warm", g, segs=10, rings=6)
    mk.light(g, (hx_, hy_, hz_ - 0.14), (255, 196, 130), 1.8, 2.8)
    # ---- server racks on the south wall
    for i, x0 in enumerate((-4.5, -3.76)):
        x1 = x0 + 0.7
        B(x0, x1, ry0, ry0 + 0.82, BF, BF + 2.0, "blk", g, bevel=0.008)
        fy = ry0 + 0.82
        for (xa, xb, za, zb) in ((x0 + 0.02, x0 + 0.05, BF + 0.04, BF + 1.96), (x1 - 0.05, x1 - 0.02, BF + 0.04, BF + 1.96),
                                 (x0 + 0.05, x1 - 0.05, BF + 1.93, BF + 1.96), (x0 + 0.05, x1 - 0.05, BF + 0.04, BF + 0.07)):
            B(xa, xb, fy, fy + 0.012, za, zb, "metal", g)
        u0, v0, u1, v1 = [c / 1024.0 for c in mats.DUI["rack"]]
        # viewer looks toward -Y: left is +X
        mk.quadn([(x1 - 0.07, fy + 0.002, BF + 1.9), (x0 + 0.07, fy + 0.002, BF + 1.9), (x0 + 0.07, fy + 0.002, BF + 0.85), (x1 - 0.07, fy + 0.002, BF + 0.85)],
                 "dui", g, (0, 1, 0), uv=((u0, v0), (u1, v0), (u1, v1), (u0, v1)))
        for k in range(1, 10):
            zz = BF + 0.85 + k * 0.105
            B(x0 + 0.07, x1 - 0.07, fy + 0.002, fy + 0.006, zz - 0.006, zz + 0.006, "metal", g)
        B(x0 + 0.07, x1 - 0.07, fy + 0.001, fy + 0.006, BF + 0.1, BF + 0.8, "peg", g)
        B(x1 - 0.1, x1 - 0.085, fy + 0.012, fy + 0.03, BF + 0.95, BF + 1.15, "steel", g, bevel=0.003)
        for k in range(3):
            mk.tube([(x0 + 0.2 + k * 0.12, ry0 + 0.3, BF + 2.0), (x0 + 0.2 + k * 0.12, ry0 + 0.3, BC - 0.13), (ty, ry0 + 0.3, BC - 0.13)], 0.012, "blk", g, segs=6)
    mk.colbox(-4.5, -3.06, ry0, ry0 + 0.82, BF, BF + 2.0, 2)
    mk.light(g, (-3.78, ry0 + 1.3, BF + 1.3), (60, 210, 255), 1.4, 3.2)
    B(-5.22, -4.72, -4.1, -3.62, BF, BF + 0.36, "sofa", g, bevel=0.006, rot=[("z", 5)])
    B(-5.16, -4.76, -4.06, -3.68, BF + 0.36, BF + 0.64, "sofa", g, bevel=0.006, rot=[("z", -7)])
    mk.colbox(-5.25, -4.7, -4.12, -3.6, BF, BF + 0.64, 2)
    # ---- pin board + steel cabinet on the south wall
    cz0, cz1 = BF + 1.05, BF + 2.15
    picture("y", ry0, -2.75, -0.55, cz0, cz1, "photos", g, 1, frame="walnut", fw=0.04)
    B(-2.85, -0.45, ry0, ry0 + 0.55, BF + 0.06, BF + 0.9, "steel", g, bevel=0.006)
    B(-2.82, -0.48, ry0 + 0.03, ry0 + 0.52, BF, BF + 0.06, "blk", g)
    B(-2.87, -0.43, ry0, ry0 + 0.57, BF + 0.9, BF + 0.93, "metal", g, bevel=0.004)
    fronts("x", ry0 + 0.55, -2.84, -0.46, BF + 0.08, BF + 0.88, 4, "peg", g, handle="steel", hz="mid", depth=-0.012)
    mk.colbox(-2.87, -0.43, ry0, ry0 + 0.57, BF, BF + 0.93, 2)
    tz = BF + 0.93
    B(-2.7, -2.25, ry0 + 0.12, ry0 + 0.4, tz, tz + 0.2, "terra", g, bevel=0.012)                   # tool box
    B(-2.72, -2.23, ry0 + 0.1, ry0 + 0.42, tz + 0.2, tz + 0.24, "terra", g, bevel=0.01)
    B(-2.56, -2.39, ry0 + 0.24, ry0 + 0.28, tz + 0.24, tz + 0.29, "metal", g, bevel=0.006)
    B(-1.95, -1.25, ry0 + 0.1, ry0 + 0.45, tz, tz + 0.3, "blk", g, bevel=0.09)                     # duffel bag
    mk.tube([(-1.8, ry0 + 0.27, tz + 0.29), (-1.7, ry0 + 0.27, tz + 0.37), (-1.5, ry0 + 0.27, tz + 0.37), (-1.4, ry0 + 0.27, tz + 0.29)], 0.012, "blk", g, segs=6)
    for i in range(3):
        for j in range(2):
            B(-1.05 + i * 0.17, -0.9 + i * 0.17, ry0 + 0.14 + j * 0.09, ry0 + 0.22 + j * 0.09, tz, tz + 0.05 + 0.02 * ((i + j) % 2), "agave", g, bevel=0.003)
            B(-1.0 + i * 0.17, -0.95 + i * 0.17, ry0 + 0.139 + j * 0.09, ry0 + 0.221 + j * 0.09, tz, tz + 0.052 + 0.02 * ((i + j) % 2), "wcloth", g)
    B(-0.85, -0.6, ry0 + 0.34, ry0 + 0.5, tz, tz + 0.12, "blk", g, bevel=0.006)                    # scanner radio
    B(-0.82, -0.7, ry0 + 0.5, ry0 + 0.503, tz + 0.05, tz + 0.1, "em_green", g)
    mk.tube([(-0.63, ry0 + 0.4, tz + 0.12), (-0.63, ry0 + 0.4, tz + 0.42)], 0.004, "steel", g, segs=5)
    # ---- weapons wall (east)
    gz0, gz1 = BF + 0.95, BF + 2.35
    B(rx1 - 0.014, rx1, -3.75, -0.85, gz0, gz1, "peg", g)
    for (ya, yb, za, zb) in ((-3.78, -0.82, gz1, gz1 + 0.03), (-3.78, -0.82, gz0 - 0.03, gz0), (-3.78, -3.75, gz0, gz1), (-0.85, -0.82, gz0, gz1)):
        B(rx1 - 0.022, rx1, ya, yb, za, zb, "metal", g)
    rifle(-3.05, BF + 2.12, g)
    rifle(-1.75, BF + 2.12, g)
    rifle(-3.05, BF + 1.78, g)
    rifle(-1.9, BF + 1.8, g, kind="smg")
    rifle(-3.25, BF + 1.45, g, kind="smg")
    for i in range(4):
        rifle(-2.55 + i * 0.36, BF + 1.42, g, kind="pistol")
    B(rx1 - 0.2, rx1 - 0.014, -3.6, -2.3, BF + 1.1, BF + 1.12, "metal", g)
    for i in range(6):
        B(rx1 - 0.17, rx1 - 0.05, -3.55 + i * 0.2, -3.42 + i * 0.2, BF + 1.12, BF + 1.2, "agave" if i % 3 else "linen", g, bevel=0.004)
    for i in range(5):
        B(rx1 - 0.05, rx1 - 0.02, -1.95 + i * 0.1, -1.89 + i * 0.1, BF + 1.02, BF + 1.2, "metal", g, bevel=0.004, rot=[("x", 6)])
    mk.light(g, (rx1 - 0.7, -2.3, BF + 2.35), (255, 210, 170), 1.8, 3.4)
    B(rx1 - 0.16, rx1 - 0.02, -3.2, -1.4, gz1 + 0.05, gz1 + 0.09, "metal", g, bevel=0.006)
    B(rx1 - 0.15, rx1 - 0.03, -3.15, -1.45, gz1 + 0.04, gz1 + 0.05, "em_warm", g)
    # hard cases + ammo cans under the weapons
    B(rx1 - 0.82, rx1 - 0.06, -3.7, -2.55, BF, BF + 0.34, "blk", g, bevel=0.03)
    B(rx1 - 0.78, rx1 - 0.1, -3.6, -2.7, BF + 0.34, BF + 0.62, "blk", g, bevel=0.03, rot=[("z", 4)])
    for yv in (-3.4, -2.85):
        B(rx1 - 0.835, rx1 - 0.82, yv - 0.04, yv + 0.04, BF + 0.2, BF + 0.28, "steel", g, bevel=0.004)
    B(rx1 - 0.84, rx1 - 0.82, -3.25, -3.0, BF + 0.14, BF + 0.17, "metal", g, bevel=0.006)
    for i in range(3):
        B(rx1 - 0.38, rx1 - 0.08, -2.35 + i * 0.36, -2.19 + i * 0.36, BF, BF + 0.26, "agave", g, bevel=0.008)
        B(rx1 - 0.3, rx1 - 0.16, -2.33 + i * 0.36, -2.21 + i * 0.36, BF + 0.26, BF + 0.29, "metal", g, bevel=0.006)
    mk.colbox(rx1 - 0.84, rx1, -3.7, -1.3, BF, BF + 0.62, 2)
    # lockers at the north-east corner
    for i in range(2):
        x0 = 0.74 + i * 0.47
        B(x0, x0 + 0.46, ry1 - 0.5, ry1, BF + 0.05, BF + 1.95, "steel", g, bevel=0.006)
        B(x0 + 0.02, x0 + 0.44, ry1 - 0.512, ry1 - 0.5, BF + 0.08, BF + 1.92, "steel", g, bevel=0.004)
        for k in range(5):
            B(x0 + 0.1, x0 + 0.36, ry1 - 0.515, ry1 - 0.512, BF + 1.6 + k * 0.04, BF + 1.615 + k * 0.04, "blk", g)
        B(x0 + 0.38, x0 + 0.4, ry1 - 0.53, ry1 - 0.512, BF + 1.0, BF + 1.12, "metal", g, bevel=0.004)
        legs4(x0, x0 + 0.46, ry1 - 0.5, ry1, BF, BF + 0.05, 0.04, "metal", g)
    mk.colbox(0.74, 1.67, ry1 - 0.5, ry1, BF, BF + 1.95, 2)
    # ---- centre table with map, laptop, cash; pendant lamp; stools
    tx0, tx1, ty0, ty1, tzt = -2.35, -0.75, -2.6, -1.6, BF + 0.9
    B(tx0, tx1, ty0, ty1, tzt - 0.04, tzt, "steel", g, bevel=0.006)
    legs4(tx0, tx1, ty0, ty1, BF, tzt - 0.04, 0.05, "metal", g, inset=0.04)
    B(tx0 + 0.06, tx1 - 0.06, ty0 + 0.06, ty1 - 0.06, BF + 0.2, BF + 0.22, "metal", g)
    mk.colbox(tx0, tx1, ty0, ty1, BF, tzt, 2)
    mk.quadn([(-2.25, -1.7, tzt + 0.002), (-1.55, -1.7, tzt + 0.002), (-1.55, -2.4, tzt + 0.002), (-2.25, -2.4, tzt + 0.002)], "map", g, (0, 0, 1))
    C(-2.2, -1.72, tzt + 0.002, tzt + 0.03, 0.03, "brass", g, segs=12)
    C(-1.6, -2.38, tzt + 0.002, tzt + 0.03, 0.03, "brass", g, segs=12)
    # laptop: base + lid (opened ~105 deg), screen faces -X toward a stool on the west side? faces +Y viewer on the north side
    lx0_, ly0_ = -1.38, -2.25
    B(lx0_, lx0_ + 0.34, ly0_, ly0_ + 0.24, tzt, tzt + 0.016, "metal", g, bevel=0.004)
    B(lx0_ + 0.02, lx0_ + 0.32, ly0_ + 0.07, ly0_ + 0.22, tzt + 0.016, tzt + 0.018, "keycap", g)
    tilt = math.radians(15)
    yb_, zb_ = ly0_ + 0.005, tzt + 0.016
    yt_, zt_ = yb_ - 0.23 * math.sin(tilt), zb_ + 0.23 * math.cos(tilt)
    mk.poly([(lx0_, yb_ - 0.008, zb_), (lx0_ + 0.34, yb_ - 0.008, zb_), (lx0_ + 0.34, yt_ - 0.008, zt_), (lx0_, yt_ - 0.008, zt_),
             (lx0_, yb_, zb_), (lx0_ + 0.34, yb_, zb_), (lx0_ + 0.34, yt_, zt_), (lx0_, yt_, zt_)],
            [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], "metal", g)
    u0, v0, u1, v1 = [c / 1024.0 for c in mats.DUI["aux"]]
    e = 0.0015
    mk.quadn([(lx0_ + 0.33, yb_ + e - 0.01 * math.sin(tilt), zb_ + 0.01), (lx0_ + 0.01, yb_ + e - 0.01 * math.sin(tilt), zb_ + 0.01),
              (lx0_ + 0.01, yt_ + e + 0.01 * math.sin(tilt), zt_ - 0.01), (lx0_ + 0.33, yt_ + e + 0.01 * math.sin(tilt), zt_ - 0.01)],
             "dui", g, (0, 1, 0.3), uv=((u0, v1), (u1, v1), (u1, v0), (u0, v0)))
    for i in range(4):
        B(-1.0 + (i % 2) * 0.09, -0.93 + (i % 2) * 0.09, -1.95 + (i // 2) * 0.17, -1.8 + (i // 2) * 0.17, tzt, tzt + 0.04 + 0.015 * i, "agave", g, bevel=0.003)
    C(-1.75, -1.9 + 0.0, tzt, tzt + 0.09, 0.04, "ceramic", g, segs=16, bevel=0.006)
    px_, py_ = (tx0 + tx1) / 2, (ty0 + ty1) / 2
    mk.tube([(px_, py_, BC), (px_, py_, BC - 0.75)], 0.006, "blk", g, segs=6)
    C(px_, py_, BC - 0.95, BC - 0.75, 0.22, "metal", g, r2=0.05, segs=28, caps=False)
    C(px_, py_, BC - 0.95, BC - 0.75, 0.215, "em_soft", g, r2=0.045, segs=28, caps=False, flip=True)
    S(px_, py_, BC - 0.86, 0.04, "em_warm", g, segs=12, rings=8)
    mk.light(g, (px_, py_, BC - 1.05), (255, 200, 140), 3.0, 4.6, shadows=True)
    for (sx_, sy_) in ((tx0 + 0.4, ty1 + 0.42), (tx1 - 0.4, ty1 + 0.42)):
        C(sx_, sy_, BF + 0.6, BF + 0.65, 0.17, "blk", g, segs=22, bevel=0.012)
        C(sx_, sy_, BF + 0.02, BF + 0.6, 0.02, "steel", g, segs=10)
        C(sx_, sy_, BF, BF + 0.02, 0.17, "steel", g, segs=22, bevel=0.005)
        C(sx_, sy_, BF + 0.2, BF + 0.215, 0.13, "steel", g, segs=22)
        mk.colbox(sx_ - 0.15, sx_ + 0.15, sy_ - 0.15, sy_ + 0.15, BF, BF + 0.65, 2)
    # floor cable + power strip
    mk.tube([(rx0 + 0.5, -3.2, BF + 0.012), (rx0 + 1.1, -3.5, BF + 0.012), (-3.9, -3.25, BF + 0.012)], 0.012, "blk", g, segs=6)
    B(-4.0, -3.7, -3.3, -3.24, BF, BF + 0.035, "wcloth", g, bevel=0.006)
    B(-3.96, -3.94, -3.275, -3.265, BF + 0.035, BF + 0.038, "em_red", g)


# ----------------------------------------------------------------------------- props (own local frames)
def props():
    # ---- bed: origin = centre of the footprint on the floor; head toward -X
    g = "p_bed"
    hx, hy = L.BED_HALF
    B(-hx, hx, -hy, hy, 0.0, 0.06, "blk", g)                                    # base board: the lid of the stair opening
    B(-hx + 0.06, hx - 0.06, -hy + 0.06, hy - 0.06, 0.06, 0.14, "blk", g)
    B(-hx, hx, -hy, hy, 0.14, 0.31, "walnut", g, bevel=0.012)
    B(-hx + 0.03, hx - 0.03, -hy + 0.04, hy - 0.04, 0.31, 0.52, "wcloth", g, bevel=0.05)
    B(-0.5, hx - 0.01, -hy + 0.005, hy - 0.005, 0.36, 0.585, "sage", g, bevel=0.05)
    B(-0.62, -0.42, -hy + 0.01, hy - 0.01, 0.50, 0.60, "wcloth", g, bevel=0.035)
    for sgn in (-1, 1):
        y0, y1 = sorted((sgn * 0.08, sgn * 0.9))
        B(-hx + 0.08, -0.68, y0, y1, 0.5, 0.66, "wcloth", g, bevel=0.07, rot=[("y", -10)], pivot=(-0.9, 0, 0.52))
    B(-0.86, -0.7, -0.28, 0.28, 0.56, 0.84, "linen", g, bevel=0.06, rot=[("y", -24)], pivot=(-0.78, 0, 0.56))
    B(0.55, 0.98, -hy - 0.002, hy + 0.002, 0.40, 0.60, "linen", g, bevel=0.03)

    # ---- hidden door: origin = bottom centre of the leaf on the landing-side wall face; front = +Y
    g = "p_door"
    dw = (L.SDOOR_X1 - L.SDOOR_X0) / 2 - L.GAP
    hgt = L.SDOOR_H - L.GAP
    B(-dw, dw, -0.014, 0.0, 0.0, hgt, "trowel_f", g, uvoff=L.DOOR_POS_CLOSED)
    B(-dw, dw, -L.DOOR_THICK, -0.014, 0.0, hgt, "steel", g)
    yb = -L.DOOR_THICK
    for (xa, xb, za, zb) in ((-dw, dw, 0.0, 0.08), (-dw, dw, hgt - 0.08, hgt), (-dw, -dw + 0.08, 0.08, hgt - 0.08), (dw - 0.08, dw, 0.08, hgt - 0.08),
                             (-dw + 0.08, dw - 0.08, 0.72, 0.78), (-dw + 0.08, dw - 0.08, 1.42, 1.48)):
        B(xa, xb, yb - 0.025, yb, za, zb, "metal", g, bevel=0.004)
    C(0.0, yb - 0.02, 1.1 - 0.012, 1.1 + 0.012, 0.13, "metal", g, axis="y", segs=28)
    C(0.0, yb - 0.035, 1.1 - 0.012, 1.1 + 0.012, 0.035, "steel", g, axis="y", segs=16)
    for k in range(3):
        a = k * math.pi / 3
        mk.tube([(0.115 * math.cos(a), yb - 0.035, 1.1 + 0.115 * math.sin(a)), (-0.115 * math.cos(a), yb - 0.035, 1.1 - 0.115 * math.sin(a))], 0.008, "steel", g, segs=6)
    for (x, z) in ((-0.3, 0.42), (0.3, 0.42), (-0.3, 1.8), (0.3, 1.8)):
        B(x - 0.07, x + 0.07, yb - 0.035, yb, z - 0.035, z + 0.035, "metal", g, bevel=0.006)
        C(x, yb - 0.04, z - 0.004, z + 0.004, 0.012, "steel", g, axis="y", segs=8)
    for (x, z) in ((-dw + 0.04, 0.04), (dw - 0.04, 0.04), (-dw + 0.04, hgt - 0.04), (dw - 0.04, hgt - 0.04), (-dw + 0.04, 1.1), (dw - 0.04, 1.1)):
        C(x, yb - 0.026, z - 0.003, z + 0.003, 0.012, "steel", g, axis="y", segs=8)

    # ---- keyboard panel: origin = centre of the hinge (bottom) edge on the wall face; keys stand on the inner (-Y) face
    g = "p_panel"
    n, sz, gp, th = L.PANEL_SIZE / 2 - L.GAP, L.PANEL_SIZE, L.GAP, L.PANEL_THICK
    B(-n, n, -0.008, 0.0, gp, sz - gp, "trowel_f", g, uvoff=L.PANEL_POS)
    B(-n, n, -th, -0.008, gp, sz - gp, "bronze", g)
    kz0, kz1 = 0.148, 0.332
    for (xa, xb, za, zb) in ((-0.162, 0.162, kz0 - 0.008, kz0 - 0.005), (-0.162, 0.162, kz1 + 0.005, kz1 + 0.008),
                             (-0.165, -0.162, kz0 - 0.008, kz1 + 0.008), (0.162, 0.165, kz0 - 0.008, kz1 + 0.008)):
        B(xa, xb, -th - 0.0015, -th, za, zb, "metal", g)
    B(-0.16, 0.16, -th - 0.002, -th, kz0 - 0.004, kz1 + 0.004, "blk", g)
    B(-0.12, 0.12, -th - 0.002, -th, 0.03, 0.12, "metal", g, bevel=0.0008)
    for i in range(9):
        B(-0.1, 0.1, -th - 0.0028, -th - 0.002, 0.04 + i * 0.008, 0.044 + i * 0.008, "blk", g)
    for (x, z) in ((-0.15, 0.02), (0.15, 0.02), (-0.15, 0.13), (0.15, 0.13)):
        C(x, -th - 0.001, z - 0.002, z + 0.002, 0.005, "steel", g, axis="y", segs=8)
    mk.tube([(-0.165, -0.004, 0.004), (0.165, -0.004, 0.004)], 0.004, "steel", g, segs=6)

    # ---- keys: origin = centre of the key base on the plate; legend faces -Y
    for i, (kid, kx, kz, kw) in enumerate(key_layout()):
        g = "p_key_" + kid.lower()
        a, b = kw / 2 - 0.0015, 0.0125
        B(-a, a, -0.0085, 0.0, -b, b, "keycap", g, bevel=0.002)
        cx, cy, cw, ch = mats.key_cell(i)
        u0, v0, u1, v1 = cx / 1024.0, cy / 1024.0, (cx + cw) / 1024.0, (cy + ch) / 1024.0
        ta, tb = a - 0.002, b - 0.002
        mk.quadn([(ta, -0.0087, -tb), (-ta, -0.0087, -tb), (-ta, -0.0087, tb), (ta, -0.0087, tb)], "keys", g, (0, -1, 0),
                 uv=((u0, v0), (u1, v0), (u1, v1), (u0, v1)))

    # ---- lamp (off / on): origin = centre of the foot on the ledge
    for g, lit in (("p_lamp_off", False), ("p_lamp_on", True)):
        C(0, 0, 0.0, 0.015, 0.065, "brass", g, segs=24, bevel=0.004)
        S(0, 0, 0.125, 0.098, "ceramic", g, scale=(1, 1, 1.12), segs=24, rings=14)
        C(0, 0, 0.225, 0.27, 0.014, "brass", g, segs=12)
        C(0, 0, 0.27, 0.3, 0.02, "brass", g, segs=12)
        sm = "em_soft" if lit else "shade"
        C(0, 0, 0.26, 0.47, 0.15, sm, g, r2=0.115, segs=32, caps=False)
        C(0, 0, 0.26, 0.47, 0.147, sm, g, r2=0.112, segs=32, caps=False, flip=True)
        for z, r in ((0.262, 0.149), (0.468, 0.114)):
            C(0, 0, z - 0.003, z + 0.003, r + 0.002, "brass", g, segs=32, caps=False)
        S(0, 0, 0.36, 0.035, "em_warm" if lit else "wcloth", g, segs=12, rings=8)
        mk.tube([(0.06, 0.0, 0.01), (0.11, 0.0, 0.004), (0.2, -0.02, 0.004)], 0.003, "blk", g, segs=5)
        if lit:
            mk.light(g, (0, 0, 0.40), (255, 196, 130), 3.2, 5.5)


def key_layout():
    """[(id, x, z, width)] on the panel's inner face (panel-local x, z). Row nearest the wall first."""
    pitch, z0, zp = 0.031, 0.165, 0.033
    out = []
    for r, row in enumerate(mats.KEY_ROWS):
        for c, k in enumerate(row):
            out.append((k, 0.1395 - (c + mats.KEY_ROW_OFFSET[r]) * pitch, z0 + r * zp, pitch - 0.004))
    for k, c0, wd in mats.KEY_SPECIAL:
        out.append((k, 0.1395 - (c0 + (wd - 1) / 2.0) * pitch, z0 + len(mats.KEY_ROWS) * zp, wd * pitch - 0.004))
    return out


def build_all():
    ext()
    house()
    hfurn()
    base()
    vault()
    props()
