#!/usr/bin/env python3
"""Join release source parts, verifying every part and the complete archive.

Verify the signed checksum manifest before using the downloaded parts manifest.
"""
from pathlib import Path
import argparse,hashlib,json,re

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('manifest',nargs='?',type=Path,default=Path('R5-source-parts.json'))
parser.add_argument('--output',type=Path)
args=parser.parse_args()
manifest=args.manifest.resolve();data=json.loads(manifest.read_text(encoding='utf-8'))
valid_hash=lambda value:isinstance(value,str) and re.fullmatch('[0-9a-f]{64}',value)
if not valid_hash(data.get('archive_sha256')):parser.error('Invalid archive checksum')
rows=data.get('parts')
if not isinstance(rows,list) or not rows:parser.error('No source parts listed')
parts=[];names=set()
for row in rows:
    name=row.get('name','')
    if not name or Path(name).name!=name or '\\' in name or name in {'.','..'} or name in names:
        parser.error('Invalid or duplicate source-part filename')
    if not valid_hash(row.get('sha256')) or not isinstance(row.get('size'),int) or row['size']<1:
        parser.error('Invalid source-part checksum or size')
    part=manifest.parent/name
    if not part.is_file() or part.stat().st_size!=row['size']:
        parser.error('Missing or incomplete source part: '+name)
    names.add(name);parts.append((part,row))
target=(args.output or manifest.parent/'R5-third-party-source.tar').resolve()
pending=target.with_name(target.name+'.reassembling')
if target.exists() or pending.exists():parser.error('Output already exists; move it aside before reassembling')
if target in {path.resolve() for path,_ in parts}:parser.error('Output cannot replace a source part')
whole=hashlib.sha256()
try:
    with pending.open('xb') as output:
        for part,row in parts:
            print('Reading',part.name,flush=True);digest=hashlib.sha256()
            with part.open('rb') as source:
                for block in iter(lambda:source.read(8*1024*1024),b''):
                    digest.update(block);whole.update(block);output.write(block)
            if digest.hexdigest()!=row['sha256']:raise SystemExit('Source part checksum mismatch: '+part.name)
    if whole.hexdigest()!=data['archive_sha256']:raise SystemExit('Combined archive checksum mismatch')
    pending.rename(target)
    print('Verified archive:',target)
    print('Extract with: tar -xf "'+str(target)+'"')
except BaseException:
    print('Source parts were kept unchanged; incomplete output, if any, remains at',pending)
    raise
