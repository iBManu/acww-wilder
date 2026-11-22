"""Regression: disabled ambassadors must not intercept Other services / Back."""
import test_storage_tabs as t
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import *
import bmg_tool
said=[]
talk,clerk,choices=0x02380000,0x02382000,0x02384000
picked=2
def native(uc,a,size,ctx):
 result=None
 if a==0x02015b30:result=choices
 elif a==0x020aa930:result=picked
 elif a==0x02067d60:said.append(t.get(uc.reg_read(UC_ARM_REG_R1),1));result=0
 if result is not None:
  uc.reg_write(UC_ARM_REG_R0,result);uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
t.u.hook_add(UC_HOOK_CODE,native)
t.put(talk+0xac,clerk);t.put(clerk+0x804,0);t.put(talk+0x1e,0xa1,1)
for who in (0,1):
 t.put(clerk+0x804,who);t.call('hook_public_hall_answer',talk,0);assert said[-1]==52
for lang in ('ENG','FRN','GER','ITA','SPN'):
 for who in ('ypelican_','opelican_'):
  b=bmg_tool.Bmg(t.root/f'build/extracted/files/script/{lang}/message/sp/npc/{who}.bmg')
  assert '{2:5:193534}' in b.text(161)
  assert len(b.text(161).split(r"\n"))>=4
print('PASS both clerks: Other services / Back returns to native civic menu; donation and move answers retained in all languages.')
