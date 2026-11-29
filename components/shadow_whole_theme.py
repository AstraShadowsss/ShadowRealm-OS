from pathlib import Path
import os,re,subprocess
import gi
gi.require_version('Gtk','3.0')
from gi.repository import Gio,GLib,Gtk,GdkPixbuf

def retarget_dock_launchers():
    """Point pinned dock entries at icons/current so theme switches apply."""
    for desktop in (Path.home()/'.config/xfce4/panel').glob('launcher-*/shadow.desktop'):
        try:
            text=desktop.read_text()
        except OSError:
            continue
        updated=re.sub(r'(/shadow-link/icons/)[^/]+/',r'\1current/',text)
        if updated!=text:
            desktop.write_text(updated)


def matching_icons(mode,base,files):
    from shadow_icon_style import repair_icons
    repair_icons(mode, base)
    home=Path.home()
    legacy_defaults={'utilities-terminal','system-file-manager','web-browser','preferences-system','security-high','network-wired','multimedia-player','bluetooth-active-symbolic','audio-volume-high','utilities-system-monitor','view-app-grid','preferences-system-time','office-calendar','camera-photo','preferences-desktop-theme','preferences-desktop-wallpaper','system-software-install','accessories-calculator','user-trash','internet-mail','accessories-text-editor'}
    palette=base/'icons'/mode['id']
    for path in files:
        text=path.read_text()
        icon_match=re.search(r'^Icon=(.*)$',text,re.M)
        if not icon_match:continue
        if icon_match[1].startswith(('sr-menu-','sr-unified-')):continue
        metadata=re.search(r'^X-ShadowRealm-OS-OriginalIcon=(.*)$',text,re.M)
        original=metadata[1] if metadata else icon_match[1]
        old=Path(original)
        factory_icon=old.is_relative_to(base/'icons') or original.startswith(('shadow-','orbital-dock-','shadowrealm-os-')) or original in legacy_defaults
        command=re.search(r'^Exec=(.*)$',text,re.M)
        managed_role=None
        if command:
            value=command[1]
            found=re.search(r'(?:shadowrealm-os-desktop\s+|shadow-link\s+--)(terminal|files|browser|control-center|shield|audio|software|menu|clock|calendar|task-manager)\b',value)
            if not found:
                found=re.search(r'(?:^|/|\s)shadow-(terminal|files|browser|task-manager|software)\b',value)
            if found:managed_role=found[1]
        managed_asset=palette/('orbital-dock-'+managed_role+'.png') if managed_role and factory_icon else None
        token=original.removeprefix('shadowrealm-os-release-').removeprefix('shadowrealm-os-app-')
        if token.startswith(('orbital-dock-','shadow-')) and (palette/(token+'.png')).is_file():
            managed_asset=palette/(token+'.png')
        branded=old.is_relative_to(base/'icons') and (palette/old.name).is_file()
        if managed_asset and managed_asset.is_file():branded=True
        if not branded:
            if metadata and (not old.is_absolute() or old.is_file()):
                restored=re.sub(r"^Icon=.*$",lambda _: "Icon="+original,text,count=1,flags=re.M)
                restored=re.sub(r"^X-ShadowRealm-OS-OriginalIcon=.*\n","",restored,count=1,flags=re.M)
                path.write_text(restored)
            continue
        # The selected icon theme supplies the artwork. Never paint a new
        # fallback family or pin a shortcut to a particular palette path.
        chosen=managed_asset if managed_asset and managed_asset.is_file() else palette/old.name
        icon=chosen.stem
        updated=re.sub(r'^Icon=.*$',lambda m:'Icon='+icon,text,count=1,flags=re.M)
        if not metadata:
            updated=updated.replace('[Desktop Entry]\n','[Desktop Entry]\nX-ShadowRealm-OS-OriginalIcon='+original+'\n',1)
        if updated!=text:path.write_text(updated)
    retarget_dock_launchers()
    subprocess.run(['gtk-update-icon-cache','-f','-t',str(home/'.local/share/icons'/mode['icons'])],stdout=subprocess.DEVNULL,check=True)

def set_widgets(professional,base):
    if professional:
        import configparser
        config = configparser.ConfigParser(interpolation=None)
        directory = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
        try:
            config.read(directory / "shadow-link-widgets.ini")
            professional = not config.getboolean("Widgets", "Professional", fallback=False)
        except (OSError, ValueError, configparser.Error):
            pass
    entry=Path.home()/'.config/autostart/shadow-link.desktop'
    if not entry.exists():
        system=Path('/etc/xdg/autostart/shadow-link.desktop')
        if not system.is_file():return
        entry.parent.mkdir(parents=True,exist_ok=True)
        entry.write_text(system.read_text())
    original=entry.read_text()
    updated=re.sub(r'^Hidden=.*\n','',original,flags=re.M)
    if professional:
        updated=updated.replace('[Desktop Entry]\n','[Desktop Entry]\nHidden=true\n',1)
    if updated!=original:entry.write_text(updated)
    binary=str(base/'bin/shadow-link')
    running=[]
    for proc in Path('/proc').glob('[0-9]*/cmdline'):
        try:
            args=proc.read_bytes().rstrip(b'\0').split(b'\0')
            if args==[os.fsencode(binary),b'--widgets']:
                running.append(int(proc.parent.name))
        except (OSError,ValueError):continue
    if professional:
        for pid in running:
            try:os.kill(pid,15)
            except ProcessLookupError:pass
    elif not running:
        subprocess.Popen([binary,'--widgets'],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
