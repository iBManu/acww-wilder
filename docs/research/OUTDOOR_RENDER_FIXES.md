# Outdoor render resource failures (2026-11-28)

Two independently reproducible resource refusals could leave placed furniture as a solid leaf and suppress barrier rendering.

## Main RAM ownership

The 2,856-byte outdoor furniture cache, its model/texture files and the shared 8,192-byte barrier display-list buffer used the small parent heap. The reference scene had roughly 20–28 KiB available there, while the native scene child heap had over 260 KiB free. The barrier's 24 KiB admission guard could therefore refuse its first allocation even though the scene had ample RAM.

These resources now use the existing scene heap at EU `0x021C95F8` (contextually remapped for USA), preserving the existing admission guards and allocation limits. Barrier cleanup retains its allocation owner. Furniture cleanup runs before its original field teardown callback and uses the same scene heap as allocation. The permanent `0x13000` reservation and 512 KiB save format are unchanged.

## Texture VRAM admission

The furniture allocator deducted the full visitor/project texture allowance from each free texture region. In a Saturday native snapshot the two free regions contained 11,408 and 17,808 bytes. Neither individually met the 18,944-byte reserve plus minimum arena requirement, so furniture obtained zero texture arenas despite 29,216 bytes being free overall.

The planner now preserves that reserve once across all four regions, bounds each arena by the largest actual contiguous region, aligns it and respects the original maximum. A native EUR boot subsequently loaded model `0x008E` without load failures; the cache owned a 15,360-byte texture arena. All 1,769 original furniture textures fit the supported texture/palette formats.

## Verification and limits

- Linked EUR/USA barrier tests cover allocation ownership, low-parent isolation, scene shortage, all connection variants and repeated cleanup.
- The VRAM regression reproduces fragmented Saturday regions, verifies a usable arena and the remaining shared reserve, and checks all 3,538 model/texture file paths after a size-saving refactor.
- A native EUR snapshot contains the furniture cache, its loaded archive and the barrier buffer in the scene child heap. Its parent retains 28,588 free bytes; the scene heap retains 262,312 with these and visitor assets loaded.
- Isolated native allocator replay restores scene free space from 262,312 to 270,520 after barrier cleanup, 301,776 after crop/visitor cleanup, and 307,204 after furniture cleanup. Repeating cleanup does not change either heap. Scheduler mutex helpers and the original teardown callback are stubbed: this is not a full console transition test.
- USA automated regression suite passes. Native visual testing is EUR; physical hardware remains to be checked.

The cache still holds 12 distinct furniture models, with eviction preferring models outside the current view or farther away. Exhausting actual texture/model capacity can still invoke the leaf fallback. Tree-shaken furniture intentionally remains a leaf until picked up. Dense mixed barriers can still cost FPS or exceed native geometry budgets; this change addresses resource admission and ownership rather than removing hardware limits.
