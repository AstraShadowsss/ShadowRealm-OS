#!/usr/bin/env python3
"""Build the current ShadowRealm-OS desktop and Terminal from editable sources.
Run on Debian 13 with build-essential, pkg-config, libgtk-3-dev,
libvte-2.91-dev and dpkg-dev installed. No account or desktop is modified.
"""
import argparse, os, shutil, subprocess, tempfile, sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);p.add_argument('--desktop-only',action='store_true');p.add_argument('--terminal-only',action='store_true');a=p.parse_args()
if a.desktop_only and a.terminal_only:p.error('Choose only one component-only option')
src=a.source.resolve();out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(src))
from panel_defaults import seed_panel
version=(src/'ASSET_VERSION').read_text().strip()
desktop_version=(src/'DESKTOP_VERSION').read_text().strip()
desktop_depends=(src/'DESKTOP_DEPENDS').read_text().strip()
arch=subprocess.check_output(['dpkg','--print-architecture'],text=True).strip()
def run(*args):subprocess.run(args,check=True)
def write(root,name,text,mode=0o644):
 path=root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text);path.chmod(mode)
def package_version(name):return desktop_version if name=='shadowrealm-os-desktop' else version

def control(root,name,depends,description):
 write(root,f'usr/share/doc/{name}/copyright',(src/'LICENSE').read_text())
 write(root,'DEBIAN/control',f'Package: {name}\nVersion: {package_version(name)}\nSection: x11\nPriority: optional\nArchitecture: {arch}\nMaintainer: ShadowRealm-OS Project <packages@shadowrealm-os.invalid>\nDepends: {depends}\nDescription: {description}\n')
def build(root,name):
 from package_files import prepare_package
 prepare_package(root)
 run('dpkg-deb','--root-owner-group','--build',str(root),str(out/f'{name}_{package_version(name)}_{arch}.deb'))
def build_terminal(root):
 binary=root/'usr/lib/shadowrealm-os/shadow-terminal-gtk-v3';binary.parent.mkdir(parents=True)
 flags=subprocess.check_output(['pkg-config','--cflags','--libs','gtk+-3.0','vte-2.91'],text=True).split()
 run('cc','-O2',str(src/'shadow-terminal.c'),'-o',str(binary),*flags)
 shutil.copyfile(src/'shadowrealm-os-terminal',root/'usr/bin/shadowrealm-os-terminal') if (root/'usr/bin').exists() else None
 write(root,'usr/bin/shadowrealm-os-terminal',(src/'shadowrealm-os-terminal').read_text(),0o755)
 assets=root/'usr/share/shadowrealm-os/terminal';assets.mkdir(parents=True)
 run('tar','-xzf',str(src/'shadowrealm-os-terminal-assets.tar.gz'),'-C',str(assets))
 for f in assets.iterdir():f.chmod(0o644)
 write(root,'usr/share/xfce4/helpers/shadowrealm-os-terminal.desktop','[Desktop Entry]\nVersion=1.0\nType=X-XFCE-Helper\nName=Terminal\nIcon=utilities-terminal\nStartupNotify=false\nX-XFCE-Binaries=shadowrealm-os-terminal;\nX-XFCE-Category=TerminalEmulator\nX-XFCE-Commands=%B;\nX-XFCE-CommandsWithParameter=%B -e %s;\n')
 write(root,'etc/skel/.config/xfce4/helpers.rc','TerminalEmulator=shadowrealm-os-terminal\n')
 write(root,'DEBIAN/postinst','''#!/bin/sh
set -e
if [ "$1" = configure ]; then update-alternatives --install /usr/bin/x-terminal-emulator x-terminal-emulator /usr/bin/shadowrealm-os-terminal 70; fi
''',0o755)
 write(root,'DEBIAN/postrm','''#!/bin/sh
set -e
if [ "$1" = remove ]; then update-alternatives --remove x-terminal-emulator /usr/bin/shadowrealm-os-terminal; fi
''',0o755)
 control(root,'shadowrealm-os-terminal','libgtk-3-0t64, libvte-2.91-0, bash, fonts-dejavu-core, shadowrealm-os-artwork (>= 0.2.26)','ShadowRealm-OS GTK and VTE Terminal with secure TLS support')
 build(root,'shadowrealm-os-terminal')

with tempfile.TemporaryDirectory(prefix='shadowrealm-os-packages-',dir=os.environ.get('TMPDIR','/var/tmp')) as td:
 if a.terminal_only:
  build_terminal(Path(td)/'terminal')
  raise SystemExit(0)
 root=Path(td)/'desktop';root.mkdir()
 from canonical_icons import seed_branding
 seed_branding(root,src)
 run('tar','-xzf',str(src/'shadowrealm-os-desktop-defaults-source.tar.gz'),'-C',str(root))
 write(root,'usr/share/shadowrealm-os/desktop/runtime-version',desktop_version+'\n')
 shutil.copyfile(src/'managed-runtime-hashes.json',root/'usr/share/shadowrealm-os/desktop/managed-runtime-hashes.json')
 walls=root/'usr/share/shadowrealm-os/desktop/wallpapers';walls.mkdir(parents=True,exist_ok=True)
 run('tar','-xzf',str(src/'shadowrealm-os-walker-wallpapers.tar.gz'),'-C',str(walls))
 from theme_variants import build_variants
 build_variants(root, src)
 import json
 modes=json.loads((root/'usr/share/shadowrealm-os/desktop/appearance-modes.json').read_text())
 from frozen_appearance import overlay as overlay_frozen_appearance
 overlay_frozen_appearance(root,src)
 from icon_consistency import finalize as finalize_icons
 finalize_icons(root,src,modes)
 # The artwork package owns the shared icon themes.  Shipping a second copy
 # here makes dpkg reject a clean co-install because the same paths would be
 # owned by two packages; the desktop package only needs its runtime icons.
 shutil.rmtree(root/'usr/share/icons',ignore_errors=True)
 # The artwork package owns the shared window/GTK themes as well. Keeping a
 # second copy here makes dpkg reject co-installation on the same XFWM files.
 shutil.rmtree(root/'usr/share/themes',ignore_errors=True)
 shutil.rmtree(root/'usr/share/shadowrealm-os/branding',ignore_errors=True)
 shutil.copyfile(src/'corridor-wallpaper-previous.json',walls.parent/'corridor-wallpaper-previous.json')
 seed_panel(root)
 # Seed the complete first-login appearance before xfwm/settings start.
 # Both themes are installed system-wide, so provisioning order cannot cause fallback.
 import xml.etree.ElementTree as ET
 profiles=root/'etc/skel/.config/xfce4/xfconf/xfce-perchannel-xml'
 for channel,values in {
  'xfwm4':{'general/theme':('string','ShadowRealm-OS-Neon'),'general/title_font':('string','DejaVu Sans Bold 10'),'general/use_compositing':('bool','true')},
 }.items():
  target=profiles/(channel+'.xml');target.parent.mkdir(parents=True,exist_ok=True)
  tree=ET.parse(target) if target.exists() else ET.ElementTree(ET.Element('channel',name=channel,version='1.0'))
  for name,(kind,value) in values.items():
   node=tree.getroot()
   for part in name.split('/'):
    child=next((x for x in node if x.get('name')==part),None)
    if child is None:child=ET.SubElement(node,'property',name=part,type='empty')
    node=child
   node.set('type',kind);node.set('value',value)
  tree.write(target,encoding='utf-8',xml_declaration=True)
 write(root,'usr/share/glib-2.0/schemas/90-shadowrealm-os.gschema.override',"[org.gnome.desktop.interface]\ncolor-scheme='prefer-dark'\n")
 runtime=root/'usr/share/shadowrealm-os/desktop/runtime/bin'
 runtime.mkdir(parents=True,exist_ok=True)
 names='wallpaper-collections.json shadow-weather.py local-file-search.py shadow-account shadow_account_preflight.py shadow_airplane.py shadow-appearance shadow-appearance-apply shadow_appearance_desktop.py shadow_display_scale.py shadow_palette.py shadow_icon_style.py shadow_shortcut_icons.py shadow_dock_layout.py shadow-audio-panel shadow-browser shadow-dock-settings shadow_effects.py shadow-files shadow-first-run shadow_network_tools.py shadow-notes shadow-screenshot shadow-software shadow-system-panels shadow-terminal shadow-trash shadow_whole_theme.py'.split()
 for name in names:
  target=runtime/name
  shutil.copyfile(src/name,target);target.chmod(0o644 if target.suffix in ('.py','.json') else 0o755)
 # Shadow Icon Studio: the Create/Icons studio, its render engine and the launcher.
 studio=src/'icon-studio'
 if studio.is_dir():
  import shutil as _shutil
  dest=root/'usr/lib/shadowrealm-os/icon-studio'
  _shutil.copytree(studio,dest,ignore=_shutil.ignore_patterns('__pycache__','*.pyc'))
  for f in dest.rglob('*'):f.chmod(0o755 if f.is_dir() else 0o644)
  write(root,'usr/bin/shadowrealm-icon-studio',(studio/'launcher').read_text(),0o755)
  write(root,'usr/share/applications/shadowrealm-icon-studio.desktop',(studio/'shadowrealm-icon-studio.desktop').read_text())
 # Generate the plated app icons for menu entries at login.  The rebuild is
 # incremental and only touches package-owned aliases after the first scan.
 write(root,'etc/xdg/autostart/shadowrealm-icon-rebuild.desktop','''[Desktop Entry]\nType=Application\nName=ShadowRealm Icon Sync\nExec=/usr/bin/python3 /usr/lib/shadowrealm-os/icon-studio/engine/rebuild.py --watch\nOnlyShowIn=XFCE;\nNoDisplay=true\n''')
 native=src
 flags=subprocess.check_output(['pkg-config','--cflags','--libs','gtk+-3.0','gio-unix-2.0'],text=True).split()
 run('cc','-O2',str(native/'shadow-link-dock.c'),'-o',str(runtime/'shadow-link'),*flags,'-lm')
 # The menu-only plated artwork is addressed by a hashed sr-menu key.  A
 # binary built without that lookup silently falls back to unbordered vendor
 # icons for every third-party and Flatpak entry.
 if b'sr-menu' not in (runtime/'shadow-link').read_bytes():
  raise SystemExit('shadow-link is missing the sr-menu menu lookup')
 for name in ('shadow-backgrounds','shadow_flatpak_exports.py','shadow-xfce-session'):
  shutil.copyfile(src/name,runtime/name);(runtime/name).chmod(0o755)
 shutil.copyfile(src/'shadowrealm-os-desktop.py',root/'usr/bin/shadowrealm-os-desktop')
 (root/'usr/bin/shadowrealm-os-desktop').chmod(0o755)
 write(root,'usr/share/applications/org.shadowrealm_os.local-search.desktop','[Desktop Entry]\nType=Application\nName=Local Search\nComment=Find files and desktop settings\nExec=shadowrealm-os-desktop search\nIcon=system-search\nCategories=Utility;FileTools;\n')
 write(root,'etc/skel/.config/shadowrealm-os/transparency.ini','[Appearance]\nterminal-opacity=84\nwidget-opacity=88\nwindow-opacity=100\nmenu-opacity=100\npanel-opacity=100\ndock-opacity=88\n')
 write(root,'etc/xdg/autostart/shadow-link.desktop','[Desktop Entry]\nType=Application\nName=ShadowRealm-OS Widgets\nExec=shadowrealm-os-desktop widgets\nOnlyShowIn=XFCE;\nNoDisplay=true\n')
 write(root,'etc/xdg/autostart/shadow-first-run.desktop','[Desktop Entry]\nType=Application\nName=ShadowRealm-OS Welcome Summary\nExec=shadowrealm-os-desktop first-run\nOnlyShowIn=XFCE;\nNoDisplay=true\n')
 write(root,'usr/share/applications/org.shadowrealm_os.welcome.desktop','[Desktop Entry]\nType=Application\nName=Welcome Summary\nComment=Review installed software, running services and network access\nExec=shadowrealm-os-desktop welcome\nIcon=system-help\nTerminal=false\nCategories=System;\n')
 write(root,'etc/xdg/autostart/shadowrealm-os-session.desktop','[Desktop Entry]\nType=Application\nName=ShadowRealm-OS Desktop Session\nExec=shadowrealm-os-desktop session\nOnlyShowIn=XFCE;\nNoDisplay=true\n')
 # The current wrapper launches the separately built, system-owned Terminal.
 shutil.copyfile(src/'shadow-terminal',runtime/'shadow-terminal');(runtime/'shadow-terminal').chmod(0o755)
 (runtime/'shadow-terminal-gtk-v3').unlink(missing_ok=True)
 # Give each factory launcher its own semantic role instead of overloading
 # a shared generic icon such as preferences-system.
 import configparser
 for identity,entry in json.loads((src/'system-app-icons.json').read_text()).items():
  desktop_entry=root/'usr/share/applications'/identity
  if not desktop_entry.is_file():continue
  fields=configparser.ConfigParser(interpolation=None,strict=False);fields.optionxform=str;fields.read(desktop_entry)
  fields['Desktop Entry']['Icon']='shadowrealm-os-app-'+entry['role']
  with desktop_entry.open('w') as file:fields.write(file,space_around_delimiters=False)
 control(root,'shadowrealm-os-desktop',desktop_depends,'ShadowRealm-OS desktop controls, appearance and account defaults')
 shutil.copytree(src/'vendor-notices',root/'usr/share/doc/shadowrealm-os-desktop/vendor-notices')
 (root/'usr/share/doc/shadowrealm-os-desktop/vendor-notices').chmod(0o755)
 for notice in (root/'usr/share/doc/shadowrealm-os-desktop/vendor-notices').rglob('*'):
  notice.chmod(0o755 if notice.is_dir() else 0o644)
 build(root,'shadowrealm-os-desktop')
 if a.desktop_only:raise SystemExit(0)
 build_terminal(Path(td)/'terminal')
print('Built source packages:',out)
