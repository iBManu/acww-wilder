# Crop product previews

Seven inventory-only product types are registered for testing before their plant
art is ready. They have no seeds, planting requests, growth or shop registration.
The existing pumpkin lifecycle remains unchanged. Each product sells for 350 Bells.

| Item ID | Product | Source PNG |
| --- | --- | --- |
| 0x16B1 | Tomato | tomato_inventory.png |
| 0x16B2 | Carrot | carrot_inventory.png |
| 0x16B3 | Potato | potato_inventory.png |
| 0x16B4 | Cauliflower | cauliflower_inventory.png |
| 0x16B5 | Eggplant | eggplant_inventory.png |
| 0x16B6 | Strawberry | strawberry_inventory.png |
| 0x16B7 | Red cabbage | lombard_inventory.png |

Names are available in ENG, SPN, FRN, GER and ITA. These previews are single
objects; stack ranges are deliberately not allocated before the full crop system
supports these types. The existing native 0x6C0 item table bound is sufficient.

Icon pixels and palette selection live in ten 130-byte ROM files (the seven
products plus the three existing pumpkin/seed/portable-plant cells). The icon hook
loads one into a temporary 132-byte stack buffer only when constructing that icon.
It uses existing inventory palettes and never writes shared UI palette memory.
The old static icon arrays are no longer included in the permanent code image.
No code arena or save format is enlarged. EUR ITCM has 36 bytes free and the heap
code reservation has 320 bytes free in this build. The shared dropped-item/plant
atlas grows from 256x32 to 256x64, adding 4 KiB of texture data when loaded.

Linked EUR and USA Rev 1 tests cover every preview icon, palette isolation,
unchanged pumpkin mechanics, and exclusion of preview products from planting.
A native EUR emulator run displays all seven products in the pockets UI.

`tools/prepare_crop_preview_save.py` creates a new 512 KiB EUR test save. It
validates both town checksums, adds the previews to resident zero, and moves any
necessary unwrapped pocket items to free legacy-storage cells. Those cells are
imported by the mod's initial home-storage migration. It refuses saves with an
existing expanded archive, verifies item conservation, preserves auxiliary data,
and never overwrites its input. The private test save is not repository content.
