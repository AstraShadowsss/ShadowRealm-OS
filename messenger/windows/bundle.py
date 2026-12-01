#!/usr/bin/env python3
"""Bundle the Windows executable with its GTK runtime and license notices."""
from pathlib import Path
import argparse,hashlib,json,os,re,shutil,subprocess,zipfile
p=argparse.ArgumentParser();p.add_argument('--prefix',type=Path,required=True);p.add_argument('--binary',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
repo=Path(__file__).resolve().parents[2];root=a.output.resolve();prefix=a.prefix.resolve()
if root.exists():raise SystemExit('Choose an absent output directory.')
root.mkdir(parents=True);shutil.copy2(a.binary,root/'Shadow Messenger.exe')
def tree(source,target):
 if source.is_dir():shutil.copytree(source,target,dirs_exist_ok=True)
for relative in ('share/glib-2.0/schemas','share/icons/Adwaita','share/icons/hicolor','etc/fonts','share/fontconfig'):
 tree(prefix/relative,root/relative)
tree(repo/'messenger/packaging/icons',root/'share/icons')
loader=prefix/'lib/gdk-pixbuf-2.0/2.10.0/loaders';tree(loader,root/'lib/gdk-pixbuf-2.0/2.10.0/loaders')
helper=prefix/'bin/gdk-pixbuf-query-loaders.exe'
if helper.is_file():shutil.copy2(helper,root/helper.name)
queue=list(root.rglob('*.dll'))+list(root.glob('*.exe'));seen=set();dlls={f.name.lower():f for f in (prefix/'bin').glob('*.dll')};system={f.name.lower() for f in (Path(os.environ['SYSTEMROOT'])/'System32').iterdir()}
while queue:
 binary=queue.pop();key=binary.name.lower()
 if key in seen:continue
 seen.add(key);text=subprocess.check_output(['objdump','-p',str(binary)],text=True,encoding='utf-8',errors='replace')
 for name in re.findall(r'DLL Name:\s*(\S+)',text):
  name=name.lower()
  if name.startswith(('api-ms-win-','ext-ms-win-')):continue
  source=dlls.get(name)
  if source is None and name in system:continue
  if source is None:raise SystemExit('Missing runtime dependency: '+name)
  dest=root/source.name
  if not dest.exists():shutil.copy2(source,dest)
  queue.append(dest)
# Copy the exact GTK runtime package notices, not just the application's license.
tree(prefix/'share/licenses',root/'Licenses/Runtime')
shutil.copy2(repo/'LICENSE',root/'Licenses/Shadow-Messenger-MIT.txt')
notices=root/'Licenses/Rust-dependencies'
subprocess.run(['python',str(repo/'messenger/collect-notices.py'),str(notices)],check=True)
shutil.copy2(repo/'messenger/native/Cargo.lock',notices/'Cargo.lock')
(root/'Licenses/MSYS2-packages.txt').write_text(subprocess.check_output(['pacman','-Q'],text=True,encoding='utf-8'),encoding='utf-8')
(root/'Licenses/Runtime-sources.txt').write_text('GTK runtime packages are supplied by MSYS2. Exact installed versions are listed in MSYS2-packages.txt. Package metadata and source recipes: https://packages.msys2.org/ and https://github.com/msys2/MINGW-packages . Bundled libraries retain their own licenses.\n',encoding='utf-8')
modes=json.loads((repo/'components/icon-studio/engine/palettes.json').read_text(encoding='utf-8'))
for name,mode in modes.items():
 mode['label']=name.replace('-',' ').title();mode['light']=sum(int(mode['background'][i:i+2],16) for i in (1,3,5))>500
(root/'share/messenger').mkdir(parents=True,exist_ok=True);shutil.copy2(repo/'messenger/windows/window-controls.css',root/'share/messenger/window-controls.css');(root/'share/messenger/appearance-modes.json').write_text(json.dumps(modes,indent=2),encoding='utf-8')
shutil.copy2(repo/'messenger/windows/README.md',root/'README.md')
files=sorted(f for f in root.rglob('*') if f.is_file());(root/'SHA256SUMS').write_text(''.join(hashlib.file_digest(f.open('rb'),'sha256').hexdigest()+'  '+f.relative_to(root).as_posix()+'\n' for f in files),encoding='utf-8')
archive=root.with_suffix('.zip')
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for f in sorted(root.rglob('*')):
  if f.is_file():z.write(f,Path(root.name)/f.relative_to(root))
print(archive)
