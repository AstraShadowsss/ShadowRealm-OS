#!/usr/bin/python3
"""Test real local icon rendering in an isolated profile on an installed desktop.

Requires a graphical session, the installed twelve-theme manifest, GTK and Pillow.
The isolated engine suppresses panel restarts and uses a faster test poll interval.
"""
from pathlib import Path
import hashlib,json,os,shutil,subprocess,tempfile,time
from PIL import Image
root=Path(tempfile.mkdtemp(prefix='sr-watch-render-',dir='/var/tmp'));home=root/'home';home.mkdir();engine=root/'engine';engine.mkdir()
shutil.copytree(Path(__file__).resolve().parents[1]/'icon-studio/engine',engine,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
p=engine/'rebuild.py';text=p.read_text();a=text.index('def refresh_panel():');b=text.index('\ndef refresh_installed():',a);p.write_text(text[:a]+'def refresh_panel():\n    pass\n\n'+text[b:])
p=engine/'watch.py';p.write_text(p.read_text().replace('poll_seconds=15','poll_seconds=1'))
profile=home/'.local/share/shadow-link';profile.mkdir(parents=True);shutil.copyfile('/usr/share/shadowrealm-os/desktop/appearance-modes.json',profile/'appearance-modes.json')
share=root/'vendor-share';apps=share/'applications';apps.mkdir(parents=True)
(share/'mime').symlink_to('/usr/share/mime')
flat=home/'.local/share/flatpak/exports/share';user_icons=home/'.local/share/icons/hicolor'
def hicolor(directory,name,color):
 target=directory/'128x128/apps';target.mkdir(parents=True,exist_ok=True)
 (directory/'index.theme').write_text('[Icon Theme]\nName=hicolor\nDirectories=128x128/apps\n[128x128/apps]\nSize=128\nType=Fixed\nContext=Applications\n')
 Image.new('RGBA',(128,128),color).save(target/(name+'.png'))
def entry(directory,identity,icon):
 directory.mkdir(parents=True,exist_ok=True)
 (directory/identity).write_text('[Desktop Entry]\nType=Application\nName=Icon Watch '+identity+'\nExec=/usr/bin/true\nIcon='+icon+'\nCategories=Utility;\n')
hicolor(user_icons,'watch-baseline','#aa44ff');entry(apps,'org.example.WatchBaseline.desktop','watch-baseline')
entry(apps,'org.example.NoArtwork.desktop','org.example.NoArtwork')
env=os.environ.copy();env.update(HOME=str(home),XDG_DATA_HOME=str(home/'.local/share'),XDG_CONFIG_HOME=str(home/'.config'),XDG_CACHE_HOME=str(home/'.cache'),XDG_STATE_HOME=str(home/'.local/state'),XDG_DATA_DIRS=str(share))
log=(root/'watch.log').open('wb');process=subprocess.Popen(['/usr/bin/python3',str(engine/'rebuild.py'),'--watch'],env=env,stdout=log,stderr=subprocess.STDOUT)
state=home/'.local/state/shadowrealm-os/icon-rebuild-v3/installed.json'
records=json.loads((profile/'appearance-modes.json').read_text())
def wait(predicate):
 end=time.monotonic()+45
 while time.monotonic()<end:
  if process.poll() is not None:raise RuntimeError('Watcher exited; inspect '+str(root/'watch.log'))
  try:
   if predicate():return
  except (OSError,KeyError,json.JSONDecodeError):pass
  time.sleep(.15)
 raise RuntimeError('Timed out; inspect '+str(root/'watch.log'))
def icon_file(identity,mode='neon'):
 name='sr-menu-'+hashlib.sha256(identity.encode()).hexdigest()[:20]
 return home/'.local/share/icons'/records[mode]['icons']/'scalable/apps'/(name+'.svg')
try:
 wait(lambda:state.is_file() and 'org.example.WatchBaseline.desktop' in json.loads(state.read_text())['menu_icons'])
 hicolor(user_icons,'watch-native','#00aaff');entry(apps,'org.example.WatchNative.desktop','watch-native')
 wait(lambda:all(icon_file('org.example.WatchNative.desktop',m).is_file() for m in records))
 before=icon_file('org.example.WatchNative.desktop').read_bytes()
 hicolor(flat/'icons/hicolor','org.example.WatchFlatpak','#ff7722');entry(flat/'applications','org.example.WatchFlatpak.desktop','org.example.WatchFlatpak')
 wait(lambda:all(icon_file('org.example.WatchFlatpak.desktop',m).is_file() for m in records))
 hicolor(user_icons,'watch-native','#00ff55')
 wait(lambda:icon_file('org.example.WatchNative.desktop').read_bytes()!=before)
 (apps/'org.example.WatchNative.desktop').unlink();(flat/'applications/org.example.WatchFlatpak.desktop').unlink()
 wait(lambda:not {'org.example.WatchNative.desktop','org.example.WatchFlatpak.desktop'} & set(json.loads(state.read_text())['menu_icons']))
 wait(lambda:not (home/'.local/share/applications/org.example.WatchNative.desktop').exists() and not (home/'.local/share/applications/org.example.WatchFlatpak.desktop').exists())
 print('PASS: native and Flatpak-style exports added after watcher startup receive all twelve themed icon variants; an icon-only update rerenders; uninstall removes managed launchers.',flush=True)
 (root/'result.json').write_text(json.dumps({'passed':True,'themes':len(records)}))
finally:
 process.terminate();process.wait(timeout=10);log.close()
 print('Test evidence:',root,flush=True)
