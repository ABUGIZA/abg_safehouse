"""Material table for abg_safehouse. Pure data: used by gen_tex.py (system Python) and build.py (Blender).

kind:
  pbr    normal_spec.sps with diffuse + normal + spec maps (procedural, tileable, box-projected in metres)
  flat   default.sps, plain colour
  em     emissive.sps, plain colour that glows (mult = brightness)
  img    spec/default shader with a painted image, explicit UVs
  emimg  emissive.sps with a painted image, explicit UVs
  glass  glass_env.sps
shared=True: the texture lives in the shared dictionary abg_safehouse_tx.ytd (needed for runtime texture swaps).
"""
import texlib as T

TXD = "abg_safehouse_tx"


def pbr(maker, tile, size=512, bump=1.0, si=1.0, sf=100.0, fr=0.75, nstr=4.0, ao=True):
    return dict(kind="pbr", maker=maker, tile=tile, size=size, bump=bump, si=si, sf=sf, fr=fr, nstr=nstr, ao=ao)


def flat(rgb):
    return dict(kind="flat", rgb=rgb, tile=1.0)


def em(rgb, mult):
    return dict(kind="em", rgb=rgb, mult=mult, tile=1.0)


M = {
    # ---- exterior
    "stucco":   pbr(T.stucco, 2.4, 1024, bump=0.7, si=0.3),
    "shingle":  pbr(T.shingles, 1.5, 1024, bump=1.6, si=0.5),
    "brick":    pbr(T.brick, 1.2, 512, bump=1.6, si=0.4),
    "conc":     pbr(lambda: T.concrete(), 2.0, 512, si=0.6),
    "metal":    pbr(lambda: T.metal_dark(), 0.6, 256, bump=0.3, si=1.0, sf=60.0),
    "walnut":   pbr(lambda: T.wood(rgb=(96, 62, 42), contrast=0.30), 1.4, 1024, bump=0.3, si=0.7, sf=70.0),
    "trim":     pbr(lambda: T.plaster(rgb=(232, 224, 208)), 2.0, 256, si=0.4),
    "agave":    pbr(lambda: T.plastic(rgb=(84, 110, 86)), 0.5, 128, si=0.3, sf=30.0),
    "rock":     pbr(lambda: T.concrete(rgb=(158, 136, 110), cloud=0.22, pits=0.8), 1.0, 256, bump=2.0, si=0.3),
    "gravel":   pbr(lambda: T.concrete(rgb=(176, 160, 136), cloud=0.3, pits=1.0, seed=77), 0.7, 256, bump=2.5, si=0.2),
    "glass":    dict(kind="glass", tile=1.0),
    # ---- house
    "wall":     pbr(lambda: T.plaster(), 2.5, 512, bump=0.18, si=0.2),
    "ceil":     pbr(lambda: T.plaster(rgb=(236, 232, 224), seed=6), 2.5, 256, bump=0.15, si=0.15, ao=False),
    "floor":    pbr(T.wood_floor, 2.4, 1024, bump=0.5, si=0.8, sf=80.0),
    "oak":      pbr(lambda: T.wood(seed=26, rgb=(182, 146, 104), contrast=0.22), 1.2, 512, bump=0.3, si=0.6, sf=60.0),
    "sofa":     pbr(lambda: T.weave(rgb=(170, 146, 114), contrast=0.12), 0.16, 512, bump=0.7, si=0.1),
    "linen":    pbr(lambda: T.weave(seed=42, rgb=(204, 192, 170), contrast=0.10), 0.14, 512, bump=0.6, si=0.1),
    "sage":     pbr(lambda: T.cloth_soft(), 0.8, 512, bump=1.0, si=0.1),
    "wcloth":   pbr(lambda: T.cloth_soft(seed=46, rgb=(226, 222, 212)), 0.8, 256, bump=1.0, si=0.1),
    "curtain":  pbr(lambda: T.weave(seed=43, rgb=(212, 202, 186), contrast=0.08), 0.18, 256, bump=0.5, si=0.1),
    "jute":     pbr(T.jute, 0.6, 512, bump=1.2, si=0.1),
    "brass":    pbr(T.bronze, 0.5, 256, si=1.2, sf=60.0, fr=0.9),
    "ceramic":  pbr(lambda: T.plastic(seed=70, rgb=(230, 224, 212)), 0.5, 128, si=0.9, sf=120.0),
    "stone":    pbr(lambda: T.concrete(seed=10, rgb=(58, 56, 54), cloud=0.2, pits=0.0, gloss=0.6, intensity=0.45), 1.5, 256, si=1.0, sf=140.0),
    "steel":    pbr(lambda: T.metal_dark(seed=54, rgb=(150, 152, 156), gloss=0.6, intensity=0.5), 0.6, 256, bump=0.2, si=1.1, sf=90.0, fr=0.9),
    "blk":      pbr(lambda: T.plastic(), 0.5, 128, si=0.9, sf=120.0),
    "shade":    pbr(lambda: T.weave(seed=44, rgb=(222, 210, 186), contrast=0.06), 0.1, 128, bump=0.4, si=0.1),
    "leaf":     pbr(lambda: T.plastic(seed=71, rgb=(62, 98, 58)), 0.5, 128, si=0.4, sf=40.0),
    "terra":    pbr(lambda: T.concrete(seed=11, rgb=(168, 104, 74), cloud=0.12, pits=0.2), 0.6, 128, si=0.3),
    "books":    dict(kind="img", tile=1.0, tiling=True),
    "art1":     dict(kind="img", tile=1.0),
    "art2":     dict(kind="img", tile=1.0),
    "art3":     dict(kind="img", tile=1.0),
    "tvoff":    pbr(lambda: T.plastic(seed=72, rgb=(8, 9, 11)), 0.5, 64, si=1.4, sf=200.0, fr=0.95),
    "em_warm":  em((255, 208, 150), 5.0),
    "em_soft":  em((255, 226, 186), 1.6),
    # ---- stairs / vault
    "trowel":   pbr(T.troweled, 2.5, 1024, bump=0.3, si=0.2),
    "trowel_f": pbr(T.troweled, 2.5, 1024, bump=0.3, si=0.2, ao=False),     # flush wall + hidden door: no baked shading
    "cdark":    pbr(T.concrete_dark, 2.5, 1024, bump=0.7, si=0.5),
    "fpol":     pbr(T.floor_polished, 2.5, 1024, bump=0.5, si=1.2, sf=160.0, fr=0.9),
    "peg":      pbr(T.pegboard, 0.5, 512, bump=1.5, si=0.5),
    "cork":     pbr(T.cork, 1.0, 512, bump=1.5, si=0.1),
    "photos":   dict(kind="img", tile=1.0),
    "map":      dict(kind="img", tile=1.0),
    "em_led":   em((225, 238, 255), 14.0),
    "em_cyan":  em((60, 220, 255), 6.0),
    "em_red":   em((255, 40, 30), 7.0),
    "em_green": em((70, 255, 110), 5.0),
    "em_amber": em((255, 170, 40), 5.0),
    "em_step":  em((255, 196, 130), 6.0),
    "dui":      dict(kind="emimg", tile=1.0, shared=True, tex="abg_dui", mult=1.6),
    "keys":     dict(kind="emimg", tile=1.0, shared=True, tex="abg_keys", mult=1.3),
    "keycap":   pbr(lambda: T.plastic(seed=73, rgb=(26, 25, 24)), 0.2, 64, si=0.9, sf=90.0),
    "bronze":   pbr(lambda: T.metal_dark(seed=58, rgb=(112, 80, 46), gloss=0.55, intensity=0.5), 0.5, 256, si=1.1, sf=70.0, fr=0.9),
}

# explicit-image sizes (w, h)
IMG = {"books": (512, 256), "art1": (512, 512), "art2": (1024, 512), "art3": (512, 512), "photos": (1024, 512), "map": (512, 512),
       "abg_dui": (1024, 1024), "abg_keys": (1024, 1024)}

# DUI atlas regions in pixels (x0, y0, x1, y1) on the 1024 x 1024 page; shared with html/dui.html
DUI = {"display": (0, 0, 640, 192), "mon1": (0, 224, 512, 512), "mon2": (512, 224, 1024, 512), "mon3": (0, 544, 512, 832),
       "rack": (512, 544, 768, 1024), "aux": (768, 544, 1024, 832)}

# keyboard: rows of key ids, nearest the wall first. Wide keys: (id, columns)
KEY_ROWS = [list("1234567890"), list("QWERTYUIOP"), list("ASDFGHJKL"), list("ZXCVBNM")]
KEY_ROW_OFFSET = [0.0, 0.0, 0.5, 1.5]
KEY_SPECIAL = [("DEL", 0.0, 2), ("ENT", 7.0, 3)]      # id, first column, width in columns (bottom row)


def key_ids():
    out = [k for row in KEY_ROWS for k in row]
    return out + [k for k, _, _ in KEY_SPECIAL]


def key_cell(i):
    """Atlas cell of key i: 8 x 8 grid of 128 px cells. Specials take the last row, 2 cells each."""
    ids = key_ids()
    n = len(ids) - len(KEY_SPECIAL)
    if i < n:
        return (i % 8) * 128, (i // 8) * 128, 128, 128
    j = i - n
    return j * 384, 896, 384, 128
