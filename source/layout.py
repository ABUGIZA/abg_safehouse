"""Shared layout numbers for abg_safehouse (metres).

Local frame: origin = centre of the house footprint, z = 0 at the top of the
house floor. +X runs along the 12 m side, +Y along the 8 m side.
The front door is on the -Y side.
"""
import math

# ---- world placement (Sandy Shores, lot found by terrain analysis) ----------
WORLD_X = 1639.0
WORLD_Y = 3793.0
HEADING_DEG = 45.0          # CCW from world +X; local -Y then faces the SE street
FLOOR_ABOVE_TERRAIN = 0.25  # house floor sits this far above the highest ground

VANILLA_YBN = "cs4_07_0"    # terrain collision file that covers the lot

# ---- house -------------------------------------------------------------------
HX, HY = 6.0, 4.0           # half footprint (12 x 8)
WALL = 0.2
CEIL = 2.7
SLAB = 0.3                  # house floor slab thickness

DOOR_X0, DOOR_X1, DOOR_H = -4.5, -3.5, 2.1      # front door in the -Y wall
PART_X0, PART_X1 = 1.1, 1.3                     # bedroom partition wall
PART_DOOR_Y0, PART_DOOR_Y1 = -1.5, -0.5

# ---- stair opening (fully under the bed) --------------------------------------
OPEN_X0, OPEN_X1 = 1.9, 4.3      # 2.4 long
OPEN_Y0, OPEN_Y1 = 1.8, 2.8      # 1.0 wide
BED_Y_CLOSED = (1.0, 3.0)        # bed 2.0 wide covers the opening
BED_SLIDE = 1.2                  # slides toward -Y
BED_H = 0.55

DEPTH = 3.3                      # house floor -> basement floor
STEPS = 18                       # risers; 17 treads
RISER = DEPTH / STEPS            # 0.1833
STAIR_TOP_X = OPEN_X1
STAIR_BOT_X = STAIR_TOP_X - (DEPTH - 0.18) / math.tan(math.radians(40.0))   # 0.582 (unchanged since the blockout)
TREAD = (STAIR_TOP_X - STAIR_BOT_X) / (STEPS - 1)
# The walking ramp (collision) runs through the step noses: flush with the house floor at the top and one
# riser above the basement floor at the bottom, so feet never sink into the visible treads.
BOT_DROP = RISER
TOP_DROP = 0.0
TAN = (DEPTH - BOT_DROP) / (STAIR_TOP_X - STAIR_BOT_X)
STAIR_DEG = math.degrees(math.atan(TAN))          # 39.97
BASE_FLOOR = -DEPTH
BASE_CEIL = BASE_FLOOR + 2.6     # -0.7, below the lowest terrain point

# vertical clearance kept above the stair line:
# 1.80 dummy + 0.25 (a 0.30 m body radius on a 40 degree slope) + margin
HEADROOM = 2.10


def _x_at_stair_z(z):
    return STAIR_TOP_X - (-z - TOP_DROP) / TAN


CHAMFER_X0 = _x_at_stair_z(-SLAB - HEADROOM)      # floor slab is chamfered between here and NOTCH_X0
# The last 16 cm before the bed opening need more head room than the floor allows, so there the floor is left open and
# the head room continues up into the hollow base of the headboard ledge that stands on top (fixed furniture).
NOTCH_X0 = 1.74
NOTCH_Z = 0.14                                    # underside of the hollow in the ledge
CORR_LOW_X = _x_at_stair_z(BASE_CEIL - HEADROOM)  # west of this the corridor ceiling drops to BASE_CEIL

# terrain collision is removed inside this rectangle (all under the house floor)
CUT_X0, CUT_X1 = 0.9, 4.5
CUT_Y0, CUT_Y1 = 1.6, 3.0

# ---- landing -------------------------------------------------------------------
LAND_X1 = STAIR_BOT_X
LAND_X0 = LAND_X1 - 2.5
LAND_Y0, LAND_Y1 = 1.05, 3.55

# ---- secret room ---------------------------------------------------------------
ROOM_X0, ROOM_X1 = -5.3, 1.7     # 7.0
ROOM_Y0, ROOM_Y1 = -4.15, 0.85   # 5.0
SDOOR_X0, SDOOR_X1, SDOOR_H = -1.5, -0.5, 2.2


def stair_z(x):
    """Height of the stair line at local x (0 at the top, BASE_FLOOR at the bottom)."""
    if x > STAIR_TOP_X:
        return 0.0
    if x <= STAIR_BOT_X:
        return BASE_FLOOR
    return -TOP_DROP - (STAIR_TOP_X - x) * TAN


def to_world(p, floor_z):
    c, s = math.cos(math.radians(HEADING_DEG)), math.sin(math.radians(HEADING_DEG))
    return (WORLD_X + c * p[0] - s * p[1], WORLD_Y + s * p[0] + c * p[1], floor_z + p[2])


def to_local(p, floor_z):
    c, s = math.cos(math.radians(HEADING_DEG)), math.sin(math.radians(HEADING_DEG))
    dx, dy = p[0] - WORLD_X, p[1] - WORLD_Y
    return (c * dx + s * dy, -s * dx + c * dy, p[2] - floor_z)


# ---- moving parts (PHASE 1) ----------------------------------------------------
# All positions are local (same frame as above). Each prop has its own origin:
#   abg_bed         origin = centre of the footprint, on the floor
#   abg_secretdoor  origin = bottom centre of the leaf, on the landing-side wall face
#   abg_keypanel    origin = centre of the bottom (hinge) edge, on the wall face
GAP = 0.002                                   # visible gap around the secret door (2 mm)
BED_X = (OPEN_X0 + OPEN_X1) / 2
BED_POS_CLOSED = (BED_X, (BED_Y_CLOSED[0] + BED_Y_CLOSED[1]) / 2, 0.0)
BED_HALF = ((OPEN_X1 - OPEN_X0) / 2, (BED_Y_CLOSED[1] - BED_Y_CLOSED[0]) / 2)
BED_SECONDS = 2.5

# Headboard ledge: a low cabinet between the partition wall and the bed head. The lamp that works the bed stands on it.
# (Tested in game: vanilla models from interior prop packs, v_res_* / v_corp_*, are NOT available to a custom
#  interior, so the furniture here is modelled in source/scene.py.)
LEDGE = (PART_X1, 1.86, -0.30, 3.80, 0.95)    # x0, x1, y0, y1, height
LAMP_POS = (1.58, 3.38, LEDGE[4])

DOOR_THICK = 0.06
DOOR_POS_CLOSED = ((SDOOR_X0 + SDOOR_X1) / 2, LAND_Y0, BASE_FLOOR)
DOOR_RECESS = WALL + 0.06                     # step 1: straight back, clear of the 0.2 m wall
DOOR_SLIDE = (SDOOR_X1 - SDOOR_X0) + 0.02     # step 3: sideways (toward -X) along the room side of the wall
DOOR_SECONDS = 3.0

PANEL_SIZE = 0.35
PANEL_THICK = 0.02                            # plate; the keys stand on its inner face
NICHE_DEPTH = 0.09
WIN_Z0, WIN_Z1 = 0.9, 2.2                     # two windows in the front (-Y) wall
WIN1_X0, WIN1_X1 = -2.4, -0.4
WIN2_X0, WIN2_X1 = 2.6, 4.6
PANEL_X = (SDOOR_X1 + LAND_X1) / 2            # between the door and the stair-side corner
PANEL_POS = (PANEL_X, LAND_Y0, BASE_FLOOR + 1.2 - PANEL_SIZE / 2)   # hinge edge; panel centre is 1.2 m high
PANEL_SECONDS = 0.6

BUTTON_POS = (PANEL_X, ROOM_Y1, BASE_FLOOR + 1.2)                   # inside button, room side of the same wall
DOORWAY_BOX = (SDOOR_X0 - 0.35, SDOOR_X1 + 0.35, ROOM_Y1 - 0.6, LAND_Y0 + 0.35)   # door will not auto-close while someone stands here
