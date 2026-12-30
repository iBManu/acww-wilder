"""Editable dialogue and item names for the ROM build."""
import argparse
import csv
from pathlib import Path, PurePosixPath

import bmg_tool
from region_resources import item_name_offset

FIELDS = ("region", "file", "id", "text")


def records(base, patched, files, region):
    name_at = item_name_offset(base)
    for name in sorted(set(files)):
        path = PurePosixPath(name)
        if path.suffix == ".bmg":
            before = bmg_tool.Bmg(base / name).msgs if (base / name).exists() else []
            after = bmg_tool.Bmg(patched / name).msgs
            for idx, (raw, _) in enumerate(after):
                if raw and (idx >= len(before) or before[idx][0] != raw):
                    value = bmg_tool.render(raw)
                    if bmg_tool.encode(value) != raw:
                        raise ValueError(f"{name}:{idx}: BMG text could not round-trip")
                    yield region, name, str(idx), value
        elif path.name == "dma.bin" and path.parts[0] == "item_info":
            old, new = (root.joinpath(name).read_bytes() for root in (base, patched))
            for start in range(0, len(new), 20):
                value = new[start+name_at:start+20].split(b"\0", 1)[0]
                if value and value != old[start+name_at:start+20].split(b"\0", 1)[0]:
                    yield region, name, f"0x{0x1000+start//20:04X}", value.decode("latin-1")


def native_pages(text):
    """The pause command alone does not move the cursor to a fresh line."""
    body, sep, options = text.partition('{2:')
    pages = body.split('{1:1}')
    for i, page in enumerate(pages[:-1]):
        lines = page.count(r'\n') + 1
        if lines > 3:
            raise ValueError(f'Page exceeds three lines: {page}')
        pages[i] = page + r'\n' * (3 - lines)
    return r'{1:1}\n'.join(pages) + sep + options


def apply(catalog, base, patched, files, region):
    expected = {(name, idx): value for _, name, idx, value in records(base, patched, files, region)}
    groups = {}
    seen = set()
    with catalog.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, delimiter=";")
        if tuple(reader.fieldnames or ()) != FIELDS:
            raise ValueError(f"{catalog}: expected {';'.join(FIELDS)}")
        rows = list(reader)
        explicit = {(row['file'], row['id']) for row in rows if row['region'] == region}
        for row in rows:
            row = dict(row)
            if row['region'] != region:
                if region not in ('us','us1') or row['region'] != 'eu':continue
                if not row['file'].startswith(('script/ENG/','item_info/ENG/')):continue
                row['file'] = row['file'].replace('item_info/ENG/', 'item_info/', 1)
                if (row['file'], row['id']) in explicit:continue
            key = row["file"], row["id"]
            if None in row or row["text"] is None or key not in expected or key in seen:
                raise ValueError(f"{catalog}:{reader.line_num}: unknown, malformed or repeated entry {key}")
            seen.add(key)
            if '/message/' in key[0] and '{1:1}' in row['text']:
                row['text'] = native_pages(row['text'])
            if row["text"] != expected[key]:
                groups.setdefault(key[0], []).append((key[1], row["text"]))
    for name, edits in groups.items():
        target = patched / name
        if target.suffix == ".bmg":
            message = bmg_tool.Bmg(target)
            for idx, value in edits:
                raw = bmg_tool.encode(value)
                old = message.msgs[int(idx)][0]
                if _semantic_tags(raw) != _semantic_tags(old):
                    raise ValueError(f"{name}:{idx}: dialogue control tags must stay unchanged")
                message.msgs[int(idx)][0] = raw
            message.save(target)
        else:
            data = bytearray(target.read_bytes())
            name_at = item_name_offset(base)
            for idx, value in edits:
                raw = value.encode("latin-1")
                if not raw or len(raw) > 17 or any(c < 32 for c in raw):
                    raise ValueError(f"{name}:{idx}: item names must contain 1 to 17 printable bytes")
                start = (int(idx, 16)-0x1000)*20
                data[start+name_at:start+20] = raw.ljust(20-name_at, b"\0")
            target.write_bytes(data)
    return sum(len(edits) for edits in groups.values())


def _semantic_tags(raw):
    """Page advances may change when translating; choices and commands may not."""
    advance = bmg_tool.encode("{1:1}")
    return [tag for tag in _tags(raw) if tag != advance]


def _tags(raw):
    tags = []
    i = 0
    while i < len(raw):
        if raw[i] == 0:
            raise ValueError("NUL inside dialogue")
        if raw[i] == 0x1a:
            size = raw[i+1] if i+1 < len(raw) else 0
            if size < 5 or i+size > len(raw):
                raise ValueError("invalid dialogue control tag")
            tags.append(raw[i:i+size])
            i += size
        else:
            i += 1
    return tags


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Export the defaults of a staged mod build to CSV.")
    parser.add_argument("base", type=Path, help="clean extraction's files directory")
    parser.add_argument("build", type=Path, help="the build directory (with files_modified.txt)")
    parser.add_argument("csv", type=Path)
    parser.add_argument("--region", default="eu")
    args = parser.parse_args()
    patched = args.build / "extracted" / "files"
    files = (args.build / "files_modified.txt").read_text().splitlines()
    with args.csv.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream, delimiter=";", lineterminator="\n")
        writer.writerow(FIELDS)
        writer.writerows(records(args.base, patched, files, args.region))

