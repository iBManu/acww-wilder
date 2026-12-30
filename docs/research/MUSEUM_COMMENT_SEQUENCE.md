# Museum exchange comments (2026-12-02)

Fossil assessment now runs receive -> identify -> comment -> return -> native follow-up.
The named native response is retained for one fossil; several fossils use the batch comment.
Both intermediate messages use no automatic next-message branch (attribute 0xFF).
Scene command 2 uses talk mode 0 and waits for the bubble to reach state 5 before returning
an item. Mode 4 would keep the bubble open and prevent that command from completing.
Inventory changes still happen once in the existing receive callback.

Partial donations select an exact returned-count message (1..15); accepted items are removed
through the native museum ledger and refused items remain in their original pocket slots.
Forgeries are distinguished from already represented pieces in the wording. The messages
are in translations/texts.csv for all five EUR languages and inherited English on USA Rev 1.

The heap unit now enables small-function automatic inlining. The arena reservation remains
0x13000; no additional permanent RAM was reserved. Both compiled regions must pass the
museum, item, rendering, storage and save regressions before distribution.

Automated tests cover callback order, native bubble-wait predicates, exact pocket contents,
cancel/empty/single/multiple assessments, duplicate fossil rotations, prior donations and
mixed genuine/forged donations. They do not replace a hardware conversation check.

## Related tool selector

Hold-R now opens a scene-loaded circular selector. A quick R tap retains tool cycling.
The interface uses the native bitmap font, touch or directional input, and temporary
backups of the borrowed BG graphics. The buffers are allocated only while open, and
scene teardown closes the interface before freeing its owner heap. The permanent arena
remains 0x13000 bytes; see `OUTDOOR_INTERACTIONS.md` for the shared controller.
