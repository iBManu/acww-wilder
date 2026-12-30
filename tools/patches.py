"""
Declarative patch table for AC:WW+ (EU ADMP). Read by tools/build_rom.py.

Each patch: (module, address, kind, expected_hex, value, note)
  module  : "arm9" (main, loads at 0x02000000) or "ovNNN"
  kind    : "bl"    -> Thumb BL at address to payload symbol `value`
            "bytes" -> raw bytes `value` (hex string)
            "ptr"   -> u32 pointer to payload symbol `value` (Thumb bit set)
            "dptr"  -> u32 pointer to payload data symbol `value`
  expected: vanilla bytes at address (hex), checked before patching
"""

FRUIT_ITEM_CLAMPS = (0x02061B40, 0x02061B7C, 0x02061C48, 0x02061D14, 0x02061DE0, 0x02061EAC,
                     0x02061F74, 0x02061FC0, 0x02061FFC, 0x020620B0, 0x020620EC, 0x020621D8,
                     0x02062214, 0x02062250, 0x0206228C, 0x020622C8, 0x02062304, 0x020623B8)

PATCHES = [
    # --- Feature 1: furniture outdoors (src/outdoor_furniture.c) ---
    ("ov003", 0x022212C2, "bl", "90300068", "hook_ov003_draw_item", "item draw loop, cat 1/3/4 branch"),
    ("ov003", 0x022212C6, "bytes", "2af6", "18e0", "b 0x022212FA (skip the vanilla icon path)"),
    ("ov003", 0x02220ADA, "bl", "24f6fbfc", "hook_ov003_teardown", "outdoor scene teardown"),
    ("arm9", 0x020B2A90, "bl", "70f162fd", "hook_ov003_item_shape", "town_query_item_shape -> ov003_item_shape"),
    ("arm9", 0x02042DB4, "bl", "00f006f8", "hook_outdoor_drop_item", "outdoor drop -> func_02042dc4"),
    ("arm9", 0x02042B7A, "bl", "00f04bf8", "hook_field_put_spot_check", "field_put_spot_find -> spot check"),
    ("arm9", 0x02044CEA, "bl", "00f063fd", "hook_tree_drop_item", "tree_shake_nonfruit_drop -> item put request"),
    ("arm9", 0x0200FAF0, "bl", "f8f174fd", "hook_ov003_act_on_target", "player_act_on_target_dispatch -> ov003 A handler"),
    # Sitting outdoors: the action tables' entries for 0x25 / 0x28 / 0x2C (ov004 handlers) -> trampolines
    ("arm9", 0x020D7074, "ptr", "21542202", "sit_start_25", "action 0x25 start -> ov004 or town sit"),
    ("arm9", 0x020D6704, "ptr", "31532202", "sit_tick_25", "action 0x25 tick -> ov004 or town sit"),
    ("arm9", 0x020D72CC, "ptr", "cd532202", "sit_exit_25", "action 0x25 exit -> ov004 or town sit"),
    ("arm9", 0x020D6B84, "ptr", "ed532202", "sit_remote_25", "action 0x25 remote -> ov004 or town sit"),
    ("arm9", 0x020D705C, "ptr", "2d4e2202", "sit_start_28", "action 0x28 start -> ov004 or town sit"),
    ("arm9", 0x020D6A7C, "ptr", "814c2202", "sit_tick_28", "action 0x28 tick -> ov004 or town sit"),
    ("arm9", 0x020D72B4, "ptr", "094e2202", "sit_exit_28", "action 0x28 exit -> ov004 or town sit"),
    ("arm9", 0x020D6BAC, "ptr", "194e2202", "sit_remote_28", "action 0x28 remote -> ov004 or town sit"),
    ("arm9", 0x020D703C, "ptr", "4d482202", "sit_start_2C", "action 0x2c start -> ov004 or town sit"),
    ("arm9", 0x020D66CC, "ptr", "f9462202", "sit_tick_2C", "action 0x2c tick -> ov004 or town sit"),
    ("arm9", 0x020D729C, "ptr", "dd472202", "sit_exit_2C", "action 0x2c exit -> ov004 or town sit"),
    ("arm9", 0x020D6CE4, "ptr", "1d482202", "sit_remote_2C", "action 0x2c remote -> ov004 or town sit"),

    # --- Feature 8: Nookington's without a visitor purchase ---
    # shop_visitor_sale_flag_test (only caller: shop_next_stage) -> movs r0,#1; bx lr
    ("arm9", 0x020AEA8C, "bytes", "01480721", "01207047", "Nookington's: visitor-purchase flag always set"),
    # nook_daily_restock: the sale day, evening sale and spotlight (rare) item need 2+ residents; also allow 1
    # (the other condition, a resident who finished Nook's part-time job, player flag 1 clear, is kept)
    ("arm9", 0x020AE8AA, "bytes", "17d0", "c046", "Nook sales / spotlight item: residents == 1 no longer skips them"),

    # --- Feature 7: monkeys obtainable ---
    # Species table 0x020CC9B8 (150 x 0x4E), +0x4B move class: 0 starter or move-in, 1 move-in only, 2 never.
    # Champ, Nana, Simon, Tammi, Monty, Elise (0x90-0x95) are class 2 in vanilla -> class 0.
    ("arm9", 0x020CF5E3, "bytes", "02", "00", "Champ (species 0x90) class 2 -> 0"),
    ("arm9", 0x020CF631, "bytes", "02", "00", "Nana (species 0x91) class 2 -> 0"),
    ("arm9", 0x020CF67F, "bytes", "02", "00", "Simon (species 0x92) class 2 -> 0"),
    ("arm9", 0x020CF6CD, "bytes", "02", "00", "Tammi (species 0x93) class 2 -> 0"),
    ("arm9", 0x020CF71B, "bytes", "02", "00", "Monty (species 0x94) class 2 -> 0"),
    ("arm9", 0x020CF769, "bytes", "02", "00", "Elise (species 0x95) class 2 -> 0"),

    # --- Feature 6: tools swapped / put away with L/R (src/tool_swap.c) ---
    # Action 2 (stand) tick: rodata pair {fn, 0} copied into the action tick table by func_02005368.
    ("arm9", 0x020D65A4, "ptr", "69cc0002", "hook_player_stand_tick", "stand tick -> tool swap poll"),
    ("arm9", 0x020D6804, "ptr", "d9c30002", "hook_player_action05_tick", "action 5 (item-selected pose) tick -> back to stand after an L/R equip"),
    ("arm9", 0x020D6634, "ptr", "39950002", "hook_player_action3f_tick", "action 0x3F (equip) tick -> buffer L/R taps"),
    ("arm9", 0x020D680C, "ptr", "71c40002", "hook_player_skid_tick", "action 4 (skid) tick -> buffer L/R taps"),
    ("arm9", 0x020D6814, "ptr", "c9c60002", "hook_player_walk_tick", "action 3 (walk) tick -> buffer L/R taps"),

    # --- Feature 5: shake trees with a rod or net equipped (src/tree_shake.c) ---
    # func_ov003_022085dc (A-button use handler) -> func_ov003_02208430 (dispatch by tool kind), 8 calls
    ("ov003", 0x022085FE, "bl", "fff717ff", "hook_ov003_use_dispatch", "use handler -> dispatch"),
    ("ov003", 0x02208696, "bl", "fff7cbfe", "hook_ov003_use_dispatch", "use handler -> dispatch"),
    ("ov003", 0x022086B8, "bl", "fff7bafe", "hook_ov003_use_dispatch", "use handler -> dispatch"),
    ("ov003", 0x022086D6, "bl", "fff7abfe", "hook_ov003_use_dispatch", "use handler -> dispatch"),
    ("ov003", 0x022087FC, "bl", "fff718fe", "hook_ov003_use_dispatch", "use handler -> dispatch"),
    ("ov003", 0x022088A8, "bl", "fff7c2fd", "hook_ov003_use_dispatch", "use handler -> dispatch"),
    ("ov003", 0x02208916, "bl", "fff78bfd", "hook_ov003_use_dispatch", "use handler -> dispatch"),
    ("ov003", 0x02208946, "bl", "fff773fd", "hook_ov003_use_dispatch", "use handler -> dispatch"),

    # --- Feature 3: skin tone on the upstairs phone (src/skin_tone.c, text in tools/file_patches.py) ---
    ("ov004", 0x0222D5A6, "bytes", "0322", "0422", "Service Center choices: cancel index 3 -> 4 (5 entries)"),
    ("ov004", 0x0222D5EC, "dptr", "78192502", "g_phone_choice_list", "upstairs Service Center choice list"),
    ("ov004", 0x0222D4A8, "dptr", "78392402", "g_phone_next_msg", "upstairs Service Center choice -> message"),
    ("ov004", 0x0222D5B2, "bytes", "0222", "0322", "Service Center (walked upstairs): cancel index 2 -> 3"),
    ("ov004", 0x0222D5F0, "dptr", "80192502", "g_phone_choice_list_awake", "walked-upstairs Service Center choice list"),
    ("ov004", 0x0222D4AC, "dptr", "74392402", "g_phone_next_msg_awake", "walked-upstairs Service Center choice -> message"),
    ("ov004", 0x02251A04, "ptr", "45d52202", "hook_phone_msg_open", "phone talk message-open callback (table)"),
    ("ov004", 0x0222D9D8, "ptr", "45d52202", "hook_phone_msg_open", "phone talk message-open callback (registered from this literal)"),
    ("arm9", 0x0200DF00, "bl", "02f06cfe", "hook_player_tan_level", "actor init -> player_tan_level"),
    ("arm9", 0x0200FC6E, "bl", "00f0b5ff", "hook_player_tan_level", "player_setup -> player_tan_level"),

    # --- Feature 4: shoe / sock colours (src/body_colors.c) ---
    ("arm9", 0x0200DF10, "bl", "00f03cf9", "hook_player_body_loader", "actor init -> player_body_loader"),

    # --- Feature 2: transparent colour in patterns (src/pattern_alpha.c) ---
    ("arm9", 0x02071864, "bl", "e4f75cf8", "hook_design_tex_upload", "design_textures_build: player design upload"),
    # editor (ov123) L/R colour cycle includes colour 0 (transparent): L wraps at 0, R wraps 15 -> 0
    ("ov123", 0x02295E58, "bytes", "0129", "0029", "editor L: cmp r1,#1 -> #0 (1 -> 0 -> 15)"),
    ("ov123", 0x02295E90, "bytes", "0121", "0021", "editor R: wrap 15 -> 0 (was -> 1)"),

    # --- Bell bags picked up go to the wallet (src/heap/bells_pickup.c) ---
    ("arm9", 0x02009F6C, "bl", "00f0c8fc", "hook_pick_up_flow", "player_action_1b_tick -> pick-up flow"),
    ("arm9", 0x0200A848, "bl", "00f05af8", "hook_pick_up_flow", "player_action_19_tick -> pick-up flow"),
    ("ov003", 0x0220CD4E, "bl", "8cf68ffb", "hook_dig_pocket_put", "action 0x60 (shovel put-away) -> pocket_put_item"),

    # --- Several items for Blathers in one go (src/heap/museum_bulk.c) ---
    ("ov101", 0x0229A6A8, "ptr", "559b2902", "hook_picker_grid", "slot picker sub-state 6 (d-pad grid): X marks"),
    ("ov047", 0x0225EC38, "ptr", "c5d12502", "hook_blathers_open_donate", "choice -> open the donation picker"),
    ("ov047", 0x0225EC20, "ptr", "9dd12502", "hook_blathers_open_assess", "choice -> open the assessment picker"),
    ("ov047", 0x0225EC28, "ptr", "9dd12502", "hook_blathers_open_assess", "choice -> open the assessment picker"),
    ("ov047", 0x0225EC78, "ptr", "49dd2502", "hook_blathers_donate_picked", "after the donation picker"),
    ("ov047", 0x0225EC70, "ptr", "a9dc2502", "hook_blathers_assess_picked", "after the assessment picker"),
    ("ov047", 0x0225ED48, "ptr", "edd12502", "hook_blathers_step", "Blathers' talk step (vtable)"),

    # --- Fruit stacks up to 9 (src/heap/fruit_stack.c, records in tools/file_patches.py) ---
    # item_info accessors clamp an index >= 0x56E to 0x56D ("garbage"): allow the 40 stack records 0x56E..0x595
    *[("arm9", a, "bytes", "6e050000", "96050000", "item_info clamp: index < 0x596")
      for a in FRUIT_ITEM_CLAMPS],
    # item_value entry -> ldr r3, =hook_item_value; bx r3 (the hook runs the 4 moved instructions itself)
    ("arm9", 0x0204BF98, "bytes", "10b584b0", "004b1847", "item_value -> hook_item_value (jump)"),
    ("arm9", 0x0204BF9C, "ptr", "041c00a8", "hook_item_value", "item_value -> hook_item_value (address)"),
    ("ov096", 0x0229B508, "bl", "fff746fb", "hook_equip_kind", "pockets: held item dropped on the player -> kind"),
    ("ov096", 0x0229CFC0, "bl", "fdf7eafd", "hook_equip_kind", "pockets: held item dropped on the player -> kind"),
    ("ov096", 0x0229D61E, "bl", "fdf7bbfa", "hook_equip_kind", "pockets: held item dropped on the player -> kind"),
    ("ov096", 0x0229AA1C, "bl", "faf53afa", "hook_queue_eat", "pockets: eat the held item"),
    ("ov096", 0x0229C474, "bl", "f8f50efd", "hook_queue_eat", "pockets: eat the slot's item"),
    ("ov096", 0x0229C65A, "bl", "fef7f9f9", "hook_equip_result", "pockets: held item after eating"),
    ("ov096", 0x0229C484, "bl", "fff7e2fb", "hook_eat_slot_clear", "pockets: slot after eating"),
    ("arm9", 0x02043D24, "bl", "00f014f8", "hook_bury_field_ids", "item put in a hole -> what it plants"),
    ("ov098", 0x0229F198, "bl", "fcf758fd", "hook_eat_slot_clear", "pockets: slot after burying its item"),
]


# The EU batch tray replaces the old X-mark mode. Other releases keep the original picker until ported.
EU_REPLACED_HOOKS = {
    "g_phone_choice_list_awake", "g_phone_next_msg_awake", "hook_phone_msg_open",
    "hook_picker_grid", "hook_blathers_open_donate", "hook_blathers_open_assess",
    "hook_blathers_donate_picked", "hook_blathers_assess_picked", "hook_blathers_step",
}
EU_REPLACED_SITES = {("ov003", 0x022212C2), ("ov003", 0x02220ADA), ("ov004", 0x0222D5B2), ("arm9", 0x020B2A90)} | {("arm9", addr) for addr in FRUIT_ITEM_CLAMPS}
EU_PATCHES = [
    ("arm9", 0x02062698, "bytes", "00060000", "c0060000", "Load expanded item tables with complete eight-record cache blocks"),
    ("arm9", 0x0200C81E, "bl", "03f0ddfb", "hook_public_player_action", "Handle escort actions ahead of normal field interactions"),
    ("arm9", 0x0200CDBC, "bl", "03f00ef9", "hook_public_player_action", "Guard local movement interactions during works escort"),
    ("ov003", 0x022092F2, "bl", "06f673fe", "hook_public_player_action", "Guard the outdoor actor's interactions during works escort"),
    ("arm9", 0x020B511A, "bl", "00f067f9", "hook_public_exit_commit", "Refuse the vanilla warp request during the street escort"),
    ("arm9", 0x0209EB78, "bl", "9ef724ff", "hook_public_save_request", "Suspend the save menu while looking for a work site"),
    ("ov003", 0x02217B8C, "bl", "9df680fa", "hook_public_building_exit", "Keep the player outdoors during an escort"),
    ("arm9", 0x0203DFEC, "bl", "77f050f8", "hook_public_building_exit", "Block entrance actions while looking for a work site"),
    ("arm9", 0x02002DA0, "bl", "faf722eb", "hook_public_preview_actor", "Hide the player in the works preview"),
    ("ov003", 0x022212C2, "bl", "90300068", "hook_exotic_ground_draw", "Draw exotic fruit using custom polygon shapes"),
    ("ov003", 0x02220ADA, "bl", "24f6fbfc", "hook_exotic_field_teardown", "Release exotic fruit shapes on leaving the field"),
    ("arm9", 0x02004E66, "bl", "1bf2c3fc", "hook_exotic_pickup_draw", "Keep exotic fruit appearance in the player pickup pose"),
    ("ov003", 0x0221EF94, "bl", "00f0dcf8", "hook_exotic_drop_animation", "Read the fruit species at the shaken tree"),
    ("ov003", 0x0221F216, "bl", "fef73ff8", "hook_exotic_spawn_falling", "Carry the exotic fruit ID through the falling animation"),
    ("ov003", 0x0221D71A, "bl", "04f023fc", "hook_exotic_draw_moving_fruit", "Use the exotic model for fruit falling from the tree"),
    ("ov003", 0x0222087C, "bl", "01f072fb", "hook_exotic_draw_moving_fruit", "Use the exotic model during pickup and drop animations"),
    ("ov003", 0x0221DA00, "bl", "03f094ff", "hook_exotic_shaking_tree", "Keep the fruit species while the tree shakes"),
    ("ov003", 0x02221CC4, "bl", "00f04ef9", "hook_exotic_draw_moving_fruit", "Draw exotic fruit on broadleaf branches"),
    ("ov003", 0x02221B06, "bl", "00f02dfa", "hook_exotic_draw_moving_fruit", "Draw bananas on palm branches"),
    ("ov117", 0x022961EC, "bl", "00f092fa", "hook_public_map_bridges", "Draw the original bridge icons from the current town layout"),
    ("ov117", 0x02295F30, "bl", "00f070f8", "hook_public_map_pixels", "Mark the existing campsite on the town map"),
    ("ov130", 0x02296AFE, "bl", "d9f511f9", "hook_seed_quantity_label", "Use a seed unit label only for Verdina purchases"),
    ("ov131", 0x02297486, "bl", "fef76fff", "hook_public_bank_limits", "Bound the visitor native quantity keypad to nine seeds"),
    ("ov131", 0x02297422, "bl", "c9f5aff8", "hook_public_bank_due", "Use project balance in the native mortgage keypad"),
    ("ov131", 0x02297618, "bl", "d7f502fd", "hook_public_bank_cancel", "Discard the works keypad context on cancel"),
    ("ov131", 0x0229767E, "bl", "fff74dfe", "hook_public_bank_pay", "Route the exact payment to the correct balance"),
    ("ov054", 0x0225E23E, "bl", "57f6d5f8", "hook_public_escort_arrival", "Load the plaza directly for the works escort"),
    ("ov054", 0x0225E20A, "bl", "53f6c7f8", "hook_public_hall_departure", "Use the hall door without starting a move by taxi"),
    ("ov054", 0x0225EE10, "ptr", "21d02502", "hook_public_hall_line_end", "Walk out with the clerk after accepting a project"),
    ("ov054", 0x0225EED8, "ptr", "25cd2502", "hook_public_hall_answer", "Public works at the civic counter"),
    ("ov003", 0x0223275C, "bl", "08f68ef8", "hook_public_preview_focus", "Center the works preview on the structure"),
    ("ov003", 0x02220C82, "bl", "2ef621f8", "hook_public_preview_item", "Hide removable scenery in the works preview"),
    ("ov003", 0x02220EAA, "bl", "00f015fd", "hook_public_preview_tree", "Draw exotic trees by saved species"),
    ("ov003", 0x0221B400, "bl", "3af69af9", "hook_public_draw_acre", "Draw prospective bridge terrain during the works preview"),
    ("arm9", 0x020B2A90, "bl", "70f162fd", "hook_public_item_shape", "Campsite collision without modifying the item grid"),
    ("arm9", 0x0204CB3A, "bl", "01f053fa", "hook_public_town_sources", "Apply due bridge works before loading town terrain"),
    ("arm9", 0x0207B22C, "bl", "00f04afb", "hook_public_camp_day", "Schedule camping visitors and move-ins"),
    ("ov017", 0x0225C16A, "bl", "59f679f9", "hook_public_camp_room_init", "Use the tent interior without Katrina for campsite visits"),
    ("ov004", 0x0222F032, "bl", "25f6c9fc", "hook_public_camp_room_draw", "Show the visiting villager inside the campsite"),
    ("arm9", 0x02069D94, "bl", "3ff032fa", "hook_public_camp_choices", "Show the actual residents in the campsite menu"),
    ("arm9", 0x02069E56, "bl", "3ff0d1f9", "hook_public_camp_choices", "Show the last page of campsite residents"),
    *[("arm9", addr, "bytes", "6e050000", "c0060000", "Include tools, fruit and beach shell stacks in item records")
      for addr in FRUIT_ITEM_CLAMPS],
    ("arm9", 0x0204C58C, "bytes", "0520", "0b20", "Choose the town fruit from all eleven species"),
    ("ov051", 0x0225C912, "bl", "0bf625fa", "hook_taxi_fruit_prompt", "Ask about fruit after confirming the character"),
    ("ov051", 0x0225C99E, "bl", "0bf6dff9", "hook_taxi_fruit_prompt", "Ask about fruit after confirming the character"),
    ("ov051", 0x0225CDE6, "bl", "0af6bbff", "hook_taxi_fruit_prompt", "Ask about fruit after confirming the character"),
    ("ov051", 0x0225CE2A, "bl", "0af699ff", "hook_taxi_fruit_prompt", "Ask about fruit after confirming the character"),
    ("ov051", 0x0225D91C, "ptr", "c9c52502", "hook_taxi_fruit_answer", "Read the native fruit choice"),
    ("arm9", 0x0204C5B4, "bl", "fff744ff", "hook_exotic_town_trees", "Create the native fruit trees"),
    ("arm9", 0x0204BFF4, "bl", "00f0c6f8", "hook_exotic_is_fruit", "Use fruit pricing for new species"),
    ("arm9", 0x0204C008, "bl", "00f0aef8", "hook_exotic_fruit_id", "Check whether its species is local"),
    ("ov003", 0x0221AAFC, "bl", "47f6fafe", "hook_exotic_sign_name", "Name the native fruit on town signs"),
    ("arm9", 0x02045064, "bl", "00f0a6fb", "hook_exotic_tile_put", "Record new species when planting a granted tree"),
    ("arm9", 0x02044D48, "bl", "00f05af8", "hook_exotic_drop_item", "Harvest the planted species"),
    ("ov121", 0x0229816C, "bl", "fff754fe", "hook_brush_buttons", "Enable the brush button only in the local town"),
    ("ov121", 0x02297E38, "bytes", "c520", "f920", "Load the brush and page button tiles"),
    ("ov121", 0x02298172, "bl", "fff7dbfd", "hook_dp_menu_start", "Open the town design gallery"),
    ("arm9", 0x0206E426, "bl", "cef7fff9", "hook_dp_load_backdrop", "Read a saved gallery backdrop directly"),
    ("arm9", 0x0206E5B2, "bl", "cef739f9", "hook_dp_queue_backdrop_texture", "Queue the selected gallery backdrop"),
    ("arm9", 0x0206E5F8, "bl", "2af088f8", "hook_dp_save_backdrop", "Save the gallery backdrop reference"),
    ("ov121", 0x022986C6, "bl", "fff745fc", "hook_dp_menu_end", "Close the town design gallery"),
    ("ov121", 0x022988B0, "ptr", "dd792902", "hook_dp_keys", "Select designs or navigate the gallery by buttons"),
    ("ov121", 0x022988D0, "ptr", "bd7c2902", "hook_dp_touch", "Touch the design gallery buttons"),
    ("ov121", 0x02297F04, "bl", "fef768fd", "hook_dp_popup", "Show the archive design name"),
    ("ov121", 0x02296A24, "bl", "dbf5bafa", "hook_dp_in_order", "Read the name from the displayed design page"),
    ("ov121", 0x02297D62, "bl", "daf51bf9", "hook_dp_in_order", "Read the image from the displayed design page"),
    ("ov121", 0x02297DAA, "bl", "daf5f7f8", "hook_dp_in_order", "Read the palette from the displayed design page"),
    ("ov125", 0x0229BC14, "bl", "fff75efe", "hook_dp_shop_start", "Open the Able Sisters design pages"),
    ("ov125", 0x0229BC6E, "bl", "fff7a3fe", "hook_dp_shop_background", "Enable the arrows while loading the shop background"),
    ("ov124", 0x0229A944, "bl", "67f586fe", "hook_dp_shop_screen", "Lay out the shop arrows with the shared inventory graphics"),
    ("ov125", 0x0229C008, "ptr", "4db62902", "hook_dp_shop_keys_alt", "Handle shop paging before selecting a design"),
    ("ov125", 0x0229C010, "ptr", "cdb62902", "hook_dp_shop_keys", "Change the shop design page with L and R"),
    ("ov125", 0x0229C018, "ptr", "b5b72902", "hook_dp_shop_touch", "Handle the shop page arrows on the touch screen"),
    ("ov125", 0x0229BFE8, "ptr", "55b82902", "hook_dp_shop_touch_alt", "Handle the arrows after a touch selection"),
    ("ov125", 0x0229B322, "bl", "d6f53bfe", "hook_dp_shop_pattern", "Read the shop design name"),
    ("ov125", 0x0229B91C, "bl", "d6f53efb", "hook_dp_shop_pattern", "Read the shop design image"),
    ("ov125", 0x0229B964, "bl", "d6f51afb", "hook_dp_shop_pattern", "Read the shop design palette"),
    ("ov004", 0x02221094, "bl", "4ff6fcfe", "hook_dp_flag_swap", "Exchange the selected archived drawing with the town flag"),
    ("ov004", 0x022211BA, "bl", "4ff6dbff", "hook_dp_flag_copy", "Copy the selected archived drawing to the town flag"),
    ("ov125", 0x0229B184, "bl", "d3f566ff", "hook_dp_shop_select", "Remember the selected design page and slot"),
    ("ov126", 0x0229B066, "bl", "d3f5f5ff", "hook_dp_shop_select_native", "Reset the page for the stock selector"),
    ("ov126", 0x0229B250, "bl", "d6f5a4fe", "hook_dp_name_read", "Load the archived design name in the naming screen"),
    ("ov126", 0x0229B12A, "bl", "d7f57df8", "hook_dp_name_write", "Save the name on the same archive page as the drawing"),
    ("ov123", 0x02297AB8, "bl", "daf570fa", "hook_dp_editor_pattern", "Open the selected extra design in the editor"),
    ("ov123", 0x022974BC, "bytes", "0228", "211c", "Pass the editor along with the design mode"),
    ("ov123", 0x022974BE, "bl", "02d00328", "hook_dp_editor_commit", "Save the design in its selected slot"),
    ("ov123", 0x022974C2, "bytes", "04d006e0201c", "002806d0f0e7", "Report success only after a successful archive write"),
    *[("ov121", addr, "bl", old, "hook_brush_design", "Equip the brush with the selected design")
      for addr, old in ((0x02297854, "fff780fc"), (0x02297BEA, "fff7b5fa"))],
    ("ov121", 0x02296D32, "bl", "fff70ffa", "hook_brush_design_worn", "Replace the brush with a design umbrella without storing it"),
    ("ov096", 0x02299DDA, "bl", "00f0b3fe", "hook_brush_takeoff_worn", "Put the brush away with no free pocket required"),
    ("arm9", 0x02094EDA, "bl", "74f76ffc", "hook_brush_equip_request", "Equip the brush through state 3F"),
    ("arm9", 0x0200966C, "bytes", "a7130000", "a8130000", "Allow the brush's equip request ordinal"),
    *[("arm9", addr, "bytes", "6e150000", "97150000", "Include the brush in the held item lookup")
      for addr in (0x02061A18, 0x02061A74, 0x020625E4)],
    ("arm9", 0x020CBA3F, "bytes", "00", "32", "Brush model ordinal"),
    ("arm9", 0x020CBA7F, "bytes", "00", "2b", "Brush has a rigid model"),
    ("arm9", 0x020CBAFE, "bytes", "0000", "3701", "Brush uses the shovel's held pose"),
    ("arm9", 0x0205E56A, "bl", "00f0f1f9", "hook_brush_load_model", "Build the brush model"),
    ("arm9", 0x02010048, "bl", "fff744fd", "hook_brush_act", "Paint the tile the brush is aimed at"),
    ("ov003", 0x0220C70E, "bl", "00f001f9", "hook_brush_face", "Keep the brush user facing the same way"),
    ("ov003", 0x0220C72C, "bl", "02f6c6fb", "hook_brush_follow", "Keep the brush user standing in place"),
    ("ov003", 0x0220C738, "bl", "00f006f8", "hook_brush_end", "Return control when the brush stroke finishes"),
    ("ov003", 0x0220C714, "bl", "00f07cf8", "hook_brush_stroke", "Paint instead of watering on the brush stroke"),
    ("ov004", 0x0222D5B2, "bytes", "0222", "0422", "Service Center: cancel selects the fifth answer"),
    ("ov004", 0x0222D5F0, "dptr", "80192502", "g_attic_phone_choices", "Offer attic settings in the Service Center"),
    ("ov004", 0x0222D4AC, "dptr", "74392402", "g_attic_phone_next", "Open attic settings"),
    ("ov004", 0x02251A04, "ptr", "45d52202", "hook_attic_phone_after", "Offer the attic settings submenu"),
    ("ov004", 0x0222D9D8, "ptr", "45d52202", "hook_attic_phone_after", "Offer the attic settings submenu (receiver)"),
    ("ov004", 0x02251A08, "ptr", "c1d22202", "hook_attic_phone_answer", "Handle the selected attic setting"),
    ("ov004", 0x0222D9BC, "ptr", "c1d22202", "hook_attic_phone_answer", "Handle the selected attic setting (receiver)"),
    ("arm9", 0x0204C75C, "bl", "00f0d8f9", "hook_attic_map_sources", "Load the attic furniture on both layers"),
    ("arm9", 0x0204C694, "bl", "00f0e6fa", "hook_attic_map_free", "Keep the attic furniture before discarding its scene"),
    ("arm9", 0x020E31C4, "ptr", "09150a02", "hook_attic_write_town", "Write attic furniture before checksumming the town image"),
    ("arm9", 0x020A3948, "bl", "fdf7d4fb", "hook_attic_load_town", "Discard the cached furniture when loading a town"),
    *[("arm9", address, "bl", old, "hook_attic_room_cells", "Keep furniture switch and step state in the attic")
      for address, old in ((0x020526A2, "00f05ff8"), (0x020526CA, "00f04bf8"), (0x020526F2, "00f037f8"),
                           (0x02052720, "00f020f8"), (0x02052746, "00f00df8"))],
    *[("ov096", address, "bl", old, "hook_attic_can_drop", "Offer indoor placement only for furniture in the attic")
      for address, old in ((0x022996AA, "00f06ffd"), (0x0229A0A6, "00f071f8"), (0x0229ADA6, "fff7f1f9"))],
    *[("ov096", address, "bl", old, "hook_attic_start_drop", "Validate the item before starting an attic drop")
      for address, old in ((0x0229A0C6, "00f021f8"), (0x0229ADEE, "fff78df9"))],
    ("ov096", 0x0229A166, "bl", "1bf631fb", "hook_attic_house_room", "Use the indoor placement flow in the attic"),
    ("ov004", 0x02237684, "bl", "7ef6a2f8", "hook_attic_house_room", "Find nearby spots for attic furniture"),
    ("ov004", 0x02237978, "bl", "f9f5e6fc", "hook_attic_floor_tile", "Keep feet of new furniture clear of beds and stairs"),
    ("ov004", 0x0220AB3C, "bl", "26f604fc", "hook_attic_floor_tile", "Protect beds and stairs when moving furniture"),
    ("ov004", 0x0220A96A, "bl_r5", "aaf62fff", "hook_attic_can_move_object", "Only move player-placed furniture in the attic"),
    ("ov004", 0x0222202E, "bl", "93f6cdfb", "hook_attic_house_room", "Use the room's B-button pickup"),
    ("ov004", 0x0222204E, "bl", "15f017fe", "hook_attic_find_pickup", "Exclude the permanent beds from pickup"),
    ("arm9", 0x0200B73C, "bl", "aaf046f8", "hook_attic_house_room", "Keep the full-pocket check for floor furniture"),
    ("ov004", 0x02226B8A, "bl", "8ef61ffe", "hook_attic_house_room", "Keep the full-pocket check for tabletop furniture"),
    ("ov004", 0x022387FC, "bl", "7cf6e6ff", "hook_attic_house_room", "Enable indoor push records in the attic"),
    ("ov004", 0x02225B3E, "bl", "8ff645fe", "hook_attic_house_room", "Allow pushing in the attic"),
    ("ov004", 0x02225CAE, "bl", "8ff68dfd", "hook_attic_house_room", "Allow pulling in the attic"),
    ("ov004", 0x02225F9A, "bl", "8ff617fc", "hook_attic_house_room", "Allow turning furniture in the attic"),
    ("ov004", 0x0222611E, "bl", "8ff655fb", "hook_attic_house_room", "Continue the attic furniture hold action"),
    ("ov004", 0x0220B99A, "bl_r5", "a9f603ff", "hook_attic_special_object", "Use normal touch selection for decorations"),
    ("ov004", 0x0220BABA, "bl_r5", "a9f673fe", "hook_attic_special_object", "Use normal touch selection when an object moves"),
    ("ov004", 0x02214764, "bl_r4", "a1f61ef8", "hook_attic_special_object", "Only resident beds offer the attic bedtime action"),
    ("ov004", 0x02227CCC, "bl", "8df66afd", "hook_attic_bed_locked", "Allow dismounting decorative attic beds; retain resident save beds"),
    ("ov096", 0x022996F0, "bl", "1cf66cf8", "hook_attic_can_decorate", "Wallpaper and carpet in the attic's pocket menu"),
    ("ov121", 0x02297F86, "bl", "1df621fc", "hook_attic_can_decorate", "Place custom patterns in the attic"),
    ("ov004", 0x0222EC06, "bl", "00f053f8", "hook_attic_surfaces", "Load saved attic surfaces"),
    ("ov004", 0x0222E648, "bl", "00f062f8", "hook_attic_floor_record", "Save attic floor"),
    ("ov004", 0x0222E6A8, "bl", "00f032f8", "hook_attic_floor_record", "Save attic floor (design)"),
    ("ov004", 0x0222E6CE, "bl", "00f01ff8", "hook_attic_floor_record", "Save attic floor"),
    ("ov004", 0x0222E8D4, "bl", "00f062f8", "hook_attic_wall_record", "Save attic wall"),
    ("ov004", 0x0222E934, "bl", "00f032f8", "hook_attic_wall_record", "Save attic wall (design)"),
    ("ov004", 0x0222E95A, "bl", "00f01ff8", "hook_attic_wall_record", "Save attic wall"),
    ("ov096", 0x02299342, "bl", "00f06ff9", "hook_fruit_menu_rows", "Fruit options (buttons)"),
    ("ov096", 0x0229C1C4, "bl", "fdf72efa", "hook_fruit_menu_rows", "Fruit options (touch)"),
    ("ov096", 0x0229C802, "bl", "fdf781f8", "hook_fruit_menu_run", "Eat or split a stack"),
    ("ov096", 0x0229B59A, "bl", "fef7ffff", "hook_fruit_merge", "Combine fruit like turnips"),
    ("ov096", 0x0229BD4C, "bl", "fef726fc", "hook_fruit_merge", "Combine fruit like turnips"),
    ("ov096", 0x0229D094, "bl", "fdf782fa", "hook_fruit_merge", "Combine fruit like turnips"),
    ("ov094", 0x02296FC0, "bl", "00f0a2f9", "hook_fruit_badge_icon", "Count for held or refreshed icon"),
    ("ov094", 0x02296FCC, "bl", "00f088fb", "hook_fruit_badge_chars", "Draw count on held or refreshed icon"),
    ("ov094", 0x022973E8, "bl", "fff78eff", "hook_fruit_badge_icon", "Count for newly loaded icon"),
    ("ov094", 0x02297404, "bl", "00f06cf9", "hook_fruit_badge_chars", "Draw count on newly loaded icon"),
    ("ov047", 0x0225EC38, "ptr", "c5d12502", "hook_batch_open_donate", "Blathers: show Nook's tray for donations"),
    ("ov047", 0x0225EC20, "ptr", "9dd12502", "hook_batch_open_assess", "Blathers: show Nook's tray for assessments"),
    ("ov047", 0x0225EC28, "ptr", "9dd12502", "hook_batch_open_assess", "Blathers: show Nook's tray for assessments"),
    ("ov047", 0x0225EC78, "ptr", "49dd2502", "hook_batch_donate", "Blathers: apply confirmed donations"),
    ("ov047", 0x0225EC70, "ptr", "a9dc2502", "hook_batch_assess", "Blathers: identify selected fossils"),
    ("ov047", 0x0225EBF0, "ptr", "79cf2502", "hook_batch_return_single", "Blathers: return a single assessed fossil"),
    ("ov100", 0x0229987E, "bl", "00f013f8", "hook_batch_tray_lock", "Only allow eligible items in Blathers' tray"),
]


# Release build (tools/build_rom.py --release): these hooks are left out, so the game runs its own code there.
# Outdoor sitting (and the indoor sit actions' trampolines) and lamp switching are not released yet: sitting is
# not hardware-tested (indoor chairs go through the trampolines too), lamp switching is new. Both are reached
# only through hook 7 (the outdoor A handler) and the sit action-table entries.
from design_use_patches import DESIGN_USE_PATCHES
EU_PATCHES.extend(DESIGN_USE_PATCHES)
from calendar_patches import CALENDAR_PATCHES
EU_PATCHES.extend(CALENDAR_PATCHES)

RELEASE_DISABLED = {"hook_ov003_act_on_target"} | {
    f"sit_{kind}_{aid}" for kind in ("start", "tick", "exit", "remote") for aid in ("25", "28", "2C")}

EU_PATCHES += [("arm9",0x020502A8,"bytes","02120000","02130000","Expand the virtual flash save to 512 KiB for home storage")]

EU_PATCHES += [
    ("ov102",0x0229A826,"bl","7ef602ee","hook_home_storage_load","Load the current resident's expanded home storage"),
    ("ov102",0x02298B4A,"bl","80f670ec","hook_home_storage_copyback","Commit the native storage window"),
    ("ov102",0x0229B150,"ptr","01ac2902","hook_home_storage_frame","Expanded storage bank navigation"),
]
EU_PATCHES += [("ov102",0x0229A110,"bl","fef7f6fc","hook_home_storage_close","Protect the capacity boundary before closing storage")]
EU_PATCHES += [("ov102",0x0229A1AA,"bl","fef7a9fc","hook_home_storage_close","Protect the capacity boundary before closing storage")]
EU_PATCHES += [("ov102",0x0229A434,"bl","fef764fb","hook_home_storage_close","Protect the capacity boundary before closing storage")]
EU_PATCHES += [("ov102",0x0229A496,"bl","fef733fb","hook_home_storage_close","Protect the capacity boundary before closing storage")]
EU_PATCHES += [("ov102",0x0229A602,"bl","fef77dfa","hook_home_storage_close","Protect the capacity boundary before closing storage")]
EU_PATCHES += [("ov102",0x0229AC36,"bl","fdf763ff","hook_home_storage_close","Protect the capacity boundary before closing storage")]

EU_PATCHES += [("ov102",0x0229AF1C,"bl","faf77efc","hook_inventory_child_closed","Return home storage to the correct inventory parent")]

EU_PATCHES += [("ov102",0x0229A9BA,"bl","faf773ff","hook_home_storage_parent_mode","Keep storage closure within its correct parent type")]

EU_PATCHES += [("ov102",0x0229B124,"ptr","6dae2902","hook_home_storage_draw","Draw storage captions after native menu widgets")]

EU_PATCHES += [("arm9",0x0206F06C,"bytes","01490870","004b1847","Home catalog mode setter tail jump"),
 ("arm9",0x0206F070,"ptr","7047c046","hook_home_menu_mode","Open wardrobes with the catalog scene")]
EU_PATCHES += [("ov004",0x02212F9E,"bl","5cf615f8","hook_home_wardrobe_open","Route the furniture's direct wardrobe opening through the catalog")]
EU_PATCHES += [("ov004",0x022132D6,"bl","a2f679fa","hook_attic_house_room","Allow the wardrobe interaction to start in a decorated attic")]
EU_PATCHES += [("arm9",0x0206EFE2,"bl","00f01dfA","hook_home_menu_start","Start wardrobe furniture with inventory tabs instead of the legacy dispatcher")]

EU_PATCHES += [("ov004",0x0222FDDA,"bl","00f025f8","hook_wardrobe_floor_item","Hide dropped room items only during wardrobe preview")]

EU_PATCHES += [("ov004",0x0222F7EC,"bl","00f01cfb","hook_wardrobe_floor_item","Hide dropped room items in wardrobe"),
 ("ov004",0x0222FBB4,"bl","00f038f9","hook_wardrobe_floor_item","Hide dropped room items in wardrobe"),
 ("ov004",0x0222FD8E,"bl","00f04bf8","hook_wardrobe_floor_item","Hide tabletop items in wardrobe"),
 ("ov004",0x0222FC00,"bl","00f03ef9","hook_wardrobe_floor_icon","Hide loose room icons in wardrobe")]



EU_PATCHES += [("arm9",0x0203ADFC,"bl","08f272fb","hook_wardrobe_camera","Initialize close wardrobe framing"), ("arm9",0x0203AD92,"bl","08f2a7fb","hook_wardrobe_camera","Update wardrobe framing")]

# Ordinances preserve the native updater and shop exception checks.
EU_PATCHES += [
    ("arm9", 0x0204693E, "bl", "01f0d1fb", "hook_ordinance_weeds", "Beautiful town: fewer daily weed batches"),
    ("arm9", 0x02046948, "bl", "01f0ccfb", "hook_ordinance_weeds", "Beautiful town: seasonal weed branch"),
    ("arm9", 0x020469FE, "bl", "02f0f7fb", "hook_ordinance_flowers", "Beautiful town: protect daily flowers"),
    ("arm9", 0x02046A2C, "bl", "02f05efb", "hook_ordinance_flowers_extra", "Beautiful town: protect skipped days too"),
    ("arm9", 0x0209A4F0, "bl", "12f084fb", "hook_ordinance_shop_open", "Extended shop hours in town state"),
    ("ov003", 0x0221AC70, "bl", "82f6f8fa", "hook_ordinance_shop_clock", "Extended Nook and Able doors; retain native exceptions"),
    ("ov050", 0x02260AFE, "bl", "26f603fc", "hook_ordinance_shop_closing", "Extended Nook closing deadline"),
    ("ov050", 0x02260B42, "bl", "26f6e1fb", "hook_ordinance_shop_closing", "Extended Nook closing deadline"),
    ("ov050", 0x02260B88, "bl", "26f6befb", "hook_ordinance_shop_closing", "Extended Nook closing deadline"),
    ("ov050", 0x02260BEA, "bl", "26f68dfb", "hook_ordinance_shop_closing", "Extended Nook closing deadline"),
    ("ov050", 0x02260C28, "bl", "26f66efb", "hook_ordinance_shop_closing", "Extended Nook closing deadline"),
    ("ov050", 0x02260C40, "bl", "26f662fb", "hook_ordinance_shop_closing", "Extended Nook closing deadline"),
]

EU_PATCHES += [
    ("arm9",0x020435EE,"bl","00f03bf8","hook_glowing_request_dig","Scope golden-hole planting to the native shovel request"),
    ("arm9",0x020438CC,"bl","fef7f0fe","hook_glowing_dig_add","Excavate daily golden spot through native shovel pickup"),
]

EU_PATCHES += [
    ("arm9",0x02040AC2,"bl","46f0f9fb","hook_ordinance_resetti","Reset Center ordinance: pending visitor/event priority"),
    ("arm9",0x02083E80,"bl","03f01afa","hook_ordinance_resetti","Reset Center ordinance: pending visitor/event priority"),
]

EU_PATCHES += [
 ("arm9",0x02042DF0,"bl","00f0aeff","hook_bury_field_ids","Plant crop seeds through the flower planting request"),
 ("arm9",0x0204513A,"bl","fdf725fb","hook_crops_water","Water crops with the native watering can"),
]


EU_PATCHES.append(("ov096",0x0229C2E0,"bl","faf7e6fe","hook_crop_plant_clear","Consume one seed per planted crop"))

EU_PATCHES.extend([
 ("ov094",0x02296FD8,"bl","00f05cfb","hook_crop_icon_palette","Crop PNG palette on refreshed/held icons"),
 ("ov094",0x02297436,"bl","00f02df9","hook_crop_icon_palette","Crop PNG palette on newly loaded icons"),
])

EU_PATCHES.extend([
 ("arm9",0x0207B214,"bl","00f07ef8","hook_ordinance_resident_day","Stay ordinance: resume packed residents before daily ageing"),
 ("arm9",0x0207B224,"bl","00f0acf8","hook_ordinance_move_plan","Stay ordinance: prevent new move-out plans"),
 ("arm9",0x0207B584,"bl","fff7a2ff","hook_ordinance_move_ready","Stay ordinance: no outgoing resident; vacant move-ins remain native"),
])

EU_PATCHES += [
 *[("arm9",a,"bl",old,"hook_seed_lookup","Use the seed packet held model without changing the saved item")
   for a,old in [(0x0200F790,"52f0fef8"),(0x0205E53C,"03f028fa"),
                 (0x0205EF0A,"02f041fd"),(0x0205EF2E,"02f02ffd"),
                 (0x0205EF56,"02f01bfd"),(0x02076104,"ebf744fc")]],
 ("arm9",0x02094A8E,"bl","03f0f9ff","hook_seed_set_held","Keep the real equipped seed stack"),
 ("arm9",0x02094AD8,"bl","03f0d4ff","hook_seed_set_held","Load the real seed packet after equipping"),
]
