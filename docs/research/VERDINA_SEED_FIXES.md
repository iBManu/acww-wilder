# Seed and visitor regressions

The three-slot native tile-request pool was not released after held-seed sowing. Exhausting it prevented further planting, including planting from inventory. Sowing now waits for the native grant/refusal and releases its owned slot in both cases. Re-entry is refused while one request is pending.

Native Answer for request kind 24 starts another field drop effect. The sowing gesture already owns presentation, so polling now reads the request result without repeating that effect. Last-seed completion submits equipment removal instead of competing idle and equipment requests.

The old “watering” constants actually selected shovel refill state 0x62 / animation 0x51. Seeds now switch that state's gesture to native watering animation 0x61; the ordinary brush path remains unchanged.

The crop icon path wrote RGB555 data into OBJ palette banks 5 and 6 on both engines. Those banks also colour interface elements. Icons now quantize to existing item banks 7–14 and never write palette VRAM. Linked tests assert byte-for-byte preservation of both palette areas.

Regression coverage: quantities 1–9, failures without consumption, request release, nine consecutive sowings, blocked re-entry, exclusive last-seed transition, watering animation selection, palette preservation, stock-list controls and all five EUR dialogue resources. Native/hardware validation is recorded separately; linked ARM tests stub native APIs and do not prove console behaviour.

A further native EUR run reproduced equipment state 5 after the last seed. A one-shot completion guard now waits for that state and restores normal field control; ordinary inventory states are untouched. Three consecutive native sowings now finish in field state 2 with an empty hand and all three request slots released.

The acre renderer previously read the layout snapshot instead of the active native acre. A newly granted crop could therefore be absent until the snapshot refreshed. Rendering now reads the live acre; an ARM regression supplies a new live sprout with a stale empty snapshot and asserts that it is drawn immediately. Asset warming covers both held seeds and the inventory Plant menu.

The grant wrapper queues a native TileChanges operation rather than writing the live grid itself. Seed grants now finish that operation at the target tile before starting the custom pop-in. A cold native EUR replay confirms a live sprout and a started pop-in timestamp while the player remains in planting state 0x62; three consecutive sowings leave all three sprouts, state 2, an empty hand and three free request slots.

## Decorative attic beds

State 8's native directional-input handler returns immediately in attic scenes, expecting the resident bed's save-dialogue controller to release the player. Decorative beds deliberately retain their ordinary furniture controller, so that unconditional return stranded the player. The patched guard checks whether the occupied tile belongs to the protected original beds; decorative beds use the ordinary dismount path. Linked ARM tests execute the actual patched EUR/USA input handler for decorative tiles, protected resident tiles, normal house rooms and an inactive attic extension. This verifies input routing; it is not a console playthrough of the full bed animation.

The identical FNV-1a routines used by attic furniture, storage, glowing spots and design archives now share one implementation. Known-vector tests confirm unchanged hashes; save layouts and the 0x13000 code reservation are unchanged.
