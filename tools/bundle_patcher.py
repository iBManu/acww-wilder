"""Bundle the static patcher for offline use. Only the six named web assets are read."""
from base64 import b64encode
from hashlib import sha256
from pathlib import Path
import sys

def bundle(destination):
    root = Path(__file__).resolve().parents[1] / 'docs' / 'patcher'
    html = (root / 'index.html').read_text(encoding='utf8')
    policies = {'script': [], 'style': []}
    for name in ['style.css', 'engine.js', 'eu.js', 'us1.js', 'app.js']:
        data = (root / name).read_text(encoding='utf8')
        tag = 'style' if name.endswith('.css') else 'script'
        marker = (f'<link rel="stylesheet" href="{name}">' if tag == 'style'
                  else f'<script src="{name}"></script>')
        if html.count(marker) != 1 or f'</{tag}' in data.lower():
            raise ValueError(name)
        digest = b64encode(sha256(data.encode()).digest()).decode()
        policies[tag].append(f"'sha256-{digest}'")
        html = html.replace(marker, f'<{tag}>{data}</{tag}>')
    for tag, values in policies.items():
        html = html.replace(f"{tag}-src 'self'", f"{tag}-src " + ' '.join(values))
    notices = '\n\n'.join((root.parents[1] / name).read_text(encoding='utf8')
                           for name in ('LICENSE', 'NOTICE.md'))
    if '-->' in notices:
        raise ValueError('Unsafe HTML comment')
    html = html.replace('</body>', '<!--\n' + notices + '\n-->\n</body>')
    if destination.suffix.lower() != '.html' or root in destination.resolve().parents:
        raise ValueError('Choose an .html output outside docs/patcher')
    destination.write_text(html, encoding='utf8', newline='\n')

if __name__ == '__main__':
    bundle(Path(sys.argv[1]))
