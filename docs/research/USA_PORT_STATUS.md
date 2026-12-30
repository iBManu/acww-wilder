# USA Rev 1 port — development status

The expanded USA Rev 1 alpha port is packaged locally. It has the same enabled
feature set as EUR. Publication remains manual; no GitHub release is created by
the build tools. Native hardware has not been tested here.
The clean USA Rev 1 input is ADME revision 1, CRC32 `7E62F586`.
USA revision 0 needs its own address mapping and patch; it is not covered here.

## Implemented development tools

- Full Wilder patch-site remapping, with expected native bytes checked before patching.
- Contextual source mapping, including overlapping field/room overlays and relocated menus.
- Complete source compilation and memory-budget checks, with source hashes preventing stale mappings.
- Regional calendar/catalog relocation and native resource-table widths.
- English dialogue overrides inherited from the European text catalogue.
- An explicitly experimental local ROM builder, separate from the normal release build.

## Verified

- All contextual runtime addresses resolve; no unresolved entries remain in the current map.
- Core, heap, storage UI and catalogue extensions compile and link within their budgets.
- European and USA menu relocation preserves external calls and internal pointers.
- Compiled USA storage passes the transfer, capacity, wardrobe and snapshot regression harness.
  Native game APIs are mocked in this harness; this does not certify native save compatibility.
- Regenerated European resources match the known-good European build byte for byte.
- USA resources use the native 28-byte furniture records and 2-byte item-name prefix;
  all 96 additional pattern furniture records are checked.
- A fresh USA game reaches town creation, the town-hall introduction and the outdoor field in DeSmuME.
- The native inventory opens, including the pattern screen and the added calendar page;
  the calendar displays English weekday/month/event text with a Monday-first week.
- Entering the starter house works. The home-only storage tab opens its native catalog
  layout and displays the initial `0/100` capacity. The native card object reports
  `0x80000` bytes.
- DeSmuME initially retained a 256 KiB backup despite the game's expanded card object.
  A first save did not finish. Converting that private fixture to 512 KiB made DeSmuME
  identify a 4 Mbit backup; a cold boot then recovered the created town and resident.
  Do not use a retained 2 Mbit emulator backup for extended storage tests.
- With the converted 512 KiB fixture, native **Save and end** reaches its final
  farewell message. A subsequent cold process boot recovers the resident outside
  the house. This validates the ordinary save cycle, not yet stored-item persistence.
- Five debug-seeded objects can be deposited through the native pocket menus and
  the catalog displays `5/100`. Testing persistence exposed a misidentified save
  callback table entry: `0x020E257C` belonged to a different activity. The native
  town writer is referenced at `0x020E258C`. Wilder pointer remapping now verifies
  callback target identity; `test_region_save_callback.py` covers this regression.
- After the callback correction, a clean process boot, native deposits and **Save
  and end** write all five exact object IDs at snapshot `0x40800`; both native town
  copies reference extension slot 3. Another cold process boot and opening storage
  recover those five IDs plus all 1,995 empty slots exactly. No emulator state is
  used for this final save/reload regression. Tested ROM CRC32: `11741914`.
- Native catalog withdrawal moves the wardrobe from storage to an empty pocket
  exactly once (`5/100` to `4/100`). Placing and interacting with that wardrobe
  opens the new catalog wardrobe with its empty studio and full-body character
  preview; the stored shirt is listed in the clothing category.
- Trying the stored work uniform changes the preview while retaining the original
  resident shirt until confirmation. The draft shirt remains visible across category
  changes and a virtual shoe preview. Leaving without confirmation restores the
  original shirt and leaves storage untouched. A separate simple confirmation
  changes the native worn-shirt field from `0x11AC` to `0x11A8`, removes `0x11A8`
  from storage and stores `0x11AC` exactly once.
- Confirmation exposed a second catalog issue: clearing the selected row without
  clearing its cart/focus state can prevent leaving the wardrobe. Confirmation now
  restores the native unselected state. `test_region_wardrobe_focus.py` executes
  the compiled ARM confirmation for successful and rejected exchanges. Both pass.
  The rebuilt candidate including this fix has CRC32 `86DC9EDD`.
- On that rebuilt candidate, native confirmation resets the row to `0xFFFF`,
  clears the cart flags and restores focus 6. The native Quit button then returns
  to the inventory and closing it restores the room. **Save and end** reaches the
  farewell message. A new emulator process recovers the confirmed `0x11A8` shirt;
  both native town copies contain it, and the current storage snapshot contains
  the previous `0x11AC` shirt exactly once, with `0x11A8` removed.
- `test_region_design_pages.py` runs the existing design-shop regression against
  the linked USA ARM payload: four pages, arrows/touch/release, names, all 24
  extra slots and failed-write preservation pass. `test_region_design_uses.py`
  checks all four resident references for clothing, hats, umbrellas and brush,
  surface/furniture IDs, pickup classification and brush sound emission. Native
  menu, texture, card and field APIs are mocked. Additional native/visual checks
  are recorded below; this harness alone does not validate rendering.
- Expanded USA design regression now also executes the patched cloth-slot
  alias, the inserted native field range check and the patched native CopySlot
  routine from the built binaries. All six clothing proxy endpoints refresh
  their destination. Ground texture/palette binding restores the original
  material afterwards. Resource/field API dependencies are still mocked; these
  checks do not certify the visual result on the GPU.
- Candidate `E409FEB0` includes the failed-archive read cache correction shared
  with EUR. `test_archive_failure_cache.py --region us1` verifies one read on
  missing/corrupt data, write protection, and retries after town reload/identity
  changes. Storage and native-ledger donation regressions still pass.
- On that candidate, a cold emulator boot reaches the existing town and opens
  the native design tab. Touching the next-page arrow displays the extra page
  without a crash. The session finishes with the native save farewell.
- A separate private 512 KiB fixture contains a distinctive checkerboard in
  design slot 8 (first slot of the second page), leaving the eight stock drawings
  unchanged. Native drag-to-shirt equips and renders that checkerboard. Native
  drag-to-brush equips the virtual tool; a stroke renders the same pattern on the
  tile ahead, and another stroke erases it. Painting again, saving normally and
  starting a new emulator process restores both the shirt and visible ground
  pattern. Both town copies retain one `0x0E00` ground token with valid checksums;
  the design index retains independent shirt/brush selectors of 8. This verifies
  one representative extra design, not every slot/use combination on hardware.
- Native drag-to-wall switches the brush to a hammer using that extra design.
  Placement renders the checkerboard wall, and placing an adjacent segment
  extends the visible connected wall. `test_region_barriers.py` additionally
  executes the USA ARM code against the native USA path model: all 336 references,
  16 connection masks, orientation-independent removal, 512-piece limit, protected
  terrain, geometry winding/shading/buffer bounds and cache reuse pass. Its
  field/allocation APIs are mocked; it does not measure hardware performance.
- `test_region_museum_batch.py` executes the compiled USA batch-donation hook
  together with the native USA museum ledger and donation callback. Duplicate
  fossil rotations, previously donated fossils, genuine/forged paintings,
  fish/insect duplicates and cancellation preserve/refuse the expected objects.
  Pocket/menu/dialogue/calendar APIs are simulated; native UI checks are recorded
  separately below.
- The first native test stopped after confirming the name. Its taxi callback was mapped
  to overlapping field-overlay data rather than overlay 51. The corrected mapping is
  covered by a regression and native testing now reaches the generated town.

- `test_region_attic.py` executes the USA attic placement hooks and patched native
  wardrobe gate. All 30 usable tiles, fixed-bed exclusion, ownership checks and
  both candidate attic models pass, including 68 carpets, original/extra designs
  and exact restoration of native floor UVs. Owner/scene/render dependencies are
  simulated; this is supplemented by the native check below.
- Native candidate `E409FEB0`, using a separate private save, places a wardrobe
  in the attic and applies a carpet and wallpaper. Opening that wardrobe reaches
  the catalogue-based clothing studio successfully. After a normal save and a
  fresh emulator process, all three decorations render correctly in the attic.
  Both native town copies have valid checksums, decoration bytes `A6 01 01` and
  an ATF7 archive containing the placed wardrobe. The fixture's house stage was
  set to 1 for this test (storage displays 4/200); this does not validate the
  natural house-upgrade event or all wardrobe interactions in the attic.

- Native public-works check on `E409FEB0`: the civic-counter menu opens the
  bridge/demolition dialogue, accepts a bridge request and fades to the plaza
  with the clerk and player already present. Talking to the clerk opens the
  preview/cancel/keep-looking choices. Cancel shows the acknowledgement, fades
  back to the civic counter and gives the follow-up dialogue; leaving the hall
  afterwards restores the outdoor player normally. This does not yet certify
  the walking trail, blocked entrances/save, bridge preview, funding or completion.
- Native museum check on the same candidate uses the actual drag-and-drop tray.
  Offering amber `450C`, its duplicate variant `450D`, a second fossil `4510`,
  bitterling `12E8` and butterfly `12B0` accepts four unique exhibits and preserves
  `450D` in its original pocket. Offering that variant again produces the native
  already-donated refusal without removing it. Assessing two `1549` fossils in one
  tray returns identified `45D4` and `4548`, with the collective dialogue and no
  automatic donation. Normal Save and end reaches the farewell; both town copies
  preserve those exact pockets and the changed native museum ledger, with valid
  checksums. A fresh emulator process restores the exact pockets and native museum
  ledger again. Item seeding and travel positioning use only a private debug fixture;
  menu interactions, donation, assessment and saving run through native game UI.

- `test_region_projects.py` executes the linked USA bridge/project ARM core
  without mocked game APIs. All 33 terrain variants pass partial contributions,
  insufficient-funds refusal, capped final payment, atomic final-payment rejection
  when a dropped object blocks the footprint, next-day completion, vegetation
  clearing, free demolition and the minimum of two bridges. No terrain changes
  occur during partial funding, and rejected payments preserve the wallet and
  project. This does not exercise the native gyroid payment UI or field preview.

- Expanded native bridge check on `E409FEB0`: the clerk follows a normal walking
  route from the hall through the town to a valid riverbank. Start does not open
  Save while searching. The bridge preview fades in, hides the player/clerk and
  renders the native bridge. Accepting reserves the site and displays the work
  fencing/gyroid. The native mortgage amount screen opens from that gyroid.
- With a debug-seeded 50,000-Bell wallet, entering 234 and confirming deducts
  exactly 234, records that contribution and reports 39,766 remaining. The native
  house record is byte-identical before/after payment. Both saved town copies
  have valid checksums and retain the exact wallet/funding state; a cold emulator
  process restores it. Cancelling the payment screen changes neither balance.
  Paying the remaining 39,766 through the same UI leaves 10,000 Bells, marks
  funding complete and schedules the bridge for the next town day. The terrain
  remains unchanged before completion.
- Using Reset clock on the native startup phone advances the private fixture
  from November 23 to November 24, 2026. Normal town loading replaces acre model
  `6A` with `6B`, clears the work order and removes the active funding area. The
  bridge renders on the field, its native icon appears immediately in the map,
  and the player crosses from the north bank over its collision surface to the
  south bank (position 55.51, 59.33). A normal final save preserves model `6B`,
  the cleared order/funding and 10,000-Bell wallet in both valid town copies.
  No raw patch to the work deadline or terrain
  is used for this completion check. This validates one diagonal bridge site;
  visual/native checks of other orientations remain outstanding.
- Native demolition on the same USA build is also checked with Phyllis. The
  preview removes the bridge and hides the characters; rejecting it preserves
  the bridge, wallet and search state. Accepting schedules a free demolition
  while retaining the bridge for the current day. After a normal save and cold
  process, advancing November 24 to 25 through the startup phone removes the
  bridge, restores river model `6A`, clears the order and removes its map icon.
  The wallet remains 10,000 Bells. With two bridges left, the native clerk
  refuses another demolition with the minimum-two dialogue. The hall entrance
  also refuses entry while the clerk is escorting the player. This covers one
  building entrance and one bridge orientation, not every placement case.
  Private RAM positioning and a preview checkpoint were used to reach the site
  and test both decisions; completion used the normal clock/load flow.
- The bridge-core regression additionally revalidates the two-bridge minimum at
  completion: if the count has fallen, it preserves the pending order, terrain
  and wallet rather than removing another bridge.
- The bridge-core regression also checks the 6 a.m. town-day boundary and
  month/year/leap-day transitions against Python's calendar dates.

- Native USA gyroid cancellation also returns the exact 234-Bell contribution
  (49,766 to 50,000), clears the funding state and removes the fenced work site.
  A private checkpoint with a debug-set 99,999-Bell wallet instead refuses the
  refund with the wallet-full message and preserves both the contribution and
  active project. These branches use the native dialogue choices; no refund
  function or funding state is invoked/patched directly.

- Fixed the single-assessment stall reproduced on `E409FEB0`: the batch tray
  now identifies in place and shows native named reply `1B`, rather than entering
  the vanilla picker's hand-off sequence. On candidate `123E326A`, a cold process
  with an ordinary save enters the museum and opens the tray normally. Selecting
  just pocket 5 identifies `1549` as `4564` (apato torso), displays its correct name
  and returns to the normal conversation. Pocket 6 remains an unidentified
  fossil; all other items and the native museum ledger remain unchanged.
  `test_region_museum_assess.py` executes the compiled USA empty/single/multiple
  branches with mocked pocket/dialogue/identification APIs, checking exact slots,
  native named reply selection and absence of the old hand-off call. Native
  identification/name rendering is checked separately by the emulator run.
- Native assessment-tray cancellation with a raw fossil actually selected
  restores all pocket items/flags exactly and leaves the museum ledger unchanged.
  This was compared against a RAM snapshot from before selection. Empty-tray
  cancellation also preserves those records.

- Expanded `test_region_storage.py` on the compiled USA candidate to four
  distinct resident identities. Each progresses through all eight house-stage
  capacities, retaining exact item codes across 32 rotating archive snapshots.
  The final four inventories contain 8,000 items in total; each owner's last
  slot remains recoverable after cache reset and reload. Switching owners
  without the required reload is refused without exposing or changing the
  current owner's cache.
- The same regression interrupts each of the 64 writes in a four-resident
  snapshot. Every interrupted operation reports failure and leaves the currently
  committed archive byte-identical; all four residents subsequently reload
  their exact inventories from it. These checks execute linked ARM storage
  code, with resident lookup, heap and card APIs simulated. They do not replace
  natural house-upgrade or multi-resident gameplay tests on the native save
  process. The save-callback identity and failed-archive-read caching checks also
  pass on the current candidate.

## Additional beta coverage

- Broaden native designs/barriers tests beyond the representative slot-8 case;
  broaden bridge orientations, other blocked-building entrances, work-site
  cancellation/refunds and attic phone restoration.
- Broaden native museum cases to mixed genuine/forged donations and further single-fossil replies.
  Mixed painting handling passes the ARM/native-ledger regression; the final
  emulator attempt was cancelled and is not counted as a completed donation test.
- Broaden native save tests to multiple residents, house upgrades and other extension data.
- Test actual consoles/loaders. The alpha instructions explicitly distinguish
  emulated checks from untested hardware and extended playthroughs.

## Packaged candidate

- Version: `alpha-2026-11-26`, USA Rev 1 only.
- Clean ROM CRC32 `7E62F586`; tested target CRC32 `123E326A`.
- Target SHA256 `7bb767af08d204c74b4b15c408a9398ef65d5d1f9ba1eb31c35cddd11bb95db6`.
- `validate_usa_port.py`: all 16 regression groups pass on that exact target.
- `package_usa_port.py`: BPS reapplied and reconstructed target compared byte
  for byte; patch CRC checked. Public ZIP contains no ROM or save.
- The internal builder retains its `--experimental` flag and experimental ROM
  filename to make the alpha status explicit. Public compatibility instructions
  cover EUR and USA Rev 1, not the original USA revision.

All ROMs, extracted assets, emulator state and test saves stay outside tracked source files.

## Reproduce locally

Configure the existing private `tools/acww_config.local.json` (ignored by Git), or its
equivalent `ACWW_*` environment variables, with `VANILLA_EXTRACTED` (EUR),
`US1_VANILLA_EXTRACTED`, `US1_ROM`, `MWCCARM_EXE` and `DSD_EXE`.
Both extractions must come from the corresponding clean inputs. No game data is
included with the source.

```text
python tools/remap_region.py us1 --wilder --patches-only
python tools/port_runtime_map.py us1 --output build/runtime-map-us1.json
python tools/test_port_runtime_map.py
python tools/build_region_port.py --region us1 --map build/runtime-map-us1.json --experimental
```

The builder recompiles the translated sources, verifies their hashes against the
runtime map and writes only to `build/us1-port`. Regenerate the runtime map after
changing C sources. Generated address candidates and compilation success alone do
not establish gameplay compatibility.
