# Animal Crossing: Wilder World — Local builds and manual releases

Build the European ROM and BPS on your own computer, then upload the patch manually to GitHub Releases. There are no GitHub Actions workflows and no runner is required. Tags do not trigger builds or publication.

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

Wilder World currently supports the European version (ADMP), not USA. Existing saves need the documented 512 KiB conversion. See the main README for player setup.
