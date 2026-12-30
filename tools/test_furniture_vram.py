"""Execute the real furniture VRAM planner against fragmented regions."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'tools'),str(root.parent/'arm-test-deps')]
import build_rom as build
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB
from unicorn.arm_const import *
out=root/'build/furniture-vram-test';out.mkdir(parents=True,exist_ok=True)
unit=out/'test.c'
unit.write_text(r'''#include "ftr_shared.h"
static void *init(u32 *k){unsigned i;for(i=0;i<5;i++)k[i]=0;return k;}
static void alloc(u32 *k,int tex,int tex4,int pal){
 unsigned i,b=0,best=0;
 if(pal && *VRAM_PAL_END_ADDR-*VRAM_PAL_CUR_ADDR>=(unsigned)pal){k[3]=1;*VRAM_PAL_CUR_ADDR+=pal;}
 for(i=0;i<4;i++){unsigned f=VRAM_TEX_HI_ADDR[i]-VRAM_TEX_LO_ADDR[i];if(f>best){best=f;b=i;}}
 if(tex && best>=(unsigned)tex){k[1]=0x10000+(VRAM_TEX_LO_ADDR[b]>>3);VRAM_TEX_LO_ADDR[b]+=tex;}
}
#undef FN_VRAM_SLOT_INIT
#undef FN_VRAM_SLOT_ALLOC
#define FN_VRAM_SLOT_INIT init
#define FN_VRAM_SLOT_ALLOC alloc
#define ACWW_EU_FEATURES 1
int public_camp_needs_vram(void){return 3;}
#include "ftr_textures.c"
#include "heap/ftr_load.c"
u32 g_ftr_perf[4];
static OutdoorFtrCache cache;
unsigned check(unsigned mode){
 unsigned i,total=0,claimed=0;unsigned char *p=(unsigned char *)&cache;
 for(i=0;i<sizeof(cache);i++)p[i]=0;
 for(i=0;i<4;i++){VRAM_TEX_LO_ADDR[i]=0;VRAM_TEX_HI_ADDR[i]=i==2?11408:i==3?17808:0;}
 if(mode==1)VRAM_TEX_HI_ADDR[3]=4096;
 *VRAM_PAL_CUR_ADDR=0;*VRAM_PAL_END_ADDR=0x4000;
 hx_claim_vram(&cache);
 for(i=0;i<4;i++)total+=VRAM_TEX_HI_ADDR[i]-VRAM_TEX_LO_ADDR[i];
 for(i=0;i<NUM_ARENAS;i++)claimed+=cache.arena_size[i];
 return (total<<16)|claimed;
}
''',encoding='utf8')
build.compile_c_source(unit,out/'test.o',include_dir=root/'src')
blob,syms,_=build.link_elf_object(out/'test.o',0x02200000)
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x02000000,0x400000);u.mem_write(0x02200000,blob)
def call(name,*args):
 for reg,value in zip((UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2),args):u.reg_write(reg,value)
 u.reg_write(UC_ARM_REG_SP,0x23f0000);u.reg_write(UC_ARM_REG_LR,0x23ff001)
 u.emu_start(syms[name]|1,0x23ff000,count=100000)
 assert u.reg_read(UC_ARM_REG_PC)==0x23ff000
 return u.reg_read(UC_ARM_REG_R0)
r=call('check',0);free,claimed=r>>16,r&65535
assert claimed>0 and free>=0x200+3*0x1800,(free,claimed)
r=call('check',1);assert r&65535==0 and r>>16==11408+4096
for model in range(0x6e9):
 for arc in (0,1):
  call('format_ftr_path',0x2370000,model,arc)
  actual=bytes(u.mem_read(0x2370000,32)).split(b'\0')[0].decode()
  expected=f"/ftr/{model>>8}/{(model>>4)&15}/{model:04x}."+('arc' if arc else 'nsbtx')
  assert actual==expected,(actual,expected)
print('PASS fragmented Saturday VRAM admits furniture while preserving one shared reserve; real shortages refuse safely; all 3,538 model paths unchanged.')
