"""Tiny modelling kit on top of Blender's bmesh, used by scene.py.

Everything is built in house-local metres (see layout.py). A model is a list of
"pieces"; each piece is one material's triangles with per-corner normals. UVs are
either box-projected at export time (world-scale tiling) or explicit.
"""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

PIECES = []      # dicts: group, mat, P (n,3), Nn (n,3), UV (n,2) or None, uvrot, uvoff
COLS = []        # collision boxes: (x0, x1, y0, y1, z0, z1, room)
SUBDIV = 0.45
LIGHTS = []      # dicts: group, pos, rgb, intensity, falloff, shadows, kind, dir, cone, hours


def _emit(bm, mat, group, smooth=40.0, uvrot=0, explicit=False, uvoff=(0.0, 0.0, 0.0), ao=1.0):
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new("abg_tmp")
    bm.to_mesh(me)
    n = len(me.loops)
    if n == 0:
        bpy.data.meshes.remove(me)
        bm.free()
        return
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.set_sharp_from_angle(angle=math.radians(smooth))
    vi = np.zeros(n, np.int32)
    me.loops.foreach_get("vertex_index", vi)
    co = np.zeros(len(me.vertices) * 3, np.float64)
    me.vertices.foreach_get("co", co)
    nr = np.zeros(n * 3, np.float64)
    me.corner_normals.foreach_get("vector", nr)
    uv = None
    if explicit and me.uv_layers:
        uv = np.zeros(n * 2, np.float64)
        me.uv_layers[0].data.foreach_get("uv", uv)
        uv = uv.reshape(-1, 2)
    PIECES.append(dict(group=group, mat=mat, P=co.reshape(-1, 3)[vi], Nn=nr.reshape(-1, 3), UV=uv, uvrot=uvrot,
                       uvoff=np.array(uvoff, float), ao=ao))
    bpy.data.meshes.remove(me)
    bm.free()


def _xform(bm, rot=None, pivot=(0, 0, 0)):
    """rot: list of (axis, degrees) applied in order about pivot."""
    if not rot:
        return
    m = Matrix.Identity(4)
    for axis, deg in rot:
        m = Matrix.Rotation(math.radians(deg), 4, axis.upper()) @ m
    p = Vector(pivot)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(p) @ m @ Matrix.Translation(-p), verts=bm.verts[:])


def box(x0, x1, y0, y1, z0, z1, mat, group, bevel=0.0, seg=2, rot=None, pivot=None, uvrot=0, col=None, smooth=40.0,
        uvoff=(0, 0, 0)):
    """Axis-aligned box, optionally with rounded edges. col=<room id> also registers a collision box."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts[:])
    bmesh.ops.translate(bm, vec=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), verts=bm.verts[:])
    if bevel > 0:
        b = min(bevel, sx * 0.49, sy * 0.49, sz * 0.49)
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=b, offset_type="OFFSET", segments=seg, profile=0.5, affect="EDGES",
                        clamp_overlap=True)
    elif max(sx, sy, sz) > 1.2:
        # long plain boxes get extra vertices so baked ambient occlusion has something to shade
        for ax, ln in ((0, sx), (1, sy), (2, sz)):
            cuts = int(math.ceil(ln / SUBDIV)) - 1
            if cuts > 0:
                es = [e for e in bm.edges if abs((e.verts[0].co - e.verts[1].co)[ax]) > ln * 0.5]
                bmesh.ops.subdivide_edges(bm, edges=es, cuts=cuts, use_grid_fill=True)
    _xform(bm, rot, pivot if pivot is not None else ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    _emit(bm, mat, group, smooth=smooth, uvrot=uvrot, uvoff=uvoff)
    if col is not None:
        COLS.append((min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1), col))


def cyl(cx, cy, z0, z1, r, mat, group, r2=None, segs=24, axis="z", rot=None, pivot=None, caps=True, bevel=0.0, smooth=50.0,
        flip=False):
    """Cylinder / cone frustum from z0 to z1 along Z at (cx, cy); 'axis' re-orients it afterwards about its centre."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=segs, radius1=r, radius2=r if r2 is None else r2,
                          depth=abs(z1 - z0))
    bmesh.ops.translate(bm, vec=(cx, cy, (z0 + z1) / 2), verts=bm.verts[:])
    if bevel > 0:
        edges = [e for e in bm.edges if len(e.link_faces) == 2 and abs(e.link_faces[0].normal.z - e.link_faces[1].normal.z) > 0.5]
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, offset_type="OFFSET", segments=2, profile=0.5, affect="EDGES")
    c = (cx, cy, (z0 + z1) / 2)
    if axis == "x":
        _xform(bm, [("y", 90)], c)
    elif axis == "y":
        _xform(bm, [("x", 90)], c)
    _xform(bm, rot, pivot if pivot is not None else c)
    if flip:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    _emit(bm, mat, group, smooth=smooth)


def sphere(cx, cy, cz, r, mat, group, scale=(1, 1, 1), segs=20, rings=12, noise=0.0, seed=0, smooth=80.0):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=r)
    if noise > 0:
        rng = np.random.default_rng(seed)
        for v in bm.verts:
            d = Vector(v.co).normalized()
            k = 1.0 + noise * (math.sin(d.x * 5.1 + seed) * math.cos(d.y * 4.3 + seed * 2) + 0.6 * math.sin(d.z * 7.7 + seed * 3))
            v.co = v.co * k
    bmesh.ops.scale(bm, vec=scale, verts=bm.verts[:])
    bmesh.ops.translate(bm, vec=(cx, cy, cz), verts=bm.verts[:])
    _emit(bm, mat, group, smooth=smooth)


def poly(verts, faces, mat, group, uvrot=0, smooth=30.0, rot=None, pivot=(0, 0, 0)):
    """Free-form mesh from vertex list and faces (index tuples, CCW seen from outside)."""
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in verts]
    for f in faces:
        try:
            bm.faces.new([vs[i] for i in f])
        except ValueError:
            pass
    bm.normal_update()
    _xform(bm, rot, pivot)
    _emit(bm, mat, group, smooth=smooth, uvrot=uvrot)


def quad(p0, p1, p2, p3, mat, group, uv=((0, 0), (1, 0), (1, 1), (0, 1))):
    """Single quad with explicit UVs (p0..p3 CCW seen from the visible side). UV origin is the top-left of the image."""
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in (p0, p1, p2, p3)]
    f = bm.faces.new(vs)
    lay = bm.loops.layers.uv.new("uv")
    for loop, t in zip(f.loops, uv):
        loop[lay].uv = t
    bm.normal_update()
    _emit(bm, mat, group, explicit=True)


def quadn(pts, mat, group, normal, uv=((0, 0), (1, 0), (1, 1), (0, 1))):
    """Like quad(), but the winding is fixed up so the face looks toward 'normal'. pts/uv stay paired."""
    p = [Vector(q) for q in pts]
    n = (p[1] - p[0]).cross(p[2] - p[0])
    if n.dot(Vector(normal)) < 0:
        pts, uv = list(pts)[::-1], list(uv)[::-1]
    quad(pts[0], pts[1], pts[2], pts[3], mat, group, uv=uv)


def tube(points, r, mat, group, segs=10):
    """Round tube along a polyline (lamp arms, faucet, rods)."""
    for a, b in zip(points[:-1], points[1:]):
        a, b = Vector(a), Vector(b)
        d = b - a
        ln = d.length
        if ln < 1e-6:
            continue
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r, depth=ln)
        q = Vector((0, 0, 1)).rotation_difference(d.normalized())
        bmesh.ops.transform(bm, matrix=Matrix.Translation((a + b) / 2) @ q.to_matrix().to_4x4(), verts=bm.verts[:])
        _emit(bm, mat, group, smooth=60.0)
        sphere(b.x, b.y, b.z, r, mat, group, segs=segs, rings=6)


def wall(axis, at, thick, u0, u1, z0, z1, holes, mat, group, uvrot=0):
    """Vertical wall slab with rectangular holes.

    axis 'x': wall runs along X at y in [at, at+thick];  axis 'y': runs along Y at x in [at, at+thick].
    holes: list of (ua, ub, za, zb).
    """
    cuts_u = sorted({u0, u1} | {h[0] for h in holes} | {h[1] for h in holes})
    cuts_z = sorted({z0, z1} | {h[2] for h in holes} | {h[3] for h in holes})
    for i in range(len(cuts_u) - 1):
        ua, ub = cuts_u[i], cuts_u[i + 1]
        run = None
        for j in range(len(cuts_z) - 1):
            za, zb = cuts_z[j], cuts_z[j + 1]
            um, zm = (ua + ub) / 2, (za + zb) / 2
            solid = not any(h[0] < um < h[1] and h[2] < zm < h[3] for h in holes)
            if solid:
                run = [za, zb] if run is None else [run[0], zb]
            if (not solid or j == len(cuts_z) - 2) and run is not None:
                if axis == "x":
                    box(ua, ub, at, at + thick, run[0], run[1], mat, group, uvrot=uvrot)
                else:
                    box(at, at + thick, ua, ub, run[0], run[1], mat, group, uvrot=uvrot)
                run = None


def light(group, pos, rgb, intensity, falloff, shadows=False, kind="point", direction=(0, 0, -1), cone=(30, 55), hours=None,
          volume=0.0):
    LIGHTS.append(dict(group=group, pos=tuple(pos), rgb=tuple(rgb), intensity=float(intensity), falloff=float(falloff),
                       shadows=shadows, kind=kind, dir=tuple(direction), cone=cone, hours=hours, volume=volume))


def colbox(x0, x1, y0, y1, z0, z1, room):
    COLS.append((min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1), room))


def take(group_prefix=None):
    """Pop and return pieces (optionally only groups starting with a prefix)."""
    global PIECES
    if group_prefix is None:
        out, PIECES = PIECES, []
        return out
    out = [p for p in PIECES if p["group"].startswith(group_prefix)]
    PIECES = [p for p in PIECES if not p["group"].startswith(group_prefix)]
    return out
