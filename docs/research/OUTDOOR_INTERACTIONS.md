# Outdoor furniture controller and tool wheel

The previous renderer already stored furniture and its orientation in the native town
grid. This change reuses those entries instead of introducing a second save archive.
The pocket action now uses the native translated "Place This" caption (0x29), retaining
the existing drop request, footprint validation and single pocket consumption.

The scene-loaded module resolves outdoor furniture anchors and stumps. A short
empty-handed A press enters the original approach/sit/stand action chain. Holding
A enters the original furniture grab state, whose native input handling selects
push, pull and rotation. Multiplayer sessions and the public-work escort are
excluded. Unhandled A presses fall through to the native dispatcher.

The build reads 131 verified routines and their data from the owner's clean
regional indoor overlay. A hash-checked relocation manifest keeps the original
animation and player movement instructions intact. Only room ownership and town
map services are adapted. No original ROM instructions are stored in the repository.
The 48 live player start/tick/exit callbacks are backed up and restored before the
scene module is freed. The native furniture movement controller loads the game's
original push/pull animation resources on demand. Rotation uses the original
angle interpolation routine. Room-only sound requests are suppressed when their
sound bank is unavailable outdoors.

Movement first snapshots the old footprint, temporarily removes only its own occupancy
for native terrain checks, then restores it before deciding whether to commit. A failed
validation writes nothing. Successful moves update all affected cells through the
native town-item setter. A temporary render transform follows the original furniture animation curve;
rotation follows the original angle interpolation, rather than a fixed timer. No pending interpolation is stored in the save.

Sitting now runs through the actual player request dispatcher: actions 0x25
(sit down), 0x28 (seated) and 0x2C (stand up). The scene module adapts the indoor
start/tick/exit pipeline to an outdoor seat and safe return point. Native animation
advancement, animation completion, movement/facing and request priority helpers are
used; there are no fixed sit/stand timers. The room-specific furniture/exit manager
is not invoked outdoors, and ov004 must never be loaded over ov003.

The native dispatchers copy pointer-to-member templates to BSS arrays on first use.
Changing the templates after actor creation leaves the live handlers unchanged.
The adapter therefore replaces the nine live start/tick/exit entries, preserves their
member adjustments and restores the original values before freeing the scene module.
There is no permanent modification of indoor furniture actions. EU/USA actor scratch
and current-action fields are four bytes before their KR decomp equivalents; animation
completion takes actor+0x2CC, not actor+0x2D0. These distinctions were checked in native
emulation, not inferred from the KR structure declarations.

The stand/walk furniture tick must advance the native animation even while holding A.
A claimed interaction consumes processed pad input before it can also reach an NPC;
the controller samples physical held keys. Lateral input rotates once per press, and
shoulder presses are buffered through the initial grab delay. Rotation preserves the
footprint's bounding origin while adjusting the stored anchor for negative offsets.

The shared module is linked at a virtual address and relocated into the native scene
heap. Internal ABS32 relocations are bounds checked. External leaf/lamp/motion and escort
imports are resolved against that build's linked symbols, without relocating them again.
The permanent code arena is not expanded. Wheel pixel/backup buffers are allocated only
while the wheel is visible and are released on cancellation, confirmation or teardown.

The field maps only sixteen KiB of main BG VRAM (bank F). The wheel therefore borrows
characters at 0x06000000, a transparent character at 0x06002000 and the native BG3 map
at 0x06003800. Using 0x06008000/0x0600F800 activates an invisible wheel because that
memory is not mapped in the field. The native display shadow must also be updated when
showing and hiding BG3; writing DISPCNT alone is overwritten on the next frame.

`test_outdoor_interactions.py` runs the real linked loader/controller at relocated
addresses, with native services stubbed. It covers seats, secondary-square benches,
movement, rotation, render offsets, rejected destinations, native A fallback, escort
and multiplayer guards, menu captions and inventory preservation. It also runs the
tool selector's input, relocation and exact graphics-restoration tests. These checks
do not establish native animation/terrain behaviour on hardware.

Native emulator checks (EUR, private fixture) confirmed sitting down, returning to
standing and translating a two-square exotic bench by one tile. The latest controller
was also exercised in the interpreter through its relocated scene module; a fresh
ROM is rebuilt for distribution. Physical key state is sampled while furniture owns
input because the native dispatcher can clear its processed pad copy before the tick.
Terrain queries use adjacent leading-edge cells rather than the player's position: the
native predicate rejects paths longer than one square. Console testing remains pending.

Native regression after the rework (private EUR fixture): sit-down reached action
0x28/animation 0x24; B returned to action 0x02/animation 0x00 at the original position.
A sideways input rotated a two-square exotic bench 300C -> 300D, moving its anchor
from (25,43) to (25,44) while retaining the bounding origin. A forward push then moved
that complete footprint one tile. The input and action dispatcher regressions exercise
live-table dispatch, native animation advancement and restoration on teardown.

## Stumps and validation

Hardwood, cedar and palm stumps (town item IDs 0x25, 0x5C and 0xC7) use the same
native seat entry and exit callbacks. They cannot be dragged or rotated.
In a private EUR emulator fixture, a bench and a hardwood stump both reached
native seated state 0x28 and returned through the native exit to standing state
0x02. Pushing advanced the full town footprint, and rotation progressed through
multiple intermediate angles before committing the new orientation. These checks
do not replace testing on physical hardware.

## Eight-slot tool selector

Hold R while standing to open the selector; a short R tap retains tool cycling.
All eight positions are drawn from `assets/toolwheel/wheel-slot.png`. Native item
icons and the inventory pointing hand are read from the clean regional ROM at
build time. Left/right cycle around the ring; up/down select its top/bottom and
diagonals select corners. Holding a direction repeats after a delay. A equips,
B cancels, touch picks a slot, and L switches pages while R remains held if more
than eight tools are available. Selecting an empty slot stores the held tool in
a free pocket (the virtual brush is removed without creating an item). Full
pockets reject the operation without discarding the tool. Moving uses
the inventory cursor sound, effect 0x0B.

The early action dispatcher blocks field interactions without erasing the wheel's
pending input. Tests cover that ordering, empty-slot confirmation, inventory
transactions, and exact restoration of the borrowed VRAM, palette and BG settings.
The graphics add 3,744 bytes to the temporary wheel buffer only; no permanent
heap/code arena enlargement is required.

### Background-mode regression

The selector borrows main BG1 (native layer 0), which is a text background in every
main-engine mode. BG3 can be affine and must not be interpreted as a text tilemap.
Its character and screen pointers include DISPCNT's independent global base offsets.
Regression tests cover modes 0, 2 and 5, distinct character/screen base combinations,
unchanged BG3 configuration, and full VRAM/control restoration on cancel.

### Selector transitions

The eight slots expand from the centre over eight ticks and contract on R release,
B, or confirmation. Release cancels without changing tools. The native equip/store
request runs after the closing animation, with inventory revalidation. Initial
selection points at the currently held tool, including its page, or slot zero when
empty-handed. The pointing hand glides to its destination over four ticks. Scene
teardown restores resources immediately without committing pending selections.

## Wheel idle animation and audio regression

The open selector advances the native body animation once per action tick without
running the standing input dispatcher. It does not draw labels in its centre.
Linked EUR/USA tests check animation advancement while native actions stay blocked.
A native EUR probe confirmed the animation frame continues changing with R held.

## Outdoor furniture sound

The outdoor map adapter emits the original generic furniture drag (0x4C1) and
rotation (0x4C4) cues only after a move/rotation is accepted. At build time only
two sequence entries and their original streams are appended to common SSAR 0.
All original banks, wave archives, file IDs, INFO records and old sequences remain
byte-identical. The aliases use native player 11, whose transient heaps are already
reserved by the outdoor sound scene, to load the original banks on demand.
Regional aliases are EUR 210/211 and USA Rev 1 469/470. Resident sequence growth is
40 bytes; neither permanent code arenas nor the shared sound bank are enlarged.

The previous common-bank expansion suppressed native field sounds, including
digging. Native EUR A/B audio captures isolated actor audio by disabling its emitter
only in a private control run: the faulty build had peak difference 7, whereas the
corrected digging test exceeded 5,000. Drag and turn aliases also produced nonzero
isolated audio, with no native panic. No diagnostic RAM patches ship in the ROM.
