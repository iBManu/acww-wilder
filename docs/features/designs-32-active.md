# 32 active designs (EU ADMP)

The three additional pages now have independent references for clothes, hats,
umbrellas, the path brush, menu backdrops, carpets, wallpaper and the four
placed design forms (shirt, hat, umbrella and easel). Using them does not copy
over any of the original eight drawings.

The existing bank layout is retained: the original eight drawings belong to
each resident, while the additional 24 drawings are shared by the town.
The sixteen reserved, checksummed bank-header bytes hold the four residents'
shirt, hat, umbrella and brush selectors. Header updates preserve drawing
references and use the archive's alternate-header commit.

Persistent world references:

| Use | Codes |
| --- | --- |
| Ground | `0x0E00..0x0E17` |
| Carpet/wallpaper | `0x1600..0x1617` |
| Menu backdrop | `0x15C0..0x15D7` |
| Placed design forms | `0x4C00..0x4D7F` (96 models, four rotations each) |

Equipped designs retain native item codes so the game's equip, take-off and
animation handling remains available. The extended selector resolves their
drawing. World references are kept independently of the currently open page.
Additional world textures use their own persistent buffers and VRAM uploads;
editing one refreshes its existing texture. Furniture records/models reuse
the game's original four design forms. Extra design objects are discarded
when picked up and cannot be sold to flea-market visitors.

These changes target the EU build. Additional pages remain unavailable in
linked sessions; the native multiplayer protocol has not been expanded.
Returning to an older mod build with extra designs still placed is unsupported,
because that build does not understand the new world references.

Validation includes linked ARM tests of all 24 extra references and all four
residents, archive restart/interrupted writes, native-slot preservation,
and DeSmuME tests of the gallery, clothing, paths and room decoration. Physical
DS/flashcard testing is still required.

Texture regression fixes:

- Resolve ClothSlots_Load's indirect ClothTexture_LoadItem alias as well as direct calls.
- Treat the three design clothing ranges independently in ClothSlots_CopySlot, so the same native item code does not retain another drawing.
- Preserve the live code and matrix registers around the injected ground-classification call.
- Temporarily replace the ground material's texture and palette addresses and restore their exact original values. Nitro ForceBind ORs the texture address into the old one, so rebinding an already bound material produced invalid addresses.
- Play the brush's refill sound (0x841) through FieldActor_PlaySound once at impact. The previous call was a tile event, not audio.

The linked ARM regression test exercises the actual cloth alias, slot copy, register preservation, material restoration, and the brush sound's timing. Visual checks use an opaque checkerboard in an extra slot to distinguish it from the original drawings.
