#!/usr/bin/env python3
"""Fetch the pinned artwork inputs needed by the package builders."""
from pathlib import Path
import argparse,hashlib,json,os,tempfile,urllib.request

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-only',action='store_true')
    args=parser.parse_args();base=Path(__file__).resolve().parent
    manifest=json.loads((base/'build-inputs.json').read_text())
    for entry in manifest['inputs']:
        name=entry['filename']
        if Path(name).name!=name:raise SystemExit('Invalid input filename')
        target=base/name
        if target.is_file():
            with target.open('rb') as stream:actual=hashlib.file_digest(stream,'sha256').hexdigest()
            if actual!=entry['sha256']:raise SystemExit(name+' differs from the release input. Preserve your edited copy before fetching the release version.')
            print('Verified '+name);continue
        if args.check_only:raise SystemExit('Missing '+name)
        if not entry['url'].startswith('https://github.com/AstraShadowsss/ShadowRealm-OS/releases/download/'):raise SystemExit('Unexpected input host')
        fd,temporary=tempfile.mkstemp(prefix='.build-input-',dir=base)
        try:
            digest=hashlib.sha256()
            with os.fdopen(fd,'wb') as output,urllib.request.urlopen(entry['url'],timeout=60) as response:
                for block in iter(lambda:response.read(1024*1024),b''):
                    digest.update(block);output.write(block)
            if digest.hexdigest()!=entry['sha256']:raise SystemExit('Checksum mismatch: '+name)
            os.replace(temporary,target);print('Downloaded and verified '+name)
        finally:Path(temporary).unlink(missing_ok=True)

if __name__=='__main__':main()
