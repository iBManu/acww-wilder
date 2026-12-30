# Pumpkin crops

> Work in progress — currently disabled in EUR and USA Rev 1. This document describes the dormant implementation. Verdina, crop items, planting and the year-round crop ordinance are unavailable; existing save data is preserved.

Available in the EUR and USA Rev 1 builds. Pumpkins are the first test crop.

Find **Verdina** wandering around town on Wednesdays, from 06:00 until Thursday 06:00. She sells seasonal seeds: currently pumpkin seeds in autumn, 280 Bells each, in quantities of one to nine. Her visit appears in the calendar on Wednesdays; K.K. remains on Saturdays. Nook no longer offers the free development seed counter. Seeds and pumpkins stack up to nine. Each harvested pumpkin sells for 350 Bells. Send both to home storage under fruit and plants.

Plant a seed on clear, diggable grass or bare soil in autumn (September–November). Keep using **Plant** in its pocket menu, or choose **Use This** to equip the seed stack. Seeds also participate in the shoulder-button tool cycle and can be dragged onto the player like a tool. Press **A** once to sow the tile you are standing on, using a short watering-style gesture. Each successful sowing consumes one seed; rejected locations consume none. Put the remaining seeds away with **L**, or switch tools. An empty stack leaves the player's hands empty. Seeds cannot be used to sow inside buildings.

Newly planted crops briefly grow into view, including when planting from the pocket menu or relocating a plant. The effect starts after the shared crop model is ready, so loading the first model does not hide the animation. Crops occupy one tile and may be planted next to each other. Day 1 is the shared sprout, day 2 growing, day 3 bloomed and day 4 ready to harvest. Pick up the ripe crop to collect its pumpkins while leaving the plant in the ground. It returns to growing and produces again two town days later.

Watering is optional: zero distinct watering days gives one pumpkin, one gives two, and two or more gives three. Repeated watering on one town day does not count twice. Rain and snow also water crops. Ripe plants wait for harvest indefinitely. They do not die from neglect.

Pumpkins die outside autumn. Pull the dead sprout up like a weed. **Town hall > Other services > Ordinances > More ordinances > Year-round crops** allows planting and growing in every season; disabling it outside autumn kills the out-of-season plants. Dig up a live plant with a shovel to move it; its encoded growth and watering state travels with it.

Town days change at 06:00. Crops use the native town item grid, rather than a separate plant ledger. The supplied PNG sources are in `tools/crop_sprites`; one shared 256×32 texture atlas supplies all seven growth/death stages. Each visible plant uses one textured quad.

The save remains 512 KiB. ATF9 adds a four-byte town-day timestamp; ATF1–ATF8 archives migrate without moving storage objects or changing existing native town data. Save normally after upgrading and keep a backup. Do not downgrade the save to an older build.

Validation includes linked ARM tests for both regions and emulator checks of planting, harvesting and normal saving on private save copies. Physical hardware has not been tested for this update.

Inventory crop icons use dedicated RGB555 colours derived from the supplied PNGs, used by harvested pumpkins and separately by portable plants. Native item palettes and the reserved UI colours are preserved.

Seeds use the original flower-seed packet icon and native colours, with the same stack-count badge. The custom pumpkin icon is reserved for harvested produce.

### Equipped seed implementation and checks

The real seed item and stack count remain in the hand/save; only the held-model ordinal is shared with the pattern tool. A separate, generated seed-packet model prevents the brush and hammer from acquiring its appearance. The original flower-seed inventory icon is unchanged.

`tools/test_seed_tools.py --region eu` (or `us1`) exercises linked ARM code for equipment, rejected equipment, exact-tile requests, successful/failed grants, one-seed consumption, native Plant-menu preservation, pocket swaps and the transient growth scale. These controlled API tests do not establish that the new gesture/model has been visually verified on a console.
