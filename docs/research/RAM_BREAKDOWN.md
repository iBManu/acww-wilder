# RAM breakdown — EUR, 2026-11-28

Measured with the current build and private DeSmuME scene snapshots (`verdina-final-loaded`). These are scene measurements, not a worst-case hardware guarantee. KiB means 1,024 bytes. No user save was modified.

## Main RAM address layout

These reservations partition the 4 MiB address space. They are not all live allocated resources.

| Region | Bytes | KiB | Meaning |
| --- | ---: | ---: | --- |
| Native ARM9 image | 950,656 | 928.38 | Resident native code and read-only tables |
| Native additional autoload image | 358,688 | 350.28 | Resident native SDK/code/data image |
| Native BSS | 803,456 | 784.63 | Native globals, town/player state and engine state; a reservation, not an allocation counter |
| Overlay window | 638,080 | 623.13 | Reused by field, houses and menus; all overlays are not resident together |
| Mod permanent reservation | 77,824 | 76.00 | Current image 77,816 bytes, including code, constants, static state, export table and veneers |
| Root heap region including wrapper | 1,361,504 | 1,329.59 | Parent of several native child heaps; do not add the child reservations again |
| Top-of-RAM SDK/shared area | 4,096 | 4.00 | Outside the root heap region |

The mod additionally occupies 9,284 bytes of ITCM, which is separate from this 4 MiB table. The permanent reservation has 8 bytes spare; ITCM has 188 bytes spare. Code space and general allocation space are different limits.

## Actual heap use in the captured outdoor scene

The root heap has 21,244 free bytes (20.75 KiB). The native general scene child heap has 275,948 free bytes (269.48 KiB) after loading Verdina. All validated EXP heaps together contain 386,068 free bytes (377.02 KiB). Their free lists are disjoint; their reservations overlap, so adding their reserved sizes would double count memory.

The native field overlay also contains an EXP heap outside the root heap. The table below lists every validated EXP heap in this snapshot. Native purposes have not all been reverse engineered; unknown pools are identified by address rather than assigned speculative names.

| Heap | Parent | Reserved payload bytes | Allocated payload bytes | Free payload bytes |
| --- | --- | ---: | ---: | ---: |
| `0x0223A274` | Outside another EXP heap | 136,088 | 129,136 | 3,736 |
| `0x022B29D0` | Outside another EXP heap | 1,361,400 | 1,338,348 | 21,244 |
| `0x022B2A48` | `0x022B29D0` | 81,884 | 71,956 | 8,904 |
| `0x022D6C10` | `0x022B29D0` | 307,220 | 31,128 | 275,948 |
| `0x02324CA0` | `0x022B29D0` | 6,164 | 1,188 | 4,816 |
| `0x0232652C` | `0x022B29D0` | 30,740 | 23,372 | 6,216 |
| `0x0232DDD0` | `0x022B29D0` | 176,148 | 156,408 | 17,932 |
| `0x0239DC90` | `0x022B29D0` | 12,996 | 3,228 | 9,736 |
| `0x023C3AF4` | `0x022B29D0` | 35,860 | 33,668 | 864 |
| `0x023CC780` | `0x022B29D0` | 12,836 | 12,720 | 4 |
| `0x023CFAD4` | `0x022B29D0` | 2,156 | 2,120 | 4 |
| `0x023D0588` | `0x022B29D0` | 35,860 | 0 | 35,844 |
| `0x023E5224` | `0x022B29D0` | 10,260 | 8,464 | 804 |
| `0x023E7AB0` | `0x022B29D0` | 20,724 | 20,576 | 4 |
| `0x023ECD0C` | `0x022B29D0` | 3,732 | 3,680 | 4 |
| `0x023EDC60` | `0x022B29D0` | 10,372 | 10,288 | 4 |
| `0x023F05DC` | `0x022B29D0` | 20,132 | 20,048 | 4 |

Allocated/free payload excludes each 16-byte block header. A parent's allocated count includes entire child reservations. This table does not identify every native allocation as audio, NPCs, terrain or UI; that requires allocation-site tracing.

## Mod systems

The following rows are subdivisions of the reservations above or conditional allocations, not another total to add to 4 MiB.

| System | RAM | Lifetime / accounting |
| --- | ---: | --- |
| Expanded storage items | 4,000 bytes | One active resident's 2,000 item IDs; all four inventories are not loaded simultaneously. Capacity upgrades do not enlarge this buffer. |
| Storage / wardrobe sorted list | 4,048 bytes | Static list shared by the catalog views; already in the permanent mod image. |
| Attic/public-project/ordinance metadata | 1,956 bytes | Shared static archive record, already in the permanent image. Not 1,956 bytes for each feature. |
| Calendar state, fonts and canvas | 21,484 bytes | Uses relocated menu-overlay storage; not a permanent root-heap allocation. |
| Extra-design menu | 2,164 bytes | Allocated while using its design-page menu. Designs are read from the save archive as needed. |
| Extra-design render cache | 764 bytes per live entry, up to 24 | Up to 18,336 payload bytes, plus allocator overhead; texture VRAM is separate. |
| Wall/fence/railing display-list buffer | 8,192 bytes | Shared rendering buffer when needed; no separate model allocation for every placed segment. |
| Outdoor furniture cache structure | 2,856 bytes | Conditional; geometry/texture files add variable memory per loaded model. Its 12 slots are a cache limit, not a placement limit. |
| Shared crop atlas/model | 6,488 bytes | Measured live allocation, shared by all visible crop plants. No model allocation per pumpkin plant. |
| Shared glowing spot atlas/model | 3,416 bytes | Measured live allocation. |
| Verdina model | 14,368 bytes | Scene child heap, Saturday visit only. |
| Verdina idle/walk/speech | 2,612 / 2,644 / 3,244 bytes | Scene child heap. |
| Verdina animation state | 68 bytes | Scene child heap. Visitor subtotal 22,936 bytes before the delivery resources below. |
| Verdina delivery animation / packet model / mesh state | 4,400 / 3,604 / 188 bytes | Same scene child heap. Total visitor payload 31,128 bytes; 31,256 with eight block headers. |
| Equipped seed packet | 3,604-byte native tool buffer | Reuses the native held-tool buffer; does not reserve an additional permanent model buffer. |
| Fruit/shell stacks and ordinances | Small static state/code | No item-model allocation per stored stack. Included in the permanent image. |

The 512 KiB save file is storage on the cartridge/SD, not 512 KiB of RAM. The 2,000-item storage contains IDs, not 2,000 fully loaded furniture models. Similarly, a ROM asset's size on disk is not automatically its live RAM cost.

## Fixes and validation

- Verdina now ticks through the local actor's regular draw callback, independent of brush/escort actions. Saturday eligibility remains 06:00 Saturday to 06:00 Sunday.
- Her assets use the existing scene child heap, guarded to leave at least 64 KiB before the bounded visitor resource load. Root-heap headroom is preserved. Assets are released before native field teardown; the owning heap is retained for cleanup.
- EUR native emulator: real Saturday eligibility at controlled Saturday noon, naturally selected spawn position, model visible and named conversation opened. The camera/player was moved near the visitor for inspection; the seed-debug flag was not used.
- Native allocator replay: scene heap free space recovers from 275,948 to 307,204 bytes after cleanup; repeated cleanup is safe.
- Inventory tab OAM templates use aligned 32-bit words. A 16-bit array could become halfword aligned when the binary layout changed, causing native ARM9 word loads to misread the icons. Reproduced the invisible icons, then confirmed their visibility with aligned templates.
- EUR and USA linked storage tests: all capacities, four residents, 8,000 exact item IDs, 32 rotating snapshots and every one of 64 interrupted writes. Low RAM, allocation failure, failed reads and hash corruption refuse access without deleting pocket items or overwriting committed data.
- USA Rev 1: all 23 regression groups passed, ROM CRC32 `A266898A`. Native visual checks above are EUR; physical hardware remains untested.

Reproduce with `tools/measure_runtime_memory.py` and a matching EUR 4 MiB `.ram` snapshot. The accompanying `.state` snapshots are private and are not distributed. Reports identify live addresses and should be regenerated whenever the scene or build changes.

The ITCM payload now starts at `0x01FFDB00`, reclaiming 256 bytes of previously unused padding. Both verified native images end at `0x01FFDAE0`; the build rejects overlap and leaves 32 bytes between native code and the payload. The main-RAM arena reservation remains unchanged.

## Outdoor rendering follow-up

Outdoor furniture cache/files and the shared barrier buffer now use the existing scene child heap instead of the small parent. Texture arenas preserve the visitor/project allowance once across the available regions, fixing zero-arena admission on the tested Saturday scene. See [OUTDOOR_RENDER_FIXES.md](OUTDOOR_RENDER_FIXES.md) for measurements, native allocator cleanup and remaining cache/hardware limits. Earlier tables describe their captured builds and do not imply a new permanent reservation.
