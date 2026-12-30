# Museum and wardrobe fixes (2026-11-26)

Applies to EUR and USA Rev 1.

## Wardrobe

The clothing lists include matching items from storage, pockets, and the currently worn outfit. Selecting an originally worn item keeps it without consuming a storage slot. Preview changes remain a draft until confirmation. Quitting explicitly reloads the original shirt, hat, and accessory models, including when the saved item IDs already match. Full-face hat compatibility also applies when reselecting an originally worn hat.

## Museum

Assessment and donation retain the native receive, return, and put-away actions. Batch processing waits for native action completion through the conversation continuation queue. Accepted donations use the native museum ledger; refused items remain in pockets. Empty and cancelled selection trays do not fall through into the original single-item picker.

Single assessment reuses the original localized named-fossil reply, followed by the original question about more fossils. It does not restart the original item handoff a second time. The result also avoids entering the native conversation-close wait before that follow-up: doing so kept the next donation menu permanently busy.

## Verification

- EUR: wardrobe draft/model restoration, assessment/follow-up, and donation regressions passed.
- USA Rev 1: all 17 groups in `tools/validate_usa_port.py` passed for target CRC32 `91280773`.
- Tests exercise the native next-menu busy guard, donation ledger callback, and continuation dispatcher, with animation entry points mocked in automated tests.
- A native USA emulator run exercised single assessment, the named reply, asking for more with no fossils left, reopening donation, and donating one item. Native animations completed and only the selected pocket item was removed. The game was saved normally and the farewell screen checked. The tested museum heap is byte-identical to the final build; the later change affects wardrobe selection only.
- Hardware has not been tested. No save-format migration is introduced by these fixes.

Run `python tools/test_wardrobe_draft.py --region eu` (or `us1`), `python tools/test_region_museum_assess.py --region eu` (or `us1`), `python tools/test_museum_batch.py` for EUR, and `python tools/validate_usa_port.py` for the complete USA regression set. These require the existing local build/test setup and clean ROM extracts.
