#!/usr/bin/env python3
"""Build checksum-verified corresponding source and upload it to a draft release."""
import argparse, concurrent.futures, hashlib, http.client, io, json, os, re, shutil, tarfile, time, urllib.parse, urllib.request
from pathlib import Path

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--release-id',type=int,required=True)
p.add_argument('--inventory',type=Path,required=True)
p.add_argument('--work',type=Path,required=True)
a=p.parse_args()
repo=Path(__file__).resolve().parents[1]
project=os.environ['GITHUB_REPOSITORY'];assert re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',project)
token=os.environ['GITHUB_TOKEN']
headers={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','User-Agent':'ShadowRealm-OS-source-builder'}
api='https://api.github.com/repos/'+project

def api_get(path):
 with urllib.request.urlopen(urllib.request.Request(api+path,headers=headers),timeout=60) as response:return json.load(response)
release=api_get('/releases/'+str(a.release_id));assert release['draft'],'Source assembly requires a draft release'
existing={row['name']:row for row in release['assets']}
inventory=json.loads(a.inventory.read_text(encoding='utf-8'));assert not inventory['missing']
a.work.mkdir(parents=True,exist_ok=True)

def sha(path):
 with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def upload(path,digest=None):
 digest=digest or sha(path)
 if path.name in existing:
  assert existing[path.name].get('digest')=='sha256:'+digest,'Existing release asset differs: '+path.name
  return
 url=urllib.parse.urlsplit(release['upload_url'].split('{')[0]+'?name='+urllib.parse.quote(path.name))
 assert url.scheme=='https' and url.netloc=='uploads.github.com'
 connection=http.client.HTTPSConnection(url.netloc,timeout=180)
 connection.putrequest('POST',url.path+'?'+url.query)
 for key,value in {**headers,'Content-Type':'application/octet-stream','Content-Length':str(path.stat().st_size)}.items():connection.putheader(key,value)
 connection.endheaders()
 with path.open('rb') as f:
  while block:=f.read(8*1024*1024):connection.send(block)
 response=connection.getresponse();data=response.read();assert response.status==201,(response.status,data[:500]);result=json.loads(data)
 if result.get('digest'):assert result['digest']=='sha256:'+digest
 connection.close();print('Uploaded '+path.name,flush=True)

def fetch(row):
 relative=Path(row['path']);assert not relative.is_absolute() and '..' not in relative.parts
 target=a.work/'inputs'/relative;target.parent.mkdir(parents=True,exist_ok=True)
 if target.is_file() and target.stat().st_size==row['size'] and sha(target)==row['sha256']:return row,target
 if row.get('kind')=='maintained':
  assert relative.parts[:2]==('Maintained','gnome-keyring')
  source=repo/'release/maintained-sources/gnome-keyring'/relative.name;shutil.copyfile(source,target)
 else:
  url=urllib.parse.urlsplit(row['url']);assert url.scheme=='https' and url.hostname in {'deb.debian.org','security.debian.org','librewolf.dev'}
  for attempt in range(4):
   try:
    with urllib.request.urlopen(row['url'],timeout=90) as response,target.open('wb') as f:shutil.copyfileobj(response,f,1024*1024)
    break
   except Exception:
    if attempt==3:raise
    time.sleep(2*(attempt+1))
 assert target.stat().st_size==row['size'] and sha(target)==row['sha256'],row['path']
 return row,target

vendor={'path':'LibreWolf/librewolf-161.0-1.source.tar.gz','url':'https://librewolf.dev/api/packages/librewolf/generic/librewolf-source/161.0-1/librewolf-161.0-1.source.tar.gz','size':None,'sha256':'81646ff5d0fda58239270ede958bd6655f502b2e3891cc7e9ce95c33629640d3'}
# Upstream external assets omit their size; pin the measured input in the inventory.
vendors=json.loads((a.inventory.parent/'r5-vendor-sources.json').read_text(encoding='utf-8'));assert len(vendors)==1
assert vendors[0]['path']==vendor['path'] and vendors[0]['sha256']==vendor['sha256'] and vendors[0]['url']==vendor['url']
rows=inventory['files']+vendors;inputs=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
 for i,result in enumerate(pool.map(fetch,rows),1):
  inputs.append(result)
  if i%250==0:print('Verified source files',i,'/',len(rows),flush=True)

class Parts:
 def __init__(self):self.n=0;self.file=None;self.used=0;self.hash=None;self.whole=hashlib.sha256();self.rows=[]
 def write(self,data):
  self.whole.update(data);length=len(data)
  while data:
   if self.file is None:
    self.n+=1;self.path=a.work/f'R5-third-party-source.tar.part{self.n:02d}';self.file=self.path.open('wb');self.hash=hashlib.sha256();self.used=0
   count=min(len(data),1900*1024*1024-self.used);block=data[:count];self.file.write(block);self.hash.update(block);self.used+=count;data=data[count:]
   if self.used==1900*1024*1024:self.finish()
  return length
 def flush(self):
  if self.file:self.file.flush()
 def finish(self):
  if self.file:
   self.file.close();digest=self.hash.hexdigest();self.rows.append({'name':self.path.name,'size':self.used,'sha256':digest});upload(self.path,digest);self.path.unlink();self.file=None
parts=Parts()
with tarfile.open(fileobj=parts,mode='w|') as archive:
 data=(json.dumps(inventory,indent=2,sort_keys=True)+'\n').encode();entry=tarfile.TarInfo('source-manifest.json');entry.size=len(data);entry.mode=0o644;archive.addfile(entry,io.BytesIO(data))
 vendor_data=(json.dumps(vendors,indent=2,sort_keys=True)+'\n').encode();entry=tarfile.TarInfo('vendor-source-manifest.json');entry.size=len(vendor_data);entry.mode=0o644;archive.addfile(entry,io.BytesIO(vendor_data))
 for row,path in sorted(inputs,key=lambda pair:pair[0]['path']):
  name=row['path'] if row.get('kind')=='maintained' or row['path'].startswith('LibreWolf/') else 'Debian/'+row['path']
  entry=tarfile.TarInfo(name);entry.size=row['size'];entry.mode=0o644;entry.mtime=0
  with path.open('rb') as f:archive.addfile(entry,f)
parts.finish()
manifest=a.work/'R5-source-parts.json';manifest.write_text(json.dumps({'archive_sha256':parts.whole.hexdigest(),'parts':parts.rows},indent=2)+'\n',encoding='utf-8');upload(manifest)
checks=a.work/'R5-source-SHA256SUMS';checks.write_text(''.join(row['sha256']+'  '+row['name']+'\n' for row in parts.rows)+sha(manifest)+'  '+manifest.name+'\n',encoding='utf-8');upload(checks)
print('Complete corresponding-source assets are staged in the draft release.',flush=True)
