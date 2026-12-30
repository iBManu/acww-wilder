"""Exercise the compiled USA storage code with the same EU transfer regressions."""
import json
import re
import struct
from pathlib import Path

root = Path(__file__).resolve().parent.parent
report = json.loads((root/'build/runtime-map-us1.json').read_text())
layout = json.loads((root/'build/us1-port-compile/layout.json').read_text())
table = {0x02000000: 0x02000000}
for entries in report['sources'].values():
    for address, record in entries.items():
        a, b = int(address,16), int(record['target'],16)
        if a < 0x02203D20:
            assert a not in table or table[a] == b, 'Conflicting native address'
            table[a] = b
table[0x0229F9A0] = layout['heap_base']
source = (root/'tools/test_home_storage.py').read_text()
source = source.replace('elif addr==0x02098bc4:answer=0',
                        'elif addr==0x02098bc4:answer=resident')
source = source.replace('if fail:answer=1',
                        'if fail is True or (type(fail) is int and writes==fail):answer=1')
source = source.replace("root/'build/heap.map'", "root/'build/us1-port-compile/heap.map'")
source = source.replace("root/'build/extracted/arm9/hx_autoload.bin'", "root/'build/us1-port-compile/heap.bin'")
native = set()
def translate(match):
    address = int(match.group(),16)
    if address in table:
        native.add(table[address])
        return hex(table[address])
    if address < 0x02203D20:
        raise AssertionError(f'Unmapped native address {address:#x}')
    return match.group()
source = re.sub(r'0x0[12][0-9a-fA-F]{6}\b', translate, source)
hook = "\n".join(f'u.hook_add(UC_HOOK_CODE,native,begin={a},end={a})' for a in sorted(native))
hook += "\nfor a in [s['home_storage_meta'],s['home_storage_slot']]:\n u.hook_add(UC_HOOK_CODE,native,begin=a,end=a)"
source = source.replace('u.hook_add(UC_HOOK_CODE,native)',hook)
g = dict(__file__=str(root/'tools/test_home_storage.py'), __name__='usa_storage_harness', resident=0)
exec(compile(source, g['__file__'], 'exec'),g)
u, call, put, get = (g[k] for k in ('u','call','put','get'))
cache,item = g['cache'],g['item']
u.mem_write(cache,struct.pack('<2000H',*([0xFFF1]*2000)))
expected=[]
for stage,capacity in enumerate([100,200,400,800,1200,1600,2000,2000]):
    for i in range(len(expected),capacity):
        code=[0x1518,0x1519,0x11A8,0x1431,0x12B0,0x12E8,0x450C,0x45DB][i%8]
        put(item,code,2)
        assert call('home_storage_deposit',item,stage)==1 and get(item,2)==0xFFF1
        expected.append(code)
    put(item,0x1518,2)
    assert call('home_storage_deposit',item,stage)==0 and get(item,2)==0x1518
    image=struct.pack('<2000H',*(expected+[0xFFF1]*(2000-len(expected))))
    assert bytes(u.mem_read(cache,4000))==image
    slot=3+stage%3
    assert call('home_storage_snapshot',slot)==1
    g['slot']=slot
    call('home_storage_reset')
    u.mem_write(cache,b'\xa5'*4000)
    assert call('home_storage_open')==1
    assert bytes(u.mem_read(cache,4000))==image
for i, code in enumerate(expected):
    put(item,0xFFF1,2)
    assert call('home_storage_withdraw',i,item)==1 and get(item,2)==code
assert bytes(u.mem_read(cache,4000))==struct.pack('<2000H',*([0xFFF1]*2000))
print('PASS USA ARM: all house capacities, full rejection, snapshot reload and exact retrieval of 2,000 items.')
print('Native APIs are mocked; native save integration and gameplay are not covered.')

# Four owners share each copy-on-write archive. Every upgrade/save by one owner
# must carry the other three inventories forward, including slots beyond 100.
call('home_storage_reset')
g['card'][:] = b'\xff'*len(g['card'])
u.mem_write(g['meta'],bytes(32))
u.mem_write(g['legacy'],b'\xf1\xff'*90)
g['slot']=-1
inventories=[[] for _ in range(4)]
capacities=[100,200,400,800,1200,1600,2000,2000]
for stage,capacity in enumerate(capacities):
    for player in range(4):
        call('home_storage_reset')
        g['resident']=player
        g['rec']=0x02300000+player*0x3000
        u.mem_write(g['rec'],bytes([player+1])*20)
        assert call('home_storage_open')==1
        expected=inventories[player]
        before=struct.pack('<2000H',*(expected+[0xFFF1]*(2000-len(expected))))
        assert bytes(u.mem_read(cache,4000))==before,(stage,player,'reload')
        for i in range(len(expected),capacity):
            code=[0x1518,0x11A8,0x1431,0x12B0,0x12E8,0x450C,0x45DB][(i+player)%7]
            put(item,code,2)
            assert call('home_storage_deposit',item,stage)==1
            expected.append(code)
        put(item,0x1519,2)
        assert call('home_storage_deposit',item,stage)==0 and get(item,2)==0x1519
        # Changing the active owner without a reload must not expose this cache.
        image=bytes(u.mem_read(cache,4000))
        g['resident']=(player+1)%4
        assert call('home_storage_open')==0
        assert bytes(u.mem_read(cache,4000))==image
        g['resident']=player
        target=3+(g['slot']-2)%3 if g['slot']>=3 else 3
        assert call('home_storage_snapshot',target)==1
        g['slot']=target
        for owner,items in enumerate(inventories):
            if not items:
                continue
            address=0x40000+(target-3)*0x5000+0x800+owner*4000
            data=struct.pack('<2000H',*(items+[0xFFF1]*(2000-len(items))))
            assert bytes(g['card'][address:address+4000])==data,(stage,player,owner,'copy')

# A failed next snapshot must leave the currently committed four-owner image
# intact. Reload each owner from that committed image and retrieve its last item.
committed=g['slot']
start=0x40000+(committed-3)*0x5000
prior=bytes(g['card'][start:start+0x5000])
# Four 4,000-byte inventories are written in 16 chunks each. Interrupt every
# possible write, not only the first one; the uncommitted target may be partial.
for interruption in range(1,65):
    g['writes']=0
    g['fail']=interruption
    assert call('home_storage_snapshot',3+(committed-2)%3)==0,interruption
    assert g['writes']==interruption
    assert bytes(g['card'][start:start+0x5000])==prior,interruption
g['fail']=False
for player in range(4):
    call('home_storage_reset')
    g['resident']=player
    g['rec']=0x02300000+player*0x3000
    u.mem_write(cache,b'\xa5'*4000)
    assert call('home_storage_open')==1
    expected=struct.pack('<2000H',*inventories[player])
    assert bytes(u.mem_read(cache,4000))==expected
    put(item,0xFFF1,2)
    assert call('home_storage_withdraw',1999,item)==1
    assert get(item,2)==inventories[player][1999]
print('PASS USA ARM: four distinct residents, every house capacity, 32 rotating snapshots, 8,000 exact items, owner-switch guard and committed-copy preservation at all 64 interrupted writes.')
