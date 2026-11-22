#include "design_pages/archive.h"

#define DP_TAG 0x31415044u /* DPA1 */

typedef char CheckIndexSize[(sizeof(DpIndex) == DP_HEADER_BYTES) ? 1 : -1];

static DpWord dp_hash(const void *data, unsigned size, DpWord seed) {
    const DpByte *b = (const DpByte *)data;
    while (size--)
        seed = (seed ^ *b++) * 16777619u;
    return seed;
}

static DpWord dp_checksum(const DpIndex *index) {
    DpWord h = dp_hash(index, 12, 2166136261u);
    return dp_hash(index->fingerprint, DP_HEADER_BYTES - 16, h);
}

static int dp_index_ok(const DpIndex *index, int records) {
    volatile DpByte used[DP_MAX_RECORDS + 1];
    unsigned i, r;
    if (index->tag != DP_TAG || index->checksum != dp_checksum(index))
        return 0;
    for (i = 0; i <= DP_MAX_RECORDS; i++) used[i] = 0;
    for (i = 0; i < DP_EXTRA; i++) {
        r = index->record[i];
        if (r && (r > (unsigned)records || used[r]))
            return 0;
        used[r] = 1;
    }
    return 1;
}

static int dp_newer(DpWord a, DpWord b) {
    return a != b && (a - b) < 0x80000000u;
}

static unsigned dp_key(unsigned resident, unsigned page, unsigned index) {
    if (resident >= DP_RESIDENTS || page == 0 || page >= DP_PAGES || index >= DP_PLACES)
        return DP_EXTRA;
    return (resident * (DP_PAGES - 1) + page - 1) * DP_PLACES + index;
}

static DpWord dp_offset(unsigned record) {
    return 2 * DP_HEADER_BYTES + (record - 1) * DP_DESIGN_BYTES;
}

int dp_open(DpArchive *archive, const DpStorage *io, DpWord town) {
    int i, newest = -1, broken = 0;
    if (!archive || !io || !io->read || !io->write || io->length < 2 * DP_HEADER_BYTES + 3 * DP_DESIGN_BYTES)
        return DP_BAD_ARGUMENT;
    archive->io = *io;
    archive->town = town;
    archive->active = -2;
    {
        DpWord left = io->length - 2 * DP_HEADER_BYTES;
        archive->records = 0;
        while (left >= DP_DESIGN_BYTES && archive->records < DP_MAX_RECORDS) {
            left -= DP_DESIGN_BYTES;
            archive->records++;
        }
    }
    for (i = 0; i < 2; i++) {
        DpIndex *index = &archive->copy[i];
        archive->valid[i] = 0;
        if (io->read(io->context, index, i * DP_HEADER_BYTES, DP_HEADER_BYTES))
            return DP_IO;
        if (!dp_index_ok(index, archive->records)) {
            broken |= (index->tag == DP_TAG && index->town == town);
            continue;
        }
        archive->valid[i] = 1;
        if (newest < 0 || dp_newer(index->serial, archive->copy[newest].serial))
            newest = i;
    }
    if (newest >= 0 && archive->copy[newest].town == town)
        archive->active = newest;
    else if (broken)
        return DP_CORRUPT;
    else
        archive->active = -1;
    return DP_OK;
}

int dp_read(const DpArchive *archive, unsigned resident, unsigned page, unsigned index, void *out) {
    unsigned key = dp_key(resident, page, index);
    const DpIndex *from;
    unsigned rec;
    if (!archive || key >= DP_EXTRA || !out)
        return DP_BAD_ARGUMENT;
    if (archive->active < 0)
        return archive->active == -1 ? DP_EMPTY : DP_IO;
    from = &archive->copy[archive->active];
    rec = from->record[key];
    if (!rec)
        return DP_EMPTY;
    if (archive->io.read(archive->io.context, out, dp_offset(rec), DP_DESIGN_BYTES))
        return DP_IO;
    return dp_hash(out, DP_DESIGN_BYTES, archive->town ^ key) == from->fingerprint[key] ?
           DP_OK : DP_CORRUPT;
}

static int dp_commit(DpArchive *archive, unsigned key, const void *data) {
    DpIndex next;
    volatile DpByte taken[DP_MAX_RECORDS + 1];
    unsigned i, r = 0, count = 0;
    int from = archive->active, dest;
    unsigned latest = 0;
    DpWord serial = 0;
    if (key >= DP_EXTRA)
        return DP_BAD_ARGUMENT;
    if (from < -1)
        return DP_IO;
    if (!data && (from < 0 || !archive->copy[from].record[key]))
        return DP_EMPTY;
    for (i = 0; i <= DP_MAX_RECORDS; i++) taken[i] = 0;
    for (i = 0; i < 2; i++) {
        unsigned j;
        if (!archive->valid[i])
            continue;
        if (!latest || dp_newer(archive->copy[i].serial, serial)) {
            latest = i + 1;
            serial = archive->copy[i].serial;
        }
        for (j = 0; j < DP_EXTRA; j++)
            taken[archive->copy[i].record[j]] = 1;
    }
    if (from >= 0) {
        next = archive->copy[from];
    } else {
        volatile DpByte *p = (volatile DpByte *)&next;
        for (i = 0; i < sizeof(next); i++)
            p[i] = 0;
    }
    if (data) {
        for (i = 0; i < DP_EXTRA; i++)
            count += next.record[i] != 0;
        if (!next.record[key] && count >= (unsigned)(archive->records - 2))
            return DP_FULL;
        for (r = 1; r <= (unsigned)archive->records && taken[r]; r++) {}
        if (r > (unsigned)archive->records)
            return DP_FULL;
        if (archive->io.write(archive->io.context, data, dp_offset(r), DP_DESIGN_BYTES)) {
            archive->active = -2;
            return DP_IO;
        }
        next.fingerprint[key] = dp_hash(data, DP_DESIGN_BYTES, archive->town ^ key);
    } else {
        next.fingerprint[key] = 0;
    }
    next.record[key] = r;
    next.tag = DP_TAG;
    next.town = archive->town;
    next.serial = serial + 1;
    next.checksum = dp_checksum(&next);
    dest = latest ? (int)(latest - 1) ^ 1 : 0;
    if (archive->io.write(archive->io.context, &next, dest * DP_HEADER_BYTES, DP_HEADER_BYTES)) {
        archive->active = -2;
        return DP_IO;
    }
    archive->copy[dest] = next;
    archive->valid[dest] = 1;
    archive->active = dest;
    return DP_OK;
}

int dp_write(DpArchive *archive, unsigned resident, unsigned page, unsigned index, const void *data) {
    return archive && data ? dp_commit(archive, dp_key(resident, page, index), data) : DP_BAD_ARGUMENT;
}

int dp_erase(DpArchive *archive, unsigned resident, unsigned page, unsigned index) {
    return archive ? dp_commit(archive, dp_key(resident, page, index), 0) : DP_BAD_ARGUMENT;
}

/* The sixteen reserved bytes belong to the four residents' equipped
 * shirt, hat, umbrella and brush selectors. Commit with the same dual
 * headers as the drawings; a failed write never replaces the live header. */
int dp_usage_set(DpArchive *archive, unsigned resident, unsigned kind, unsigned design) {
    DpIndex next;
    int dest, from = archive->active;
    unsigned i;
    if (resident >= 4 || kind >= 4 || design >= 32 || from < -1)
        return DP_BAD_ARGUMENT;
    if (from >= 0) next = archive->copy[from];
    else {
        DpByte *p = (DpByte *)&next;
        for (i=0;i<sizeof(next);i++) p[i]=0;
    }
    if (next.reserved[resident*4+kind] == design) return DP_OK;
    next.reserved[resident*4+kind] = design;
    next.tag = DP_TAG;
    next.town = archive->town;
    next.serial++;
    next.checksum = dp_checksum(&next);
    dest = from < 0 ? 0 : from^1;
    if (archive->io.write(archive->io.context,&next,dest*DP_HEADER_BYTES,DP_HEADER_BYTES))
        return DP_IO;
    archive->copy[dest] = next;
    archive->valid[dest] = 1;
    archive->active = dest;
    return DP_OK;
}

