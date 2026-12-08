"""Writes stream/_manifest.ymf for abg_safehouse.

Why: GTA V only creates the "interior proxy" for an MLO placement when the
pack's _manifest.ymf lists the ymap with the INTERIOR_DATA flag (the same way
Rockstar's own interior placement packs do). Without it the FiveM client
crashes at GTA5_b3258.exe+93419F (null interior proxy) when the area streams.

The file is a small PSO document (big-endian) describing one CPackFileMetaData:
  imapDependencies_2 : ymap  -> INTERIOR_DATA, depends on the ytyp
  itypDependencies_2 : ytyp  -> INTERIOR_DATA
  Interiors          : MLO archetype name -> its collision (ybn) files
The schema blobs below are the game's own class descriptions, copied from
vanilla manifests (v_int_75, sunset_instance_placement).

    python make_manifest.py <out _manifest.ymf> <ymap name> <ytyp name> <mlo name> <ybn name> [<ybn name> ...]
"""
import struct
import sys

H_ROOT, H_IMAP, H_ITYP, H_BOUNDS, H_ENUM, H_HASHARRAY = 0x93A68A2F, 0xC11F3EE1, 0x5A564E50, 0x2C325290, 0x6452A05B, 0x6
INTERIOR_DATA = 1

SCHEMA = [  # (type hash, definition blob, signature)
    (H_ROOT, "0000000c0000006000000000000001000c000000c25b3923b52cae230d00000000000000000001000c00000059869c63f78afb230d00001000000002000001000c000000d0ad6e622bda143f0d00002000000004000001000c000000c11f3ee1dd4c5ccc0d00003000000006000001000c0000005a564e50d2611c990d00004000000008000001000c0000002c32529038767a8f0d0000500000000a", 0xA584C593),
    (H_IMAP, "00000005000000180000000031af439f0b07000000000000000001000e0000006452a05b6452a05b0f00000400200001000001000b070000000000008fb42ae60d00000800000003", 0x2DD529EC),
    (H_ITYP, "000000050000001800000000ac4450640b07000000000000000001000e0000006452a05b6452a05b0f00000400200001000001000b070000000000008fb42ae60d00000800000003", 0xD06C9828),
    (H_BOUNDS, "000000030000001800000000acec22be0b07000000000000000001000b07000000000000c496e4a80d00000800000001", 0x2CFF0E49),
    (H_ENUM, "010000012156909600000000", 0x121423BD),
]


def joaat(s):
    h = 0
    for c in s.lower().encode():
        h = (h + c) & 0xFFFFFFFF
        h = (h + (h << 10)) & 0xFFFFFFFF
        h ^= h >> 6
    h = (h + (h << 3)) & 0xFFFFFFFF
    h ^= h >> 11
    return (h + (h << 15)) & 0xFFFFFFFF


def pad(buf, align=16, fill=b"\x70"):
    while len(buf) % align:
        buf += fill
    return buf


def array(block_id, offset, count):
    """atArray: pointer = (offset << 12) | block id (1-based PMAP index)."""
    if not count:
        return b"\0" * 16
    return struct.pack(">IIHHI", (offset << 12) | block_id, 0, count, count, 0)


def schema_sections():
    head = 12 + 8 * len(SCHEMA)
    index, body = b"", b""
    for h, blob, _ in SCHEMA:
        index += struct.pack(">II", h, head + len(body))
        body += bytes.fromhex(blob)
    psch = struct.pack(">I", len(SCHEMA)) + index + body
    psig = b"".join(struct.pack(">I", s) for _, _, s in SCHEMA)
    return (b"PSCH" + struct.pack(">I", len(psch) + 8) + psch) + (b"PSIG" + struct.pack(">I", len(psig) + 8) + psig)


def build(ymap, ytyp, mlo, bounds):
    data = pad(bytearray(b"PSIN" + b"\0\0\0\0"))
    blocks = []                                   # (type hash, offset, length); PMAP ids are 1-based in this order

    def block(h, payload):
        nonlocal data
        blocks.append((h, len(data), len(payload)))
        data += payload
        data = pad(data)
        return len(blocks)

    hashes = struct.pack(">I", joaat(ytyp)) + b"".join(struct.pack(">I", joaat(b)) for b in bounds)
    B_HASH, B_IMAP, B_ITYP, B_BOUNDS = 1, 2, 3, 4
    block(H_HASHARRAY, hashes)
    block(H_IMAP, struct.pack(">II", joaat(ymap), INTERIOR_DATA) + array(B_HASH, 0, 1))
    block(H_ITYP, struct.pack(">II", joaat(ytyp), INTERIOR_DATA) + array(0, 0, 0))
    block(H_BOUNDS, struct.pack(">II", joaat(mlo), 0) + array(B_HASH, 4, len(bounds)))
    # root: MapDataGroups, HDTxdBindingArray, imapDependencies, imapDependencies_2, itypDependencies_2, Interiors
    root = b"\0" * 48 + array(B_IMAP, 0, 1) + array(B_ITYP, 0, 1) + array(B_BOUNDS, 0, 1)
    root_id = block(H_ROOT, root)
    struct.pack_into(">I", data, 4, len(data))
    pmap = struct.pack(">iHH", root_id, len(blocks), 0x7070)
    for h, off, ln in blocks:
        pmap += struct.pack(">IiiI", h, off, 0, ln)
    pmap = b"PMAP" + struct.pack(">I", len(pmap) + 8) + pmap
    return bytes(data) + pmap + schema_sections()


if __name__ == "__main__":
    out, ymap, ytyp, mlo = sys.argv[1:5]
    b = build(ymap, ytyp, mlo, sys.argv[5:])
    open(out, "wb").write(b)
    print("MANIFEST_OK", len(b), "bytes", ymap, ytyp, mlo, sys.argv[5:])
