from region_resources import languages, table_path
"""Storage UI uses the ROM's own small font and editable localized captions."""
import csv
from pathlib import Path
from calendar_files import native_font, ascii_text

def storage_files(src, dst):
    table=Path(__file__).resolve().parent.parent/'translations/storage.csv'
    with table.open(encoding='utf-8-sig',newline='') as stream:
        rows=list(csv.DictReader(stream))
    with (table.parent/'wardrobe.csv').open(encoding='utf-8-sig',newline='') as stream:
        wardrobe=list(csv.DictReader(stream))
    assert len(wardrobe)==5
    font=native_font(src,'fontB')
    paths=[]
    for lang in languages(src):
        data=bytearray(font)
        for row in rows:
            text=ascii_text(row[lang]).encode('ascii')
            if not 0<len(text)<48:raise ValueError(f"Storage caption too long: {row['key']} {lang}")
            data.extend(text.ljust(48,b'\0'))
        rel=Path(f'menu/inventory/hs{lang}.bin')
        (dst/rel).write_bytes(data);paths.append(rel)
        data=b''.join(ascii_text(row[lang]).encode('ascii').ljust(32,b'\0') for row in wardrobe)
        assert len(data)==160
        rel=Path(f'menu/inventory/wc{lang}.bin');(dst/rel).write_bytes(data);paths.append(rel)
    return paths
