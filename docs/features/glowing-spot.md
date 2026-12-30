# Daily glowing spot

A New Horizons-style daily golden digging spot for European ADMP and USA Rev 1 ADME.

## Playing

The spot is restricted to native grass ground: never beach/shore sand, stone or paved building plazas (including town hall and the house). Find the golden sparkle on a clear patch of grass and dig it up with any shovel. The native digging animation, item message and pocket handling give you a 1,000-Bell bag. Bury a Bell bag in the glowing hole before filling it or using it for another item. A money-tree sapling replaces the hole.

The tree follows the native growth cycle and yields three bags once, with the amount decided at successful planting:

| Buried | 70% result per bag | 30% result per bag |
|---|---|---|
| 100–1,000 Bells | 1,000 | 1,000 |
| 2,000–9,000 Bells | 1,000 | Buried amount |
| 10,000–99,000 Bells | 10,000 | Buried amount |

The spot and opportunity belong to the town, rather than each player. The town day changes at 6 a.m. A stored day counter prevents extra rewards from moving the clock backwards. If the town has no suitable clear grass area, no scenery is removed to create one. Planting outside the golden hole retains Wild World's existing money-tree rules.

## Persistence and compatibility

The save remains **512 KiB**. Existing ATF1–ATF7 extension records are authenticated using their original lengths and upgraded to ATF9 when the game next saves. Storage inventory locations and existing data do not move. The main extension contains a four-byte checksum and a four-byte crop update day; the daily spot and money-tree rewards occupy 1,544 bytes in unused space after the four storage inventories within each existing snapshot slot.

Golden-tree records store a tile and the selected Bell-bag denomination. There is room for 512 outstanding golden trees; exhausted or removed trees release their record. If all records are occupied, another golden-tree planting is refused instead of consuming the bag. Never downgrade a save written by this build to a version that cannot read ATF9. Keep a backup when upgrading.

An unfilled golden hole is restored once after reloading on the same game day, without another Bell reward. The saved spot and rewards are checked before use. Failed reads are cached to avoid repeated card access stalls, and a failed golden-state load prevents overwriting that archive. Town-copy commits write the associated golden-state snapshot before the native town checksum/pointer commit. New state is disabled during multiplayer and offline ambassador travel.

## Verification

`tools/test_glowing_spot.py --region eu` and `--region us1` execute the linked ARM implementation with simulated terrain/card APIs. They cover every native Bell-bag denomination and all 100 probability rolls, accepted and rejected field grants, day/clock rewind behaviour, cancellation, native fallback and persisted rewards. `tools/test_home_storage_migration.py` covers the authenticated ATF1–ATF7 upgrade and ATF9 snapshot/reload alongside existing archive data. Native rendering, dialogue and inventory interactions are checked separately in an emulator; these automated tests do not establish console compatibility.

## Custom field sprites

The golden mark and open golden hole use `tools/glowing_sprites/glowing_mark.png` and `glowing_hole.png`, supplied by the project author. They share one 64�32 texture atlas. A single transparent ground quad selects the appropriate half before and after excavation; planting/filling and rewards keep the existing rules. Both EUR and USA Rev 1 use these resources.

The native hole remains in the town grid for digging and Bell planting. Its ordinary renderer is suppressed only at the active glowing-hole tile, so it cannot cover the supplied open-hole sprite. Other holes render normally.
