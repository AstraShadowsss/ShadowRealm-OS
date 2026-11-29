#!/usr/bin/env python3
"""Refresh the website package table from a verified APT Packages index."""
import argparse, html, re, subprocess
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('index', type=Path)
parser.add_argument('page', type=Path)
args = parser.parse_args()
latest = {}
for paragraph in args.index.read_text().strip().split('\n\n'):
    fields = dict(line.split(': ', 1) for line in paragraph.splitlines()
                  if ': ' in line and not line.startswith((' ', '\t')))
    if not all(fields.get(k) for k in ('Package', 'Version', 'Filename')):
        raise SystemExit('Incomplete package record')
    location = Path(fields['Filename'])
    if location.is_absolute() or '..' in location.parts or not fields['Filename'].startswith('pool/main/'):
        raise SystemExit('Invalid package location')
    previous = latest.get(fields['Package'])
    if previous is None or subprocess.run(['dpkg', '--compare-versions', fields['Version'], 'gt', previous['Version']]).returncode == 0:
        latest[fields['Package']] = fields
rows = ''.join('<tr><td><a href="' + html.escape(f['Filename'], quote=True) + '">' +
               html.escape(name) + '</a></td><td>' + html.escape(f['Version']) + '</td></tr>'
               for name, f in sorted(latest.items()))
page = args.page.read_text()
page, count = re.subn(r'<tbody>.*?</tbody>', '<tbody>' + rows + '</tbody>', page, flags=re.S)
if count != 1:raise SystemExit('Expected one package table')
page = re.sub(r'Current signed catalog: \d+ packages', f'Current signed catalog: {len(latest)} packages', page)
args.page.write_text(page)
print(f'Rendered {len(latest)} current package links')
