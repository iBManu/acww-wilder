"""Redirect storage catalog calls, leaving Nook's original catalog behavior intact."""
import struct,re
def patch_catalog(root,blob,symbols,encode,port=None):
 if port is not None:
  from regional_catalog_patch import patch_catalog_port
  return patch_catalog_port(root,blob,symbols,encode,port)
 p=root/'arm9_overlays/ov142.bin';d=bytearray(p.read_bytes());assert len(d)==12416
 # Relocate past the inventory parent's icon overlay, like the chest.
 old,delta=0x02295B20,0x2D00;end=old+len(d)+224
 for off in range(0,len(d)-3,2):
  hi,lo=struct.unpack_from('<HH',d,off)
  if hi&0xF800!=0xF000 or lo&0xF800 not in (0xF800,0xE800):continue
  value=((hi&2047)<<11)|(lo&2047);signed=value-(1<<22) if value&(1<<21) else value
  pc=old+off+4
  if lo&0xF800==0xE800:pc&=~3
  target=pc+signed*2
  if not old<=target<end:
   value=(value-delta//2)&((1<<22)-1)
   struct.pack_into('<HH',d,off,0xF000|(value>>11),(lo&0xF800)|(value&2047))
 for off in range(0,len(d)-3,4):
  value=struct.unpack_from('<I',d,off)[0]
  if old<=value<end:struct.pack_into('<I',d,off,value+delta)
 arm=root/'arm9/arm9.bin';a=bytearray(arm.read_bytes());at=0xE2C38
 assert struct.unpack_from('<I',a,at)[0]==0x02298888
 struct.pack_into('<I',a,at,0x02298888+delta);arm.write_bytes(a)
 targets={0x0229AD18:'hook_storage_catalog_setup',0x022998DC:'hook_storage_catalog_item',
 0x02299378:'hook_storage_catalog_pick',0x02299F98:'hook_storage_catalog_counts',0x0229A3EC:'hook_storage_catalog_order',
 0x02299F0C:'hook_storage_catalog_message',0x022958A4:'hook_storage_catalog_parent',
 0x0229581C:'hook_storage_catalog_closed',0x02299E18:'hook_storage_catalog_category',0x02062808:'hook_storage_catalog_name'}
 counts={n:0 for n in targets.values()}
 for off in range(0,0x2CFC,2):
  a,b=struct.unpack_from('<HH',d,off)
  if a&0xF800!=0xF000 or b&0xF800!=0xF800:continue
  disp=((a&0x7FF)<<12)|((b&0x7FF)<<1)
  if disp&0x400000:disp-=0x800000
  address=0x02298820+off;target=address+4+disp
  if target in targets:
   name=targets[target];d[off:off+4]=encode(address,symbols[name]);counts[name]+=1
 assert all(counts.values()),counts
 # Only the catalog's category icon calls are filtered in wardrobe mode.
 for address in (0x0229B33E,0x0229B35C):
  off=address-0x02298820;d[off:off+4]=encode(address,symbols['hook_storage_catalog_tab_draw'])
 # Keep the native cart artwork for both storage and wardrobe actions.
 off=0x0229B38C-0x02298820;d[off:off+4]=encode(0x0229B38C,symbols["hook_storage_catalog_cart"])
 # Draw through the native catalog vtable, preserving normal Nook rendering.
 assert struct.unpack_from('<I',d,0x2EAC)[0]==0x0229B221
 struct.pack_into('<I',d,0x2EAC,symbols['hook_storage_catalog_draw']|1)
 p.write_bytes(d+bytes(224)+blob)
 table=root/'arm9_overlays/overlays.yaml';s=table.read_text()
 s,n=re.subn(r'(  - id: 142\n    base_address: 36264736\n    code_size: )12416(\n    bss_size: )224',lambda m:m[1]+str(len(d)+224+len(blob))+m[2]+'0',s)
 assert n==1
 match=re.search(r'(?m)^  - id: 142\n(?:(?!  - id:).|\n)*',s);block=match[0]
 for key in ('base_address','ctor_start','ctor_end'):
  block=re.sub(r'('+key+r': )(\d+)',lambda m:m[1]+str(int(m[2])+delta),block)
 table.write_text(s[:match.start()]+block+s[match.end():])
 print('      Native storage catalog hooks:',counts)

 # A wardrobe's native group 9 request loads the catalog's group 0x23 instead.
 for path in [root/'arm9/arm9.bin']+list((root/'arm9_overlays').glob('ov*.bin')):
  if path.name=='arm9.bin':base=0x02000000
  else:
   oid=int(path.stem[2:]);text=table.read_text();m=re.search(r'  - id: '+str(oid)+r'\n    base_address: (\d+)',text)
   if not m:continue
   base=int(m[1])
  raw=bytearray(path.read_bytes());changed=False
  # Only native regions, never payload code that intentionally calls the original.
  bound=0x30000 if path.name=='arm9.bin' else (12416 if oid==142 else (0x2A40 if oid==102 else len(raw)))
  if path.name=='arm9.bin':bound=len(raw)
  for off in range(0,min(bound,len(raw))-3,2):
   hi,lo=struct.unpack_from('<HH',raw,off)
   if hi&0xF800!=0xF000 or lo&0xF800!=0xF800:continue
   disp=((hi&2047)<<12)|((lo&2047)<<1)
   if disp&0x400000:disp-=0x800000
   address=base+off
   if address+4+disp==0x0206F3E0:
    raw[off:off+4]=encode(address,symbols['hook_home_menu_request']);changed=True
  if changed:path.write_bytes(raw)
