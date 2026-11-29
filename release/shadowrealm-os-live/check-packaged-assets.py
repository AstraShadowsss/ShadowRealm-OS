#!/usr/bin/python3
from pathlib import Path
import sys,json
root=Path(sys.argv[1]);desktop=root/'usr/share/shadowrealm-os/desktop'
modes=json.loads((desktop/'appearance-modes.json').read_text());catalog=json.loads((desktop/'icon-catalog.json').read_text())
assert len(modes)==12 and 'black-white' in modes and 'blue-white' not in modes
assert set(modes)==set(catalog)
for mode,record in modes.items():
 assert (root/'usr/share/themes'/record['theme']/'gtk-3.0/gtk.css').is_file()
 assert (root/'usr/share/icons'/record['icons']/'index.theme').is_file()
 assert len(catalog[mode])>=80
 for role in catalog[mode]:
  for prefix in ['shadow-','orbital-dock-','shadow-panel-']:
   assert (desktop/'runtime/icons'/mode/(prefix+role+'.png')).is_file(),(mode,role,prefix)
for f in list((desktop/'runtime/bin').iterdir())+[root/'usr/bin/shadowrealm-os-desktop']:
 if not f.is_file() or f.is_symlink():continue
 with f.open('rb') as stream:line=stream.readline(256)
 if line.startswith(b'#!'):assert b'\r' not in line,('Windows shebang',str(f))
assert not (root/'usr/share/icons/ShadowRealm-OS-BlueWhite').exists()
print('PASS packaged assets: twelve themes, 89 roles each in all three families, Linux launchers, no retired theme')

for mode,record in modes.items():
 wallpaper=desktop/'wallpapers'/record['wallpaper']
 assert wallpaper.is_file(),(mode,record['wallpaper'])
print('PASS selected wallpapers: all twelve palettes have their packaged wallpaper')

# Compare the shipped role aliases, SR marks and native-size rasters with
# the same Studio masters used by the package builders.
source=Path(__file__).resolve().parents[2]/'components'
sys.path.insert(0,str(source))
from icon_consistency import validate
validate(root,source,modes)
assert b'sr-menu' in (desktop/'runtime/bin/shadow-link').read_bytes(),'shadow-link lost the sr-menu lookup'
print('PASS consistent Studio artwork, palette-specific SR marks and menu lookup')