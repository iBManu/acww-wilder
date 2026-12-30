# Animal Crossing: Wilder World — Local builds and manual releases

Build the ROM and BPS on your own computer, then upload the patch manually to GitHub Releases. There are no GitHub Actions workflows and no runner is required. Tags do not trigger builds or publication.

## Local prerequisites

Use Windows, Python 3.12 with Pillow, `dsd.exe`, a licensed Metrowerks DS compiler and your own clean European Wild World dump. Keep proprietary files outside the repository.

| Environment variable | Local input |
|---|---|
| `ACWW_CLEAN_ROM` | Clean EU ADMP ROM, CRC32 `C677970C` |
| `ACWW_VANILLA_EXTRACTED` | Matching extraction containing `config.yaml` |
| `ACWW_DSD_EXE` | Path to `dsd.exe` |
| `ACWW_MWCCARM_EXE` | Path to `mwccarm.exe` |

Alternatively, configure the untracked `tools/acww_config.local.json`. The compiler expects `Path(mwccarm).parents[2] / 'license.dat'`. Do not set `ACWW_NO_FILES=1` for a release build.

## Build and generate the patch

Run from the repository root, replacing the example version with your release version:

```sh
python tools/build_rom.py --release --region eu
python tools/make_patch.py v0.2.0 --region eu
```

The local ROM is `build/acww_plus_release.nds`. The patch is `build/release/acww_plus_v0.2.0.bps`; that directory also contains `hashes.txt` and player instructions. Internal filenames retain the inherited build naming.

Patch generation reapplies the BPS and checks that it reconstructs the built ROM byte-for-byte. This does not replace gameplay and save/reload checks.

## Publish manually

1. Test the build and preserve a backup of your save.
2. Open the repository's **Releases**, choose **Draft a new release**, and select or create the intended version tag.
3. Title the release **Animal Crossing: Wilder World v0.2.0**, or your chosen version.
4. Attach the BPS for this version, its `hashes.txt`, player instructions, `LICENSE` and `NOTICE.md`. Include `tools/expand_home_save.py` when distributing the expanded-save build.
5. Review the compatibility and save instructions, then publish the release.

Attach only the files for the intended version: `build/release/` can also contain older patches. Do not upload the ROM, extracted game resources, compiler or licence.

## USA Rev 1 alpha

The expanded USA port uses a separate builder. Do not use the legacy
`build_rom.py --region us1` / `make_patch.py --region us1` route for Wilder World;
that older route builds the base QoL feature set.

Configure `US1_ROM` (clean ADME Rev 1, CRC32 `7E62F586`) and
`US1_VANILLA_EXTRACTED` in the local config, alongside the EUR extraction used
for address matching and the compiler/dsd paths. Python test dependencies include
Pillow, Unicorn and Capstone. Then run:

```sh
python tools/port_runtime_map.py us1 --output build/runtime-map-us1.json
python tools/build_region_port.py --region us1 --map build/runtime-map-us1.json --experimental
python tools/validate_usa_port.py
python tools/package_usa_port.py --version alpha-2026-11-26 --output ../release-usa-rev1
```

The local ROM stays in `build/us1-port/wilder-world-us1-experimental.nds`.
The packager requires all automated regressions to pass for that exact ROM,
verifies that the BPS reconstructs it byte for byte, and creates a ZIP beside
the chosen output folder. The folder/ZIP contain the BPS, hashes, validation
report, instructions, save converter, MIT licence and legal notice; no ROM or
save is included. Upload the ZIP manually after reviewing the alpha testing
limitations in its instructions. The original USA revision is not covered.

Both expanded regions require 512 KiB saves. Expansion does not convert saves
between regions. See the main README for player setup.
