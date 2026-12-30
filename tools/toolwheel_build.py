"""Build a relocatable tool module, loaded only into the native scene heap."""
import json,struct
from pathlib import Path
BASE=0x00100000

def build_module(build, source, output, obj=None, exports=None, region='eu'):
    obj=obj or build.BUILD_DIR/'toolwheel.o'
    build.compile_c_source(source,obj,include_dir=source.parent.parent)
    relocs=[]
    imports={n:exports[n] for n in ('s_lamp_tog','g_furniture_motion')} if exports else {}
    if exports: imports['leaf_has']=exports['leaf_has']|1
    if exports: imports['public_work_searching']=exports['public_work_searching']|1
    image,symbols,_=build.link_elf_object(obj,BASE,externs=imports,relocs_out=relocs)
    from native_furniture_capsule import append_capsule
    image=bytearray(append_capsule(image,symbols,relocs,region))
    struct.pack_into('<2H',image,symbols['of_move_sounds']-BASE,*( (469,470) if region=='us1' else (210,211) ))
    image=bytes(image)
    entry=symbols['tool_module_tick']-BASE
    assert len(image)<0xC000 and entry<len(image)
    assert len(relocs)==len(set(relocs))
    assert all(not (at&3) and at+4<=len(image) for at in relocs)
    size=32+len(image)+len(relocs)*4
    header=struct.pack('<8I',0x314C5754,size,entry,0,len(image),len(relocs),0,0)
    output.parent.mkdir(parents=True,exist_ok=True)
    order=output.parents[3]/"path_order.txt"
    entries=order.read_text().splitlines()
    if "/menu/toolwheel/module.bin" not in entries:
        order.write_text("\n".join(entries+["/menu/toolwheel/module.bin"])+"\n")
    output.write_bytes(header+image+struct.pack('<%dI'%len(relocs),*relocs))
    (obj.with_suffix('.map')).write_text(''.join(f'0x{v:08X} {n}\n' for n,v in symbols.items()),encoding='utf8')
    print(f'      Tool module: {len(image)} scene bytes, {len(relocs)} checked relocations; no permanent arena growth')
    return size
