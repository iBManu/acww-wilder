# Calendar inventory page (EU ADMP)

**Current status:** town history and offline visits are disabled. The home-only storage tab and calendar tab are active. Historical implementation notes below about the town flag do not describe an available feature. See [the current player guide](../GUIA_SISTEMAS.md).

The native inventory toolbar has two additional buttons on its left: a calendar
and a town flag. Touch them to open the corresponding page. The existing pocket,
design, encyclopedia and other tabs remain in their native positions. Touch
another tab to switch, or B/X/Close to close the inventory.

The same monthly calendar remains available from the bulletin board's Calendar
button or X. Weeks start on Monday. L/R and Previous/Next change month; Today
returns to the current date. Touch a day or use the directional pad. A or touching
the event line cycles all entries on that date, with a current/total indicator.
B/X/Posts returns to announcements when opened at the board.

Birthdays use the current town's eight resident slots and native birthday data.
Native rules mark tournaments, flea markets, La-Di-Day, Yay Day, Flower Fest,
fireworks, Acorn Festival, Bright Nights and New Year. Saturday concerts,
Halloween (31 October) and Christmas (25 December) are informational marks.
The calendar does not activate events. Date range is 2000..2099.

## Translation and rendering

The active game language selects ENG, FRN, GER, ITA or SPN resources, including
native localized villager names. Edit translations/calendar.csv,
calendar_buttons.csv and visited_towns.csv, preserving keys/order and limits,
then rebuild. The compact native-font renderer transliterates accents to their
unaccented forms. Button captions must fit 36 pixels.

The inventory uses the original bulletin paper/frame on sub BG3 and retains the
inventory's native toolbar. The standalone bulletin retains its main BG3 and
native controls. Original paper pin tiles 318/319 are preserved above the canvas.
The empty top-left canvas tile must remain blank because it also clears paper
margins. The native board's post bitmaps and captions are restored on return.

The board's overlay 113 is relocated by 0x400 to 0x02295F20 so it can coexist
with parent inventory overlay 90. calendar_relocate.py adjusts its literal
pointers, external Thumb branches, overlay constructor metadata and ARM9 factory
profile. The native pocket child uses a separate, higher address range.

## Town history

The town flag lists visited destinations with completed visit counts and last
return dates. L/R or Previous/Next changes pages; touch a row or use Up/Down to
select it. A visit is counted only after returning home successfully. Cancelled
or failed trips and power-offs do not add visits. History is shared by the town
and saved with the ATF6 archive; save normally after returning. Destination
state remains temporary, as described in municipal-ambassadors.md.

## Verification

The linked ARM suite checks all months in 2000..2099, native festival rules,
resident birthdays, all five resources, multiple-entry navigation, preserved pin
tiles, restored announcements, allocation fallback and cleanup. DeSmuME checks
the actual inventory parent/child lifecycle and native board interaction. A
physical DS has not been used for these additions.
