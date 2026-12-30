# Town memory and save boundaries

The checks below cover EUR (ADMP) and USA Rev 1 (ADME). The Korean reference tree has different field widths. Its offsets must not be copied directly.

## Persistent data

Offsets below are hexadecimal, relative to the start of one town copy unless marked otherwise. End offsets are exclusive.

| Range | Owner | Constraint |
| --- | --- | --- |
| 0002–000C | Town ID and name | Exactly 10 bytes. At 000C the first resident's first drawing starts. |
| 000C–8A3C | Four players | Stride 228C. The owner key uses player-relative 2276–228A, ending before gender. |
| 8A3C–C23C | Eight villagers | Stride 700. |
| C354–E354 | Town grid | 4096 halfwords. Barriers and paths use item codes in this grid. |
| E558–FAE8 | Five house rooms | Each last byte at room +44F holds the archive slot or a checksum byte. Keep the flags at +44E intact. |
| FAF5–FAF8 | Attic surfaces | Three bytes after song bits and before house flags. |
| 14FCA–14FCC | Base skin tones | Four nibbles in the post office padding. |

The shoe and sock presets share player byte 1DD9. The brush uses bits 4–6 at player offset 1C6B. Preserve the other bits on every edit. Pocket items end at 1B40, followed by the wallet and the packed pocket flags at 1B44. A pocket index must be below 15 before any offset calculation or flag shift.

Older saves may use four drawing bytes in the previous checksum seed. Only the compatibility reader should use them. Do not write new town snapshots with that seed.

## Cartridge layout

| Absolute range | Use |
| --- | --- |
| 00000–2BFC0 | Two native town copies |
| 2C000–2D800 | Three legacy archive slots |
| 3AA10–3FFFC | Design bank with two 512-byte indices and copy-on-write records |
| 40000–4F000 | Three rotating 5000-byte extended snapshots |

Each extended snapshot has 7A4 bytes of metadata, four 4000-byte (decimal) inventories starting at 0800, and 1544 bytes (decimal) of glowing-tree data starting at 4680. Unlisted regions are **not** known free space. A loader that truncates the file at 256 KiB loses all three extended snapshots.

## Repeatable checks

Run `python tools/audit_town_memory.py --region eu PATH.ram` or use `--region us1` after generating the USA runtime map. Use private 4 MiB main RAM dumps from an offline town with a resident loaded. Keep dumps, ROMs and saves out of Git.

The checker verifies native accessor literals, player order arrays and owner boundaries, selected non-overlapping ranges, both root EXP heap lists, and VRAM allocator cursors. It rejects cyclic lists and out-of-range block sizes. The range list is a review baseline, not a discovery mechanism for unused space.

In DeSmuME on a test town per region, opening the extra design page consumed 2,180 bytes in the root allocator. Closing the inventory restored the original largest block. Five further open/close sequences ended with the same block counts and texture/palette cursors.

| Root allocator measurement in bytes | EUR | USA Rev 1 |
| --- | ---: | ---: |
| Outdoors before opening | 34,312 | 46,312 |
| Design page | 32,132 | 44,132 |
| Outdoors after closing | 34,312 | 46,312 |

These measurements are scene-specific. They do not measure free space inside child heaps, peak stack usage, GPU command timing or physical flashcart behavior. Recheck after changes to native offsets, actor layouts, save metadata, scene overlays or the loader.
