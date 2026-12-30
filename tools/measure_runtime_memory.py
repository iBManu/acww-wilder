"""Read EUR heap ownership and live mod allocations from a private RAM snapshot.

Nested heap reservations overlap their parents. Free blocks are disjoint;
reserved/allocated rows must never be added across parent and child heaps.
Unknown native heaps are identified by address, not guessed feature names.
"""
import argparse, json, struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def measure(path):
    data = path.read_bytes()
    if len(data) != 0x400000:
        raise ValueError('Expected a 4 MiB EUR main-RAM snapshot')

    itcm=None
    companion=path.with_suffix('.state')
    if companion.exists():
        state=companion.read_bytes();at=state.index(b'ITCM')
        size=struct.unpack_from('<I',state,at+8)[0];itcm=state[at+12:at+12+size]
    def word(a):
        if 0x01ff8000<=a<=0x01fffffc and itcm is not None:
            return struct.unpack_from('<I',itcm,a-0x01ff8000)[0]
        if not 0x02000000 <= a <= 0x023ffffc:
            raise ValueError('Pointer outside main RAM')
        return struct.unpack_from('<I', data, a-0x02000000)[0]

    def blocks(a, offset, start, end):
        node = word(a+offset); seen = set(); result = []
        while node:
            if node in seen or not start <= node < end-16:
                raise ValueError('Invalid heap list')
            seen.add(node); size = word(node+4)
            if node+16+size > end:
                raise ValueError('Block exceeds heap')
            result.append(dict(address=node+16, bytes=size))
            node = word(node+12)
        return result

    heaps = []
    for i in range(0, len(data)-64, 4):
        if data[i:i+4] != b'HPXE':
            continue
        a = 0x02000000+i
        try:
            start, end = word(a+24), word(a+28)
            if not 0x02000000 <= start < end <= 0x02400000:
                continue
            free = blocks(a, 36, start, end)
            used = blocks(a, 44, start, end)
            # Reject signatures in stale or coincidental byte sequences.
            if sum(b['bytes']+16 for b in free+used) != end-start:
                continue
            heaps.append(dict(address=a, start=start, end=end,
                              span=end-start, free=sum(b['bytes'] for b in free),
                              largest_free=max((b['bytes'] for b in free), default=0),
                              allocated=sum(b['bytes'] for b in used), blocks=used))
        except (ValueError, struct.error):
            continue
    for heap in heaps:
        parents = [p for p in heaps if p['start'] <= heap['address'] < p['end']]
        heap['parent'] = min(parents, key=lambda p:p['span'])['address'] if parents else None

    symbols = {n:int(a,16) for a,n in
               (line.split() for filename in ('heap.map','payload.map') for line in (ROOT/'build'/filename).read_text().splitlines())}
    allocations = []
    objects = [('crop atlas', 's_crop_mesh', 184), ('glowing spot', 's_glow_mesh', 184),
               ('Verdina model', 's_seed_mesh', 184), ('Verdina idle', 's_seed_idle', 0),
               ('Verdina walking', 's_seed_walk', 0), ('Verdina speech', 's_seed_speech', 0),
               ('Verdina animation state', 's_seed_anim', 24),
               ('Verdina delivery animation', 'seed_delivery_anim', 0),
               ('Verdina delivery mesh state', 'seed_delivery_mesh', 0),
               ('storage item cache', 's_hs_items', 0), ('wall display lists', 's_bdl', 0),
               ('design menu', 's_dp_menu', 0), ('outdoor furniture cache', 's_cache', 0)]
    for label, name, offset in objects:
        if name not in symbols or (symbols[name]<0x02000000 and itcm is None):
            continue
        pointer = word(symbols[name]+offset)
        if label=='Verdina delivery mesh state' and pointer:
            objects.append(('Verdina delivery packet file','seed_delivery_packet_file',0))
            symbols['seed_delivery_packet_file']=pointer+184
        owners = [(h,b) for h in heaps for b in h['blocks']
                  if b['address'] <= pointer < b['address']+b['bytes']]
        owner = min(owners, key=lambda hb:hb[0]['span']) if owners else None
        allocations.append(dict(name=label, pointer=pointer,
                                bytes=owner[1]['bytes'] if owner else 0,
                                heap=owner[0]['address'] if owner else None))
    # Only disjoint free blocks are summed; child reservations are not.
    return dict(snapshot=str(path), main_ram_bytes=len(data),
                disjoint_exp_heap_free=sum(h['free'] for h in heaps),
                mod_permanent_reservation=0x13000,
                mod_permanent_image_bytes=(ROOT/'build/extracted/arm9/hx_autoload.bin').stat().st_size,
                mod_itcm_bytes=(ROOT/'build/payload_itcm.bin').stat().st_size,
                heaps=heaps, mod_allocations=allocations,
                caveat='Captured scene only. Unknown native allocation purposes remain unclassified. '
                       'Parent/child spans overlap; do not sum reservations. VRAM, ITCM and saves are separate.')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('snapshots', nargs='+', type=Path)
    p.add_argument('--output', type=Path)
    args = p.parse_args()
    result = [measure(path) for path in args.snapshots]
    text = json.dumps(result, indent=2)
    if args.output:
        args.output.write_text(text+'\n', encoding='utf8')
    print(text)
