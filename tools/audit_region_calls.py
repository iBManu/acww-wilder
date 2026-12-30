"""Cross-check native BL destinations against the independently mapped C APIs.

Only calls with an unambiguous API mapping are covered. Some BL hooks replace
ordinary instructions rather than a native call; these are reported separately.
"""
import argparse
import json
import struct
from pathlib import Path
from remap_region import Remapper
from region_port import wilder_patches
from regions.adme_rev1_wilder import ADDR

def branch(data,offset,pc):
    hi,lo=struct.unpack_from('<HH',data,offset)
    if hi&0xF800!=0xF000 or lo&0xF800 not in (0xF800,0xE800):return None
    delta=((hi&2047)<<12)|((lo&2047)<<1)
    if delta&0x400000:delta-=0x800000
    return ((pc+4)&(~3 if lo&0xF800==0xE800 else -1))+delta

def audit(path):
    mapper=Remapper('us1')
    report=json.loads(path.read_text(encoding='utf-8'));known={}
    if report['region']!='us1' or report['unresolved']:raise ValueError('Complete USA Rev 1 map required')
    for entries in report['sources'].values():
        for address,value in entries.items():
            known.setdefault(int(address,16),set()).add((value['module'],int(value['target'],16)))
    checked=0;uncovered=[];bad=[]
    for module,site,kind,expect,hook,note in wilder_patches():
        if kind!='bl':continue
        eu_base,eu_data,_=mapper.eu.mods[module]
        us_base,us_data,_=mapper.us.mods[mapper.us_mod(module)]
        target_site=ADDR[site]
        old=branch(eu_data,site-eu_base,site)
        new=branch(us_data,target_site-us_base,target_site)
        options=known.get(old,set())
        same={value for mod,value in options if mod==module or (old is not None and old<0x02203D20 and mod is None)}
        targets=same or {value for _,value in options}
        entry=dict(site=f'0x{site:08X}',module=module,hook=hook)
        if old is None or new is None or len(targets)!=1:
            uncovered.append(entry);continue
        checked+=1
        if new not in targets:
            bad.append(dict(entry,eu_target=hex(old),native_target=hex(new),expected=[hex(v) for v in targets]))
    return dict(checked=checked,not_covered=uncovered,mismatches=bad)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--map',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();result=audit(args.map)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(f"Checked {result['checked']} native calls; {len(result['not_covered'])} not covered; {len(result['mismatches'])} mismatches.")
    if result['mismatches']:raise SystemExit(1)
