"""Read-only validation of a live town's 4 MiB RAM dump (EUR/USA Rev 1).
Run after loading a resident outdoors. No ROM or personal bytes are exported.
"""
import argparse
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def validate_ranges(size, ranges):
    end = 0
    for start, length, name in sorted(ranges):
        require(start >= end and length > 0 and start + length <= size, name)
        end = start + length


def inspect_ram(path, region):
    raw = Path(path).read_bytes()
    require(len(raw) == 0x400000, 'Expected exactly 4 MiB of main RAM')
    table = {}
    if region == 'us1':
        source = json.loads((ROOT/'build/runtime-map-us1.json').read_text())['sources']
        for values in source.values():
            for addr, value in values.items():
                table.setdefault(int(addr, 16), set()).add(int(value['target'], 16))

    def native(addr):
        if region == 'eu':
            return addr
        require(len(table.get(addr, ())) == 1, f'Missing or ambiguous address {addr:#x}')
        return next(iter(table[addr]))

    def read(addr, n):
        require(0x02000000 <= addr <= 0x02400000 - n, f'Outside RAM {addr:#x}')
        return raw[addr-0x02000000:addr-0x02000000+n]

    def word(addr):
        return struct.unpack('<I', read(addr, 4))[0]

    town = native(0x021DA9F8)
    require(native(0x021DAA04) == town + 12, 'First pattern must follow town name')
    require(native(0x021E3434) == town + 12 + 4*0x228C, 'Resident stride')
    require(native(0x021E8F50) == town + 0xE558, 'House base')
    require(native(0x021EF9C2) == town + 0x14FCA, 'Skin base')
    for getter, offset in [(0x02098BD8, 0x2276), (0x020989B4, 0x1C6B)]:
        pc = native(getter)
        require(read(pc, 6) == bytes.fromhex('014940187047') and word(pc+8) == offset,
                f'Unexpected native accessor at {pc:#x}')

    validate_ranges(0x228C, [(0, 8*0x228, 'drawings'), (0x1140, 8, 'order'),
        (0x1B22, 30, 'pockets'), (0x1B40, 4, 'wallet'), (0x1B44, 4, 'flags'),
        (0x1C6B, 1, 'options'), (0x1DD9, 1, 'colors'), (0x220A, 8, 'outfit'),
        (0x223D, 1, 'tan'), (0x2276, 20, 'owner'), (0x228A, 1, 'gender')])
    validate_ranges(0x15FE0, [(2, 10, 'town'), (12, 4*0x228C, 'players'),
        (0x8A3C, 8*0x700, 'neighbors'), (native(0x021E6D4C)-town, 8192, 'terrain'),
        (0xE558, 5*0x450, 'rooms'), (0xE558+0x159D, 3, 'attic surfaces'),
        (0xE558+0x15A0, 4, 'house flags'), (0x14FCA, 2, 'skin')])
    validate_ranges(0x80000, [(0, 2*0x15FE0, 'town copies'), (0x2C000, 3*0x800, 'legacy'),
        (0x3AA10, 0x3FFFC-0x3AA10, 'designs'), (0x40000, 3*0x5000, 'snapshots')])
    validate_ranges(0x5000, [(0, 0x7A4, 'metadata'), (0x800, 4*4000, 'storage'),
                            (0x4680, 1544, 'glowing trees')])
    active = 0
    for i in range(4):
        rec = town + 12 + 0x228C*i
        owner = read(rec+0x2276, 20)
        if owner[:2] == bytes(2):
            continue
        require(owner[:10] == read(town+2, 10), 'Owner belongs to a different town')
        require(sorted(read(rec+0x1140, 8)) == list(range(8)), 'Invalid design order')
        active += 1
    require(active, 'No loaded resident')

    heap = word(word(native(0x021F7ECC))+20)
    require(word(heap) == 0x45585048, 'Not an EXP heap')
    start, end = word(heap+24), word(heap+28)
    require(0x02000000 <= start < end <= 0x02400000, 'Heap bounds')
    blocks = []
    for head, kind in [(36, 'free'), (44, 'used')]:
        node, prev = word(heap+head), 0
        seen = set()
        while node:
            require(node not in seen and start <= node <= end-16, 'Heap list cycle or bounds')
            seen.add(node)
            require(word(node+8) == prev, 'Inconsistent previous pointer')
            blocks.append((node-start, 16+word(node+4), kind))
            prev, node = node, word(node+12)
        require(prev == word(heap+head+4), 'Inconsistent heap tail')
    validate_ranges(end-start, blocks)
    free = [n-16 for _, n, kind in blocks if kind == 'free']
    textures = [word(native(0x021F2CB4)+4*i)-word(native(0x021F2CC4)+4*i) for i in range(4)]
    palette = word(native(0x021F2CD4))-word(native(0x021F2CB0))
    require(all(0 <= n <= 0x20000 for n in textures+[palette]), 'Invalid VRAM cursors')
    return dict(region=region, residents=active, blocks=len(blocks), free=sum(free),
                largest=max(free, default=0), texture_banks=textures, palette=palette)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--region', required=True, choices=['eu', 'us1'])
    cli.add_argument('dumps', nargs='+', type=Path)
    args = cli.parse_args()
    for path in args.dumps:
        print(path.name, json.dumps(inspect_ram(path, args.region)))
