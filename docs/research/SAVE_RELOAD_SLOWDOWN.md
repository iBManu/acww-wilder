# Save/reload slowdown reported against v1.0.0

## Confirmed mechanism

The published v1.0.0 source (commit 656d75e) returns early from af_load only
when s_af_loaded == 1 and the town identity matches. A missing, unreadable or
hash-invalid archive sets s_af_loaded to -1. Every subsequent consumer then
repeats the synchronous cartridge read. Field consumers can call this loader
repeatedly during ordinary play, affecting more than geometry rendering.

The working version caches both success and failure for that town/session.
Loading a town resets the cache. Failed extension reads remain read-only and
are never treated as an empty replacement archive. This correction was already
present before the December 4 outdoor-seat build; no new runtime patch was
needed for this investigation.

## Evidence and limits

- tools/test_archive_retry_regression.py runs the compiled EUR/USA ARM loader.
  A private in-memory change to the two guard instructions recreates the
  published success-only condition. Against identical absent data, 120 calls
  issue 120 reads with that condition and one read with failure caching. No
  writes occur. This counts IO; it is not a measurement of hardware FPS.
- tools/test_archive_failure_cache.py covers missing data, native read errors,
  invalid hashes, town/session changes and a valid archive.
- tools/test_home_storage_migration.py verifies ATF1..ATF9 migration and an
  atomic snapshot/hash/reload cycle, preserving pre-existing save bytes.
- The previously supplied user fixture has valid native checksums in both town
  copies, each referencing slot 3 at 0x40000. Its expanded archive is all FF.
  Its 512 KiB conversion preserves the original 256 KiB exactly and pads the
  rest with FF. Expansion therefore did not create the missing data and cannot
  recover it. The fixture establishes missing extension data, not why a device
  originally failed to retain those bytes.

This mechanism explains the save/reload pattern for that fixture. It does not
establish that every reported slowdown has the same cause. File length alone
cannot prove that extension contents are present or correct. A 512 KiB file
can still contain a missing or invalid archive.

## Handling affected saves

Use tools/inspect_wilder_save.py path/to/save.sav for a read-only JSON report.
It accepts raw 256/512 KiB saves and standard DeSmuME containers. It checks
native copy checksums and referenced ATF1/7/8/9 payload hashes. Other older
archive versions are explicitly left for manual inspection.

Keep the original save and device backups. The current ROM avoids repeated IO
but does not recreate lost expanded storage, attic furniture or project data.
Prefer a valid earlier backup. tools/repair_missing_home_archive.py is a
separate, deliberately narrow reset for entirely absent archives; it refuses
nonempty slots and writes a new file, but necessarily loses unrecoverable mod
metadata. It should not be run as a generic conversion or repair operation.

No release was uploaded and no user save was modified during this investigation.
