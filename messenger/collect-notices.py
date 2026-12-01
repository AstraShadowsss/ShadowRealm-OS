#!/usr/bin/env python3
"""Collect pinned Cargo dependency notices for the distributed Messenger binary."""
import argparse, hashlib, json, shutil, subprocess, urllib.request, urllib.error
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('output', type=Path)
args = parser.parse_args()
base = Path(__file__).resolve().parent
metadata = json.loads(subprocess.check_output([
    'cargo', 'metadata', '--locked', '--format-version', '1',
    '--manifest-path', str(base/'native/Cargo.toml')], text=True, encoding="utf-8"))
args.output.mkdir(parents=True, exist_ok=True)
sysroot = Path(subprocess.check_output(['rustc', '--print', 'sysroot'], text=True, encoding="utf-8").strip())
rust_docs = next((candidate for candidate in (sysroot/'share/doc/rust', sysroot/'share/doc/rustc')
                  if (candidate/'COPYRIGHT-library.html').is_file() and (candidate/'licenses').is_dir()), None)
if rust_docs is None:
    raise SystemExit('The toolchain standard-library copyright and license files are required.')
toolchain = args.output/'toolchain'
toolchain.mkdir(exist_ok=True)
shutil.copyfile(rust_docs/'COPYRIGHT-library.html', toolchain/'COPYRIGHT-library.html')
shutil.copytree(rust_docs/'licenses', toolchain/'licenses', dirs_exist_ok=True)
(toolchain/'rustc-version.txt').write_text(subprocess.check_output(['rustc', '--version'], text=True, encoding="utf-8"), encoding="utf-8")
records, missing = [], []
for package in sorted(metadata['packages'], key=lambda p: (p['name'], p['version'])):
    if not package.get('source'):
        continue
    root = Path(package['manifest_path']).parent
    identity = package['name'] + '-' + package['version']
    texts = []
    for path in root.iterdir():
        if path.is_file() and path.name.upper().startswith(('LICENSE', 'LICENCE', 'COPYING', 'NOTICE', 'COPYRIGHT', 'AUTHORS')):
            texts.append(path)
        elif path.is_dir() and path.name.lower() in {'license', 'licenses', 'licences'}:
            texts.extend(p for p in path.rglob('*') if p.is_file())
    if package.get('license_file'):
        path = root/package['license_file']
        if path.is_file():
            texts.append(path)
    texts = sorted(set(texts))
    copied = []
    for path in texts:
        relative = path.relative_to(root)
        target = args.output/'licenses'/identity/relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
        copied.append(str(Path('licenses')/identity/relative))
    provenance = []
    # Some workspace crates omit license texts from their crates.io archive.
    # Retrieve them from the exact upstream commit recorded in that archive.
    vcs = root/'.cargo_vcs_info.json'
    repository = (package.get('repository') or '').removesuffix('.git').rstrip('/')
    supported = repository.startswith(('https://github.com/', 'https://codeberg.org/'))
    if not texts and vcs.is_file() and supported:
        commit = json.loads(vcs.read_text(encoding="utf-8")).get('git', {}).get('sha1', '')
        if len(commit) == 40 and all(c in '0123456789abcdef' for c in commit):
            upstream = repository.split('/')[3:5]
            if repository.startswith('https://github.com/'):
                prefix = 'https://raw.githubusercontent.com/'+'/'.join(upstream)+'/'+commit+'/'
            else:
                prefix = 'https://codeberg.org/'+'/'.join(upstream)+'/raw/commit/'+commit+'/'
            for filename in ('LICENSE', 'LICENSE-MIT', 'LICENSE-APACHE', 'COPYING', 'NOTICE',
                             'LICENSE.md', 'LICENSE.txt', 'LICENSE.MIT', 'LICENSE.APACHE2.0', 'LICENSE.LGPL2.1'):
                url = prefix+filename
                cache = args.output/'.upstream-cache'/hashlib.sha256(url.encode()).hexdigest()
                if not cache.exists():
                    try:
                        with urllib.request.urlopen(url, timeout=20) as response:
                            data = response.read(2_000_000)
                    except urllib.error.HTTPError as error:
                        if error.code == 404:
                            data = b''
                        else:
                            raise
                    cache.parent.mkdir(parents=True, exist_ok=True)
                    cache.write_bytes(data)
                data = cache.read_bytes()
                if data:
                    relative = Path('licenses')/identity/filename
                    target = args.output/relative
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(data)
                    copied.append(str(relative))
                    provenance.append({'url': url, 'sha256': hashlib.sha256(data).hexdigest()})
    if not copied:
        missing.append(identity)
    records.append({'name': package['name'], 'version': package['version'],
                    'license': package.get('license'), 'repository': package.get('repository'),
                    'source': package['source'],
                    'source_archive': f"https://static.crates.io/crates/{package['name']}/{identity}.crate",
                    'notice_files': copied,
                    'upstream_notice_sources': provenance})
(args.output/'dependencies.json').write_text(json.dumps(records, indent=2)+'\n', encoding="utf-8")
lines = ['# Shadow Messenger dependency notices', '',
         'Original ShadowRealm-OS code is MIT licensed. Dependencies retain their own licenses.',
         'The files below correspond to the versions pinned by the distributed Cargo lockfile.', '',
         'Exact dependency source archives and upstream notice locations are listed in dependencies.json.', '',
         '| Dependency | Version | License |', '| --- | --- | --- |']
lines.extend(f"| {p['name']} | {p['version']} | {p['license'] or 'See upstream notices'} |" for p in records)
(args.output/'README.md').write_text('\n'.join(lines)+'\n', encoding="utf-8")
print(f'Collected notices for {len(records)} pinned dependencies.')
if missing:
    print('No bundled notice text found for: '+', '.join(missing))
    raise SystemExit(1)
(args.output/'cargo-lock.sha256').write_text(hashlib.sha256((base/'native/Cargo.lock').read_bytes()).hexdigest()+'\n', encoding="utf-8")
