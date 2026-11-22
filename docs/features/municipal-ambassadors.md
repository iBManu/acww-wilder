> **DISABLED:** municipal visits, debug entry and town-history inventory tab are currently disabled. The following notes describe retained experimental code.

# Municipal ambassadors (ADMP prototype)

Offline travel now generates and loads real, walkable towns. Their 50 stable
IDs, names and seeds are in `translations/ambassador_towns.csv`. Generation uses
the native town-layout and initial-villager routines, with independent seed
streams for terrain, the three initial residents and native fruit. Repeated
visits recreate the same layout, house plots, residents and fruit; seasonal
appearance and daily shop stock can change. Destination edits are discarded.

## Playing and instant testing

- Outdoors, press **L + R + SELECT** together for a debug visit to Oakridge.
  No house upgrade, enrollment, invitation or date change is required.
- For any of the 50 destinations, ask the town-hall clerk for **Other services >
  Visit town (debug)**. Next/Previous pages list all destinations. Confirm Go.
- Return by walking into the town gate, by the same shortcut outdoors, or by
  Other services > Visit town (debug) at the destination's town hall.
- The native inventory, movement, interactions and buildings remain available.
  Native opening hours apply. Shops receive fresh stock for the destination.
  Inventory, Bells, pocket letters and the player's catalogue come home with you.
- Save after returning. Native town saving is blocked during visits; a power-off
  reloads the last ordinary home save. A visit is offline and unavailable during
  a linked session or while choosing a public-work site.

After the second completed house expansion (built size >= 2), each resident
receives Tortimer's welcome letter. Register under **Town visits** at town hall.
The clerk handles registration on the mayor's behalf; there is no new mayor
actor or dedicated mayor cutscene in this prototype.

From the third day after enrollment, each new day has a 25% invitation chance,
checked when the town is loaded. Reopening menus or rewinding the clock does
not reroll a checked date. A pending invitation waits for mailbox space and
prevents further rolls. Carry the invitation in your pocket letters and walk
into the gate to travel. It is consumed only on arrival. Check invitation at
the counter reissues a lost letter without duplicating one in pockets/mailbox.

## Persistence and memory

The existing attic/public-works archive advances to ATF6: 64 bytes for the four residents plus
204 bytes for visit counts and last-return dates for 50 destinations.
ATF1..ATF5 migrate in memory, preserving their previous
payload/checksums and both protected native town copies. Archive slots remain
0x2C000, 0x2C800 and 0x2D000; the save still fits 256 KiB.

The home town is compressed into an exactly sized heap allocation using word
runs and a short backreference history. Return restores that snapshot around
the live player record, avoiding an additional 9 KB copy. No home snapshot is
written to the card. The extra design archive continues to use the home town's
identity during travel. Destination mail, museum and shop records start fresh.
Native terrain, house maps and room switches are refreshed on return.

The code reserve is 0xF300. A preflight memory check reserves headroom for the
native scene loader and refuses the trip before changing town data when the
home snapshot is too large. In that case the player remains at the home town
hall. Very large saves need further memory work; this is not a guarantee that
every possible four-resident save fits. No physical-DS travel test has been run.

## Editable text

`translations/texts.csv` contains clerk dialogue, menu choices and debug pages
(B0..BA and C0..D8, as decimal message IDs). Preserve dialogue control tags.
`ambassador_letters.csv` has welcome and invitation header/body/footer fields,
with native capacities 12/64/16 glyphs. The invitation's sender footer is
replaced by the chosen destination name. The exporter currently accepts
printable ASCII and maps it to the game's native glyph indices. Rebuild the ROM
after editing any CSV. Keep destination IDs and seeds stable when renaming;
if translating the debug pages in texts.csv, keep their destination labels in
sync with ambassador_towns.csv.

## Verification

`tools/test_ambassadors.py` runs the linked ARM code in Unicorn: enrollment,
four profiles, migrations, native mail insertion, full-box/duplicate guards,
read/marked invitations, ticket consumption, archive transactions, native clerk
routing and bounded snapshot decoding (including preserved-range references).

Headless DeSmuME checks covered arrival, control/movement, return, the original
home terrain and a carried item, different destinations and repeated terrain.
The calendar and 32-design regression suites also pass. Detailed NPC
conversations, buying/selling and flashcart behavior still need playtesting.


## Visit history and audit

The inventory town-flag page reads the ATF6 shared history. Counters saturate at
65535; dates are packed year/month/day. Only a completed home restoration adds
one visit, once. Old ATF5 enrollment is preserved and history starts empty.
Native town and archive writers are guarded while visiting. Reset/power-off
loads the last home save; carried items and visit history since that save are
lost as with other unsaved progress. A destination's museum starts fresh and is
discarded on departure; donating there does not donate to the home museum.

Batch museum tests execute the native donation ledger: already donated items,
duplicate fossils (including rotations), duplicate insects/fish and forged
paintings stay in their slots; accepted items are removed individually. The
first accepted copy updates the ledger before the next duplicate is checked.
The native multi-selection portraits have no compatible Blathers artwork, so
the existing Nook portrait is retained.


The current combined build was additionally checked in DeSmuME with START
pressed during a visit (save remained closed), followed by a native reset.
The last home identity/terrain loaded, the temporary destination was gone,
and an unsaved item collected abroad was absent. This does not replace broader
playtesting of every NPC conversation and shop transaction.
