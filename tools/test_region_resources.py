"""Generate regional resources on disposable copies and verify table layouts."""
import argparse
import tempfile
import shutil
from pathlib import Path
import file_patches
from features import CROPS_ENABLED
import bmg_tool
from mod_text import apply
from region_resources import table_path, item_name_offset


def check(region,src,baseline=None):
    with tempfile.TemporaryDirectory() as tmp:
        dst=Path(tmp)/'files';shutil.copytree(src,dst)
        file_patches.LANGS=['ENG'] if region=='us1' else ['ENG','FRN','GER','ITA','SPN']
        files=[]
        for patch in file_patches.FILE_PATCHES+file_patches.EU_FILE_PATCHES:
            files.extend(p.as_posix() for p in patch(src,dst))
        catalog=Path(__file__).resolve().parent.parent/'translations/texts.csv'
        edits=apply(catalog,src,dst,files,region)
        languages=file_patches.LANGS
        for lang in languages:
            owl=Path('script')/lang/'message/sp/npc/owl_.bmg'
            museum=bmg_tool.Bmg(dst/owl)
            assert len(museum.msgs)==0xFE, "FE and FF must never resolve to dialogue"
            assert museum.msgs[0xF0][0]==museum.msgs[0x1B][0]
            assert museum.msgs[0xF0][1][4]==0xFF
            assert museum.msgs[0xEB][1][4]==0xFF
            for who in ('ypelican_','opelican_'):
                civic=bmg_tool.Bmg(dst/Path('script')/lang/'message/sp/npc'/(who+'.bmg'))
                assert len(civic.msgs)==0xE9
                assert '{2:5:a2a334}' in civic.text(0xA0)
                assert '{2:5:020134}' in civic.text(0xA8)
                assert '{2:6:1935da34}' in civic.text(0xA1)
                for picker in (0xDA,0xE7,0xE8):
                    assert ('{2:7:dbdde0e634}' if CROPS_ENABLED else '{2:7:dbdde0e434}') in civic.text(picker)
                    assert civic.text(picker).split('{2:')[1]==civic.text(0xDA).split('{2:')[1]
                assert '{2:3:34}' in civic.text(0xDF)
                assert ('{2:5:e2e434}' if CROPS_ENABLED else '{2:4:e434}') in civic.text(0xE6)
                assert '{4:3}' in civic.text(0xDA), 'ordinance introduction names the current town'
                for idx in (*range(160,170), 218):
                    for page in civic.text(idx).split('{2:')[0].split(r'{1:1}\n'):
                        assert len(page.split(r'\n'))<=3, (region,lang,who,idx,page)
                for idx in (0xDB,0xDC,0xDD,0xDE,0xE0,0xE1,0xE2,0xE3,0xE4,0xE5):
                    tag='e734' if idx in (0xDB,0xDD,0xE0,0xE2,0xE4) else 'e834'
                    assert '{2:4:'+tag+'}' in civic.text(idx)
                    assert all(len(page.split(r'\n'))<=3 for page in civic.text(idx).split('{2:')[0].split(r'{1:1}\n'))
            visitor=bmg_tool.Bmg(dst/f'script/{lang}/message/sp/etc/sequence2_.bmg')
            assert len(visitor.msgs)==0xC9
            assert '{2:5:000000}' in visitor.text(0xC0)
            assert '{2:5:000000}' in visitor.text(0xC8)
            assert '{2:4:0000}' in visitor.text(0xC1), 'choose seed type before quantity'
            assert len(visitor.text(0xC8).split('{7:b}')[0].split(r'\n'))<=15, 'keep cultivation explanation brief'
            for idx in (0xC0,0xC4,0xC5,0xC6,0xC7,0xC8):
                text=visitor.text(idx).split('{7:b}')[0]
                assert '{1:1}' not in text, 'pauses must not replace page line breaks'
                assert len(text.split(r'\n'))%3==0, 'native pages have three lines'
            rel=table_path(src,'ftr_info',lang,'dma.bin')
            old=(src/rel).read_bytes();new=(dst/rel).read_bytes();size=len(old)//0x800
            assert len(new)==len(old) and size==(28 if region=='us1' else 32)
            assert new[:0x700*size]==old[:0x700*size] and new[0x760*size:]==old[0x760*size:]
            for kind,template in enumerate([0x361,0x489,0x3A9,0x3C9]):
                for slot in range(24):
                    index=0x700+kind*24+slot
                    assert new[index*size:(index+1)*size]==old[template*size:(template+1)*size]
            rel=table_path(src,'item_info',lang,'dma.bin');new=(dst/rel).read_bytes()
            assert len(new)==0x6c0*20
            off=0x56E*20+item_name_offset(src)
            assert new[off:off+8]==b'2 apples' if lang=='ENG' else True
        if baseline:
            different=[name for name in set(files) if (dst/name).read_bytes()!=(baseline/name).read_bytes()]
            assert not different,different
        import struct
        for lang in languages:
            prices=(dst/table_path(src,'item_info',lang,'always.bin')).read_bytes()
            for n in range(1,10):
                assert struct.unpack_from('<H',prices,(0x669+n-1)*12)[0]==350*4*n
                assert struct.unpack_from('<H',prices,(0x660+n-1)*12)[0]==0
                assert prices[(0x660+n-1)*12+2:(0x660+n)*12]==prices[0x4fe*12+2:0x4ff*12], 'seeds retain the native flower-seed packet record'
        crop_model=(dst/'fg/crops.nsbmd').read_bytes()
        # 256 x 64 at 4 bpp plus the model, palette and Nitro headers.
        assert crop_model[:4]==b'BMD0' and 8192 <= len(crop_model) < 8192+3072
        print(f'PASS {region}: {len(set(files))} resources, {edits} CSV edits, native record widths and all 96 extra furniture records.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--eu-extracted',type=Path,required=True)
    parser.add_argument('--us1-extracted',type=Path,required=True)
    parser.add_argument('--eu-baseline',type=Path)
    args=parser.parse_args()
    check('us1',args.us1_extracted/'files')
    check('eu',args.eu_extracted/'files',args.eu_baseline)
