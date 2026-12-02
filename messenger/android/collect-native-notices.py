#!/usr/bin/env python3
"""Collect license files from the exact SDK lockfile archives, verifying crate hashes."""
import argparse, concurrent.futures, hashlib, io, json, pathlib, tarfile, time, tomllib, urllib.request, urllib.error

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('lockfile', type=pathlib.Path)
p.add_argument('output', type=pathlib.Path)
p.add_argument('--cache', required=True, type=pathlib.Path)
p.add_argument('--workspace-directory', default='matrix-sdk')
a = p.parse_args()
a.output.mkdir(parents=True, exist_ok=True)
a.cache.mkdir(parents=True, exist_ok=True)

def download(url, checksum=None):
    path = a.cache / hashlib.sha256(url.encode()).hexdigest()
    for attempt in range(4):
        try:
            data = path.read_bytes() if path.exists() else urllib.request.urlopen(url, timeout=45).read()
            if checksum and hashlib.sha256(data).hexdigest() != checksum:
                raise ValueError('Archive checksum mismatch: ' + url)
            path.write_bytes(data)
            return data
        except Exception:
            if attempt == 3:
                raise
            time.sleep(attempt + 1)

def is_notice(name):
    return pathlib.PurePosixPath(name).name.upper().startswith(('LICENSE', 'LICENCE', 'COPYING', 'COPYRIGHT', 'NOTICE', 'AUTHORS'))

def collect(package):
    name, version, source = package['name'], package['version'], package.get('source', '')
    identity = name + '-' + version
    if source.startswith('registry+'):
        url = f'https://static.crates.io/crates/{name}/{identity}.crate'
        data = download(url, package['checksum'])
    elif source.startswith('git+'):
        repo, commit = source[4:].split('#')
        repo = repo.split('?')[0].removesuffix('.git')
        if not repo.startswith('https://github.com/'):
            raise ValueError('Unsupported source: ' + source)
        url = 'https://codeload.github.com/' + '/'.join(repo.split('/')[3:5]) + '/tar.gz/' + commit
        data = download(url)
    else:
        # Workspace crates share the pinned Matrix SDK repository license.
        return {'name': name, 'version': version, 'source': 'workspace', 'notice_directory': a.workspace_directory}
    notices, manifest, vcs, source_texts = {}, {}, {}, {}
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as archive:
        for member in archive.getmembers():
            if not member.isfile() or member.size > 5_000_000:
                continue
            rel = pathlib.PurePosixPath(*pathlib.PurePosixPath(member.name).parts[1:])
            if '..' in rel.parts:
                raise ValueError('Unsafe archive member')
            if is_notice(str(rel)):
                notices[str(rel)] = archive.extractfile(member).read()
            if str(rel) == 'Cargo.toml':
                source_texts['Cargo.toml'] = archive.extractfile(member).read()
                manifest = tomllib.loads(source_texts['Cargo.toml'].decode())
            if str(rel) == 'README.md':
                source_texts['README.md'] = archive.extractfile(member).read()
            if str(rel) == '.cargo_vcs_info.json':
                vcs = json.load(archive.extractfile(member))
    info = manifest.get('package', {})
    if not notices:
        repo = str(info.get('repository', '')).removesuffix('.git').rstrip('/')
        commit = vcs.get('git', {}).get('sha1', '')
        if repo.startswith(('https://github.com/', 'https://codeberg.org/')):
            project = '/'.join(repo.split('/')[3:5])
            if not commit and repo.startswith('https://github.com/'):
                # Older crate archives lack VCS metadata. Pin the upstream license revision.
                revision = json.loads(download('https://api.github.com/repos/' + project + '/commits?per_page=1'))
                commit = revision[0]['sha']
            root = ('https://raw.githubusercontent.com/' + project + '/' + commit + '/' if repo.startswith('https://github.com/')
                    else 'https://codeberg.org/' + project + '/raw/commit/' + commit + '/')
            for filename in ['LICENSE', 'LICENSE-MIT', 'LICENSE-APACHE', 'LICENSE.md', 'LICENSE.txt', 'COPYING', 'NOTICE']:
                try:
                    notices[filename] = download(root + filename)
                except urllib.error.HTTPError as e:
                    if e.code != 404:
                        raise
    if not notices and identity in {'cms-0.2.3', 'htmlescape-0.3.1'}:
        # These archives declare Apache-2.0 but omit the standard license file.
        # Retain their original attribution and declaration alongside that license.
        notices.update(source_texts)
        notices['LICENSE-APACHE-2.0.txt'] = download('https://raw.githubusercontent.com/spdx/license-list-data/v3.26.0/text/Apache-2.0.txt')
        notices['LICENSE-SELECTION.txt'] = b'This distribution uses the Apache-2.0 license offered in the original Cargo.toml.\n'
    target = a.output / 'crates' / identity
    for rel, data in notices.items():
        f = target / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(data)
    return {'name': name, 'version': version, 'license': info.get('license'), 'source': source,
            'source_archive': url, 'archive_sha256': hashlib.sha256(download(url)).hexdigest(),
            'notice_directory': 'crates/' + identity, 'notice_files': sorted(notices)}

packages = tomllib.loads(a.lockfile.read_text())['package']
records, errors = [], []
with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
    futures = {pool.submit(collect, package): package for package in packages}
    for i, future in enumerate(concurrent.futures.as_completed(futures), 1):
        try:
            records.append(future.result())
        except Exception as e:
            errors.append({'package': futures[future]['name'], 'error': str(e)})
        if i % 100 == 0:
            print(f'Collected {i}/{len(packages)}', flush=True)
records.sort(key=lambda r: (r['name'], r['version']))
(a.output / 'dependencies.json').write_text(json.dumps(records, indent=2) + '\n')
missing = [r['name'] + '-' + r['version'] for r in records if r.get('source_archive') and not r.get('notice_files')]
(a.output / 'collection-status.json').write_text(json.dumps({'errors': errors, 'missing_notice_files': missing}, indent=2))
print('Collected', len(records), 'errors', len(errors), 'missing', missing, flush=True)
if errors or missing:
    raise SystemExit(1)
