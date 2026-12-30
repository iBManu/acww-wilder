"""Regressions for overlay aliases that can compile but jump into unrelated data."""
from port_runtime_map import origin

# The field shape lookup was initially inferred as an indoor function. Both
# overlays occupy this address, so matching bytes in the wrong overlay is unsafe.
assert origin('ftr_shared.h',0x022235BC)==('ov003',0x022235BC,None)
assert origin('ftr_shared.h',0x022085DC)==('ov003',0x022085DC,None)
assert origin('tree_shake.c',0x02208430)==('ov003',0x02208430,None)
assert origin('eu_exotic_fruit.c',0x0225C5C8)==('ov051',0x0225C5C8,None)
# Calendar and catalog pointers are written for their relocated runtime base;
# the old storage overlay uses the same RAM range without that relocation.
assert origin('eu_calendar.c',0x02299DB0)==('ov113',0x022970B0,113)
assert origin('catalog.c',0x022998DC)==('ov142',0x02296BDC,142)
assert origin('ui.c',0x02299DB0)==('ov102',0x02299DB0,None)
assert origin('eu_public_field.c',0x02296364)==('ov130',0x02296364,None)
assert origin('eu_fruit_menu.c',0x02295FD4)==('ov094',0x02295FD4,None)
print('PASS: field/indoor alias, relocated menu context and shared keypad/inventory dependencies.')
