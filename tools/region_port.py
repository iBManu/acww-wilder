"""Inventory full Wilder World port requirements without claiming binary compatibility."""
import argparse
import importlib
import json
from pathlib import Path

import regions

ROOT = Path(__file__).resolve().parent.parent


def wilder_sources():
    return sorted(p for p in (ROOT / 'src').rglob('*')
                  if p.suffix in ('.c', '.h', '.inc'))


def wilder_patches():
    from patches import PATCHES, EU_PATCHES, EU_REPLACED_HOOKS, EU_REPLACED_SITES
    return [p for p in PATCHES
            if p[4] not in EU_REPLACED_HOOKS and p[:2] not in EU_REPLACED_SITES] + EU_PATCHES


def audit(region):
    info = regions.REGIONS[region]
    table = importlib.import_module('regions.' + info['table'])
    uses = {}
    for source in wilder_sources():
        code = regions.strip_c_comments(source.read_text(encoding='utf-8-sig'))
        for match in regions.ADDR_RE.finditer(code):
            address = int(match.group(), 16)
            uses.setdefault(address, set()).add(source.relative_to(ROOT).as_posix())
    patches = wilder_patches()
    missing = {f'0x{a:08X}': sorted(paths) for a, paths in sorted(uses.items())
               if a not in table.ADDR}
    patch_gaps = [{'module': p[0], 'address': f'0x{p[1]:08X}', 'hook': p[4], 'purpose': p[5]}
                  for p in patches
                  if p[1] not in table.ADDR or p[1] not in table.PATCH_EXPECT
                  or table.PATCH_EXPECT[p[1]] is None]
    return dict(region=region, source_files=len(wilder_sources()),
                source_addresses=len(uses), patch_sites=len(patches),
                missing_source_addresses=missing, unmapped_patch_sites=patch_gaps,
                # Even complete literal coverage cannot validate raw branch bytes,
                # record offsets, overlay extensions or resource layouts.
                compatibility_verified=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--region', choices=['us', 'us1'], default='us')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    report = audit(args.region)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f"{args.region}: {report['source_files']} source files, "
          f"{report['source_addresses']} address literals, {report['patch_sites']} patch sites")
    print(f"Missing source mappings: {len(report['missing_source_addresses'])}; "
          f"unmapped patch sites: {len(report['unmapped_patch_sites'])}")
    print('Full Wilder World compatibility is not yet verified.')


if __name__ == '__main__':
    main()
