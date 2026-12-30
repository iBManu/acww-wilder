"""Package the validated Wilder World USA Rev 1 alpha; never distribute a ROM."""
import argparse
import hashlib
import json
import re
import shutil
import struct
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version',required=True)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,79}',args.version):
        parser.error('Invalid version; use letters, digits, dots, underscores or hyphens.')
    import regions
    from make_patch import make_bps, apply_bps
    source = regions.REGIONS['us1']['clean_rom'].read_bytes()
    target = (ROOT/'build/us1-port/wilder-world-us1-experimental.nds').read_bytes()
    if zlib.crc32(source)!=0x7E62F586:
        raise SystemExit('Expected clean USA Rev 1, CRC32 7E62F586.')
    if target[12:16]!=b'ADME' or target[30]!=1:
        raise SystemExit('The target is not USA Rev 1.')
    report = json.loads((ROOT/'build/us1-validation/report.json').read_text(encoding='utf-8'))
    digest = hashlib.sha256(target).hexdigest()
    if not report['all_passed'] or report['target_sha256']!=digest:
        raise SystemExit('Run tools/validate_usa_port.py successfully against this ROM first.')
    if args.output.exists():
        raise SystemExit('Output already exists; choose a new release folder.')
    print('Creating and verifying USA Rev 1 BPS...',flush=True)
    patch = make_bps(source,target)
    if apply_bps(source,patch)!=target or zlib.crc32(patch[:-4])!=struct.unpack_from('<I',patch,len(patch)-4)[0]:
        raise SystemExit('BPS reconstruction/checksum verification failed.')
    args.output.mkdir(parents=True)
    stem = f'wilder-world-{args.version}-usa-rev1'
    (args.output/(stem+'.bps')).write_bytes(patch)
    for filename in ('LICENSE','NOTICE.md'):
        shutil.copyfile(ROOT/filename,args.output/filename)
    shutil.copyfile(ROOT/'docs/release/README_USA_REV1.md',args.output/'README.txt')
    shutil.copyfile(ROOT/'tools/expand_home_save.py',args.output/'expand_home_save.py')
    shutil.copyfile(ROOT/'build/us1-validation/report.json',args.output/'validation.json')
    manifest = dict(project='Animal Crossing: Wilder World',version=args.version,
                    region='USA Rev 1',release_status='alpha',
                    source_crc32=f'{zlib.crc32(source):08X}',
                    target_crc32=f'{zlib.crc32(target):08X}',
                    target_sha256=digest,save_bytes=0x80000,
                    bps_reconstruction_verified=True,hardware_tested=False,
                    files={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in args.output.iterdir()})
    (args.output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    lines = [f"Clean USA Rev 1 ROM CRC32: {manifest['source_crc32']}",
             f"Patched ROM CRC32: {manifest['target_crc32']}",
             f"Patched ROM SHA256: {digest}",'', 'SHA256 (release files):']
    lines += [f'{value}  {name}' for name,value in manifest['files'].items()]
    (args.output/'hashes.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    archive = args.output.parent/(stem+'.zip')
    if archive.exists():
        raise SystemExit('ZIP already exists; release files were left in the output folder.')
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as out:
        for path in sorted(args.output.iterdir()):
            if path.suffix.lower() in ('.nds','.sav','.dsv','.bin','.dll','.exe'):
                raise SystemExit('Refusing to package private game/tool data.')
            out.write(path,path.name)
    print(f'Package: {archive}\nFiles: {args.output}\nROM stays private in build/us1-port.',flush=True)

if __name__ == '__main__':
    main()
