"""Regional form of the EU storage/wardrobe catalog overlay patch."""
import struct
from regional_overlays import layouts, relocate_menu, update_manifest


def calls(data, base, bound=None):
    for off in range(0,min(len(data),bound or len(data))-3,2):
        hi,lo=struct.unpack_from('<HH',data,off)
        if hi&0xF800!=0xF000 or lo&0xF800!=0xF800:continue
        value=((hi&2047)<<12)|((lo&2047)<<1)
        if value&0x400000:value-=0x800000
        yield off,base+off,base+off+4+value


def patch_catalog_port(root,blob,symbols,encode,port):
    native=layouts(port['vanilla'])
    plan=port['menus'][142]
    extras=port['extras']
    address=port['source_address']
    catalog=lambda a:address('src/storage/catalog.c',a)
    relocate_menu(root,142,plan,extras['catalog_factory'],extras['catalog_profile'])
    path=root/'arm9_overlays/ov142.bin'
    data=bytearray(path.read_bytes())
    targets={catalog(a):name for a,name in [
        (0x0229AD18,'hook_storage_catalog_setup'),(0x022998DC,'hook_storage_catalog_item'),
        (0x02299378,'hook_storage_catalog_pick'),(0x02299F98,'hook_storage_catalog_counts'),
        (0x0229A3EC,'hook_storage_catalog_order'),(0x02299F0C,'hook_storage_catalog_message'),
        (0x022958A4,'hook_storage_catalog_parent'),(0x0229581C,'hook_storage_catalog_closed'),
        (0x02299E18,'hook_storage_catalog_category'),(0x02062808,'hook_storage_catalog_name')]}
    counts={name:0 for name in targets.values()}
    for off,site,target in calls(data,plan['new_base']):
        if target in targets:
            name=targets[target]
            data[off:off+4]=encode(site,symbols[name]);counts[name]+=1
    if not all(counts.values()):raise ValueError(f'Missing catalog native calls: {counts}')
    for key,hook in [('catalog_tab_a','hook_storage_catalog_tab_draw'),
                     ('catalog_tab_b','hook_storage_catalog_tab_draw'),('catalog_cart','hook_storage_catalog_cart')]:
        site=extras[key]+plan['delta'];off=site-plan['new_base']
        if not any(pos==off for pos,_,_ in calls(data,plan['new_base'])):
            raise ValueError(f'Expected native BL at {site:#x}')
        data[off:off+4]=encode(site,symbols[hook])
    original=struct.pack('<I',catalog(0x0229B220)|1)
    matches=[off for off in range(0,len(data)-3,4) if data[off:off+4]==original]
    if len(matches)!=1:raise ValueError(f'Ambiguous catalog draw callback: {matches}')
    struct.pack_into('<I',data,matches[0],symbols['hook_storage_catalog_draw']|1)
    path.write_bytes(data+bytes(plan['bss_size'])+blob)
    update_manifest(root,142,dict(plan,delta=0),len(data)+plan['bss_size']+len(blob),0)
    # Preserve the original Nook catalog and route only the new wardrobe flow.
    request=address('src/heap/eu_inventory_pages.c',0x0206F3E0)
    for path in [root/'arm9/arm9.bin']+list((root/'arm9_overlays').glob('ov*.bin')):
        if path.name=='arm9.bin':base,bound=0x02000000,path.stat().st_size
        else:
            number=int(path.stem[2:]);base=native[number].base;bound=native[number].code
            if number in (113,142):base=port['menus'][number]['new_base']
        raw=bytearray(path.read_bytes());changed=False
        for off,site,target in calls(raw,base,bound):
            if target==request:
                raw[off:off+4]=encode(site,symbols['hook_home_menu_request']);changed=True
        if changed:path.write_bytes(raw)
    print('Regional catalog hooks:',counts)
