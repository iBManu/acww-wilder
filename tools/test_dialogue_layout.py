"""Check the staged, localized game messages, including real newline bytes."""
import re, struct
from pathlib import Path
import bmg_tool
root=Path(__file__).resolve().parents[1]
for region,folder,langs in [('eu','build',('ENG','SPN','GER','FRN','ITA')),('us1','build/us1-port',('ENG',))]:
 files=root/folder/'extracted/files'
 attrs=bmg_tool.unwrap((files/'font/fontA_attr.bin').read_bytes())
 widths={chr(struct.unpack_from('<H',attrs,i)[0]):attrs[i+2]+1 for i in range(0,len(attrs),4)}
 checked=0
 for lang in langs:
  script=files/'script'/lang
  menu=bmg_tool.Bmg(script/'2d/2d_menu.bmg')
  assert menu.text(250)==dict(ENG='Place furniture',SPN='Colocar mueble',FRN='Installer',GER='Aufstellen',ITA='Posiziona')[lang]
  for file,ids in [('sp/npc/owl_',range(235,254)),('sp/etc/sequence1_',range(67,79)),('sp/etc/sequence3_',(52,53)),('sp/etc/sequence2_',range(160,191)),('obj/etc/error_',(32,33))]+[('sp/npc/'+who,[4,8,28,52,93,94,99,100,*range(160,170),*range(218,233)]) for who in ('ypelican_','opelican_')]:
   b=bmg_tool.Bmg(script/'message'/(file+'.bmg'))
   if file.endswith('owl_'):
    assert len(b.msgs)==254
    assert '14' in b.text(237) and '15' not in b.text(235)
   for i in ids:
    if i>=len(b.msgs):continue
    body=b.text(i).partition('{2:')[0]
    if not body:continue
    if 'pelican' in file and i<160 and '{2:7:3d49a1a001}' not in b.text(i):continue
    for page in body.split(r'{1:1}\n')[:-1]:assert page.count(r'\n')==2,(lang,file,i,page)
    for line in body.split(r'\n'):
     text=re.sub(r'\{[^}]*\}','',line.replace('{4:3}','W'*8).replace('{4:f}','40000'))
     assert sum(widths.get(c,8) for c in text)<=156,(region,lang,file,i,line)
    checked+=1
 print('PASS',region,checked,'localized dialogue entries, museum control IDs and placement labels')
