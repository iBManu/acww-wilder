"""Relocate the owner's native indoor furniture routines into the scene module.

The manifest contains offsets, hashes and imports only, never ROM bytes. Native
instructions and animation data are read from the clean regional extraction.
Only room/map services are redirected; player animation/state code is unchanged.
"""
import hashlib
import json
import struct
from pathlib import Path

BASE = 0x00100000
MANIFEST = Path(__file__).with_name('native_furniture_manifest.json')


def thumb_bl(at, target):
    delta = target - at - 4
    if delta & 1 or not -(1 << 22) <= delta < (1 << 22):
        raise ValueError('Native furniture branch out of range')
    return struct.pack('<HH', 0xF000 | ((delta >> 12) & 0x7FF),
                       0xF800 | ((delta >> 1) & 0x7FF))


def append_capsule(image, symbols, relocations, region):
    import regions
    spec = json.loads(MANIFEST.read_text(encoding='utf8'))[region]
    ovbase, native, _ = regions.vanilla_modules(region)['ov004']
    out = bytearray(image)
    locations = {}
    for block in spec['blocks']:
        address, size = block['address'], block['size']
        raw = native[address-ovbase:address-ovbase+size]
        if hashlib.sha256(raw).hexdigest() != block['sha256']:
            raise ValueError(f'Native furniture source mismatch: {block["name"]}')
        while len(out) % 4 != address % 4:
            out.append(0)
        locations[block['name']] = BASE + len(out)
        out.extend(raw)
    while len(out) & 3:
        out.append(0)

    def resolve(target):
        if isinstance(target, int):
            return target, False
        name, offset = target
        if name in locations:
            return locations[name] + offset, True
        if name not in symbols:
            raise ValueError(f'Unresolved native furniture import: {name}')
        return symbols[name] + offset, True

    veneers = {}
    for block in spec['blocks']:
        start = locations[block['name']] - BASE
        for offset, kind, target in block['fixups']:
            value, local = resolve(target)
            at = start + offset
            if kind == 'word':
                struct.pack_into('<I', out, at, value)
                if local:
                    relocations.append(at)
            elif kind == 'bl':
                # Preserve all four argument registers (r3 is NOT scratch when
                # forwarding native calls with four or more arguments).
                key = (value, local)
                if key not in veneers:
                    v = len(out)
                    veneers[key] = BASE + v
                    out.extend(bytes.fromhex('08b4024b9c4608bc6047c046'))
                    out.extend(struct.pack('<I', value))
                    if local:
                        relocations.append(v + 12)
                out[at:at+4] = thumb_bl(BASE + at, veneers[key])
            else:
                raise ValueError(f'Unknown native relocation {kind}')
    table = symbols['of_house'] - BASE
    for i, target in enumerate(spec['api']):
        if target is None:
            continue
        value, local = resolve(target)
        struct.pack_into('<I', out, table + i*4, value | 1)
        if local:
            relocations.append(table + i*4)
    return bytes(out)
