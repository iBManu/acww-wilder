"""Build a local experimental USA Rev 1 port; not a release certification."""
import argparse
import importlib
import json
import re
import shutil
import struct
import subprocess
import sys
import zlib
from pathlib import Path

import regions
from region_port import wilder_patches
from regional_overlays import layouts, menu_plan, relocate_menu, update_manifest


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--region',choices=['us1'],required=True)
    parser.add_argument('--map',type=Path,required=True)
    parser.add_argument('--experimental',action='store_true',required=True)
    args=parser.parse_args()
    report=json.loads(args.map.read_text())
    if report['region']!=args.region or report['unresolved'] or 'extras' not in report:
        parser.error('Complete source and menu mappings are required')
    import build_rom as build
    root=Path(__file__).resolve().parent.parent
    info=regions.REGIONS[args.region]
    if zlib.crc32(info['clean_rom'].read_bytes())!=info['clean_crc32']:
        raise ValueError('The clean ROM CRC does not match USA Rev 1')
    compile_dir=root/'build/us1-port-compile'
    subprocess.run([sys.executable,str(root/'tools/compile_region_port.py'),
                    '--region',args.region,'--map',str(args.map)],check=True)
    out=root/'build/us1-port';out.mkdir(parents=True,exist_ok=True)
    extracted=out/'extracted'
    shutil.copytree(info['vanilla'],extracted,dirs_exist_ok=True)
    build.BUILD_DIR=out;build.EXTRACTED_DIR=extracted;build.SRC_DIR=compile_dir/'src'
    build.HEAP_UNITY_C=out/'heap.c';build.HEAP_OBJ_O=out/'heap.o'
    build.HEAP_CODE_RESERVE=0x13000;build.RELEASE=True
    table=importlib.import_module('regions.adme_rev1_wilder')
    build.REGION_ADDR,build.REGION_EXPECT=table.ADDR,table.PATCH_EXPECT
    # Relink core from the translated sources, not a previously generated ROM.
    payload,core_symbols,_=build.link_elf_object(compile_dir/'core.o',build.PAYLOAD_BASE_ADDR)
    arm=extracted/'arm9'
    vanilla_itcm=(arm/'itcm.bin').read_bytes()
    if len(vanilla_itcm)>build.PAYLOAD_OFFSET_IN_ITCM:raise ValueError('Native ITCM too large')
    itcm=vanilla_itcm.ljust(build.PAYLOAD_OFFSET_IN_ITCM,b'\0')+payload
    if 0x01FF8000+len(itcm)>0x02000000:raise ValueError('ITCM overflow')
    (arm/'itcm.bin').write_bytes(itcm)
    y=(arm/'itcm.yaml').read_text()
    (arm/'itcm.yaml').write_text(re.sub(r'code_size:\s*\d+',f'code_size: {len(itcm)}',y))
    heap_symbols=build.build_heap_code(core_symbols,full_features=True)
    symbols={**heap_symbols,**core_symbols}
    native=layouts(info['vanilla']);menus=menu_plan(info['vanilla'])
    def link_extension(name,base):
        blob,exports,_=build.link_elf_object(compile_dir/(name+'.o'),base,
                                            externs={n:a|1 for n,a in symbols.items()})
        if base+len(blob)>build.HEAP_CODE_BASE:raise ValueError('Menu extension overlaps arena')
        symbols.update({n:a for n,a in exports.items() if base<=a<base+len(blob)})
        return blob
    ui=link_extension('ui',native[102].end)
    catalog=link_extension('catalog',menus[142]['end'])
    from toolwheel_build import build_module
    build_module(build,compile_dir/"src/toolwheel/module.c",extracted/"files/menu/toolwheel/module.bin",compile_dir/"toolwheel.o",exports=symbols,region=args.region)
    build.apply_patches(symbols,patches_override=wilder_patches())
    chest=extracted/'arm9_overlays/ov102.bin';data=chest.read_bytes()
    if len(data)!=native[102].code:raise ValueError('Unexpected chest overlay')
    chest.write_bytes(data+bytes(native[102].bss)+ui)
    update_manifest(extracted,102,dict(delta=0),len(data)+native[102].bss+len(ui),0)
    extras=report['extras']
    relocate_menu(extracted,113,menus[113],extras['calendar_factory'],extras['calendar_profile'])
    def source_address(path,address):
        return int(report['sources'][path][f'0x{address:08X}']['target'],16)
    from storage_catalog_patches import patch_catalog
    patch_catalog(extracted,catalog,symbols,build.encode_thumb_bl,
                  port=dict(vanilla=info['vanilla'],menus=menus,extras=extras,source_address=source_address))
    build.apply_file_patches(extra_features=True)
    (out/'heap.map').write_text(''.join(f'0x{a:08X} {n}\n' for n,a in sorted(symbols.items())))
    rom=out/'wilder-world-us1-experimental.nds'
    subprocess.run([str(build.DSD_EXE),'rom','build','--config',str(extracted/'config.yaml'),'--rom',str(rom)],check=True)
    data=rom.read_bytes()
    if data[12:16]!=b'ADME' or data[30]!=1:raise ValueError('Wrong output region/revision')
    print('Built experimental port:',rom,f'CRC32 {zlib.crc32(data):08X}')
    print('Do not publish as supported: gameplay and save compatibility need verification.')


if __name__=='__main__':
    main()
