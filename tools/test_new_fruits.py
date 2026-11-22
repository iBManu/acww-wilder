import runpy
from pathlib import Path
ns=runpy.run_path(str(Path(__file__).resolve().parent/'test_shell_stacks.py'));call=ns['call'];get=ns['get'];kind=ns['kind']
for species,base in [(0,0x1598),(6,0x15ce)]:
 for n in range(1,10):
  item=call('fruit_item',species+5,n)
  assert item==base+n-1
  assert call('fruit_count',item,kind)==n and get(kind)==species+5
 assert call('exotic_ordinal',base)==species
print('PASS lemon and fig stack IDs, quantities, and single-fruit recognition; shell IDs unchanged.')
