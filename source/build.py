"""Build every game file of abg_safehouse from scene.py.

    python gen_tex.py <tex cache>                                   (system Python, once / when textures change)
    blender -b --python build.py -- <vanilla cs4_07_0.ybn> <stream dir> <tex cache>

Writes into the stream dir: the MLO drawables (abg_sh_*), the moving props (abg_bed, abg_secretdoor, abg_keypanel,
abg_lamp_*, abg_key_*), the shared texture dictionary, collision, ytyp/ymap and the cut terrain collision.
Also writes shared/layout.lua and source/build_info.json.
"""
import dataclasses
import json
import math
import os
import sys
import time
from pathlib import Path

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_blockout as bb  # noqa: E402  (collision shell, terrain cut, ytyp helpers)
import layout as L  # noqa: E402
import mats  # noqa: E402
import mk  # noqa: E402
import scene  # noqa: E402

from mathutils import Vector as MV  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
from szio.gta5 import (  # noqa: E402
    Archetype, ArchetypeAssetType, ArchetypeType, AssetDrawable, AssetMapTypes, Geometry, LodLevel, MloPortal, MloRoom, Model,
    RenderBucket, ShaderGroup, ShaderInst, ShaderParameter, save_asset,
)
from szio.gta5.drawables import Light, LightFlashiness, LightType, VertexDataType  # noqa: E402
from szio.gta5.entities import EntityFlags, EntityLodLevel, EntityMloInstance, EntityMloInstanceFlags, EntityPriorityLevel, Entity  # noqa: E402
from szio.gta5.maps import AssetMapData, MapContentFlags, MapFlags  # noqa: E402
from szio.gta5.textures import AssetTextureDictionary, EmbeddedTexture  # noqa: E402
from szio.types import DataSource, Quaternion, Vector  # noqa: E402

TARGET = bb.TARGET
NAME = bb.NAME
TEX = {}          # texture name -> (w, h, bytes)

GROUPS = {"ext": ("abg_sh_ext", 0), "house": ("abg_sh_house", 1), "hfurn": ("abg_sh_hfurn", 1), "base": ("abg_sh_base", 2),
          "vault": ("abg_sh_vault", 2)}
# vertex colour: (natural ambient, artificial ambient) per room
AMBIENT = {0: (1.0, 0.25), 1: (0.3, 1.0), 2: (0.0, 1.0)}
PROP_NAMES = {"p_bed": "abg_bed", "p_door": "abg_secretdoor", "p_panel": "abg_keypanel", "p_lamp_off": "abg_lamp_off", "p_lamp_on": "abg_lamp_on"}
PROP_ROOM = {"p_bed": 1, "p_lamp_off": 1, "p_lamp_on": 1}


def prop_name(group):
    return PROP_NAMES.get(group) or ("abg_" + group[2:])


# ----------------------------------------------------------------------------- textures / shaders
def load_textures(cache):
    index = json.load(open(os.path.join(cache, "index.json")))
    for name, (w, h) in index.items():
        TEX[name] = (w, h, open(os.path.join(cache, name + ".dds"), "rb").read())


def emb(name):
    w, h, data = TEX[name]
    return EmbeddedTexture(name, w, h, DataSource.create(data, name + ".dds"))


def v4(*a):
    a = list(a) + [0.0] * (4 - len(a))
    return Vector(tuple(float(x) for x in a))


def shader_for(mat):
    """-> (ShaderInst, [embedded texture names], has_tangent, white_vertex_colour)"""
    m = mats.M[mat]
    k = m["kind"]
    anim = [ShaderParameter("globalanimuv1", v4(0, 1, 0)), ShaderParameter("globalanimuv0", v4(1, 0, 0))]
    if k == "pbr":
        d, n, s = f"abg_{mat}_d", f"abg_{mat}_n", f"abg_{mat}_s"
        if mat == "trowel_f":
            d, n, s = "abg_trowel_d", "abg_trowel_n", "abg_trowel_s"
        return ShaderInst("normal_spec", "normal_spec.sps", RenderBucket.OPAQUE, [
            ShaderParameter("diffusesampler", d), ShaderParameter("bumpsampler", n), ShaderParameter("specsampler", s),
            ShaderParameter("hardalphablend", v4(1)), ShaderParameter("usetessellation", v4(0)), ShaderParameter("wetnessmultiplier", v4(1)),
            ShaderParameter("bumpiness", v4(m["bump"])), ShaderParameter("specmapintmask", v4(1, 0, 0)),
            ShaderParameter("specularintensitymult", v4(m["si"])), ShaderParameter("specularfalloffmult", v4(m["sf"])),
            ShaderParameter("specularfresnel", v4(m["fr"]))]), [d, n, s], True, False
    if k in ("flat", "img"):
        d = f"abg_{mat}_d"
        return ShaderInst("default", "default.sps", RenderBucket.OPAQUE, [
            ShaderParameter("diffusesampler", d), ShaderParameter("matmaterialcolorscale", v4(1, 0, 0, 1)), ShaderParameter("hardalphablend", v4(1)),
            ShaderParameter("usetessellation", v4(0)), ShaderParameter("wetnessmultiplier", v4(1))] + anim), [d], False, False
    if k in ("em", "emimg"):
        d = m.get("tex") or f"abg_{mat}_d"
        return ShaderInst("emissive", "emissive.sps", RenderBucket.OPAQUE, [
            ShaderParameter("diffusesampler", d), ShaderParameter("matmaterialcolorscale", v4(1, 0, 0, 1)), ShaderParameter("hardalphablend", v4(1)),
            ShaderParameter("usetessellation", v4(0)), ShaderParameter("emissivemultiplier", v4(m["mult"]))] + anim), ([] if m.get("shared") else [d]), False, True
    if k == "glass":
        return ShaderInst("glass_env", "glass_env.sps", RenderBucket.ALPHA, [
            ShaderParameter("diffusesampler", "abg_glass_d"), ShaderParameter("bumpsampler", "abg_glass_n"), ShaderParameter("specsampler", "abg_glass_s"),
            ShaderParameter("usetessellation", v4(0)), ShaderParameter("bumpiness", v4(1)), ShaderParameter("specmapintmask", v4(1, 0, 0)),
            ShaderParameter("specularintensitymult", v4(1.2)), ShaderParameter("specularfalloffmult", v4(180)), ShaderParameter("specularfresnel", v4(0.95))] + anim), \
            ["abg_glass_d", "abg_glass_n", "abg_glass_s"], True, True
    raise ValueError(k)


# ----------------------------------------------------------------------------- ambient occlusion
def hemi_dirs(n=14):
    out = []
    for i in range(n):
        u = (i + 0.5) / n
        r, phi = math.sqrt(u), i * 2.399963
        out.append((r * math.cos(phi), r * math.sin(phi), math.sqrt(max(0.0, 1.0 - u))))
    return np.array(out)


DIRS = hemi_dirs()


def make_bvh(pieces):
    P = np.concatenate([p["P"] for p in pieces if mats.M[p["mat"]]["kind"] != "glass"])
    verts = [MV(v) for v in P.tolist()]
    tris = [(i, i + 1, i + 2) for i in range(0, len(verts), 3)]
    return BVHTree.FromPolygons(verts, tris, all_triangles=True)


def bake_ao(P, N, bvh, maxd=0.75, strength=0.8):
    key = np.round(np.hstack([P * 500.0, N * 6.0])).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(-1)
    Pu, Nu = P[first], N[first]
    # tangent frames
    a = np.where(np.abs(Nu[:, [2]]) < 0.9, np.array([[0.0, 0.0, 1.0]]), np.array([[1.0, 0.0, 0.0]]))
    t1 = np.cross(a, Nu)
    t1 /= np.linalg.norm(t1, axis=1, keepdims=True) + 1e-12
    t2 = np.cross(Nu, t1)
    D = DIRS[None, :, 0, None] * t1[:, None, :] + DIRS[None, :, 1, None] * t2[:, None, :] + DIRS[None, :, 2, None] * Nu[:, None, :]
    O = Pu + Nu * 0.012
    occ = np.zeros(len(Pu))
    cast = bvh.ray_cast
    nd = len(DIRS)
    Ol, Dl = O.tolist(), D.tolist()
    for i in range(len(Ol)):
        o, acc = Ol[i], 0.0
        for d in Dl[i]:
            hit = cast(o, d, maxd)
            if hit[0] is not None:
                n = hit[1]
                if d[0] * n[0] + d[1] * n[1] + d[2] * n[2] > 0.0:
                    continue          # hit a back face: the ray started inside a trim piece that touches this surface
                acc += 1.0 - hit[3] / maxd
        occ[i] = acc / nd
    ao = np.clip(1.0 - strength * occ * 1.25, 0.28, 1.0)
    return ao[inv]


# ----------------------------------------------------------------------------- geometry
DT_TAN = np.dtype([("Position", "<f4", (3,)), ("Normal", "<f4", (3,)), ("Colour0", "u1", (4,)), ("TexCoord0", "<f4", (2,)), ("Tangent", "<f4", (4,))])
DT_STD = np.dtype([("Position", "<f4", (3,)), ("Normal", "<f4", (3,)), ("Colour0", "u1", (4,)), ("TexCoord0", "<f4", (2,))])


def box_uv(P, tile, uvrot):
    tri = P.reshape(-1, 3, 3)
    fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    ax = np.repeat(np.argmax(np.abs(fn), axis=1), 3)
    ua = np.choose(ax, [1, 0, 0])
    va = np.choose(ax, [2, 2, 1])
    if uvrot:
        ua, va = va, ua
    idx = np.arange(len(P))
    return np.stack([P[idx, ua] / tile, -P[idx, va] / tile], 1)


def tangents(P, N, UV):
    tri, uv = P.reshape(-1, 3, 3), UV.reshape(-1, 3, 2)
    e1, e2 = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    d1, d2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
    det = np.where(np.abs(det) < 1e-12, 1e-12, det)
    T = (e1 * d2[:, [1]] - e2 * d1[:, [1]]) / det[:, None]
    Bt = (e2 * d1[:, [0]] - e1 * d2[:, [0]]) / det[:, None]
    T, Bt = np.repeat(T, 3, axis=0), np.repeat(Bt, 3, axis=0)
    t = T - N * np.sum(N * T, axis=1, keepdims=True)
    ln = np.linalg.norm(t, axis=1, keepdims=True)
    bad = ln[:, 0] < 1e-9
    t = np.where(bad[:, None], np.cross(N, np.array([[0.0, 0.0, 1.0]])) + 1e-6, t / np.where(ln < 1e-9, 1.0, ln))
    w = np.where(np.sum(np.cross(N, t) * Bt, axis=1) < 0, -1.0, 1.0)
    return np.hstack([t, w[:, None]])


def make_drawable(name, pieces, lights, amb, bvh):
    by_mat = {}
    for p in pieces:
        by_mat.setdefault(p["mat"], []).append(p)
    shaders, textures, geoms, allpos = [], {}, [], []
    for mat in sorted(by_mat):
        m = mats.M[mat]
        sh, texs, has_tan, white = shader_for(mat)
        si = len(shaders)
        shaders.append(sh)
        for t in texs:
            textures[t] = emb(t)
        Ps, Ns, UVs = [], [], []
        for p in by_mat[mat]:
            Ps.append(p["P"])
            Ns.append(p["Nn"])
            UVs.append(p["UV"] if p["UV"] is not None else box_uv(p["P"] + p["uvoff"][None, :], m["tile"], p["uvrot"]))
        P, N, UV = np.concatenate(Ps), np.concatenate(Ns), np.concatenate(UVs)
        N = N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)
        if white:
            col = np.full((len(P), 4), 255.0)
        else:
            ao = bake_ao(P, N, bvh) if (bvh is not None and m.get("ao", True)) else np.ones(len(P))
            col = np.stack([255.0 * amb[0] * ao, 255.0 * amb[1] * ao, np.zeros(len(P)), np.full(len(P), 255.0)], 1)
        cols = [P, N, UV, col]
        if has_tan:
            cols.append(tangents(P, N, UV))
        rec = np.hstack(cols)
        allpos.append(P)
        step = 60000
        for s0 in range(0, len(rec), step):
            chunk = rec[s0:s0 + step]
            uq, inv = np.unique(np.round(chunk, 5), axis=0, return_inverse=True)
            vb = np.zeros(len(uq), DT_TAN if has_tan else DT_STD)
            vb["Position"], vb["Normal"], vb["TexCoord0"] = uq[:, 0:3], uq[:, 3:6], uq[:, 6:8]
            vb["Colour0"] = np.clip(uq[:, 8:12] + 0.5, 0, 255).astype(np.uint8)
            if has_tan:
                vb["Tangent"] = uq[:, 12:16]
            geoms.append(Geometry(VertexDataType.DEFAULT, vb, inv.reshape(-1).astype(np.uint32), np.zeros(0, np.uint32), si))
    d = AssetDrawable()
    d.name = name
    d.shader_group = ShaderGroup(shaders, textures)
    d.models = {LodLevel.HIGH: [Model(0, geoms, 255, False, 0, 0)]}
    d.lod_thresholds = {LodLevel.HIGH: 9998.0, LodLevel.MEDIUM: 9998.0, LodLevel.LOW: 9998.0, LodLevel.VERYLOW: 9998.0}
    if lights:
        d.lights = [make_light(l, i) for i, l in enumerate(lights)]
    pos = np.concatenate(allpos)
    return d, pos.min(0).astype(float), pos.max(0).astype(float), sum(len(g.index_buffer) if hasattr(g, "index_buffer") else 0 for g in geoms)


# Seen in game: with the exponent at 32 a light only reaches about a quarter of its falloff distance (lit discs on the
# ceiling, dark rooms). 8 lets it fill roughly half the distance with a soft edge.
FALLOFF_EXP = 8.0
NIGHT = sum(1 << h for h in (19, 20, 21, 22, 23, 0, 1, 2, 3, 4, 5, 6))


def make_light(l, i):
    spot = l["kind"] == "spot"
    flags = 0x1C0 if l["shadows"] else 0
    return Light(LightType.SPOT if spot else LightType.POINT, Vector(tuple(l["pos"])), Vector(tuple(l["dir"])), Vector((1.0, 0.0, 0.0)),
                 Vector((1.0, 1.0, 1.0)), tuple(int(c) for c in l["rgb"]), LightFlashiness.CONSTANT, l["intensity"], flags,
                 NIGHT if l["hours"] == "night" else 16777215, 0, 0, (i * 37 + 11) % 256, l["falloff"], FALLOFF_EXP, Vector((0.0, 0.0, -1.0)), 1.0,
                 l["volume"], 1.0, (255, 255, 255), 0.0, 1.0, 0.0, 0.0, 0.1, "", 0, 0, 0, 0, 0.01, 0,
                 float(l["cone"][0]) if spot else 0.0, float(l["cone"][1]) if spot else 0.0)


# ----------------------------------------------------------------------------- lua
def lua_layout(floor_z):
    def v(p):
        return "vec3(%.4f, %.4f, %.4f)" % tuple(p)
    b = L.DOORWAY_BOX
    keys = ",\n".join("        { id = '%s', model = `abg_key_%s`, x = %.4f, z = %.4f, w = %.4f }" % (k, k.lower(), x, z, w) for k, x, z, w in scene.key_layout())
    hl = L.PANEL_SIZE / 2
    return f"""-- GENERATED by source/build.py from source/layout.py + source/scene.py. Do not edit by hand.
-- Positions are local to the house: x along the 12 m side, y along the 8 m side, z = 0 on the house floor.
ABG_LAYOUT = {{
    origin = {v((L.WORLD_X, L.WORLD_Y, floor_z))},
    heading = {L.HEADING_DEG:.3f},
    lamp = {{ off = `abg_lamp_off`, on = `abg_lamp_on`, room = `abg_house`, pos = {v(L.LAMP_POS)} }},
    bed = {{ model = `abg_bed`, room = `abg_house`, closed = {v(L.BED_POS_CLOSED)}, slide = {v((0.0, -L.BED_SLIDE, 0.0))}, seconds = {L.BED_SECONDS} }},
    door = {{ model = `abg_secretdoor`, room = `abg_basement`, closed = {v(L.DOOR_POS_CLOSED)}, recess = {v((0.0, -L.DOOR_RECESS, 0.0))},
             slide = {v((-L.DOOR_SLIDE, 0.0, 0.0))}, seconds = {L.DOOR_SECONDS} }},
    panel = {{ model = `abg_keypanel`, room = `abg_basement`, hinge = {v(L.PANEL_POS)}, size = {L.PANEL_SIZE}, thick = {L.PANEL_THICK}, seconds = {L.PANEL_SECONDS} }},
    display = {v((L.PANEL_X, L.LAND_Y0 - L.NICHE_DEPTH, L.PANEL_POS[2] + 0.26))},
    keys = {{
{keys}
    }},
    button = {v(L.BUTTON_POS)},
    doorway = {{ x0 = {b[0]:.3f}, x1 = {b[1]:.3f}, y0 = {b[2]:.3f}, y1 = {b[3]:.3f}, z = {L.BASE_FLOOR:.3f} }},
    dui = {{ txd = '{mats.TXD}', txn = 'abg_dui' }},
}}
"""


# ----------------------------------------------------------------------------- main
def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    src_ybn, out_dir, cache = Path(argv[0]), Path(argv[1]), argv[2]
    out_dir.mkdir(parents=True, exist_ok=True)
    load_textures(cache)
    t0 = time.time()

    floor_z, tz0, tz1, removed, added, deproc = bb.cut_terrain(src_ybn, out_dir, None)

    scene.build_all()
    pieces = mk.take()
    static = [p for p in pieces if p["group"] in GROUPS]
    print("pieces", len(pieces), "tris", sum(len(p["P"]) for p in pieces) // 3, "t=%.1f" % (time.time() - t0), flush=True)
    bvh = make_bvh(static)

    # shared texture dictionary (textures that scripts replace at run time)
    ytd = AssetTextureDictionary(textures={n: emb(n) for n in ("abg_dui", "abg_keys")})
    save_asset(ytd, TARGET, out_dir, mats.TXD)

    def arch(name, lo, hi, lod, phys=""):
        c = (lo + hi) / 2
        return Archetype(name, ArchetypeType.BASE, 32, lod, 0, lod, mats.TXD, "", "", phys, Vector(tuple(lo)), Vector(tuple(hi)),
                         Vector(tuple(c)), float(np.linalg.norm(hi - lo) / 2), name, ArchetypeAssetType.DRAWABLE, [])

    archs, bbs, stats = [], {}, {}
    for g, (dn, room) in GROUPS.items():
        gp = [p for p in static if p["group"] == g]
        d, lo, hi, _ = make_drawable(dn, gp, [l for l in mk.LIGHTS if l["group"] == g], AMBIENT[room], bvh)
        save_asset(d, TARGET, out_dir, dn)
        bbs[g] = (lo, hi)
        archs.append(arch(dn, lo, hi, 150.0))
        stats[dn] = sum(len(p["P"]) for p in gp) // 3
        print("drawable", dn, stats[dn], "t=%.1f" % (time.time() - t0), flush=True)

    # collision: walk-tested shell from the blockout + furniture boxes
    parts = bb.build_parts() + [bb.box(x0, x1, y0, y1, z0, z1, "col", "grey", room) for (x0, x1, y0, y1, z0, z1, room) in mk.COLS]
    comp, clo, chi = bb.make_collision(parts)
    save_asset(comp, TARGET, out_dir, NAME)

    # props
    col_parts = bb.build_props()
    prop_archs = []
    groups = sorted({p["group"] for p in pieces if p["group"].startswith("p_")})
    for g in groups:
        pn = prop_name(g)
        gp = [p for p in pieces if p["group"] == g]
        room = PROP_ROOM.get(g, 2)
        d, lo, hi, _ = make_drawable(pn, gp, [l for l in mk.LIGHTS if l["group"] == g], AMBIENT[room], make_bvh(gp) if g in ("p_bed", "p_lamp_on", "p_lamp_off") else None)
        phys = ""
        if pn in col_parts and any(p.collide for p in col_parts[pn]):
            d.bounds = bb.make_collision(col_parts[pn])[0]
            phys = pn          # without it the game ignores the collision embedded in the drawable
        save_asset(d, TARGET, out_dir, pn)
        prop_archs.append(arch(pn, lo, hi, 100.0, phys))
        stats[pn] = sum(len(p["P"]) for p in gp) // 3
    save_asset(AssetMapTypes(name=NAME + "_props", archetypes=prop_archs), TARGET, out_dir, NAME + "_props")
    print("props", len(prop_archs), "t=%.1f" % (time.time() - t0), flush=True)

    # MLO
    def room(name, lo, hi, nportals, objs, tc):
        return MloRoom(name, Vector(lo), Vector(hi), 1.0, tc, "", 96, nportals, 0, -1, objs)

    def ent(name, lod, pos=(0.0, 0.0, 0.0), heading=0.0):
        h = math.radians(heading) / 2
        return Entity(name, Vector(tuple(pos)), Quaternion((math.cos(h), 0.0, 0.0, -math.sin(h))), 1.0, 1.0, EntityFlags(1572864),
                      abs(hash(name)) % (2 ** 32), -1, lod, 0.0, EntityLodLevel.ORPHANHD, EntityPriorityLevel.REQUIRED, 0, 255, 255, 0, [])

    names = [GROUPS[g][0] for g in GROUPS]
    entities = [ent(n, 150.0) for n in names] + [ent("prop_off_chair_05", 60.0, (-3.95, -1.85, L.BASE_FLOOR), 90.0)]
    by_room = {0: [], 1: [], 2: []}
    for i, g in enumerate(GROUPS):
        by_room[GROUPS[g][1]].append(i)
    by_room[2].append(len(names))
    ix, iy = L.HX - 0.1, L.HY - 0.1
    rooms = [
        room("limbo", tuple(clo), tuple(chi), 3, by_room[0], ""),
        room("abg_house", (-ix, -iy, -0.02), (ix, iy, L.CEIL), 4, by_room[1], "new_trevorstrailer"),
        room("abg_basement", (L.ROOM_X0 - 0.2, L.ROOM_Y0 - 0.2, L.BASE_FLOOR), (L.STAIR_TOP_X + 0.2, L.LAND_Y1 + 0.2, -0.02), 1, by_room[2], "int_lesters"),
    ]
    yd = -L.HY + 0.1

    def front_portal(x0, x1, z0, z1):      # house -> outside, normal faces -Y
        return MloPortal(1, 0, 0, 0, 0, 0, (Vector((x1, yd, z0)), Vector((x1, yd, z1)), Vector((x0, yd, z1)), Vector((x0, yd, z0))), [])

    portals = [
        front_portal(L.DOOR_X0, L.DOOR_X1, 0.0, L.DOOR_H),
        front_portal(L.WIN1_X0, L.WIN1_X1, L.WIN_Z0, L.WIN_Z1),
        front_portal(L.WIN2_X0, L.WIN2_X1, L.WIN_Z0, L.WIN_Z1),
        MloPortal(1, 2, 0, 0, 0, 0, (Vector((L.CHAMFER_X0, L.OPEN_Y0, -0.02)), Vector((L.CHAMFER_X0, L.OPEN_Y1, -0.02)),
                                     Vector((L.OPEN_X1, L.OPEN_Y1, -0.02)), Vector((L.OPEN_X1, L.OPEN_Y0, -0.02))), []),
    ]
    alo = np.minimum.reduce([b[0] for b in bbs.values()])
    ahi = np.maximum.reduce([b[1] for b in bbs.values()])
    mlo = Archetype(NAME, ArchetypeType.MLO, 0, 150.0, 0, 0.0, "", "", "", NAME, Vector(tuple(alo)), Vector(tuple(ahi)),
                    Vector(tuple((alo + ahi) / 2)), float(np.linalg.norm(ahi - alo) / 2), NAME, ArchetypeAssetType.ASSETLESS, [],
                    0, 0, rooms, entities, portals, [], [])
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

    for old in ("abg_sh_bo_ext", "abg_sh_bo_house", "abg_sh_bo_base"):
        f = out_dir / (old + ".ydr")
        if f.exists():
            f.unlink()

    info = dict(world=pos, heading_deg=L.HEADING_DEG, floor_z=floor_z, terrain_min=tz0, terrain_max=tz1,
                terrain_tris_removed=removed, terrain_tris_added=added, procedural_cleared=deproc,
                stair_run=L.STAIR_TOP_X - L.STAIR_BOT_X, stair_deg=L.STAIR_DEG, depth=L.DEPTH, triangles=stats,
                lights=len(mk.LIGHTS), collision_boxes=len(mk.COLS),
                door_world=L.to_world(((L.DOOR_X0 + L.DOOR_X1) / 2, -L.HY - 2.0, 0.0), floor_z))
    (Path(HERE) / "build_info.json").write_text(json.dumps(info, indent=2))
    (Path(HERE).parent / "shared" / "layout.lua").write_text(lua_layout(floor_z), encoding="utf-8")
    print("BUILD_OK t=%.1f" % (time.time() - t0), json.dumps(info))


main()
