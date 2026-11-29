"""Repair shortcuts produced by the former generic-icon export fallback."""
from pathlib import Path
import configparser,os,re,shlex,shutil,subprocess,tempfile

BUILTINS={
 ('Appearance','shadow-appearance'):'theme',
 ('Shadow Shield','shadow-link --shield'):'shield',
 ('Shadow Control Center','shadow-link --control-center'):'control-center',
 ('Shadow Widgets','shadow-link --widget-settings'):'widgets',
 ('Shadow Network','shadow-link --network'):'network',
 ('Shadow Audio','shadow-link --audio'):'audio',
 ('Shadow Bluetooth','shadow-link --bluetooth'):'bluetooth',
 ('Software & Updates','shadow-software'):'updates',
 ('Choose Default Browser','shadow-browser --settings'):'browser',
}

def repair(home):
 home=Path(home);desktop=home/'Desktop'
 if home==Path.home():
  try:
   candidate=Path(subprocess.check_output(['xdg-user-dir','DESKTOP'],text=True,timeout=5).strip())
   if candidate.is_absolute() and candidate.resolve().is_relative_to(home.resolve()):desktop=candidate
  except (OSError,ValueError,subprocess.SubprocessError):pass
 roots=[desktop,home/'.local/share/applications',home/'.cache/shadowrealm-os/launchers'];count=0
 for root in roots:
  if root.is_symlink() or not root.resolve().is_relative_to(home.resolve()):continue
  for path in root.glob('*.desktop'):
   if path.is_symlink() or not path.is_file():continue
   cfg=configparser.ConfigParser(interpolation=None,strict=False);cfg.optionxform=str
   try:
    text=path.read_text();cfg.read_string(text);entry=cfg['Desktop Entry']
    if entry.get('Icon')!='application-x-executable':continue
    command=shlex.split(entry.get('Exec',''));role=next((role for (name,exe),role in BUILTINS.items() if entry.get('Name')==name and command==shlex.split(exe)),None)
   except (OSError,ValueError,KeyError,configparser.Error):continue
   if not role:continue
   # Limit replacement to the main group; preserve actions and localization.
   before,mark,tail=text.partition('[Desktop Entry]');main,sep,rest=tail.partition('\n[')
   main=re.sub(r'^Icon=.*$',f'Icon=shadowrealm-os-dock-{role}',main,count=1,flags=re.M)
   updated=before+mark+main+sep+rest
   backup=home/'.local/state/shadowrealm-os/shortcut-icon-repair'/path.relative_to(home)
   if not backup.exists():backup.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,backup)
   fd,name=tempfile.mkstemp(prefix='.icon-repair-',dir=path.parent)
   try:
    with os.fdopen(fd,'w') as stream:stream.write(updated)
    os.chmod(name,path.stat().st_mode&0o777);os.replace(name,path);count+=1
   finally:Path(name).unlink(missing_ok=True)
 return count
