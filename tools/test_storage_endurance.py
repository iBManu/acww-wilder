"""EUR four-owner endurance replay using the shared storage regressions."""
from pathlib import Path
import struct,re
root=Path(__file__).resolve().parents[1]
source=(root/'tools/test_home_storage.py').read_text()
source=source.replace('elif addr==0x02098bc4:answer=0','elif addr==0x02098bc4:answer=resident')
source=source.replace('if fail:answer=1','if fail is True or (type(fail) is int and writes==fail):answer=1')
native_addresses=sorted({int(a,16) for a in re.findall(r'addr==(0x[0-9a-fA-F]+)',source)})
hooks='\n'.join(f'u.hook_add(UC_HOOK_CODE,native,begin={a},end={a})' for a in native_addresses)
hooks+="\nfor a in [s['home_storage_meta'],s['home_storage_slot']]:\n u.hook_add(UC_HOOK_CODE,native,begin=a,end=a)"
source=source.replace('u.hook_add(UC_HOOK_CODE,native)',hooks)
g=dict(__file__=str(root/'tools/test_home_storage.py'),__name__='eur_storage_harness',resident=0)
exec(compile(source,g['__file__'],'exec'),g)
u,call,put,get=(g[k] for k in ('u','call','put','get'))
cache,item=g['cache'],g['item']
# Execute exactly the same 2,000-item/four-resident/interrupted-write scenarios.
scenarios=(root/'tools/test_region_storage.py').read_text()
scenarios=scenarios[scenarios.index('u.mem_write(cache,struct.pack'):].replace('PASS USA ARM','PASS EUR ARM')
exec(compile(scenarios,str(root/'tools/test_region_storage.py'),'exec'),globals())

