# Memory budget investigation (2026-11-27)

## Scope and reproducibility

Measurements use private EUR emulator copies with the original 0x13000 permanent
code reservation, not the unfinished Verdina build or the user's console save.
Run `tools/measure_snapshot_memory.py` on 4 MiB EUR RAM snapshots. The tool reads
validated EXP-heap free lists and the native VRAM allocation bounds without
executing ROM code, mutating the save, or adding runtime instrumentation.
Root-heap figures must not be presented as the total free RAM of the game:
several native child heaps have their own reserved, partly unused memory.

## Measured reference scene

| Quantity | Bytes |
| --- | ---: |
| Root heap address | 0x022B29D0 |
| Root heap span | 1,361,400 |
| Root total free / largest free block | 24,116 / 24,116 |
| Free texture regions | 0 / 0 / 12,944 / 20,880 |
| Free palette region | 15,408 |
| Loaded shared crop file | 6,488 |
| Furniture cache structure (ARM compiler) | 5,640 |
| Required spare RAM after creating that cache | 20,480 |
| Minimum to create furniture cache, excluding allocator overhead | 26,120 |

The reference scene cannot create the cache with its current safety guard:
26,120 > 24,116. Leaves can therefore indicate a refused allocation, without a
leak or missing furniture asset. The low-RAM eviction fix helps an existing
cache reclaim eligible models; it does not solve failure to create that cache.
Do not simply lower the safety threshold: model loading temporarily needs both
texture and geometry files and must leave room for native scene transitions.

## Controlled crop rendering check

The crop atlas was already resident in the reference snapshot. A single crop,
then seven clear tiles populated with crops and cleared again across three
cycles, left root free RAM and the VRAM bounds unchanged (24,116 bytes root
free). Tests changed only a private emulator's RAM grid; they did not execute
normal planting or its inventory-close path. Snapshot filenames containing
`nine-crops` are legacy probe names; seven eligible empty cells were used.

This supports shared rendering without per-plant allocations, but does NOT
reproduce or rule out the reported first-plant/inventory-close console freeze.
Inventory-opening attempts were not visually confirmed and are not counted as
inventory lifecycle tests. A save-menu attempt also did not visibly complete;
only private copied saves were involved, never the user's original save.

## Implemented optimization and validation

- Restored the permanent code reservation to 0x13000 in EUR and USA Rev 1.
- Moved pure texture, crop-state, order and calendar-date helpers into spare ITCM.
- Excluded disabled ambassador calendar rendering and removed the hidden Nook
  trial-seed handler; the real merchant retains the shared order logic.
- Cache now holds 12 distinct models, using 2,856 instead of 5,640 bytes.
  It saves 2,784 RAM bytes and reserves 1,536 fewer palette bytes. This is a
  model-cache limit, not a limit on placed furniture. Original RAM guard remains.
- EUR code: 9,048 ITCM bytes (168 spare), 77,788 permanent bytes including
  veneers (36 spare). USA: 9,048 ITCM bytes, 77,752 permanent bytes before
  regional patching. Build guards reject overflow instead of expanding RAM.
- New EUR native boot reached scene 0 with a valid player. The reference now
  creates a cache and loads furniture model 0x008E with zero cache load errors.
  Its 19,728 remaining root bytes reflect that successful additional allocation.
- Native heap replay: 19,728 free before cleanup, 26,216 after crop cleanup,
  31,644 after furniture/cache cleanup; repeated crop cleanup is idempotent.
  The replay skips scheduler mutex helpers and the original scene-teardown
  callback, but runs the real heap free implementation. It is not a console test.
- Automated crop, seed-order, palette and furniture low-RAM tests pass.

## Source lifetime audit and remaining work

The crop teardown cancels a pending texture request before releasing its file.
The mesh file remains resident during normal field rendering, as its model
pointers reference it. Moving files or changing heap ownership without auditing
those pointers would be unsafe.

The current Verdina work also enlarged the code reservation to 0x13900. Earlier
controlled native tests found town loading failed with that reservation and
worked again at 0x13000 using identical resources. That enlarged reservation was reverted by this optimization; both builds now
fit the original budget. The NPC visual/conversation hardware checks remain pending.

Next validation must measure a real inventory transition and normal seed
planting, from first model load through closing the menu, including a console
retest. Also measure peak geometry/texture file allocations before changing
furniture cache sizing or its heap. No claim of a console freeze fix is made.

## Equipped seeds (2026-11-27)

Seed tools reuse the native held-tool buffer and a 3,604-byte packet model,
constructed from the base tool during the ROM build. Brush/hammer meshes retain
their own loading path. Four transient crop appearance entries live in ITCM;
there is no per-plant allocation or save expansion.

Unreleased outdoor sitting/lamp interactions and disabled ambassador calendar
navigation are excluded at compile time while their source remains available.
This recovers code space for seed equipment without enlarging the original
0x13000 main-arena reservation. This change does not establish that the reported
3DS planting freeze has been reproduced or fixed.

Linked ARM tests cover real seed IDs/counts, pocket swaps, exact-tile requests,
rejected grants and growth scale timing. Snapshot replay also runs the native
ordinal lookup, ordinal-to-item conversion and held-item setter in both regions;
request submission, model construction and body refresh are stubbed for that
isolated check. Native console rendering and the complete gesture remain manual
validation items.


## Updated visitor and full heap measurements (2026-11-28)

See [RAM_BREAKDOWN.md](RAM_BREAKDOWN.md) for the current reservation layout, all validated EXP heaps, per-system allocations and the Verdina scene-heap fix. Earlier figures above describe their original snapshots and are not totals for the current scene.
