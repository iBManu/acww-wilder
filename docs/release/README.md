# Animal Crossing: Wilder World — European build

Apply this BPS to your own clean EU ADMP ROM, CRC32 `C677970C`. No ROM is included. Check the supplied hashes.

Includes fruit/shell stacks, Bell-bag merging, bulk museum trays, 32 active designs, brush, connected custom-design barriers (512 total), home storage (100–2,000 entries per resident), catalogue wardrobe, attic decoration, bridges/public works and monthly calendar. See the repository README and illustrated guide for controls and limitations. The extra 24 designs are town-shared; the first eight remain per resident.

New exotic fruits, municipal ambassadors/offline visits and new campsite construction are disabled. Release builds exclude outdoor sitting and lamp switching. The USA version is not supported.

## Apply the BPS in your browser

1. Download the **`.bps` patch** from this repository's Releases page. Extract it first if it is inside a ZIP archive.
2. Open **[Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/)** in your browser. You do not need to compile the mod or install a patching program.
3. Under **ROM file**, select your own clean European **Animal Crossing: Wild World `.nds`** dump (ADMP). Check that the displayed **CRC32 is `C677970C`**.
4. Under **Patch file**, select the Wilder World **`.bps`** you downloaded.
5. Click **Apply patch** and save the resulting patched **`.nds`** file. Keep your original dump unchanged.
6. Open the patched `.nds` in your emulator, or copy it to your compatible flashcart / TWiLight Menu++ / NDS Forwarder setup. Follow the save instructions below before reusing an existing town.

If the patcher reports that the ROM does not match, check its CRC32: a USA dump, a trimmed or modified dump, or an already patched ROM will not match the required clean European base. To update Wilder World, apply the new BPS to your **clean original dump**, not to the previous patched `.nds`.

## Saves

This build uses **512 KiB backup memory**. Back up and convert an existing save:

```sh
python expand_home_save.py original.sav expanded.sav
# DeSmuME .dsv is also supported.
```

The converter refuses to overwrite its destination. Close the emulator before replacing its save; rename the expanded copy to match the ROM in the loader save directory. TWiLight Menu++/NDS Forwarder must use 512 KiB backup memory. New games already use this format. Never open expanded saves with older builds or another region.

Alpha: keep backups. Build and patch integrity checks do not replace gameplay or hardware testing.

## Legal and licence

Unofficial fan modification, not affiliated with or endorsed by Nintendo. Supply your own legally obtained copy of the supported game; no ROM is included. Animal Crossing and Nintendo trademarks and game content remain the property of their respective owners.

Original code, tools and documentation contributions are provided under MIT. The upstream AC:WW+ notice is retained. This licence does not cover Nintendo game content or other third-party material. See the accompanying LICENSE and NOTICE.md for terms, scope and attribution.
