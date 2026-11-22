"""Generate the bridge site table from the European game's unmodified acre archives.

Run: python tools/analysis/bridge_acres.py <extracted-rom> > src/heap/eu_bridge_acres.inc
"""

import argparse
from pathlib import Path
from struct import unpack_from

from nitro_tex import dict_names, lz10


def narc_files(data):
    if data[:4] != b"NARC":
        raise ValueError("expected a NARC archive")
    offset = 16
    blocks = {}
    while offset < len(data):
        length, = unpack_from("<I", data, offset + 4)
        if length < 8 or offset + length > len(data):
            raise ValueError("invalid NARC section")
        blocks[data[offset:offset + 4]] = data[offset + 8:offset + length]
        offset += length
    fat, image = blocks[b"BTAF"], blocks[b"GMIF"]
    for index in range(unpack_from("<H", fat)[0]):
        start, end = unpack_from("<II", fat, 4 + index * 8)
        item = image[start:end]
        yield lz10(item) if item.startswith(b"LZ77") else item


def read_acres(extracted):
    for archive in sorted((extracted / "files/bg").glob("a[0-8]/*.arc")):
        files = list(narc_files(archive.read_bytes()))
        model = next((item for item in files if item.startswith(b"BMD0")), None)
        collision = next((item for item in files if len(item) == 384), None)
        if model is None or collision is None:
            continue
        mdl = model.index(b"MDL0")
        [(name, entry)] = dict_names(model, mdl + 8)
        record = mdl + unpack_from("<I", model, entry)[0]
        materials = record + unpack_from("<I", model, record + 8)[0]
        names = {key for key, _ in dict_names(model, materials + 4)}
        yield name, (int(archive.stem, 16), collision[:256], names)


def adjacent(tile):
    x, z = tile % 16, tile // 16
    return [
        nz * 16 + nx
        for nx, nz in ((x - 1, z), (x + 1, z), (x, z - 1), (x, z + 1))
        if 0 <= nx < 16 and 0 <= nz < 16
    ]


def connected_parts(tiles):
    remaining = set(tiles)
    while remaining:
        first = min(remaining)
        remaining.remove(first)
        part = {first}
        todo = [first]
        while todo:
            new = remaining.intersection(adjacent(todo.pop()))
            remaining -= new
            part.update(new)
            todo.extend(new)
        yield part


def masks(plain, bridge):
    changed = {i for i, (a, b) in enumerate(zip(plain, bridge)) if a != b}
    if not changed or any(i % 16 in (0, 15) or i // 16 in (0, 15) for i in changed):
        raise ValueError("collision changes at an acre boundary")
    # 0x2b..0x49 are the stock bridge deck and its ramp/edge tiles. Some river
    # mouth variants also change remote banks. Those tiles do not belong to
    # the bridge and must not block it or cause unrelated objects to be removed.
    deck = max(connected_parts(i for i in changed if 0x2B <= bridge[i] <= 0x49), key=len)
    if len(deck) < 8:
        raise ValueError("no bridge deck")
    land = {3, 9}  # The two flat grass/dirt types, safe in both models.
    banks = set(deck)
    for _ in range(3):
        banks |= {a for i in banks for a in adjacent(i)}
    markers = {i for i in banks - deck if plain[i] in land and bridge[i] in land}
    blocked = deck | {i for tile in deck for i in adjacent(tile)
                      if i in changed and bridge[i] in (0x4A, 0x4B)}
    return markers, blocked


def bridge_pairs(extracted):
    acres = dict(read_acres(extracted))
    # ADMP AcreKind_Flags reads this table. Bit 2 distinguishes bridge
    # terrain; the archive's model name identifies the exact variant.
    arm9 = (extracted / "arm9/arm9.bin").read_bytes()
    kinds = (extracted / "files/bg/bkattr.bin").read_bytes()
    flags = unpack_from("<55I", arm9, 0xC9110)
    bridges = set()
    for name, (bridge_id, bridge_collision, mats) in acres.items():
        if "_b_" not in name:
            continue
        if name.replace("_b_", "_") not in acres or "m_grd_brg" not in mats:
            raise ValueError(f"bridge {name} is missing its plain variant or bridge geometry")
        plain_id, plain_collision, plain_mats = acres[name.replace("_b_", "_")]
        if "m_grd_brg" in plain_mats or (flags[kinds[plain_id]] | 4) != flags[kinds[bridge_id]]:
            raise ValueError(f"mismatched acre kinds in {name}")
        markers, blocked = masks(plain_collision, bridge_collision)
        bridges.add(bridge_id)
        yield plain_id, bridge_id, markers, blocked
    expected = {model for model, kind in enumerate(kinds) if flags[kind] & 4}
    if bridges != expected:
        raise ValueError(f"bridge coverage differs from stock: {bridges ^ expected}")


def native_map_icons(extracted):
    """Port the icon anchor search at ADMP 02030CA8 using each archive's collision."""
    arm9 = (extracted / "arm9/arm9.bin").read_bytes()
    tiles = [bytes(arm9[0xC8190+i*30:0xC8194+i*30]) for i in range(0x7C)]
    rows = {}
    for _, (model, collision, mats) in read_acres(extracted):
        if "m_grd_brg" not in mats:
            continue
        for i, v in enumerate(collision):
            if i % 16 > 13:
                continue
            a, b, c = (tiles[t] if t < len(tiles) else bytes(4) for t in collision[i:i+3])
            if a == b == bytes([20])*4:
                kind = int(c == a)
            elif a[0] != 20 and a[1] != 20 and a[2:] == bytes([20,20]) and b[0] != 20 and b[1:3] == bytes([20,20]) and b[3] != 20:
                kind = 3 if b[3] < len(tiles) and arm9[0xC8198+b[3]*30] else 2
            else:
                continue
            rows[model] = (i, kind)
            break
    return rows


def write_c(rows, icons):
    print("/* Generated by tools/analysis/bridge_acres.py using the clean ADMP ROM. */")
    for plain, bridge, markers, blocked in rows:
        print(f"    {{ 0x{plain:02X}, 0x{bridge:02X},")
        tile, kind = icons[bridge]
        print(f"        0x{tile:02X}, {kind},")
        for tiles in (markers, blocked):
            words = [sum(1 << (tile % 32) for tile in tiles if tile // 32 == word) for word in range(8)]
            print("        { " + ", ".join(f"0x{word:08X}u" for word in words) + " },")
        print("    },")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("extracted", type=Path)
    root = parser.parse_args().extracted
    write_c(sorted(bridge_pairs(root)), native_map_icons(root))
