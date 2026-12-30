# Attic carpet quadrant mapping

Native carpet textures are 128x128 quarter images, composed into the complete
floor by mirrored repetition in S and T. The citrus carpet (item 0x1173,
carpet/floor_47.nsbtx) makes the missing quadrants particularly visible.

The previous attic hook halved both UV coordinates and retained the attic
wood material's missing horizontal mirror. This exposed only one quadrant.
The corrected hook keeps the native 0..256 UV span for catalog carpets and
sets TEXIMAGE_PARAM flip-S, matching the ordinary room's repeat/mirror bits
0xF0000. The original attic bits are 0xB0000. Native floor material offsets
are 0x280 (parameter at 0x294) in both guarded attic model versions.

Custom-design coordinate handling remains unchanged. Removing the carpet
restores the original UV list and material flags exactly. Cache maintenance
now covers the model, including its modified material parameter. Neither
permanent RAM reserve nor compiled heap image size increased.

Validation: linked ARM tests cover every carpet, original/extra patterns,
both model variants, repeated changes and byte-for-byte default restoration.
EUR and USA Rev 1 builds fit the existing budgets. Console visual validation
and a full native citrus-floor interaction test remain manual; decoded native
art and the ordinary-room material were inspected directly.
