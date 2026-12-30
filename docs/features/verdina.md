# Verdina, seasonal seed merchant

> Work in progress — currently disabled in EUR and USA Rev 1. This document describes the dormant implementation. Verdina, crop items, planting and the year-round crop ordinance are unavailable; existing save data is preserved.

Verdina is a green koala based on Yuka's geometry, with her own generated palette and independent model file. Yuka's model, name, resident slot and personality are unchanged.

She visits the offline home town every Wednesday, from 06:00 until Thursday 06:00, and wanders over clear, plantable ground. Her visit is marked in the bulletin-board and inventory calendars on Wednesdays. K.K.'s concerts remain on Saturdays; select a date again to cycle through multiple events.

Talk to her, select a seed type from her stock list, then enter a quantity from one to nine. Each seed costs 280 Bells. Currently the only crop is pumpkin, so she stocks pumpkin seeds in autumn. During the other seasons she explains that she has no seasonal stock yet. The year-round growing ordinance changes planting rules, not her seasonal stock.

Orders merge into unlocked seed stacks or empty pockets. The entire order must fit and the wallet must cover the exact cost before anything changes. No town save expansion is needed for this visitor; her field position is temporary, and purchased seeds use the existing item/save format.

Dialogue is editable in `translations/texts.csv`, `sequence2_.bmg` entries 192–200. The calendar label is in `translations/calendar.csv`.

The visitor loads her assets only after the field is ready, queues texture uploads for VBlank, and frees her model and animations on scene changes. Automated tests cover the Wednesday schedule, 06:00 day boundary, leap years, 1â€“9 quantities, price/stack handling, insufficient money and full/locked pockets. Physical hardware validation remains manual.


The visitor update is independent of tools and public-works escorts. Her model and animations use a guarded native scene child heap, and release their allocations before field teardown. Earlier EUR emulator checks confirmed the visitor spawn and named conversation; the Wednesday schedule is covered by date regressions; physical-console validation remains pending. See [RAM breakdown](../research/RAM_BREAKDOWN.md).

The greeting offers seed shopping, a separate vegetable-growing tutorial, and goodbye. Seed quantities use the native numerical input screen, defaulting to one and limited to nine. Cancelling makes no purchase. Dialogue pages use native line pagination rather than pause controls, and all five EUR languages remain editable in the translation CSV.

Successful purchases play the native exchange gesture and show a separate upright seed packet moving towards the player. The animation does not perform another inventory transaction: payment and item insertion happen once, when the numerical order is accepted. Cancelling and refused orders do not trigger delivery. The packet model, animation and mesh state are transient and are freed with the visitor before scene teardown.

The cultivation explanation is intentionally brief: water on different days for larger harvests, leave the plant for repeat harvests, and respect each crop's season. It describes crops generally rather than treating pumpkins as the only possible crop.

Roaming uses longer, freely directed waypoints with normalized movement, gradual turning and occasional pauses, instead of a mandatory pause after every cardinal tile. Verdina remains a separate transient visitor mesh; she does not occupy a resident slot or use the complete native villager AI.

Seed sowing uses the native watering-can gesture. Its granted field request is polled without starting a duplicate drop effect, then its native request slot is released. Only one equipment/idle transition is submitted when the last seed runs out. The shared crop atlas is warmed while seeds are held so the sprout can grow into view during the planting gesture.

Crop inventory icons use the closest existing native item palette. Drawing or picking up a crop never overwrites shared interface palettes. This avoids recolouring inventory slots, though Nintendo DS palette quantization can differ slightly from the source PNG.
