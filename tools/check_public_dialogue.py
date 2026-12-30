"""Check public-works dialogue using the original font's glyph advances.

Use --fix to wrap overlong body lines in the editable CSV. Choice labels
are checked separately and never wrapped (their line order is functional).
"""
import csv
import re
import struct
import sys
from pathlib import Path
import bmg_tool

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT.parent / 'ADMP-extracted/files'
LIMIT = 160  # Stock clerk dialogue reaches 161 px, including glyph spacing.
TAG = re.compile(r'\{[^}]*\}')


def selected(row):
    number = int(row['id'], 0)
    return ('pelican_.bmg' in row['file'] and (160 <= number <= 169 or 218 <= number <= 232) or
            'sequence2_.bmg' in row['file'] and
            (160 <= number <= 167 or 179 <= number <= 190 or 192 <= number <= 199))


def main():
    attrs = bmg_tool.unwrap((SOURCE / 'font/fontA_attr.bin').read_bytes())
    widths = {chr(struct.unpack_from('<H', attrs, i)[0]): attrs[i+2]+1
              for i in range(0, len(attrs), 4)}

    def width(text):
        # Public-works {4:f} substitutes the outstanding donation (max 40000).
        text = text.replace('{4:f}', '40000').replace('{4:3}', 'W'*8)
        return sum(widths[c] for c in TAG.sub('', text))

    path = ROOT / 'translations/texts.csv'
    with path.open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f, delimiter=';'))
    changed = checked = 0
    for row in rows:
        if not selected(row):
            continue
        checked += 1
        old = row['text']
        for page in old.split('{2:')[0].split('{1:1}'):
            # Visitor scripts use automatic three-line pages in sequence2.
            if 'sequence2_.bmg' in row['file'] and 192 <= int(row['id']) <= 199:
                lines = len(page.split(r'\n'))
                assert lines <= 3 or lines % 3 == 0, (row['file'], row['id'], 'partial automatic page')
                continue
            assert len(page.split(r'\n')) <= 3, (row['file'],row['id'],'page overflow',page)
        parts = re.split(r'(\{1:1\}|\{2:[^}]*\})', old)
        choices = False
        for i, part in enumerate(parts):
            if part.startswith('{2:'):
                choices = True
            lines = part.split(r'\n')
            if i % 2 or not part or all(width(line) <= LIMIT for line in lines):
                continue
            if choices or '--fix' not in sys.argv:
                raise AssertionError((row['file'], row['id'], width(part), part))
            # Treat control tags as indivisible tokens, including spaces in tags.
            words = re.findall(r'(?:\{[^}]*\}|[^\s{])+', ' '.join(lines))
            lines, line = [], ''
            for word in words:
                candidate = line + (' ' if line else '') + word
                if width(candidate) > LIMIT and line:
                    lines.append(line)
                    line = word
                else:
                    line = candidate
                assert width(line) <= LIMIT, (row['file'], row['id'], word)
            parts[i] = r'\n'.join(lines + [line])
        row['text'] = ''.join(parts)
        assert TAG.findall(old) == TAG.findall(row['text']), 'Control tags changed'
        changed += old != row['text']
    if '--fix' in sys.argv:
        with path.open('w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=['region', 'file', 'id', 'text'], delimiter=';')
            writer.writeheader()
            writer.writerows(rows)
    print(f'Public works: {checked} messages checked; {changed} rewrapped; limit {LIMIT}px.')


if __name__ == '__main__':
    main()
