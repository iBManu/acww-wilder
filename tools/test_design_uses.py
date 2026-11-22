"""Exercise the linked ARM references independently for every extra slot."""
import test_design_pages as t
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import *
u,put,get,call,s=t.u,t.put,t.get,t.call,t.symbols
record, image, model, output=0x02320000,0x02323000,0x02324000,0x02325000
resident=0
seen=[]
texkey=0

def native(uc,addr,size,ctx):
    global texkey
    a,b,c,d=[uc.reg_read(r) for r in t.registers]
    result=None
    if addr==0x02098BC4: result=resident
    elif addr==0x02097858: result=record
    elif addr==0x0203C7BC:
        seen.append(bytes(u.mem_read(b,0x228)) if b else None)
        result=1
    elif addr==0x0203C828:
        seen.append(('native',get(b,2)))
        result=1
    elif addr==0x02237600:
        put(a,get(b,2))
        result=1
    elif addr==0x02297104: result=b
    elif addr in (0x02237590,0x02237500,0x02237548,0x022374B8):
        seen.append(('native-furniture',addr,b))
        result=1
    elif addr==0x02034474:
        put(a,0x1188+(b&7),2)
        result=0
    elif addr==0x02296154: result=0x12a8 if b==0 else 0x1429 if b==1 else 0x13a0
    elif addr==0x02296D20:
        seen.append(('wear',b))
        result=0
    elif addr==0x022974D4:
        seen.append(('error',b))
        result=0
    if result is not None:
        uc.reg_write(UC_ARM_REG_R0,result)
        uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))

u.hook_add(UC_HOOK_CODE,native,begin=0x02000000,end=0x0229F99F)
before=bytes(u.mem_read(record,0x1148))
for resident in range(4):
    print('Checking resident',resident,flush=True)
    for kind,code in enumerate((0x12a8,0x1429,0x13a0)):
        for design in range(8,32):
            assert call('dp_use_select',record,kind,design)==1
            put(output,code,2)
            assert call('hook_dp_cloth',model,output,record)==1
            assert seen[-1][0]==design, (resident,kind,design,seen[-1][:1])
            put(s['s_du_usage_ready'],0)
            assert call('hook_dp_cloth',model,output,record)==1
            assert seen[-1][0]==design
        assert call('dp_use_select',record,kind,0)==1
        call('hook_dp_cloth',model,output,record)
        assert seen[-1]==('native',code)
    for design in range(8,32):
        assert call('dp_use_select',record,3,design)==1
        put(s['s_du_usage_ready'],0)
        assert call('dp_brush_code',record)==0xe00+design-8

assert before==bytes(u.mem_read(record,0x1148)), 'The live drawings were overwritten'
for design in range(8,32):
    call('hook_dp_surface_code',output,design)
    assert get(output,2)==0x1600+design-8
    for kind,name in enumerate(('shirt','hat','umbrella','easel')):
        assert call('hook_dp_place_'+name,output,design,0)==1
        assert get(output,2)==0x4c00+(kind*24+design-8)*4
for code in range(0xe00,0xe18):
    assert call('hook_dp_is_ground',code)==1
    put(output,code,2)
    assert call('hook_dp_receive',output)==1
    assert get(call('dp_ground_view',output),2)==0xa7
assert call('hook_dp_is_ground',0xe18)==0
assert call('hook_dp_is_ground',0x1518)==0

# An interrupted selector commit keeps the previous equipped reference.
resident=0
assert call('dp_use_select',record,0,12)==1
t.fail_write=True
assert call('dp_use_select',record,0,31)==0
t.fail_write=False
put(s['s_du_usage_ready'],0)
put(output,0x12a8,2)
call('hook_dp_cloth',model,output,record)
assert seen[-1][0]==12

print('PASS: every extra slot, all four residents, clothes/hat/umbrella/brush, restart, surfaces, four furniture forms, pickup classification and failed writes; first eight unchanged.')

# Exercise the actual linked alias used by ClothSlots_Load. Calling only
# hook_dp_cloth directly missed this production route in the first tests.
u.mem_write(0x0203c77c,(t.build/'extracted/arm9/arm9.bin').read_bytes()[0x3c77c:0x3c784])
assert get(0x0203c780,4)==s['hook_dp_cloth']|1
assert call('dp_use_select',record,0,31)==1
put(output,0x12a8,2)
s['test_cloth_alias']=0x0203c77c
assert call('test_cloth_alias',model,output,record)==1
assert seen[-1][0]==31

# This range check is inserted inside a native function, with live caller-
# saved registers. Preserve both the code (also used by later branches) and
# matrix arguments, including when the code is not a design.
overlay=(t.build/'extracted/arm9_overlays/ov003.bin').read_bytes()
base=0x02207f60
u.mem_write(0x022211c6,overlay[0x022211c6-base:0x022211d0-base])
assert bytes(u.mem_read(0x022211c6,2))==bytes.fromhex('1db4')
for code in (0xa7,0xc6,0xe00,0xe17,0xd4,0xffff):
 for marked in (0,1):
  expected=(code,marked or 0xa7<=code<=0xc6 or 0xe00<=code<=0xe17,0x12345678,0xabcdef01)
  for reg,val in zip(t.registers,(code,marked,expected[2],expected[3])):u.reg_write(reg,val)
  u.reg_write(UC_ARM_REG_SP,0x023f0000)
  u.emu_start(0x022211c7,0x022211d0,count=10000)
  assert tuple(u.reg_read(reg) for reg in t.registers)==expected
  assert u.reg_read(UC_ARM_REG_SP)==0x023f0000
print('PASS: real cloth-slot alias and in-place ground guard preserve native draw arguments.')

# A previously bound ground material must replace its VRAM address, not OR
# two addresses, and restore both words before the next stock path draws.
process,mdl,tex,entry=0x02338000,0x02336000,0x02334000,0x02333000
mat=mdl+0x60
old_param,old_palette=0x2d23aaaa,0x1234
put(mdl+8,0x40)
put(mdl+0x44+6,8,2)
put(mdl+0x50,0x20)
put(mat+0x14,old_param)
put(mat+0x1c,old_palette,2)
put(process+0x3068+0x5c,mdl)
put(tex+0x0e,0x3c,2);put(tex+0x34,0x60,2)
put(tex+0x3c+6,8,2);put(tex+0x60+6,8,2)
put(tex+0x48,0x2d200000);put(tex+0x6c,2,2)
put(tex+8,0x80);put(tex+0x2c,0x100)
put(s['s_du_textures'],entry)
draws=[]
def draw_native(uc,addr,size,ctx):
    result=None
    if addr==0x0203c78c: result=tex
    elif addr==0x022213ac:
        assert get(uc.reg_read(UC_ARM_REG_R1),2)==0xa7
        assert get(mat+0x14,4)==(old_param&0xc00f0000)|0x2d200080
        assert get(mat+0x1c,2)==0x81
        draws.append(1);result=process+0x3068
    if result is not None:
        uc.reg_write(UC_ARM_REG_R0,result)
        uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
h=u.hook_add(UC_HOOK_CODE,draw_native,begin=0x02000000,end=0x0229f99f)
put(output,0xe00,2)
assert call('hook_dp_ground_draw',process,output,0,0)==process+0x3068
assert draws and get(mat+0x14,4)==old_param and get(mat+0x1c,2)==old_palette
u.hook_del(h);put(s['s_du_textures'],0)
print('PASS: independent ground texture and palette binding; original material restored.')

# One brush stroke emits the refill sound once, through the native actor
# emitter. It must not start a map event in place of playing a sound.
actor,cell=0x02331000,0x02330f00
sounds=[];events=[]
put(0x021c7ba4,0x02330000)
put(record+0x220a,0x1596,2)
assert call('dp_use_select',record,3,31)==1
put(actor+0x7d0,0x4272,2);put(actor+0x700,0x51);put(actor+0x2d4,5<<12)
put(cell,0xfff1,2)
def brush_native(uc,addr,size,ctx):
    a,b,c,d=[uc.reg_read(r) for r in t.registers]
    result=None
    if addr==0x02095550:result=actor
    elif addr==0x020b55bc:result=0
    elif addr==0x0204ef38:put(a,10);put(b,10);result=0
    elif addr==0x0204ed00:result=cell
    elif addr==0x0204e9b4:result=0
    elif addr==0x0204547c:result=0xffffffff
    elif addr==0x02030fd4:result=1
    elif addr==0x02220304:put(cell,c,2);result=0
    elif addr==0x0200edb0:sounds.append((a,b));result=1
    elif addr==0x0221d458:events.append(1);result=0
    elif addr in (0x0200ecf0,0x0204eeb4,0x0209067c,0x020109e8):result=0
    if result is not None:
        uc.reg_write(UC_ARM_REG_R0,result)
        uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
h=u.hook_add(UC_HOOK_CODE,brush_native,begin=0x02000000,end=0x0229f99f)
call('hook_brush_stroke',actor)
assert get(cell,2)==0xe17
call('hook_brush_stroke',actor)
assert sounds==[(actor,0x841)] and not events
u.hook_del(h)
print('PASS: brush paints once and plays the native refill sound once without map events.')

# The stock CopySlot shortcut incorrectly combined the three design ranges
# with AND, skipping a new drawing when its native proxy ID was unchanged.
arm9=(t.build/'extracted/arm9/arm9.bin').read_bytes()
u.mem_write(0x0205cb2c,arm9[0x5cb2c:0x5cc28])
s['test_cloth_copy']=0x0205cb2c
source,target,slot=0x0232a000,0x0232b000,0x0232c000
put(slot,2)
copies=[]
cloth_code=0x12a8
def copy_native(uc,addr,size,ctx):
    a,b,c,d=[uc.reg_read(r) for r in t.registers]
    result=None
    if addr==0x0205ce54:put(a,cloth_code,2);result=0
    elif addr==0x0205ce64:result=source if b==1 else target
    elif addr==0x0203c784:result=0x2c4
    elif addr==0x0211942c:
        u.mem_write(b,bytes(u.mem_read(a,c)));copies.append(c);result=0
    elif addr==0x0205ce48:result=0
    if result is not None:
        uc.reg_write(UC_ARM_REG_R0,result)
        uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
h=u.hook_add(UC_HOOK_CODE,copy_native,begin=0x02000000,end=0x0229f99f)
for cloth_code in (0x12a8,0x12af,0x1429,0x1430,0x13a0,0x13a7):
    u.mem_write(source,bytes([cloth_code&255])*0x2c4)
    u.mem_write(target,b'\0'*0x2c4)
    call('test_cloth_copy',slot,1)
    assert bytes(u.mem_read(source,0x2c4))==bytes(u.mem_read(target,0x2c4))
assert len(copies)==6
u.hook_del(h)
print('PASS: changing between designs sharing a clothing proxy always refreshes the destination slot.')
