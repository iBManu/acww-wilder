"""Compile/link the complete candidate port without generating a playable ROM.

This checks source coverage, compiler errors, unresolved symbols and memory
budgets. It does not validate native ABI, save offsets, resources or gameplay.
"""
import argparse
import hashlib
import json
from pathlib import Path

import regions
from region_port import wilder_sources
from regional_overlays import layouts, menu_plan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--region', choices=['us1'], required=True)
    parser.add_argument('--map', type=Path, required=True)
    args = parser.parse_args()
    report = json.loads(args.map.read_text())
    if report['region'] != args.region or report['unresolved']:
        parser.error('A complete contextual map for the selected region is required')
    import build_rom as build
    root = Path(__file__).resolve().parent.parent
    hashes = {p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in wilder_sources()}
    if hashes != report.get('source_sha256'):
        parser.error('Source files changed: regenerate the contextual map before compiling')
    out = root / 'build' / (args.region + '-port-compile')
    src = out / 'src'
    out.mkdir(parents=True, exist_ok=True)
    for relative, entries in report['sources'].items():
        source = root / relative
        text = source.read_text(encoding='utf-8-sig')
        table = {int(a, 16): int(v['target'], 16) for a, v in entries.items()}
        text = regions.translate_c(text, table, relative)
        dest = out / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(text, encoding='utf-8')
    def compile_unit(name, files):
        unit = out / (name + '.c')
        unit.write_text('#define ACWW_EU_FEATURES 1\n' +
                        ''.join(f'#include "{p.as_posix()}"\n' for p in files))
        obj = out / (name + '.o')
        build.compile_c_source(unit, obj, include_dir=src)
        return obj
    core = compile_unit('core', sorted(src.glob('*.c')))
    payload, symbols, _ = build.link_elf_object(core, build.PAYLOAD_BASE_ADDR)
    if build.PAYLOAD_BASE_ADDR + len(payload) > build.ITCM_END_ADDR:
        raise RuntimeError('Core exceeds ITCM budget')
    native = layouts(regions.REGIONS[args.region]['vanilla'])
    arena = max(v.end for v in native.values())
    files = sorted(p for p in (src / 'heap').glob('*.c') if p.name != 'museum_bulk.c')
    heap_obj = compile_unit('heap', files)
    heap, heap_symbols, _ = build.link_elf_object(heap_obj, arena+32, externs=symbols)
    if len(heap)+32 > 0x13000:
        raise RuntimeError('Heap code exceeds the EU feature budget')
    exports = {**symbols, **heap_symbols}
    (out / 'heap.bin').write_bytes(bytes(32) + heap)
    (out / 'core.bin').write_bytes(payload)
    (out / 'heap.map').write_text(''.join(f'0x{a:08X} {n}\n' for n,a in sorted(heap_symbols.items())))
    (out / 'layout.json').write_text(json.dumps(dict(heap_base=arena,
        core_base=build.PAYLOAD_BASE_ADDR, symbols=exports), indent=2)+'\n')
    linked = dict(core=len(payload), heap=len(heap)+32)
    plan = menu_plan(regions.REGIONS[args.region]['vanilla'])
    for name, base in [('ui', native[102].end), ('catalog', plan[142]['end'])]:
        obj = compile_unit(name, [src / 'storage' / (name + '.c')])
        blob, _, _ = build.link_elf_object(obj, base, externs={n:a|1 for n,a in exports.items()})
        if base+len(blob) > arena:
            raise RuntimeError(f'{name} overlaps permanent code')
        linked[name] = len(blob)
    print('PASS: full source translation, ARM compilation, link and memory budgets:', linked)
    print('No ROM generated: resource adapters, hooks and gameplay still need validation.')


if __name__ == '__main__':
    main()
