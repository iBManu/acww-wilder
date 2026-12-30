from region_resources import languages, table_path
"""Dedicated native furniture records and models for the 24 extra designs."""
from pathlib import Path
import shutil


def design_use_files(src, dst):
    out = []
    templates = (0x361, 0x489, 0x3a9, 0x3c9)  # shirt, hat, umbrella, easel
    for lang in languages(src):
        for name, size in (('always.bin', 8), ('indoor.bin', 4), ('dma.bin', 32)):
            rel = table_path(src,'ftr_info',lang,name)
            data = bytearray((src / rel).read_bytes())
            size = len(data)//0x800
            assert len(data) == 0x800 * size and size in (4,8,28,32)
            for kind, template in enumerate(templates):
                record = data[template*size:(template+1)*size]
                for slot in range(24):
                    number = 0x700 + kind*24 + slot
                    data[number*size:(number+1)*size] = record
            (dst / rel).write_bytes(data)
            out.append(rel)
    for kind, template in enumerate(templates):
        for slot in range(24):
            number = 0x700 + kind*24 + slot
            for ext in ('arc', 'nsbtx'):
                source = Path('ftr') / str(template>>8) / str(template>>4&15) / f'{template:04x}.{ext}'
                rel = Path('ftr') / str(number>>8) / str(number>>4&15) / f'{number:04x}.{ext}'
                (dst / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src / source, dst / rel)
                out.append(rel)
    return out
