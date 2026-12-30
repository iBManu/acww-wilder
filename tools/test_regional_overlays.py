"""Check regional menu layouts and relocation without modifying local dumps."""
import argparse
import struct
import tempfile
from pathlib import Path
from regional_overlays import menu_plan, relocate_blob


def target(data, off, base):
    hi, lo = struct.unpack_from('<HH', data, off)
    value = ((hi & 2047) << 11) | (lo & 2047)
    signed = value - (1 << 22) if value & (1 << 21) else value
    pc = base + off + 4
    return (pc & ~3 if lo & 0xF800 == 0xE800 else pc) + signed * 2


def check_native(root):
    plans = menu_plan(root)
    for number, p in plans.items():
        data = (root / f'arm9_overlays/ov{number:03d}.bin').read_bytes()
        assert len(data) == p['code_size']
        old, new = p['old_base'], p['new_base']
        end = old + len(data) + p['bss_size']
        result = relocate_blob(data, old, new, p['bss_size'])
        assert len(result) == len(data)
        calls = 0
        for off in range(0, len(data)-3, 2):
            hi, lo = struct.unpack_from('<HH', data, off)
            if hi & 0xF800 == 0xF000 and lo & 0xF800 in (0xF800, 0xE800):
                before = target(data, off, old)
                after = target(result, off, new)
                assert after == before + (p['delta'] if old <= before < end else 0)
                calls += 1
        print(f'PASS ov{number}: {calls} native calls preserved; delta={p["delta"]:#x}')
    return plans


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--eu-extracted', type=Path, required=True)
    parser.add_argument('--us1-extracted', type=Path, required=True)
    args = parser.parse_args()
    eu = check_native(args.eu_extracted)
    us = check_native(args.us1_extracted)
    assert eu[113]['delta'] == 0x2D00
    assert us[113]['delta'] == 0x2CE0
    # The generic helper must reproduce the existing EU relocation exactly.
    from calendar_relocate import relocate_calendar
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for rel in ('arm9/arm9.bin', 'arm9_overlays/ov113.bin', 'arm9_overlays/overlays.yaml'):
            dest = root / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes((args.eu_extracted / rel).read_bytes())
        data = (root / 'arm9_overlays/ov113.bin').read_bytes()
        expected = relocate_blob(data, eu[113]['old_base'], eu[113]['new_base'], eu[113]['bss_size'])
        relocate_calendar(root)
        assert (root / 'arm9_overlays/ov113.bin').read_bytes() == expected
    print('PASS: EUR byte-for-byte parity; USA layout and call relocation verified.')


if __name__ == '__main__':
    main()
