"""Map source pointers in overlay context, including relocated menu overlays.

Generated candidates are for review, not permission to build a release. A single
flat address table cannot represent two overlays using the same RAM address.
"""
import argparse
import hashlib
import json
from pathlib import Path

import regions
from region_port import ROOT, wilder_sources
from regional_overlays import layouts, menu_plan
from remap_region import Remapper, OVERLAY_HINTS

MENU_EXTRAS = [('calendar_factory','arm9',0x020E2BF8),('catalog_factory','arm9',0x020E2C38),
               ('calendar_profile','ov113',0x02297188),('catalog_profile','ov142',0x02298888),
               ('catalog_tab_a','ov142',0x0229863E),('catalog_tab_b','ov142',0x0229865C),
               ('catalog_cart','ov142',0x0229868C)]


def origin(filename, address):
    """Return (native EU module, native address, relocation overlay or None)."""
    if filename == 'eu_exotic_fruit.c' and address == 0x0225C5C8:
        return 'ov051', address, None
    if address in OVERLAY_HINTS:
        return OVERLAY_HINTS[address], address, None
    if address < 0x02203D20:
        return None, address, None
    if address < 0x02207F60:
        return 'ov002', address, None
    if address < 0x0225C140:
        field = filename in ('eu_design_brush.c', 'eu_barriers.c', 'eu_crops.c', 'eu_glowing_spot.c', 'eu_exotic_fruit.c', 'eu_public_field.c')
        field |= filename == 'eu_design_uses.c' and address == 0x022213AC
        return ('ov003' if field else 'ov004'), address, None
    if address < 0x022954A0:
        module = {'eu_museum_batch.c': 'ov047', 'eu_public_town.c': 'ov054', 'eu_crops_shop.c': 'ov050',
                  'eu_public_field.c': 'ov017', 'eu_exotic_fruit.c': 'ov003'}.get(filename)
        return module or OVERLAY_HINTS.get(address), address, None
    if filename == 'eu_calendar.c':
        if address >= 0x02298820:
            return 'ov113', address-0x2D00, 113
        return 'ov090', address, None
    if filename in ('catalog.c', 'wardrobe_catalog.h'):
        if address >= 0x02298820:
            return 'ov142', address-0x2D00, 142
        return 'ov090', address, None
    if filename == 'ui.c':
        return ('ov090' if address < 0x02298820 else 'ov102'), address, None
    if filename == 'eu_inventory_pages.c':
        return 'ov090', address, None
    if filename == 'eu_design_pages.c':
        module = 'ov125' if address >= 0x0229B000 else 'ov121'
        if address in (0x0229791C, 0x022979B4, 0x0229631C):
            module = 'ov123'
        return module, address, None
    if filename == 'eu_design_brush.c':
        return ('ov096' if address == 0x0229AB44 else 'ov121'), address, None
    if filename == 'eu_design_uses.c':
        return 'ov121', address, None
    if filename == 'eu_fruit_menu.c':
        return ('ov094' if address in (0x02297308, 0x022976E0, 0x022982D0, 0x02295FD4, 0x022970B0) else 'ov096'), address, None
    if filename == 'eu_museum_batch.c':
        return 'ov101', address, None
    if filename == 'eu_attic_furniture.c':
        return 'ov096', address, None
    if filename == 'eu_public_field.c':
        return ('ov130' if address == 0x02296364 else 'ov131'), address, None
    if filename == 'eu_public_town.c':
        return 'ov117', address, None
    return OVERLAY_HINTS.get(address), address, None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('region', choices=['us1', 'us'])
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    mapper = Remapper(args.region)
    native = layouts(regions.REGIONS[args.region]['vanilla'])
    plan = menu_plan(regions.REGIONS[args.region]['vanilla'])
    result, errors = {}, []
    for source in wilder_sources():
        code = regions.strip_c_comments(source.read_text(encoding='utf-8-sig'))
        entries = {}
        for address in sorted({int(m.group(), 16) for m in regions.ADDR_RE.finditer(code)}):
            module, original, relocation = origin(source.name, address)
            try:
                if address in (0x02000000, 0x02400000):
                    target, evidence = address, 'RAM boundary'
                elif address == 0x0229F9A0:
                    target, evidence = max(v.end for v in native.values()), 'native arena boundary'
                elif source.name == 'eu_calendar.c' and address == 0x0229A0E0:
                    target = plan[113]['new_base']+plan[113]['code_size']+plan[113]['bss_size']
                    evidence = 'reserved calendar scratch after native BSS'
                else:
                    target, evidence = mapper.code(original, module, thumb=True)
                    if target is None:
                        raise ValueError(evidence)
                    if relocation:
                        target += plan[relocation]['delta']
                        evidence += f'; runtime relocation for ov{relocation:03d}'
                entries[f'0x{address:08X}'] = dict(target=f'0x{target:08X}', module=module, evidence=evidence)
            except (ValueError, KeyError, TypeError) as exc:
                errors.append(dict(source=source.relative_to(ROOT).as_posix(),
                                   address=f'0x{address:08X}', module=module, reason=str(exc)))
        result[source.relative_to(ROOT).as_posix()] = entries
    extras = {}
    for label,module,address in MENU_EXTRAS:
        value,evidence = mapper.code(address,module,thumb=label.startswith('catalog_tab') or label=='catalog_cart')
        if value is None:
            errors.append(dict(source='menu relocation',address=f'0x{address:08X}',module=module,reason=evidence))
        else:
            extras[label] = value
    for label in ('calendar','catalog'):
        if all(label+'_'+key in extras for key in ('factory','profile')):
            import struct
            pointer=struct.unpack_from('<I',mapper.us.mods['arm9'][1],extras[label+'_factory']-0x02000000)[0]
            if pointer!=extras[label+'_profile']:
                raise ValueError(f'{label}: native factory entry does not point at the mapped profile')
    hashes = {p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in wilder_sources()}
    report = dict(region=args.region, verified=False, sources=result, unresolved=errors,
                  extras=extras, source_sha256=hashes)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print(f'{sum(len(v) for v in result.values())} contextual mappings; {len(errors)} unresolved')
    for error in errors:
        print(error)


if __name__ == '__main__':
    main()
