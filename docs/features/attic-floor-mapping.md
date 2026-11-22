# Attic floor texture mapping (EU ADMP)

Both native attic shells, 1003 and 1008, use a floor mesh whose UV coordinates
span 0..256 texels in both directions. Applying a catalog carpet previously
repeated the 128x128 image twice per axis, cutting and duplicating its motif.

The attic now maps a catalog carpet once across the whole usable floor.
Player designs retain six columns, while their vertical coordinates match the
five physical rows rather than stretching six rows into five. Native flip mode
remains available. Coordinates are written from an immutable table, so changing
floors repeatedly cannot accumulate scaling errors.

Removing the floor with the attic phone restores every original UV value and
the original wood texture. Existing saved floor selections are corrected when
the attic loads; no save migration is needed for the mapping itself.

The change is confined to the shared 524-byte floor display list of the two
attic models, and flushes the CPU cache before rendering. Other rooms, walls,
stairs and furniture geometry are unchanged. The 0x1600..0x1617 extra design
surface identifiers remain reserved; beach shell stacks start at 0x1618.

`tools/test_attic_floor_uv.py` executes the linked ARM hooks for all 68 catalog
carpets, 32 original design references and 24 extra references on both models,
including exact restoration after each change. DeSmuME before/after captures
confirm the catalog carpet occupies the whole floor. Physical DS testing remains
pending.
