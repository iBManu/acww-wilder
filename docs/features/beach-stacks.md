# Beach shell stacks (EU ADMP)

All nine native shells (0x1554..0x155C) stack up to nine. Picking up another
shell merges it into a matching stack when it fits. Inventory dragging also
combines stacks, retaining any overflow. The native shell icon carries a number.
Split one requires a free pocket slot. Shells have no Eat one action.
Dropping a stack moves the whole stack; burying uses one and retains the rest.
Selling pays the original single-shell price multiplied by the quantity.

Item codes 0x1618..0x165F represent the 72 additional quantities. Each copies
its shell's native localized name, icon, model and metadata; table accessors
now cover 0x660 records. Files and the native loader reserve 0x660
records so the final eight-record cache block is complete. The new codes require this build when present in a save.
The existing fruit, extra-fruit and design codes are unchanged. This change
covers shells, not every object that can appear on the beach.

`tools/test_shell_stacks.py` checks all species and quantities, every merge and
overflow combination, split behavior, non-edible menus and all five localized
item tables. `fruit_stack.c` and `eu_fruit_menu.c` share the existing fruit stack
mechanism. No additional save archive is needed.

DeSmuME also renders all nine shell species as nine-item stacks together in the
native inventory, with the original shell icons and numeric badges.
