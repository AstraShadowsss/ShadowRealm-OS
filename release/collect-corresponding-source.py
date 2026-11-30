#!/usr/bin/python3
"""Inventory installed packages and matching SHA256-verified Debian source inputs.
Run on Debian with python3-apt and matching trusted deb-src indexes available.
Vendor sources and original ShadowRealm-OS components are supplied separately.
"""
import argparse,json,pathlib,subprocess,re,hashlib
import apt_pkg
p=argparse.ArgumentParser();p.add_argument('--root',type=pathlib.Path,required=True);p.add_argument('--output',type=pathlib.Path,required=True);p.add_argument('--maintained-root',type=pathlib.Path);a=p.parse_args()
apt_pkg.init();root=a.root.resolve();assert (root/'var/lib/dpkg/status').is_file()
apt_pkg.config.set('Dir::State::lists',str(root/'var/lib/apt/lists'))
apt_pkg.config.set('Dir::Etc::sourcelist',str(root/'etc/apt/sources.list'))
apt_pkg.config.set('Dir::Etc::sourceparts',str(root/'etc/apt/sources.list.d'))
apt_pkg.config.set('Dir::Etc::trusted',str(root/'etc/apt/trusted.gpg'))
apt_pkg.config.set('Dir::Etc::trustedparts',str(root/'etc/apt/trusted.gpg.d'))
custom={'shadowrealm-os-archive-keyring','shadowrealm-os-experience','shadowrealm-os-desktop','shadowrealm-os-terminal','shadowrealm-os-panel','shadowrealm-os-security','shadowrealm-os-artwork','shadowrealm-os-release','shadowrealm-os-installer-settings','shadowrealm-os-messenger','shadow-pinball','shadow-runner','skull-invaders','circuit-chase','marble-reactor','neon-ascent','neon-breaker','shadow-snake','shadow-solitaire'}
vendors={'librewolf','jami','jami-daemon','libqt-jami'}
fmt='${db:Status-Status}\t${binary:Package}\t${Version}\t${source:Package}\t${source:Version}\n'
raw=subprocess.check_output(['dpkg-query','--admindir='+str(root/'var/lib/dpkg'),'-W','-f='+fmt],text=True)
sources=set();packages=[]
for line in raw.splitlines():
 status,name,version,source,sversion=line.split('\t')
 if status!='installed':continue
 packages.append(dict(package=name,version=version,source=source,source_version=sversion))
 if source not in custom|vendors:sources.add((source,sversion))
embedded=[]
with (root/'var/lib/dpkg/status').open() as status_file:
 for section in apt_pkg.TagFile(status_file):
  if section.get('Status')!='install ok installed':continue
  for field in ('Built-Using','Static-Built-Using'):
   value=section.get(field,'').strip()
   if not value:continue
   for dependency in value.split(','):
    match=re.fullmatch(r'\s*([a-z0-9][a-z0-9+.-]*)\s*\(=\s*([^\s)]+)\)\s*',dependency)
    if not match:raise RuntimeError('Unexpected embedded source declaration: '+dependency)
    name,version=match.groups()
    embedded.append(dict(package=section['Package'],field=field,source=name,version=version))
    if name not in custom|vendors:sources.add((name,version))
files={};missing=[];records=apt_pkg.SourceRecords()
maintained={}
if a.maintained_root:
 manifest=pathlib.Path(__file__).parent/'maintained-sources/manifest.json'
 for entry in json.loads(manifest.read_text())['sources']:
  identity=(entry['source'],entry['version'])
  if identity in maintained:raise ValueError('Duplicate maintained source')
  maintained[identity]=entry

for source,version in sorted(sources):
 if (source,version) in maintained:
  entry=maintained[(source,version)]
  for file in entry['files']:
   path=(a.maintained_root/file['path']).resolve()
   if not path.is_relative_to(a.maintained_root.resolve()):raise ValueError('Source path leaves source root')
   if path.stat().st_size!=file['size']:raise ValueError('Maintained source size mismatch')
   with path.open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
   if digest!=file['sha256']:raise ValueError('Maintained source checksum mismatch')
   files[file['path']]=dict(file,url=None,kind='maintained',source=source,version=version)
  continue
 records.restart();found=False
 while records.lookup(source):
  if records.version!=version:continue
  if not records.index.is_trusted:raise RuntimeError('Untrusted source index: '+source)
  found=True
  for file in records.files:
   sha=file.hashes.find('SHA256')
   if not sha:raise RuntimeError('Missing SHA256: '+file.path)
   files[file.path]=dict(url=records.index.archive_uri(file.path).replace('http:','https:'),path=file.path,size=file.size,sha256=sha.hashvalue,source=source,version=version)
  break
 if not found:missing.append(dict(source=source,version=version))
data=dict(packages=packages,files=list(files.values()),missing=missing,embedded_sources=embedded,separate_vendor_sources=sorted({row['source'] for row in packages}&vendors),original_components=sorted({row['source'] for row in packages}&custom))
a.output.write_text(json.dumps(data,indent=2)+'\n')
print('Packages:',len(packages),'Debian sources:',len(sources),'Files:',len(files),'Bytes:',sum(f['size'] for f in files.values()),'Missing:',missing)
if missing:raise SystemExit(1)
