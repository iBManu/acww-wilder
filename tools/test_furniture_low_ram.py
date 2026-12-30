"""Execute the ARM furniture loader under low RAM, with mocked allocation/card IO."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'tools'),str(root.parent/'arm-test-deps')]
import build_rom as build
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB
from unicorn.arm_const import *
out=root/'build/furniture-ram-test';out.mkdir(parents=True,exist_ok=True)
unit=out/'test.c'
unit.write_text('''#include "ftr_shared.h"
static u32 available, frees, reads;
static u32 space(u32 h,int a){return available;}
static void release(u32 h,void *p){frees++;available+=0x3000;}
static void *load(const char *p,u32 h,int a,u32 *n){reads++;return 0;}
#undef FN_HEAP_ALLOCATABLE
#undef FN_HEAP_FREE
#undef FN_FS_LOAD_DECOMPRESS
#define FN_HEAP_ALLOCATABLE space
#define FN_HEAP_FREE release
#define FN_FS_LOAD_DECOMPRESS load
#include "ftr_textures.c"
#include "heap/ftr_load.c"
u32 g_ftr_perf[4];
static OutdoorFtrCache cache;
unsigned cache_bytes(void){return sizeof(OutdoorFtrCache);}
unsigned check(unsigned mode){
 unsigned i;unsigned char *p=(unsigned char *)&cache;
 for(i=0;i<sizeof(cache);i++)p[i]=0;
 for(i=0;i<MAX_FTR_SLOTS;i++)cache.slots[i].model_id=0xffff;
 available=mode==2 ? 0x6000 : 0x2000;frees=reads=0;
 cache.frame_seq=10;cache.slots[0].model_id=1;
 cache.slots[0].arc_buf=(void *)0x2340000;
 cache.slots[0].last_frame_seq=mode==1 ? 10 : 1;
 cache.slots[0].dist=1;
 hx_load_model(&cache,2,1,1);
 return frees|(reads<<8);
}
''',encoding='utf8')
build.compile_c_source(unit,out/'test.o',include_dir=root/'src')
blob,syms,_=build.link_elf_object(out/'test.o',0x02200000)
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x02000000,0x400000);u.mem_write(0x02200000,blob)
for mode,expected in ((0,0x101),(1,0),(2,0x100)):
 u.reg_write(UC_ARM_REG_R0,mode);u.reg_write(UC_ARM_REG_SP,0x23f0000);u.reg_write(UC_ARM_REG_LR,0x23ff001)
 u.emu_start(syms['check']|1,0x23ff000,count=100000)
 assert u.reg_read(UC_ARM_REG_PC)==0x23ff000
 assert u.reg_read(UC_ARM_REG_R0)==expected,(mode,hex(u.reg_read(UC_ARM_REG_R0)))
u.reg_write(UC_ARM_REG_SP,0x23f0000);u.reg_write(UC_ARM_REG_LR,0x23ff001)
u.emu_start(syms['cache_bytes']|1,0x23ff000,count=100000)
cache_bytes=u.reg_read(UC_ARM_REG_R0)
assert cache_bytes==2952,cache_bytes
assert cache_bytes+0x5000<24116,'Cache must fit the measured reference without lowering HEAP_MIN_FREE'
print('PASS: 2,952-byte cache fits reference root heap with original 20,480-byte safety guard.')
print('PASS: low RAM reclaims stale models; visible models are retained; sufficient RAM does not evict.')
