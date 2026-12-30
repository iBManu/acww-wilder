"""Run USA Rev 1 regressions and record results; hardware checks remain manual."""
import concurrent.futures
import hashlib
import json
import os
import subprocess
import sys
import time
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def main():
    import regions
    from features import CROPS_ENABLED
    tests = [[name] for name in (
        'test_port_runtime_map.py',
        'test_region_storage.py', 'test_region_save_callback.py',
        'test_region_wardrobe_focus.py', 'test_region_museum_batch.py',
        'test_region_museum_assess.py', 'test_region_design_pages.py',
        'test_region_design_uses.py', 'test_region_barriers.py',
        'test_region_attic.py', 'test_region_projects.py',
        'test_expand_home_save.py', 'test_repair_missing_home_archive.py')]
    tests += [['test_outdoor_sounds.py'],['test_outdoor_interactions.py','--region','us1'],
              ['test_seed_visitor.py','--region','us1'],
              ['test_crop_presentation.py','--region','us1'],
              ['test_crops.py','--region','us1'],
              ['test_seed_tools.py','--region','us1'],
              ['test_glowing_spot.py','--region','us1'],
              ['test_ordinances.py','--region','us1'],
              ['test_wardrobe_draft.py','--region','us1'],
              ['test_regional_overlays.py','--eu-extracted',str(regions.REGIONS['eu']['vanilla']),
               '--us1-extracted',str(regions.REGIONS['us1']['vanilla'])],
              ['test_archive_failure_cache.py','--region','us1'],
              ['test_region_resources.py','--eu-extracted',str(regions.REGIONS['eu']['vanilla']),
               '--us1-extracted',str(regions.REGIONS['us1']['vanilla'])]]
    if not CROPS_ENABLED:
        dormant_tests={'test_seed_visitor.py','test_crop_presentation.py','test_crops.py','test_seed_tools.py'}
        tests=[test for test in tests if test[0] not in dormant_tests]
        tests.append(['test_crops_disabled.py','--region','us1'])
    logs = ROOT/'build/us1-validation'
    logs.mkdir(parents=True,exist_ok=True)
    env = os.environ.copy()
    # Optional local test dependencies; installed packages work without this dir.
    deps = ROOT.parent/'arm-test-deps'
    if deps.is_dir():
        env['PYTHONPATH'] = str(deps)+os.pathsep+env.get('PYTHONPATH','')
    def run(args):
        start = time.monotonic()
        result = subprocess.run([sys.executable,str(ROOT/'tools'/args[0]),*args[1:]],
                                cwd=ROOT,env=env,capture_output=True,text=True,
                                encoding='utf-8',errors='replace')
        (logs/(args[0]+'.log')).write_text(result.stdout+result.stderr,encoding='utf-8')
        record = dict(test=args[0],passed=result.returncode==0,
                      seconds=round(time.monotonic()-start,2))
        print(('PASS ' if record['passed'] else 'FAIL ')+args[0],flush=True)
        return record
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(run,tests))
    rom = ROOT/'build/us1-port/wilder-world-us1-experimental.nds'
    data = rom.read_bytes()
    report = dict(region='us1',base_crc32='7E62F586',
                  target_crc32=f'{zlib.crc32(data):08X}',
                  target_sha256=hashlib.sha256(data).hexdigest(),
                  all_passed=all(t['passed'] for t in results),tests=results,
                  scope='Automated regressions; native emulator results are documented separately. Hardware not tested.')
    (logs/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    if not report['all_passed']:
        raise SystemExit('USA validation failed; see build/us1-validation/*.log')
    print(f"PASS all {len(tests)} USA regression groups; ROM {report['target_crc32']}")

if __name__ == '__main__':
    main()
