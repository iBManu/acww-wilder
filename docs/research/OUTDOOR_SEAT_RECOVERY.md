# Outdoor seating and Start recovery

The outdoor adapter runs the original regional indoor furniture state machine.
The exit predicate previously required ITEM_EMPTY, which rejected otherwise
walkable design tiles and loose objects. Exits now use the native town terrain
and occupancy checks, and reject cells still covered by the same seat.

Start during an outdoor furniture action is latched. While moving or rotating
furniture, the original transaction finishes first. While seated, the adapter
requests the original claim/turn/step-off sequence toward a valid exit. Only
when the player has left the furniture state is Start replayed to the original
save menu. Opening that menu does not write a save automatically.

If all three native dismount directions are obstructed, the last standing
position is revalidated and may be used for recovery. An occupied/invalid refuge
is never entered. Start also cancels the tool wheel without changing equipment
and is no longer swallowed by the furniture input filter. Ordinary event,
network, public-work and save validation remain in force.

This handles interaction/input locks while the game loop is running; a complete
CPU freeze cannot process Start.

Validation: tools/test_outdoor_interactions.py (EUR and USA Rev 1) exercises
walkable exits, blocked/covered exits, callback lifetime, deferred Start during
transactions, native unseat requests, Start replay and refuge validation.
The tool-wheel suite also checks Start dismissal without equipping an item.
An interpreter emulator check on EUR used a sideways seat, a pattern on its
exit tile, normal dismount, Start dismount and the original save-and-quit dialog.
