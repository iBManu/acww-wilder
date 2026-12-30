# Animal Crossing: Wilder World — Local builds and manual releases

Build the games and the standalone HTML on your own computer. There are no GitHub Actions workflows and no runner is required. Tags do not trigger builds or publication.

## Local prerequisites

Use Windows, Python 3.12 with Pillow, `dsd.exe`, a licensed Metrowerks DS compiler and your own clean European Wild World dump. Keep proprietary files outside the repository.

| Environment variable | Local input |
|---|---|
| `ACWW_CLEAN_ROM` | Clean EU ADMP ROM, CRC32 `C677970C` |
| `ACWW_VANILLA_EXTRACTED` | Matching extraction containing `config.yaml` |
| `ACWW_DSD_EXE` | Path to `dsd.exe` |
| `ACWW_MWCCARM_EXE` | Path to `mwccarm.exe` |

Alternatively, configure the untracked `tools/acww_config.local.json`. The compiler expects `Path(mwccarm).parents[2] / 'license.dat'`. Do not set `ACWW_NO_FILES=1` for a release build.

## European build

```sh
python tools/build_rom.py --release --region eu
```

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
```

## Generate the offline patcher

Use Node.js 24 and Python 3.12 from the repository root. Replace the two clean input paths below with your own paths. Check the version in `docs/patcher/index.html` before bundling.

```sh
node tools/web_recipe.cjs "path/to/clean-eu.nds" build/acww_plus_release.nds eu
node tools/web_recipe.cjs "path/to/clean-us1.nds" build/us1-port/wilder-world-us1-experimental.nds us1
node tools/test_web_patcher.cjs "path/to/clean-eu.nds" "path/to/clean-us1.nds"
python tools/bundle_patcher.py ../Wilder-World-Patcher-v1.1.0.html
```

The developer tool compares each local build against its matching input. It decodes compressed resources before looking for reusable bytes, records references to the player's data and rebuilds the compression layout in the browser. The generated eu.js and us1.js contain a compressed list of instructions and changes for each region. They are required by the static site. The builder checks the two town hall models, scans literal runs for 16-byte matches to the input and decoded resources, then reconstructs and compares the complete output before writing each recipe. This scan does not establish licensing rights or detect all possible transformed content.

## Publish manually

1. Test the standalone HTML offline with both games, check the downloaded hashes and test a backup save. Confirm the ROMs also work in game.
2. Review and commit the source and both generated recipes together. Keep local ROMs, saves, extracted resources, compilers and old BPS files out of Git and Releases.
3. Zip only the generated HTML and attach the ZIP to the intended release tag after review. The file embeds the licence and notice. No service, database, dependency installation or network connection is needed by players.
4. In **Settings → Pages**, choose **Deploy from a branch**, select **main** and **/docs**, then click **Save**. With GitHub Pages configured to serve `main /docs`, the patcher lives at `/acww-wilder/patcher/`. The rest of docs would also be public. The hosted page downloads its static files before selection. No ROM or save data is sent to a server.

Legacy BPS generation and package scripts are for local testing only. Do not attach their builds to this release.
