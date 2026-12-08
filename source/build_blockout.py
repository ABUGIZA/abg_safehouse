"""PHASE 0 grey blockout for abg_safehouse.

Run with Blender's Python (needs the Sollumz szio/pymateria libraries):
    blender -b --python build_blockout.py -- <vanilla cs4_07_0.ybn> <stream dir>

Writes into the stream dir:
    abg_sh_bo_ext.ydr / abg_sh_bo_house.ydr / abg_sh_bo_base.ydr   grey meshes
    abg_safehouse.ybn        MLO collision
    abg_safehouse.ytyp       archetypes + MLO rooms/portals
    abg_safehouse.ymap       places the MLO in Sandy Shores
    cs4_07_0.ybn             vanilla terrain collision with the stair hole cut
and build_info.json next to this script.
"""
import dataclasses
import json
import math
import os
import struct
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import layout as L  # noqa: E402

from szio.gta5 import (  # noqa: E402
    Archetype, ArchetypeAssetType, ArchetypeType, AssetBoundBvh, AssetBoundComposite,
    AssetBoundGeometry, AssetDrawable, AssetFormat, AssetMapTypes, AssetTarget, AssetVersion,
    BoundPrimitive, BoundPrimitiveType, BoundVertex, CollisionFlags, CollisionMaterial,
    CollisionMaterialFlags, Geometry, LodLevel, MloPortal, MloRoom, Model, RenderBucket,
    ShaderGroup, ShaderInst, ShaderParameter, save_asset, try_load_asset,
)
from szio.gta5.drawables import VertexDataType  # noqa: E402
from szio.gta5.entities import (  # noqa: E402
    Entity, EntityFlags, EntityLodLevel, EntityMloInstance, EntityMloInstanceFlags, EntityPriorityLevel,
)
from szio.gta5.maps import AssetMapData, MapContentFlags, MapFlags  # noqa: E402
from szio.gta5.textures import EmbeddedTexture  # noqa: E402
from szio.types import DataSource, Quaternion, Vector  # noqa: E402

TARGET = [AssetTarget(AssetFormat.NATIVE, AssetVersion.GEN8)]
MAT_CONCRETE = 1          # index in the GTA collision material table (CONCRETE)
NAME = "abg_safehouse"


# --------------------------------------------------------------------------- parts
class Part:
    def __init__(self, corners, group, colour, room, stairs=False, collide=True):
        self.c = np.array(corners, dtype=np.float64)  # 8 corners: bottom 4 CCW, top 4 CCW
        self.group, self.colour, self.room, self.stairs, self.collide = group, colour, room, stairs, collide

    QUADS = ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))

    def quads(self):
        for q in self.QUADS:
            yield self.c[list(q)]


def box(x0, x1, y0, y1, z0, z1, group, colour, room, **kw):
    return Part([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                 (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], group, colour, room, **kw)


def wedge_x(x0, x1, y0, y1, zb0, zb1, zt0, zt1, group, colour, room, **kw):
    """Box whose bottom/top heights differ at x0 and x1."""
    return Part([(x0, y0, zb0), (x1, y0, zb1), (x1, y1, zb1), (x0, y1, zb0),
                 (x0, y0, zt0), (x1, y0, zt1), (x1, y1, zt1), (x0, y1, zt0)], group, colour, room, **kw)


def build_parts():
    P = []
    hx, hy, w = L.HX, L.HY, L.WALL
    lw = w / 2  # leaf thickness: outer leaf -> exterior mesh, inner leaf -> house room mesh
    H = L.CEIL

    # --- exterior shell (limbo) ---
    # plinth core (visual only), left open above the stairwell so it does not cap the stair opening
    sx0, sx1, sy0, sy1 = L.STAIR_BOT_X, L.STAIR_TOP_X + w, L.OPEN_Y0 - w, L.OPEN_Y1 + w
    for (x0, x1, y0, y1) in ((-hx, sx0, -hy, hy), (sx1, hx, -hy, hy), (sx0, sx1, -hy, sy0), (sx0, sx1, sy1, hy)):
        P.append(box(x0, x1, y0, y1, -0.9, -L.SLAB, "ext", "grey", 0, collide=False))
    for (x0, x1, y0, y1) in ((-hx, hx, -hy, -hy + lw), (-hx, hx, hy - lw, hy), (-hx, -hx + lw, -hy, hy), (hx - lw, hx, -hy, hy)):
        P.append(box(x0, x1, y0, y1, -0.9, 0.0, "ext", "grey", 0))                            # plinth skirt
    P.append(box(-hx, hx, -hy, hy, H + 0.05, H + 0.25, "ext", "grey", 0))                     # roof
    # outer wall leafs; front (-Y) has the door gap
    P.append(box(-hx, L.DOOR_X0, -hy, -hy + lw, 0, H + 0.05, "ext", "grey", 0))
    P.append(box(L.DOOR_X1, hx, -hy, -hy + lw, 0, H + 0.05, "ext", "grey", 0))
    P.append(box(L.DOOR_X0, L.DOOR_X1, -hy, -hy + lw, L.DOOR_H, H + 0.05, "ext", "grey", 0))
    P.append(box(-hx, hx, hy - lw, hy, 0, H + 0.05, "ext", "grey", 0))
    P.append(box(-hx, -hx + lw, -hy + lw, hy - lw, 0, H + 0.05, "ext", "grey", 0))
    P.append(box(hx - lw, hx, -hy + lw, hy - lw, 0, H + 0.05, "ext", "grey", 0))
    P.append(box(L.DOOR_X0 - 0.3, L.DOOR_X1 + 0.3, -hy - 0.6, -hy, -0.9, 0.0, "ext", "grey", 0))        # door step 2
    P.append(box(L.DOOR_X0 - 0.3, L.DOOR_X1 + 0.3, -hy - 1.2, -hy - 0.6, -0.9, -0.2, "ext", "grey", 0))  # door step 1

    # --- house room (1) ---
    ix, iy = hx - lw, hy - lw
    P.append(box(-ix, L.DOOR_X0, -iy, -iy + lw, 0, H, "house", "grey", 1))
    P.append(box(L.DOOR_X1, ix, -iy, -iy + lw, 0, H, "house", "grey", 1))
    P.append(box(L.DOOR_X0, L.DOOR_X1, -iy, -iy + lw, L.DOOR_H, H, "house", "grey", 1))
    P.append(box(-ix, ix, iy - lw, iy, 0, H, "house", "grey", 1))
    P.append(box(-ix, -ix + lw, -iy + lw, iy - lw, 0, H, "house", "grey", 1))
    P.append(box(ix - lw, ix, -iy + lw, iy - lw, 0, H, "house", "grey", 1))
    P.append(box(-ix, ix, -iy, iy, H, H + 0.05, "house", "grey", 1))                          # ceiling
    # bedroom partition with a doorway
    in_y = hy - w
    P.append(box(L.PART_X0, L.PART_X1, -in_y, L.PART_DOOR_Y0, 0, H, "house", "grey", 1))
    P.append(box(L.PART_X0, L.PART_X1, L.PART_DOOR_Y1, in_y, 0, H, "house", "grey", 1))
    P.append(box(L.PART_X0, L.PART_X1, L.PART_DOOR_Y0, L.PART_DOOR_Y1, 2.1, H, "house", "grey", 1))
    # floor slab around the stair opening
    s = -L.SLAB
    P.append(box(-ix, L.CHAMFER_X0, -iy, iy, s, 0, "house", "grey", 1))                       # west of chamfer (full width)
    P.append(box(L.OPEN_X1, ix, -iy, iy, s, 0, "house", "grey", 1))                           # east of opening
    P.append(box(L.CHAMFER_X0, L.OPEN_X1, -iy, L.OPEN_Y0, s, 0, "house", "grey", 1))          # south of opening
    P.append(box(L.CHAMFER_X0, L.OPEN_X1, L.OPEN_Y1, iy, s, 0, "house", "grey", 1))           # north of opening
    # chamfered slab edge above the stair (keeps HEADROOM)
    zc0 = L.stair_z(L.CHAMFER_X0 + 1e-6) + L.HEADROOM
    zc1 = L.stair_z(L.NOTCH_X0) + L.HEADROOM
    P.append(wedge_x(L.CHAMFER_X0, L.NOTCH_X0, L.OPEN_Y0, L.OPEN_Y1, max(zc0, s), min(zc1, -0.03), 0, 0, "house", "grey", 1))

    # --- basement room (2) ---
    bf, bc = L.BASE_FLOOR, L.BASE_CEIL
    y0, y1 = L.OPEN_Y0, L.OPEN_Y1
    # stair: solid wedge, top face is the walking ramp
    P.append(wedge_x(L.STAIR_BOT_X, L.STAIR_TOP_X, y0, y1, bf - 0.2, bf - 0.2, bf + L.BOT_DROP, -L.TOP_DROP, "base", "orange", 2, stairs=True))
    # stair side walls + end wall, up to the underside of the house slab
    P.append(box(L.STAIR_BOT_X, L.STAIR_TOP_X + w, y0 - w, y0, bf - 0.2, s, "base", "blue", 2))
    P.append(box(L.STAIR_BOT_X, L.STAIR_TOP_X + w, y1, y1 + w, bf - 0.2, s, "base", "blue", 2))
    P.append(box(L.STAIR_TOP_X, L.STAIR_TOP_X + w, y0, y1, bf - 0.2, s, "base", "blue", 2))
    # corridor ceiling west of CORR_LOW_X (below the terrain)
    P.append(box(L.STAIR_BOT_X, L.CORR_LOW_X, y0, y1, bc, bc + 0.2, "base", "blue", 2))
    P.append(box(L.CORR_LOW_X - 0.05, L.CORR_LOW_X, y0, y1, bc, s, "base", "blue", 2))        # riser between the two ceilings
    # landing
    lx0, lx1, ly0, ly1 = L.LAND_X0, L.LAND_X1, L.LAND_Y0, L.LAND_Y1
    P.append(box(lx0 - w, lx1 + w, ly0 - w, ly1 + w, bf - 0.2, bf, "base", "blue", 2))        # floor
    P.append(box(lx0 - w, lx1 + w, ly0 - w, ly1 + w, bc, bc + 0.2, "base", "blue", 2))        # ceiling
    P.append(box(lx0 - w, lx0, ly0, ly1, bf, bc, "base", "blue", 2))                          # west wall
    P.append(box(lx0 - w, lx1 + w, ly1, ly1 + w, bf, bc, "base", "blue", 2))                  # north wall
    P.append(box(lx1, lx1 + w, ly0, y0 - w, bf, bc, "base", "blue", 2))                       # east wall, south of stair
    P.append(box(lx1, lx1 + w, y1 + w, ly1, bf, bc, "base", "blue", 2))                       # east wall, north of stair
    # wall between landing and secret room, with the (future hidden) door gap
    P.append(box(lx0 - w, L.SDOOR_X0, ly0 - w, ly0, bf, bc, "base", "blue", 2))
    px0, px1 = L.PANEL_POS[0] - L.PANEL_SIZE / 2, L.PANEL_POS[0] + L.PANEL_SIZE / 2
    pz0, pz1, nd = L.PANEL_POS[2], L.PANEL_POS[2] + L.PANEL_SIZE, ly0 - L.NICHE_DEPTH
    P.append(box(L.SDOOR_X1, lx1 + w, ly0 - w, nd, bf, bc, "base", "blue", 2))                # wall behind the niche
    P.append(box(L.SDOOR_X1, px0, nd, ly0, bf, bc, "base", "blue", 2))                        # front layer around the niche
    P.append(box(px1, lx1 + w, nd, ly0, bf, bc, "base", "blue", 2))
    P.append(box(px0, px1, nd, ly0, bf, pz0, "base", "blue", 2))
    P.append(box(px0, px1, nd, ly0, pz1, bc, "base", "blue", 2))
    P.append(box(px0 + 0.03, px1 - 0.03, nd - 0.001, nd + 0.004, pz0 + 0.03, pz1 - 0.03, "base", "orange", 2, collide=False))   # niche back plate
    bx, by, bz = L.BUTTON_POS
    P.append(box(bx - 0.05, bx + 0.05, by - 0.02, by, bz - 0.05, bz + 0.05, "base", "orange", 2, collide=False))               # inside button
    P.append(box(L.SDOOR_X0, L.SDOOR_X1, ly0 - w, ly0, bf + L.SDOOR_H, bc, "base", "blue", 2))
    # secret room
    rx0, rx1, ry0, ry1 = L.ROOM_X0, L.ROOM_X1, L.ROOM_Y0, L.ROOM_Y1
    P.append(box(rx0 - w, rx1 + w, ry0 - w, ry1, bf - 0.2, bf, "base", "blue", 2))            # floor
    P.append(box(rx0 - w, rx1 + w, ry0 - w, ry1, bc, bc + 0.2, "base", "blue", 2))            # ceiling
    P.append(box(rx0 - w, rx0, ry0, ry1, bf, bc, "base", "blue", 2))
    P.append(box(rx1, rx1 + w, ry0, ry1, bf, bc, "base", "blue", 2))
    P.append(box(rx0 - w, rx1 + w, ry0 - w, ry0, bf, bc, "base", "blue", 2))
    # rest of the room's north wall (outside the landing wall span)
    P.append(box(rx0, lx0 - w, ry1, ry1 + w, bf, bc, "base", "blue", 2))
    P.append(box(lx1 + w, rx1, ry1, ry1 + w, bf, bc, "base", "blue", 2))
    return P


def build_props():
    """Moving props, each in its own local frame (see layout.py)."""
    hx, hy = L.BED_HALF
    g, t, n = L.GAP, L.DOOR_THICK, L.PANEL_SIZE / 2 - L.GAP
    dw = (L.SDOOR_X1 - L.SDOOR_X0) / 2 - g
    return {
        "abg_bed": [box(-hx, hx, -hy, hy, 0.0, L.BED_H, "prop", "orange", 0)],
        "abg_secretdoor": [box(-dw, dw, -t, 0.0, 0.0, L.SDOOR_H - g, "prop", "blue", 0)],
        # outer skin matches the wall; the inner slab becomes the keyboard top when the panel flips down
        "abg_keypanel": [box(-n, n, -0.008, 0.0, g, L.PANEL_SIZE - g, "prop", "blue", 0, collide=False),
                         box(-n, n, -L.PANEL_THICK + 0.006, -0.008, g, L.PANEL_SIZE - g, "prop", "orange", 0, collide=False)],
    }


def lua_layout(floor_z):
    def v(p):
        return "vec3(%.4f, %.4f, %.4f)" % tuple(p)
    b = L.DOORWAY_BOX
    return f"""-- GENERATED by source/build_blockout.py from source/layout.py. Do not edit by hand.
-- Positions are local to the house: x along the 12 m side, y along the 8 m side, z = 0 on the house floor.
ABG_LAYOUT = {{
    origin = {v((L.WORLD_X, L.WORLD_Y, floor_z))},
    heading = {L.HEADING_DEG:.3f},
    lamp = {v(L.LAMP_POS)},
    bed = {{ model = `abg_bed`, room = `abg_house`, closed = {v(L.BED_POS_CLOSED)}, slide = {v((0.0, -L.BED_SLIDE, 0.0))}, seconds = {L.BED_SECONDS} }},
    door = {{ model = `abg_secretdoor`, room = `abg_basement`, closed = {v(L.DOOR_POS_CLOSED)}, recess = {v((0.0, -L.DOOR_RECESS, 0.0))},
             slide = {v((-L.DOOR_SLIDE, 0.0, 0.0))}, seconds = {L.DOOR_SECONDS} }},
    panel = {{ model = `abg_keypanel`, room = `abg_basement`, hinge = {v(L.PANEL_POS)}, size = {L.PANEL_SIZE}, seconds = {L.PANEL_SECONDS} }},
    button = {v(L.BUTTON_POS)},
    doorway = {{ x0 = {b[0]:.3f}, x1 = {b[1]:.3f}, y0 = {b[2]:.3f}, y1 = {b[3]:.3f}, z = {L.BASE_FLOOR:.3f} }},
}}
"""


# --------------------------------------------------------------------------- textures
def dds_grid(rgb):
    n = 64
    img = np.zeros((n, n, 4), np.uint8)
    img[..., :3] = rgb[::-1]          # BGRA
    img[..., 3] = 255
    dark = (np.array(rgb[::-1]) * 0.55).astype(np.uint8)
    img[:2, :, :3] = dark
    img[:, :2, :3] = dark
    hdr = struct.pack("<4sIIIIIII44x", b"DDS ", 124, 0x1 | 0x2 | 0x4 | 0x8 | 0x1000, n, n, n * 4, 0, 1)
    pf = struct.pack("<IIIIIIII", 32, 0x41, 0, 32, 0x00FF0000, 0x0000FF00, 0x000000FF, 0xFF000000)
    caps = struct.pack("<IIII4x", 0x1000, 0, 0, 0)
    return hdr + pf + caps + img.tobytes()


COLOURS = {"grey": (170, 170, 170), "blue": (120, 150, 190), "orange": (220, 150, 70)}


def make_drawable(name, parts):
    cols = sorted({p.colour for p in parts})
    shaders, textures = [], {}
    for c in cols:
        tex = f"abg_bo_{c}"
        textures[tex] = EmbeddedTexture(tex, 64, 64, DataSource.create(dds_grid(COLOURS[c]), tex + ".dds"))
        shaders.append(ShaderInst("default", "default.sps", RenderBucket.OPAQUE, [
            ShaderParameter("diffusesampler", tex),
            ShaderParameter("matmaterialcolorscale", Vector((1.0, 0.0, 0.0, 1.0))),
            ShaderParameter("hardalphablend", Vector((1.0, 0.0, 0.0, 0.0))),
            ShaderParameter("usetessellation", Vector((0.0, 0.0, 0.0, 0.0))),
            ShaderParameter("wetnessmultiplier", Vector((1.0, 0.0, 0.0, 0.0))),
            ShaderParameter("globalanimuv1", Vector((0.0, 1.0, 0.0, 0.0))),
            ShaderParameter("globalanimuv0", Vector((1.0, 0.0, 0.0, 0.0))),
        ]))
    dt = np.dtype([("Position", "<f4", (3,)), ("Normal", "<f4", (3,)), ("Colour0", "u1", (4,)), ("TexCoord0", "<f4", (2,))])
    geoms = []
    allpos = []
    for si, c in enumerate(cols):
        verts, idx = [], []
        for p in parts:
            if p.colour != c:
                continue
            for q in p.quads():
                n = np.cross(q[1] - q[0], q[2] - q[0])
                ln = np.linalg.norm(n)
                if ln < 1e-9:
                    continue
                n = n / ln
                ax = int(np.argmax(np.abs(n)))
                ua, va = ((1, 2), (0, 2), (0, 1))[ax]
                base = len(verts)
                for v in q:
                    verts.append((tuple(v), tuple(n), (255, 255, 0, 255), (v[ua], -v[va])))
                idx += [base, base + 1, base + 2, base, base + 2, base + 3]
        vb = np.array(verts, dtype=dt)
        allpos.append(vb["Position"])
        geoms.append(Geometry(VertexDataType.DEFAULT, vb, np.array(idx, dtype=np.uint32), np.zeros(0, np.uint32), si))
    d = AssetDrawable()
    d.name = name
    d.shader_group = ShaderGroup(shaders, textures)
    d.models = {LodLevel.HIGH: [Model(0, geoms, 255, False, 0, 0)]}
    d.lod_thresholds = {LodLevel.HIGH: 9998.0, LodLevel.MEDIUM: 9998.0, LodLevel.LOW: 9998.0, LodLevel.VERYLOW: 9998.0}
    pos = np.concatenate(allpos)
    return d, pos.min(0), pos.max(0)


# --------------------------------------------------------------------------- collision
def make_collision(parts):
    verts, prims = [], []
    for p in parts:
        if not p.collide:
            continue
        flags = CollisionMaterialFlags.STAIRS if p.stairs else CollisionMaterialFlags(0)
        mat = CollisionMaterial(MAT_CONCRETE, 0, 0, p.room, 0, flags)
        for q in p.quads():
            if np.linalg.norm(np.cross(q[1] - q[0], q[2] - q[0])) < 1e-9:
                continue
            base = len(verts)
            verts += [BoundVertex(Vector(tuple(v)), None) for v in q]
            prims.append(BoundPrimitive.new_triangle(base, base + 1, base + 2, mat))
            prims.append(BoundPrimitive.new_triangle(base, base + 2, base + 3, mat))
    co = np.array([tuple(v.co) for v in verts])
    lo, hi = co.min(0), co.max(0)
    bvh = AssetBoundBvh()
    bvh.geometry_vertices, bvh.geometry_primitives = verts, prims
    bvh.geometry_center = Vector(tuple((lo + hi) / 2))
    bvh.centroid = Vector(tuple((lo + hi) / 2))
    bvh.bb_min, bvh.bb_max = Vector(tuple(lo)), Vector(tuple(hi))
    bvh.radius_around_centroid = float(np.linalg.norm(hi - lo) / 2)
    bvh.margin = 0.005
    bvh.composite_collision_type_flags = CollisionFlags(62)
    bvh.composite_collision_include_flags = CollisionFlags(133414592)
    comp = AssetBoundComposite()
    comp.children = [bvh]
    comp.bb_min, comp.bb_max = Vector(tuple(lo)), Vector(tuple(hi))
    comp.centroid = Vector(tuple((lo + hi) / 2))
    comp.radius_around_centroid = bvh.radius_around_centroid
    comp.margin = 0.005
    return comp, lo, hi


# --------------------------------------------------------------------------- terrain cut
def clip(poly, axis, value, keep_less):
    out = []
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        ina = (a[axis] <= value) if keep_less else (a[axis] >= value)
        inb = (b[axis] <= value) if keep_less else (b[axis] >= value)
        if ina:
            out.append(a)
        if ina != inb:
            t = (value - a[axis]) / (b[axis] - a[axis])
            out.append(a + t * (b - a))
    return out


def cut_terrain(src_path, out_dir, floor_z_fn):
    asset = try_load_asset(str(src_path))
    assert isinstance(asset, AssetBoundComposite)
    # 1) floor height: highest terrain point under the footprint
    zmax, zmin = -1e9, 1e9
    geoms = [k for k in asset.children if isinstance(k, AssetBoundGeometry)]
    for k in geoms:
        V = np.array([tuple(v.co) for v in k.geometry_vertices])
        for pr in k.geometry_primitives:
            if pr.primitive_type != BoundPrimitiveType.TRIANGLE:
                continue
            tri = V[list(pr.vertices)]
            loc = np.array([L.to_local(t, 0.0) for t in tri])
            if loc[:, 0].max() < -L.HX or loc[:, 0].min() > L.HX or loc[:, 1].max() < -L.HY or loc[:, 1].min() > L.HY:
                continue
            poly = [p for p in loc]
            for ax, val, less in ((0, -L.HX, False), (0, L.HX, True), (1, -L.HY, False), (1, L.HY, True)):
                poly = clip(poly, ax, val, less)
                if len(poly) < 3:
                    break
            if len(poly) >= 3:
                zs = [p[2] for p in poly]
                zmax, zmin = max(zmax, max(zs)), min(zmin, min(zs))
    floor_z = round(zmax + L.FLOOR_ABOVE_TERRAIN, 3)
    # 2) cut
    removed = added = deproc = 0
    for k in geoms:
        V = [np.array(tuple(v.co), dtype=np.float64) for v in k.geometry_vertices]
        has_col = bool(k.geometry_vertices and k.geometry_vertices[0].color is not None)
        new_prims = []
        for pr in k.geometry_primitives:
            if pr.primitive_type != BoundPrimitiveType.TRIANGLE:
                new_prims.append(pr)
                continue
            tri = [V[i] for i in pr.vertices]
            loc = [np.array(L.to_local(t, floor_z)) for t in tri]
            xs = [p[0] for p in loc]
            ys = [p[1] for p in loc]
            zs = [p[2] for p in loc]
            in_foot = max(xs) > -L.HX and min(xs) < L.HX and max(ys) > -L.HY and min(ys) < L.HY
            if in_foot and pr.material.procedural_id != 0 and max(zs) < 1.0:
                pr = dataclasses.replace(pr, material=dataclasses.replace(pr.material, procedural_id=0))
                deproc += 1
            hit = (max(xs) > L.CUT_X0 and min(xs) < L.CUT_X1 and max(ys) > L.CUT_Y0 and min(ys) < L.CUT_Y1
                   and max(zs) < 1.0 and min(zs) > -2.0)
            if not hit:
                new_prims.append(pr)
                continue
            mid = clip(clip(loc, 0, L.CUT_X0, False), 0, L.CUT_X1, True)
            inside = clip(clip(mid, 1, L.CUT_Y0, False), 1, L.CUT_Y1, True) if len(mid) >= 3 else []
            if len(inside) < 3:
                new_prims.append(pr)
                continue
            removed += 1
            pieces = [clip(loc, 0, L.CUT_X0, True), clip(loc, 0, L.CUT_X1, False),
                      clip(mid, 1, L.CUT_Y0, True), clip(mid, 1, L.CUT_Y1, False)]
            col = k.geometry_vertices[pr.vertices[0]].color if has_col else None
            for poly in pieces:
                if len(poly) < 3:
                    continue
                wp = [np.array(L.to_world(p, floor_z)) for p in poly]
                for i in range(1, len(wp) - 1):
                    a, b, c = wp[0], wp[i], wp[i + 1]
                    if np.linalg.norm(np.cross(b - a, c - a)) < 1e-5:
                        continue
                    base = len(V)
                    V += [a, b, c]
                    k.geometry_vertices += [BoundVertex(Vector(tuple(p)), col) for p in (a, b, c)]
                    new_prims.append(BoundPrimitive.new_triangle(base, base + 1, base + 2, pr.material, pr.material_color))
                    added += 1
        k.geometry_primitives = new_prims
    save_asset(asset, TARGET, Path(out_dir), L.VANILLA_YBN)
    return floor_z, zmin, zmax, removed, added, deproc


# --------------------------------------------------------------------------- ytyp / ymap
def ent(name, lod, pos=(0.0, 0.0, 0.0)):
    return Entity(name, Vector(tuple(pos)), Quaternion((1.0, 0.0, 0.0, 0.0)), 1.0, 1.0, EntityFlags(1572864),
                  abs(hash(name)) % (2 ** 32), -1, lod, 0.0, EntityLodLevel.ORPHANHD, EntityPriorityLevel.REQUIRED,
                  0, 255, 255, 0, [])


def base_arch(name, lo, hi, lod):
    c = (lo + hi) / 2
    return Archetype(name, ArchetypeType.BASE, 32, lod, 0, lod, "", "", "", "", Vector(tuple(lo)), Vector(tuple(hi)),
                     Vector(tuple(c)), float(np.linalg.norm(hi - lo) / 2), name, ArchetypeAssetType.DRAWABLE, [])


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    src_ybn, out_dir = Path(argv[0]), Path(argv[1])
    out_dir.mkdir(parents=True, exist_ok=True)

    floor_z, tz0, tz1, removed, added, deproc = cut_terrain(src_ybn, out_dir, None)

    parts = build_parts()
    groups = {"ext": "abg_sh_bo_ext", "house": "abg_sh_bo_house", "base": "abg_sh_bo_base"}
    archs, bbs = [], {}
    for g, dn in groups.items():
        d, lo, hi = make_drawable(dn, [p for p in parts if p.group == g])
        save_asset(d, TARGET, out_dir, dn)
        bbs[g] = (lo.astype(float), hi.astype(float))
        archs.append(base_arch(dn, *bbs[g], 150.0))

    comp, clo, chi = make_collision(parts)
    save_asset(comp, TARGET, out_dir, NAME)

    # moving props: drawable with its own (embedded) collision, registered in a second ytyp that is always loaded
    prop_archs = []
    for pn, pparts in build_props().items():
        d, lo, hi = make_drawable(pn, pparts)
        if any(p.collide for p in pparts):
            d.bounds = make_collision(pparts)[0]
        save_asset(d, TARGET, out_dir, pn)
        # physics_dictionary = own name: without it the game ignores the collision embedded in the drawable
        prop_archs.append(dataclasses.replace(base_arch(pn, lo.astype(float), hi.astype(float), 100.0), physics_dictionary=pn))
    save_asset(AssetMapTypes(name=NAME + "_props", archetypes=prop_archs), TARGET, out_dir, NAME + "_props")

    def room(name, lo, hi, nportals, objs, tc):
        return MloRoom(name, Vector(lo), Vector(hi), 1.0, tc, "", 96, nportals, 0, -1, objs)

    ix, iy = L.HX - 0.1, L.HY - 0.1
    rooms = [
        room("limbo", tuple(clo), tuple(chi), 1, [0], ""),
        room("abg_house", (-ix, -iy, -0.02), (ix, iy, L.CEIL), 2, [1, 3], "new_trevorstrailer"),
        room("abg_basement", (L.ROOM_X0 - 0.2, L.ROOM_Y0 - 0.2, L.BASE_FLOOR), (L.STAIR_TOP_X + 0.2, L.LAND_Y1 + 0.2, -0.02), 1, [2],
             "new_trevorstrailer"),
    ]
    yd = -L.HY + 0.1
    portals = [
        # front door: house -> outside, normal faces -Y
        MloPortal(1, 0, 0, 0, 0, 0, (Vector((L.DOOR_X1, yd, 0.0)), Vector((L.DOOR_X1, yd, L.DOOR_H)),
                                     Vector((L.DOOR_X0, yd, L.DOOR_H)), Vector((L.DOOR_X0, yd, 0.0))), []),
        # stair opening: house -> basement, normal faces down
        MloPortal(1, 2, 0, 0, 0, 0, (Vector((L.CHAMFER_X0, L.OPEN_Y0, -0.02)), Vector((L.CHAMFER_X0, L.OPEN_Y1, -0.02)),
                                     Vector((L.OPEN_X1, L.OPEN_Y1, -0.02)), Vector((L.OPEN_X1, L.OPEN_Y0, -0.02))), []),
    ]
    alo = np.minimum.reduce([b[0] for b in bbs.values()])
    ahi = np.maximum.reduce([b[1] for b in bbs.values()])
    mlo = Archetype(NAME, ArchetypeType.MLO, 0, 150.0, 0, 0.0, "", "", "", NAME, Vector(tuple(alo)), Vector(tuple(ahi)),
                    Vector(tuple((alo + ahi) / 2)), float(np.linalg.norm(ahi - alo) / 2), NAME, ArchetypeAssetType.ASSETLESS, [],
                    0, 0, rooms, [ent(groups["ext"], 150.0), ent(groups["house"], 150.0), ent(groups["base"], 150.0),
                     ent(L.LAMP_MODEL, 60.0, L.LAMP_POS)], portals, [], [])
    save_asset(AssetMapTypes(name=NAME, archetypes=archs + [mlo]), TARGET, out_dir, NAME)

    half = math.radians(L.HEADING_DEG) / 2
    pos = (L.WORLD_X, L.WORLD_Y, floor_z)
    inst = EntityMloInstance(NAME, Vector(pos), Quaternion((math.cos(half), 0.0, 0.0, math.sin(half))), 1.0, 1.0,
                             EntityFlags(1572864), 0xAB65AFE1, -1, 150.0, 0.0, EntityLodLevel.ORPHANHD,
                             EntityPriorityLevel.REQUIRED, 0, 255, 255, 0, [], 0, 0, [], 1, EntityMloInstanceFlags(0))
    corners = np.array([L.to_world((x, y, z), floor_z) for x in (alo[0], ahi[0]) for y in (alo[1], ahi[1]) for z in (alo[2], ahi[2])])
    elo, ehi = corners.min(0), corners.max(0)
    ymap = AssetMapData()
    ymap.name = NAME
    ymap.flags = MapFlags(0)
    ymap.content_flags = MapContentFlags.HAS_ENTITIES_HD | MapContentFlags.HAS_MLO_INSTANCE | MapContentFlags.HAS_PHYSICS
    ymap.entities_extents = (Vector(tuple(elo)), Vector(tuple(ehi)))
    ymap.streaming_extents = (Vector(tuple(elo - 150.0)), Vector(tuple(ehi + 150.0)))
    ymap.entities = [inst]
    ymap.physics_dictionaries = [NAME]
    save_asset(ymap, TARGET, out_dir, NAME)

    info = dict(world=pos, heading_deg=L.HEADING_DEG, floor_z=floor_z, terrain_min=tz0, terrain_max=tz1,
                terrain_tris_removed=removed, terrain_tris_added=added, procedural_cleared=deproc,
                stair_run=L.STAIR_TOP_X - L.STAIR_BOT_X, stair_deg=L.STAIR_DEG, depth=L.DEPTH,
                door_world=L.to_world(((L.DOOR_X0 + L.DOOR_X1) / 2, -L.HY - 2.0, 0.0), floor_z))
    here = Path(os.path.dirname(os.path.abspath(__file__)))
    (here / "build_info.json").write_text(json.dumps(info, indent=2))
    (here.parent / "shared").mkdir(exist_ok=True)
    (here.parent / "shared" / "layout.lua").write_text(lua_layout(floor_z), encoding="utf-8")
    print("BUILD_OK", json.dumps(info))


if __name__ == "__main__":
    main()
