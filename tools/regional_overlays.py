"""Plan menu-overlay relocations using each region's native layout.

The result is a porting primitive, not an assertion that all hooks or resources
have been ported. Keep code generation separate from applying the final patch.
"""
import re
import struct
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Layout:
    base: int
    code: int
    bss: int

    @property
    def end(self):
        return self.base + self.code + self.bss


def layouts(extracted):
    text = (Path(extracted) / 'arm9_overlays/overlays.yaml').read_text()
    result = {}
    for block in text.split('- id:')[1:]:
        number = int(block.split()[0])
        values = [int(re.search(key + r':\s*(\d+)', block)[1])
                  for key in ('base_address', 'code_size', 'bss_size')]
        result[number] = Layout(*values)
    return result


def menu_plan(extracted):
    native = layouts(extracted)
    destination = native[102].base
    arena = max(v.end for v in native.values())
    result = {}
    for number, extra in ((113, 0x5500), (142, 0)):
        old = native[number]
        end = destination + old.code + old.bss + extra
        if destination < native[90].end or end > arena:
            raise ValueError(f'Overlay {number} would overlap parent or permanent code')
        result[number] = dict(old_base=old.base, new_base=destination,
                              delta=destination-old.base, code_size=old.code,
                              bss_size=old.bss, extra_bss=extra, end=end)
    return result


def relocate_blob(data, old_base, new_base, bss_size):
    """Preserve external Thumb calls and relocate internal absolute pointers.

    Like the existing EU relocation, this handles this game's verified menu
    overlays; it is not a general ARM executable relocator. In particular, ARM
    functions and embedded data need a separate check before using it elsewhere.
    """
    data = bytearray(data)
    end = old_base + len(data) + bss_size
    delta = new_base - old_base
    if delta % 4:
        raise ValueError('Overlay relocation must preserve word alignment')
    for off in range(0, len(data)-3, 2):
        hi, lo = struct.unpack_from('<HH', data, off)
        if hi & 0xF800 != 0xF000 or lo & 0xF800 not in (0xF800, 0xE800):
            continue
        value = ((hi & 2047) << 11) | (lo & 2047)
        signed = value - (1 << 22) if value & (1 << 21) else value
        pc = old_base + off + 4
        if lo & 0xF800 == 0xE800:
            pc &= ~3
        target = pc + signed * 2
        if not old_base <= target < end:
            displacement = signed * 2 - delta
            if not -0x400000 <= displacement < 0x400000:
                raise ValueError('Relocated call out of Thumb branch range')
            value = (displacement // 2) & ((1 << 22)-1)
            struct.pack_into('<HH', data, off, 0xF000 | (value >> 11),
                             (lo & 0xF800) | (value & 2047))
    for off in range(0, len(data)-3, 4):
        value = struct.unpack_from('<I', data, off)[0]
        if old_base <= value < end:
            struct.pack_into('<I', data, off, value + delta)
    return bytes(data)


def update_manifest(extracted, number, plan, code_size, bss_size):
    path = Path(extracted)/'arm9_overlays/overlays.yaml'
    text = path.read_text()
    match = re.search(r'(?m)^  - id: '+str(number)+r'\n(?:(?!  - id:).|\n)*', text)
    if not match:
        raise ValueError(f'Missing overlay {number}')
    block = match[0]
    for key in ('base_address','ctor_start','ctor_end'):
        block = re.sub('('+key+r': )(\d+)', lambda m:m[1]+str(int(m[2])+plan['delta']), block)
    for key, value in [('code_size',code_size),('bss_size',bss_size)]:
        block = re.sub('('+key+r': )(\d+)', lambda m:m[1]+str(value), block)
    path.write_text(text[:match.start()]+block+text[match.end():])


def relocate_menu(extracted, number, plan, factory_entry, native_profile):
    path = Path(extracted)/f'arm9_overlays/ov{number:03d}.bin'
    data = path.read_bytes()
    if len(data) != plan['code_size']:
        raise ValueError('Unexpected native menu size')
    data = relocate_blob(data,plan['old_base'],plan['new_base'],plan['bss_size'])
    arm_path = Path(extracted)/'arm9/arm9.bin'
    arm = bytearray(arm_path.read_bytes())
    off = factory_entry-0x02000000
    if struct.unpack_from('<I',arm,off)[0] != native_profile:
        raise ValueError('Factory class profile does not match the selected region')
    struct.pack_into('<I',arm,off,native_profile+plan['delta'])
    arm_path.write_bytes(arm)
    path.write_bytes(data)
    update_manifest(extracted,number,plan,len(data),plan['bss_size']+plan['extra_bss'])
