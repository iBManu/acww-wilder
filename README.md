# Animal Crossing: Wilder World

![A custom-design brick garden with outdoor furniture in Wilder World](docs/images/showcase/wilder-world-intro.png)

**Animal Crossing: Wilder World** expands Wild World with more ways to decorate, organise your belongings and shape your town, while keeping its original feel. It is a fork of [AC:WW+ by migueliranzo](https://github.com/migueliranzo/acww-plus).

Alongside the original mod's **outdoor 3D furniture, transparent designs, L/R tool switching, tree shaking with tools equipped, phone options for skin tone, shoes and socks, monkey villagers, and Nookington's upgrade without multiplayer**, Wilder World adds:

- **Fruit and shell stacks of up to nine**, compatible Bell-bag merging, and bulk fossil assessment and museum donations.
- **32 usable custom designs**, a brush for painting paths, and connected walls, fences and railings textured with your designs.
- **Home storage that grows from 100 to 2,000 entries per resident**, plus a wardrobe for previewing and applying complete outfits.
- **Attic decoration** with furniture, flooring and wallpaper, and phone options to restore its original surfaces.
- **Public-works bridges**, with site selection, previews, gradual funding and demolition.
- A **monthly calendar** for resident birthdays and seasonal dates, and a native-fruit choice during the taxi introduction.

> **European version only — ADMP.** The USA version is not supported.

> **Status: alpha.** Back up your save. Emulator testing does not establish full compatibility with every console and loader.

[Features](#features) · [How to play](#playing-and-saves) · [Known limitations](#known-limitations) · [Work in progress](#work-in-progress) · [Building](#building-and-releases) · [Licence](#legal-and-licence)

---

## Features

### Paint custom paths

The pattern brush is a virtual tool for placing your custom designs on the ground, one tile at a time. Open the inventory's Designs page outdoors and drag a design onto the brush button to equip it. Press **A** to paint the tile in front of you; painting the same design there again erases it. It does not paint automatically while you walk, and unequipping it does not add a brush item to your pockets.

| Paint and erase paths |
|:---:|
| ![Painting and erasing paths with a custom design](docs/images/showcase/custom-design-brush.gif) |

### Build walls, fences and railings

Create physical barriers around gardens, paths and other outdoor spaces, using your own custom designs as their textures. Outdoors, the three upper decoration buttons on the Designs page become **wall, fence and railing** buttons. Drag a design onto one to equip a virtual hammer, then press **A** to place a segment in front of you.

Neighbours of the same barrier type connect automatically, including corners, T-junctions and crossings. Hit an existing segment with the same type and design to remove it, regardless of your facing direction. Barriers have collision and are saved with the town.

The town supports **512 segments in total**. At the limit, new placements are refused; replacement and removal remain available. Indoors, the three buttons retain their original decoration functions.

> **Performance limitation:** mixing walls, fences and railings in the same area can cause frame-rate drops. The 512-segment town limit does not guarantee smooth rendering when many pieces are visible together.

| Build with your own designs |
|:---:|
| ![Placing custom-design barriers with the hammer](docs/images/showcase/custom-design-hammer.gif) |

---

### Find the new inventory tabs

Open your **inventory** and look at the row of icons **across the top of the lower screen**. The two added icons are at the left: the **storage-box icon** opens home storage, and the **calendar icon** opens the monthly calendar. The storage icon is visible only while you are inside your house, including the attic.

| New tab | Where to find it | When it is available |
|---|---|---|
| Home storage | Storage-box icon, first at the left | Inside your house, including the attic |
| Calendar | Calendar icon, second at the left | In the inventory, indoors and outdoors |

![Top row of inventory tabs: storage box first, calendar second](docs/images/showcase/inventory-tabs.png)

### Home storage

Home storage is a large household item collection, separate from your pockets. It replaces the limited storage previously offered by wardrobes and similar furniture, so you can keep furniture, clothes and other belongings without carrying everything around.

**At home**, open your inventory and select an item, then choose **Send to storage**. To retrieve items, select the **storage-box tab at the top of the inventory**. A catalogue-style screen lets you filter categories, browse item previews and use the shopping-cart button to move the selected item back into your pockets. Taking an item out costs no Bells and requires pocket space.

![Sending an item from the pockets to home storage](docs/images/showcase/send-to-home-storage.png)

Storage grows with house upgrades from **100 to 2,000 entries per resident**. A stack occupies one entry. Furniture, clothing, tools, plants, fruit, shells, fish, insects and fossils are supported; fish and insects share the Fossils category.

![Browsing the home-storage catalogue](docs/images/showcase/home-storage-catalogue.png)

### Wardrobe and outfit preview

The wardrobe is an **outfit-building system**: try several clothes and accessories together, see the complete look on your character, and apply the outfit in one confirmation. Wardrobes and other former storage furniture now open this dressing interface rather than the old item-storage menu.

Open a wardrobe at home to browse clothes from your pockets and home storage, plus skin-tone, shoe and sock colours. Your character appears in an empty preview studio so the room's furniture does not obscure the outfit. Draft selections stay on while you change categories: choosing shoes or a skin tone does not undo the shirt you were trying.

Use the **shopping-cart button** to confirm the complete outfit. The system equips your choices and transfers displaced clothes to storage as needed. **Quit** discards changes made since the last confirmation; an outfit you already confirmed stays equipped. Leaving restores the normal house view.

![Trying a complete outfit in the wardrobe studio](docs/images/showcase/wardrobe-studio.png)

---

### Inventory and item stacks

Fruit and native beach shells stack up to **nine**, with visible quantities. Fruit menus let you eat one, plant one, separate one into a free pocket slot, or drop the whole stack. Selling a stack accounts for its full quantity.

Compatible Bell bags can be merged when the total has a native bag denomination. Merging bags does not deposit Bells in your wallet.

| Action | What happens |
|---|---|
| Eat or plant fruit | Uses one fruit from the stack |
| Split one | Moves one unit into a free pocket slot |
| Drop the stack | Places the whole stack on the ground |
| Sell the stack | Pays for every unit |

The inventory includes a calendar tab and a home-only storage tab.

![Fruit stack with eat-one and split-one actions](docs/images/showcase/fruit-stack-menu.png)

### 32 usable custom designs

Keep **32 designs across four pages of eight**. Use them directly for clothing, hats, umbrellas, paths and supported decoration, without copying a design into the first page. Page arrows and L/R navigate the inventory design bank and the personal-design selector at Able Sisters.

The first eight slots belong to each resident; the additional 24 slots are shared by the town. Designs retain their names and can be edited at Able Sisters.

![Custom-design pages and construction buttons](docs/images/showcase/custom-design-pages.png)

---

### Bulk fossil assessment and museum donations

The museum now accepts batches instead of requiring a separate conversation for every object. Give Blathers several fossils to identify in one visit, or submit several exhibits for donation. The selection tray supports dragging items or marking them with **Y**, then confirming with **Start/the confirmation control**.

A single fossil keeps its individual identification dialogue; a batch uses a collection message. Duplicate exhibits and objects already represented in the museum are returned.

| Assess several fossils | Donate several exhibits |
|:---:|:---:|
| ![Multiple fossils in the assessment tray](docs/images/showcase/bulk-fossil-assessment.png) | ![Multiple items in the donation tray](docs/images/showcase/museum-bulk-donation.png) |

### Attic decoration

The attic becomes an additional room you can decorate, rather than only a place for beds and saving. Furniture can use the free tiles across its six-by-five floor, with native beds and structural boundaries protected. Wardrobes placed here open the same outfit interface as in the other rooms. Place furniture, flooring, wallpaper and custom designs there, using the normal inventory decoration actions. The home phone's attic settings can remove the installed flooring or wallpaper and restore the original surface. Removing either surface requires a free pocket slot for the returned item.

| Furnish the attic | Change its flooring |
|:---:|:---:|
| ![Decorated attic](docs/images/showcase/attic-decoration.png) | ![Selecting a floor in the attic](docs/images/showcase/attic-flooring.png) |

---

### Public works

Public works let you add permanent structures to your town, choose where they go and fund their construction over time. The currently available construction is a **bridge**. Ask the town-hall clerk about **Public works** to begin. The assistant accompanies you while you choose a site. Talk to her to inspect a preview, accept the location, keep looking or cancel.

A fenced construction site and donation gyroid mark the accepted location. Contribute any amount through the native payment keypad until the **40,000-Bell** goal is reached. Fully funded construction completes the following day. Projects can be canceled, and completed bridges use the game's native map representation.

The demolition service removes supported public works for free. Bridge demolition must leave **at least two bridges** in town.

| Find a place together | Propose the location |
|:---:|:---:|
| ![The assistant follows while you choose a site](docs/images/showcase/public-works-assistant.png) | ![Talking to the public-works assistant](docs/images/showcase/public-works-site-dialogue.png) |

| Preview the bridge | Fund it at your own pace |
|:---:|:---:|
| ![Bridge placement preview](docs/images/showcase/bridge-preview.png) | ![Partial payment through the donation keypad](docs/images/showcase/public-works-funding.png) |

---

### Monthly calendar

The monthly calendar is a reference screen for upcoming resident birthdays and seasonal dates. Open it from the bulletin board, or open your **inventory** and select the **calendar icon in its top row**, beside the home-storage icon. Weeks start on **Monday**, with birthdays of current residents and seasonal dates marked. When several events share a date, cycle them with **A/the event line**.

Calendar captions support English, French, German, Italian and Spanish. The calendar is informational: selecting a date does not change the clock or trigger an event.

![Monthly calendar](docs/images/showcase/monthly-calendar.png)

### Choose your town fruit

During the taxi introduction, Kapp'n's rain-and-desert-island conversation lets you choose **apples, cherries, oranges, peaches or pears**, or leave the choice random. The answer determines your town's native fruit.

---

### Inherited AC:WW+ features

These improvements come from the original [AC:WW+ project](https://github.com/migueliranzo/acww-plus):

| Feature | What it changes |
|---|---|
| Outdoor furniture | Dropped furniture displays its 3D model and collision; tree drops retain the leaf |
| Transparent designs | The editor's additional transparent colour shows the terrain through paths |
| L/R tool controls | R cycles tools; L puts a tool away or takes it back out |
| Shake trees with tools | Shake trees while holding a net or fishing rod |
| Phone appearance settings | Choose a base skin tone and shoe/sock colours |
| Monkey villagers | The six monkey villagers can move into town |
| Offline Nookington's | The final shop upgrade no longer requires a visitor's purchase |

### Screenshots and gameplay

See the [complete gallery](docs/SHOWCASE.md) for all screenshots and both gameplay GIFs, or the [illustrated player guide (Spanish)](docs/GUIA_SISTEMAS.md) for controls and save setup. The new examples were recorded by Manu. [Media sources and conversion settings](docs/images/showcase/SOURCES.md).

---

## Known limitations

This is an experimental build, not a stable release. Keep save backups.

- Mixed walls, fences and railings in the same area can cause frame-rate drops.
- The Able Sisters design-page correction passes code-level tests; a complete in-game retest of that selector is still pending.
- Compatibility with every console and loader has not been established. Wilder World uses an expanded save format; follow the conversion instructions below.

---

## Work in progress

These are planned experiences, not features available in the current release:

- **Municipal ambassadors and offline town visits.** A program introduced by the mayor, with invitation letters to neighbouring towns. Visit towns to meet villagers, shop and gather fruit without multiplayer. Named destinations would use stable seeds so returning to the same town feels familiar, with a travel history showing previous visits.
- **Campsite.** A public work that brings occasional visiting villagers to town. Meet them inside their tent and invite them to move in. If the town is full, choose a resident to replace or let the visitor choose randomly.
- **More fruit varieties.** Additional fruit, including lemon and fig, with matching inventory, tree and ground artwork, and native-fruit choices during town creation.
- **Town ordinances.** A town-hall service for changing town-wide behaviour, such as adjusting shop opening hours or preventing villagers from moving away.
- **More outdoor interactions.** Sitting on outdoor furniture and switching outdoor lamps on and off.

---

## Playing and saves

Download the latest patch from **[GitHub Releases](https://github.com/iBManu/acww-wilder/releases)**.

Releases contain **BPS patches, not ROMs**. Apply the matching patch to your own clean dump with a BPS-compatible patcher. Do not apply it to an already patched ROM.

Use your own clean **European ADMP** dump, CRC32 **`C677970C`**. USA dumps are not supported by Wilder World.

### Apply the BPS in your browser

1. Download the **`.bps` patch** from this repository's [Releases page](https://github.com/iBManu/acww-wilder/releases). Extract it first if it is inside a ZIP archive.
2. Open **[Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/)** in your browser. You do not need to compile the mod or install a patching program.
3. Under **ROM file**, select your own clean European **Animal Crossing: Wild World `.nds`** dump (ADMP). Check that the displayed **CRC32 is `C677970C`**.
4. Under **Patch file**, select the Wilder World **`.bps`** you downloaded.
5. Click **Apply patch** and save the resulting patched **`.nds`** file. Keep your original dump unchanged.
6. Open the patched `.nds` in your emulator, or copy it to your compatible flashcart / TWiLight Menu++ / NDS Forwarder setup. Follow the save instructions below before reusing an existing town.

If the patcher reports that the ROM does not match, check its CRC32: a USA dump, a trimmed or modified dump, or an already patched ROM will not match the required clean European base. To update Wilder World, apply the new BPS to your **clean original dump**, not to the previous patched `.nds`.

### Set up your save

The expanded **EU build uses a 512 KiB save**. Preserve your original and convert an existing save before using it:

```sh
python tools/expand_home_save.py original.sav expanded.sav
# DeSmuME .dsv files are also supported:
python tools/expand_home_save.py original.dsv expanded.dsv
```

Close the emulator before replacing its save. Use the expanded file under the patched ROM's base name in your loader's save directory. On TWiLight Menu++/NDS Forwarder, ensure the loader uses 512 KiB backup memory. New games use the expanded format. Do not reuse an expanded EU save with an older build or another region. See [storage/save details](docs/TRASTERO_Y_VESTIDOR.md).

---

## Building and releases

Windows, Python 3.12, `dsd`, a licensed Metrowerks DS compiler and your own clean ROM dumps are required. Configure `ACWW_*` environment variables or a local, untracked `tools/acww_config.local.json`; see [local build and release instructions](docs/CI_RELEASES.md).

```sh
python tools/build_rom.py --release --region eu
python tools/make_patch.py v0.2.0 --region eu
```

Build the ROM and generate the BPS locally. See the [local build and manual release instructions](docs/CI_RELEASES.md) for packaging and publishing a release.

---

## Texts, technical documentation and credits

New dialogue is maintained in [translations/texts.csv](translations/texts.csv); storage, wardrobe and calendar resources have their own CSV files in that directory. Preserve control tags and format limits, then rebuild. This is not a runtime language-pack loader.

See the [feature documentation](docs/features), [wall/fence implementation](docs/MUROS_Y_VALLAS.md), [manual release process](docs/CI_RELEASES.md) and [references](docs/REFERENCES.md).

Original AC:WW+ code and research: [Miguel Iranzo and upstream contributors](https://github.com/migueliranzo/acww-plus). This fork extends that work; upstream release claims and test results should not be read as validation of the newer systems. Nintendo and Animal Crossing belong to their respective owners. See [LICENSE](LICENSE) for this project's licence.

---

## Legal and licence

Animal Crossing: Wilder World is an unofficial fan project, not affiliated with or endorsed by Nintendo. You need your own legally obtained copy of the supported game. Releases provide **BPS patches, not ROMs**.

The project's original code, tools and documentation contributions are available under the **[MIT License](LICENSE)**, retaining the upstream AC:WW+ copyright notice. Nintendo's game content, trademarks and other third-party material are not covered by that licence. Gameplay screenshots and GIFs contain game content and do not relicense it.

See [NOTICE.md](NOTICE.md) for attribution, licence scope and distribution details. A patch format or disclaimer does not itself grant permission to the underlying game.
