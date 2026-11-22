#ifndef ACWW_DESIGN_ARCHIVE_H
#define ACWW_DESIGN_ARCHIVE_H

typedef unsigned char DpByte;
typedef unsigned int DpWord;

enum {
    DP_RESIDENTS = 4,
    DP_PLACES = 8,
    DP_PAGES = 4,
    DP_EXTRA = DP_RESIDENTS * (DP_PAGES - 1) * DP_PLACES,
    DP_DESIGN_BYTES = 0x228,
    DP_HEADER_BYTES = 0x200,
    DP_MAX_RECORDS = DP_EXTRA + 2
};

enum {
    DP_OK, DP_EMPTY, DP_BAD_ARGUMENT, DP_IO, DP_FULL, DP_CORRUPT
};

typedef struct {
    void *context;
    /* Callers give the actual region after verifying the cartridge size and
       that the game does not own it. These offsets are relative to it. */
    DpWord length;
    int (*read)(void *context, void *out, DpWord offset, DpWord count);
    int (*write)(void *context, const void *data, DpWord offset, DpWord count);
} DpStorage;

typedef struct {
    DpWord tag, town, serial, checksum;
    DpWord fingerprint[DP_EXTRA];
    DpByte record[DP_EXTRA];
    DpByte reserved[DP_HEADER_BYTES - 16 - 5 * DP_EXTRA];
} DpIndex;

typedef struct {
    DpStorage io;
    DpIndex copy[2];
    DpWord town;
    int records, active;
    DpByte valid[2];
} DpArchive;

int dp_open(DpArchive *, const DpStorage *, DpWord town);
int dp_read(const DpArchive *, unsigned resident, unsigned page, unsigned index, void *out);
int dp_write(DpArchive *, unsigned resident, unsigned page, unsigned index, const void *data);
int dp_erase(DpArchive *, unsigned resident, unsigned page, unsigned index);
int dp_usage_set(DpArchive *, unsigned resident, unsigned kind, unsigned design);

#endif
