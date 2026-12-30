# Animal Crossing: Wilder World — USA Rev 1 alpha

This is the expanded Wilder World port for the English USA Rev 1 game. It includes
the EUR feature set: 32 designs, paths and barriers, home storage and wardrobe,
attic decoration, bulk museum interactions, public-works bridges, stacking,
calendar and taxi fruit choice. Features disabled in EUR remain disabled here.

## Apply the patch

1. Back up your ROM and save. Use your own clean USA Rev 1 dump (ADME), CRC32
   **7E62F586**. The original USA revision (F24508AA) and European ROM need
   different patches; they cannot use this one.
2. Open https://www.marcrobledo.com/RomPatcher.js/ and select your clean `.nds`
   under ROM file and this package's `.bps` under Patch file.
3. Apply the patch and save the new `.nds`. Never patch an already modified ROM.
4. Match its CRC32 against hashes.txt, then load it in your emulator or loader.

## Saves

The mod requires **512 KiB (524,288 bytes)** of raw backup memory. Preserve your
original USA save and expand an existing 256 KiB file before playing:

    python expand_home_save.py original.sav expanded.sav

DeSmuME `.dsv` files are also supported (their footer adds bytes beyond the raw
backup memory). Close the emulator before replacing a save. Rename the converted
file to match the patched ROM's base name and use your loader's save directory.
This conversion expands storage; it does not convert EUR towns to USA towns.
Use USA saves with this build. Do not load an expanded save in vanilla/older ROMs.

New towns use the expanded format, but your flashcart/loader must also allow
512 KiB. Check that setting and the saved file's size before relying on it.

## Alpha status and testing

Automated linked-ARM regressions and native DeSmuME checks cover the major
systems. The BPS has been reapplied and reconstructs the tested ROM byte for
byte. validation.json records the automated checks for this exact build.

This is not exhaustive hardware certification. Console/loader testing, natural
house-upgrade playthroughs, full multi-resident playthroughs and further placement
combinations remain useful beta testing. Public works are experimental. Mixing
many barrier types can reduce the frame rate, as in EUR. Back up saves before
updating and keep the backup outside the loader's active save folder.

Report issues with the region/revision, loader or emulator, a description of the
steps and whether they reproduce from a normal save (not an older save state).

Project and updates: https://github.com/iBManu/acww-wilder
Original AC:WW+: https://github.com/migueliranzo/acww-plus

Only the patch, conversion tool and documentation are supplied. No ROM is
included. See LICENSE and NOTICE.md for code licensing and third-party rights.
