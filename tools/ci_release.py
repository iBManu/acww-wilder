"""Build and stage one region's patch; never stage a ROM or a save."""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def valid_version(value):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}", value):
        raise argparse.ArgumentTypeError("Use a version/tag of 1–80 letters, digits, dots, underscores or hyphens")
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--region", required=True, choices=("eu", "us", "us1"))
    parser.add_argument("--version", required=True, type=valid_version)
    parser.add_argument("--preflight-only", action="store_true")
    args = parser.parse_args()
    if os.environ.get("ACWW_NO_FILES") == "1":
        raise SystemExit("ACWW_NO_FILES=1 is incompatible with a complete release")
    import acww_config
    import regions
    info = regions.REGIONS[args.region]
    paths = {"base ROM": info["clean_rom"],
             "dsd": Path(acww_config.get("DSD_EXE")),
             "mwccarm": Path(acww_config.get("MWCCARM_EXE"))}
    paths["compiler licence"] = paths["mwccarm"].parents[2] / "license.dat"
    for label, path in paths.items():
        if not path.is_file():
            raise SystemExit(f"Missing {label}: configure tools/acww_config.local.json or ACWW_* on the runner")
    source = paths["base ROM"].read_bytes()
    if zlib.crc32(source) != info["clean_crc32"]:
        raise SystemExit(f"Wrong base ROM: expected CRC32 {info['clean_crc32']:08X}")
    # EU extraction must be supplied: its older extractor has no automatic EU fallback.
    if args.region == "eu" and not (info["vanilla"] / "config.yaml").is_file():
        raise SystemExit("Set ACWW_VANILLA_EXTRACTED to an EU extraction containing config.yaml")
    print(f"Preflight passed: {info['title']}")
    if args.preflight_only:
        return
    def run(*command):
        subprocess.run([sys.executable, *command], cwd=ROOT, check=True)
    run("tools/build_rom.py", "--release", "--region", args.region)
    if args.region == "eu":
        run("tools/test_rom_resources.py")
        run("tools/test_expand_home_save.py")
    # make_patch applies its BPS and compares the reconstructed ROM byte-for-byte.
    run("tools/make_patch.py", args.version, "--region", args.region)
    suffix = info["suffix"]
    readme = "README.md" if args.region == "eu" else f"README{suffix.upper()}.md"
    output = ROOT / "build" / "release"
    stage = ROOT / "build" / "ci-release" / args.region / args.version
    if stage.exists():
        raise SystemExit("Release staging directory already exists; use a clean checkout")
    stage.mkdir(parents=True)
    names = (f"acww_plus_{args.version}{suffix}.bps", f"hashes{suffix}.txt", readme,
             "LICENSE", "NOTICE.md")
    for name in names:
        shutil.copyfile(output / name, stage / name)
    if args.region == "eu":
        shutil.copyfile(ROOT / "tools/expand_home_save.py", stage / "expand_home_save.py")
    manifest = {"region": args.region, "version": args.version,
                "base_crc32": f"{info['clean_crc32']:08X}",
                "feature_set": "expanded-eu" if args.region == "eu" else "base-qol-us",
                "sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in stage.iterdir()}}
    (stage / f"manifest_{args.region}.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Patch and public metadata staged in {stage}")


if __name__ == "__main__":
    main()
