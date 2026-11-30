#!/usr/bin/python3
"""Package the ShadowRealm-OS live installer using Debian's maintained Calamares modules."""
import argparse, re, shutil, subprocess, tarfile, tempfile
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument('source', type=Path)
p.add_argument('output', type=Path)
a = p.parse_args()
a.output.mkdir(parents=True, exist_ok=True)
version_file = a.source/'INSTALLER_VERSION'
version = (version_file if version_file.is_file() else a.source/'VERSION').read_text().strip()

def put(root, name, text, mode=0o644):
    path = root/name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    path.chmod(mode)

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    cfg = root/'etc/shadowrealm-os/calamares'
    cfg.mkdir(parents=True)
    with tarfile.open(a.source/'calamares-settings-source.tar.gz') as archive:
        archive.extractall(cfg, filter='data')
    (cfg/'qml').symlink_to('/usr/share/calamares/qml')
    (cfg/'branding').symlink_to('/usr/share/calamares/branding')
    settings = cfg/'settings.conf'
    text = settings.read_text().replace('branding: debian', 'branding: shadowrealm-os')
    text = text.replace('  - bootloader-config', '  - shadowrealm-os-bootloader-config')
    # grubcfg rewrites the kernel command line, so apply the branded GRUB
    # background after it and before the bootloader builds grub.cfg.
    text = text.replace('  - shadowrealm-os-bootloader-config\n  - grubcfg\n',
                        '  - grubcfg\n  - shadowrealm-os-bootloader-config\n')
    text = text.replace('  - sources-final', '  - shadowrealm-os-finalize')
    text = text.replace('  - unpackfs', '  - shadowrealm-os-target-check\n  - unpackfs')
    # The complete system and bootloader files are already in the live image.
    # Do not add a second, older installer/CD package repository to the target.
    text = text.replace('  - sources-media\n', '').replace('  - sources-media-unmount\n', '')
    text = text.replace('prompt-install: false', 'prompt-install: true')
    text = text.replace('disable-cancel-during-exec: false', 'disable-cancel-during-exec: true')
    text = text.replace('  - finished\n', '  - notesqml\n  - finished\n')
    text += '\nhide-back-and-next-during-exec: true\n'
    settings.write_text(text)
    welcome = cfg/'modules/welcome.conf'
    # Only the three upstream link toggles are ours to turn off. A blanket
    # true-to-false rewrite would also disable requirement checks if a future
    # Calamares release adds one, so name each setting explicitly.
    welcome_text = welcome.read_text()
    for flag in ('showSupportUrl', 'showKnownIssuesUrl', 'showReleaseNotesUrl'):
        welcome_text = re.sub(rf'(?m)^({flag}:\s*)true\s*$', r'\1false', welcome_text)
    welcome_text = welcome_text.replace('requiredStorage:    15', 'requiredStorage:    20')
    welcome_text = welcome_text.replace('requiredRam:        1.0', 'requiredRam:        2.0')
    welcome.write_text(welcome_text)
    with welcome.open('a') as file:
        file.write('\ninternetCheckUrl: "https://deb.debian.org/debian/"\n')
    # The final page is only a success screen; put the restart/media sequence
    # on a dedicated page before it and make the restart opt-in.
    put(root, 'etc/shadowrealm-os/calamares/modules/finished.conf', '''---
restartNowMode: user-unchecked
restartNowCommand: "systemctl -i reboot"
notifyOnFinished: false
''')
    put(root, 'etc/shadowrealm-os/calamares/modules/notesqml.conf', '''---
qmlSearch: branding
qmlFilename: finish-notes
qmlLabel:
  notes: "Before you restart"
''')
    put(root, 'etc/shadowrealm-os/calamares/modules/locale.conf', '''---
useSystemTimezone: true
adjustLiveTimezone: true
geoip:
  style: none
''')
    put(root, 'etc/shadowrealm-os/calamares/modules/partition.conf', '''# Calamares 3.3 partition options: upstream configuration is CC0-1.0.
# https://github.com/calamares/calamares/blob/v3.3.14/src/modules/partition/partition.conf
---
efi:
  mountPoint: /boot/efi
  recommendedSize: 512MiB
  minimumSize: 300MiB
  label: EFI
userSwapChoices: [none, file]
initialSwapChoice: file
initialPartitioningChoice: none
defaultFileSystemType: ext4
luksGeneration: luks1
enableLuksAutomatedPartitioning: true
preCheckEncryption: false
allowManualPartitioning: true
lvm:
  enable: true
''')
    packages = cfg/'modules/packages.conf'
    packages.write_text(packages.read_text()+"      - 'shadowrealm-os-installer-settings'\n      - 'calamares'\n      - 'debian-installer-launcher'\n")
    put(root, 'usr/share/calamares/branding/shadowrealm-os/branding.desc', '''---
componentName: shadowrealm-os
welcomeStyleCalamares: true
welcomeExpandingLogo: true
windowExpanding: fullscreen
windowSize: 900px,640px
windowPlacement: center
strings:
  productName: ShadowRealm-OS
  shortProductName: ShadowRealm-OS
  version: "2026.11"
  shortVersion: "2026.11"
  versionedName: ShadowRealm-OS 2026.11
  shortVersionedName: ShadowRealm-OS 2026.11
  bootloaderEntryName: ShadowRealm-OS
sidebar: widget
navigation: widget
slideshow: show.qml
slideshowAPI: 2
images:
  productLogo: logo.png
  productIcon: logo.png
  productWelcome: logo.png
style:
  SidebarBackground: "#090910"
  SidebarText: "#eeeeee"
  SidebarTextCurrent: "#00dce9"
  SidebarBackgroundCurrent: "#25202d"
''')
    with tarfile.open(a.source/'shadowrealm-os-artwork-source.tar.gz') as archive:
        member = archive.getmember('./usr/share/shadowrealm-os/branding/ShadowRealm-OS-Circular-Neon.png')
        logo = archive.extractfile(member).read()
    logo_path = root/'usr/share/calamares/branding/shadowrealm-os/logo.png'
    logo_path.write_bytes(logo)
    put(root, 'usr/share/calamares/branding/shadowrealm-os/finish-notes.qml', '''import QtQuick 2.0
Item {
    anchors.fill: parent
    Rectangle { anchors.fill: parent; color: "#090910" }
    Flickable {
        anchors.fill: parent
        anchors.margins: 30
        contentWidth: width
        contentHeight: content.height
        clip: true
        Column {
            id: content
            width: parent.width
            spacing: 14
            Text {
                text: qsTr("Before you restart")
                font.pixelSize: 30; font.bold: true; color: "#f2eff8"
            }
            Text {
                text: qsTr("The installation is complete. Keep the USB drive or DVD in place until you are told to remove it.")
                width: parent.width; wrapMode: Text.WordWrap; font.pixelSize: 16; color: "#c8c1d2"
            }
            Rectangle {
                width: parent.width; height: stepOne.height + 28
                color: "#15151e"; radius: 7; border.width: 1; border.color: "#595064"
                Column {
                    id: stepOne
                    anchors { left: parent.left; right: parent.right; top: parent.top; margins: 14 }
                    spacing: 4
                    Text { text: "1. Finish the installer first"; font.pixelSize: 17; font.bold: true; color: "#00dce9" }
                    Text { text: qsTr("Do not remove the installation media while this window is still open."); width: parent.width; wrapMode: Text.WordWrap; color: "#f2eff8" }
                }
            }
            Rectangle {
                width: parent.width; height: stepTwo.height + 28
                color: "#15151e"; radius: 7; border.width: 1; border.color: "#595064"
                Column {
                    id: stepTwo
                    anchors { left: parent.left; right: parent.right; top: parent.top; margins: 14 }
                    spacing: 4
                    Text { text: "2. Choose when to restart"; font.pixelSize: 17; font.bold: true; color: "#00dce9" }
                    Text { text: qsTr("Click Next. On the All done page, turn on Restart now and click Done. The restart begins only at that moment."); width: parent.width; wrapMode: Text.WordWrap; color: "#f2eff8" }
                }
            }
            Rectangle {
                width: parent.width; height: stepThree.height + 28
                color: "#15151e"; radius: 7; border.width: 1; border.color: "#595064"
                Column {
                    id: stepThree
                    anchors { left: parent.left; right: parent.right; top: parent.top; margins: 14 }
                    spacing: 4
                    Text { text: "3. Remove the media when the restart screen appears"; font.pixelSize: 17; font.bold: true; color: "#00dce9" }
                    Text { text: qsTr("Keep the media connected while drives are unmounted. When the large removal screen appears, remove the USB drive or DVD. Restart continues automatically after 20 seconds; no key press is needed. If the live installer starts again, power off, remove the media, and start from the installed disk."); width: parent.width; wrapMode: Text.WordWrap; color: "#f2eff8" }
                }
            }
            Text {
                text: qsTr("Encrypted installation: keep the disk passphrase somewhere separate from this computer.")
                width: parent.width; wrapMode: Text.WordWrap; font.pixelSize: 14; color: "#ff8ce5"
            }
        }
    }
}
''')
    put(root, 'usr/share/calamares/branding/shadowrealm-os/show.qml', '''import QtQuick 2.0
import calamares.slideshow 1.0
Presentation {
    Slide {
        anchors.fill: parent
        Rectangle { anchors.fill: parent; color: "#090910" }
        Column {
            anchors.centerIn: parent
            spacing: 16
            Image {
                source: "logo.png"
                width: 160; height: 160
                fillMode: Image.PreserveAspectFit
                anchors.horizontalCenter: parent.horizontalCenter
            }
            Text {
                text: qsTr("ShadowRealm-OS is being installed.")
                width: 500; font.pixelSize: 24; color: "#f2eff8"
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.WordWrap
            }
            Text {
                text: qsTr("Keep this computer powered on until installation finishes.")
                width: 500; font.pixelSize: 16; color: "#f2eff8"
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.WordWrap
            }
        }
    }
}
''')
    asset_dir = root/'usr/share/shadowrealm-os/installer'
    asset_dir.mkdir(parents=True, exist_ok=True)
    for name in ('off', 'on', 'off-disabled', 'on-disabled'):
        shutil.copyfile(a.source/f'installer-toggle-{name}.png', asset_dir/f'toggle-{name}.png')
    put(root, 'usr/share/shadowrealm-os/installer.qss', '''QWidget { background-color: #000000; color: #f2eff8; }
QLineEdit, QComboBox, QAbstractItemView { background-color: #15151e; color: #f2eff8; selection-background-color: #80159a; selection-color: white; border: 1px solid #595064; padding: 7px; min-height: 30px; }
QPushButton { background-color: #211527; color: #f2eff8; border: 1px solid #73517e; border-radius: 4px; padding: 9px 20px; }
QPushButton:hover, QPushButton:focus { border-color: #00dce9; background-color: #302039; }
QPushButton:disabled { color: #77717e; border-color: #37313d; }
QCheckBox { spacing: 12px; padding: 8px 3px; font-size: 12pt; font-weight: 600; }
QCheckBox::indicator { width: 48px; height: 26px; border: none; background: transparent; image: url(/usr/share/shadowrealm-os/installer/toggle-off.png); }
QCheckBox::indicator:checked { image: url(/usr/share/shadowrealm-os/installer/toggle-on.png); }
QCheckBox::indicator:disabled { image: url(/usr/share/shadowrealm-os/installer/toggle-off-disabled.png); }
QCheckBox::indicator:checked:disabled { image: url(/usr/share/shadowrealm-os/installer/toggle-on-disabled.png); }
QCheckBox:focus { color: #00dce9; }
QRadioButton { spacing: 9px; padding: 4px 2px; }
QRadioButton::indicator { width: 22px; height: 22px; border: 1px solid #00dce9; border-radius: 11px; background: #15151e; }
QRadioButton::indicator:checked { background: #bd00cd; border: 2px solid #00dce9; }
QRadioButton::indicator:disabled { border-color: #37313d; background: #101017; }
QCheckBox:disabled, QRadioButton:disabled, QLabel:disabled { color: #77717e; }
QLineEdit:focus, QComboBox:focus, QAbstractItemView:focus { border: 2px solid #00dce9; }
QLineEdit:disabled, QComboBox:disabled { color: #77717e; background: #101017; border-color: #37313d; }
QGroupBox { border: 1px solid #595064; border-radius: 6px; margin-top: 12px; padding: 14px 10px 10px 10px; font-size: 12pt; }
QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 6px; color: #00dce9; font-size: 12pt; font-weight: 600; }
QScrollBar:vertical { background: #101017; width: 12px; }
QScrollBar::handle:vertical { background: #595064; min-height: 24px; border-radius: 6px; }
QScrollBar::handle:vertical:hover { background: #00aab5; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; width: 0; }
QProgressBar { border: 1px solid #595064; background: #15151e; color: #f2eff8; text-align: center; }
QProgressBar::chunk { background: #00aab5; }
PartitionLabelsView, PartitionLabelsView QWidget { background-color: #eeeeee; color: #111111; }
QToolTip { background: #211527; color: white; border: 1px solid #00dce9; }
''')
    for name, body in {
        'shadowrealm-os-bootloader-config': '''import pathlib
import shutil
import libcalamares
def run():
    root=pathlib.Path(libcalamares.globalstorage.value("rootMountPoint"))
    if root==pathlib.Path("/") or not (root/"etc/debian_version").is_file():
        return ("Invalid installation target", "The installer target was not mounted.")
    if not (root/"usr/sbin/grub-install").is_file():
        return ("Bootloader files are missing", "The live image must include GRUB for offline installation.")
    # A LUKS key in the initramfs must never be readable by ordinary accounts.
    folder=root/"etc/initramfs-tools/conf.d"
    folder.mkdir(parents=True,exist_ok=True)
    (folder/"shadowrealm-os-permissions").write_text("UMASK=0077\\n")
    # Debian's 05_debian_theme falls back to its blue artwork unless
    # GRUB_BACKGROUND names a real file in the target. The live image has no
    # /boot/grub, so put a branded wallpaper in the target before running
    # grub-mkconfig instead of relying on the live root.
    grub=root/"etc/default/grub"
    background=root/"boot/grub/shadowrealm-os-background.png"
    source=root/"usr/share/backgrounds/shadowrealm-os/logo-focused/ShadowRealm-OS-Neon.png"
    if source.is_file():
        background.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source,background)
    marker="# ShadowRealm-OS boot appearance"
    if grub.is_file() and background.is_file():
        lines=[line for line in grub.read_text().splitlines()
               if not line.startswith("GRUB_BACKGROUND=") and line != marker]
        lines.extend((marker,"GRUB_BACKGROUND=/boot/grub/shadowrealm-os-background.png"))
        grub.write_text("\\n".join(lines)+"\\n")
    return None
''',
        'shadowrealm-os-target-check': '''import pathlib
import shutil
import libcalamares

# Stop before unpackfs writes into a target that cannot hold the system.
# 20 GB is the installer's advertised minimum; 18 GiB is the same target
# minus the EFI partition and filesystem overhead.
MINIMUM_BYTES = 18 * 1024 ** 3

def run():
    value=libcalamares.globalstorage.value("rootMountPoint")
    if not isinstance(value,str) or not value:
        return ("Installation target is not mounted", "No target filesystem was provided. Restart the live session before retrying the installation.")
    root=pathlib.Path(value).resolve()
    if root==pathlib.Path("/") or not root.is_mount():
        return ("Installation target is not mounted", "The target disk could not be mounted. Files have not been copied. Restart the live session before retrying the installation.")
    total=shutil.disk_usage(root).total
    if total < MINIMUM_BYTES:
        return ("The selected disk is too small",
                "ShadowRealm-OS needs at least 20 GB of disk space. This target has %.1f GB, so installation stopped before any system files were copied. Choose a larger disk or expand the virtual disk, then restart the installer." % (total / 1024 ** 3))
    return None
''',
        'shadowrealm-os-finalize': '''import pathlib
import libcalamares
def run():
    root=pathlib.Path(libcalamares.globalstorage.value("rootMountPoint"))
    if root==pathlib.Path("/") or not (root/"etc/debian_version").is_file():
        return ("Invalid installation target", "The installer target was not mounted.")
    # The filesystem root must be traversable by services and user sessions.
    # Staging directories created by mktemp are private and can otherwise
    # propagate mode 0700 through an archive into the installed root.
    root.chmod(0o755)
    sources="""# Debian repositories; package signatures are verified by APT.
deb https://deb.debian.org/debian trixie main contrib non-free-firmware
deb-src https://deb.debian.org/debian trixie main contrib non-free-firmware
deb https://deb.debian.org/debian trixie-updates main contrib non-free-firmware
deb-src https://deb.debian.org/debian trixie-updates main contrib non-free-firmware
deb https://security.debian.org/debian-security trixie-security main contrib non-free-firmware
deb-src https://security.debian.org/debian-security trixie-security main contrib non-free-firmware
"""
    (root/"etc/apt/sources.list").write_text(sources)
    # Drop the stock duplicate and live-build's temporary unsigned local feed.
    for name in ("zz-sources.list", "packages.list"):
        (root/"etc/apt/sources.list.d"/name).unlink(missing_ok=True)
    # Debian's signed EFI GRUB may start with its prefix on the ESP, rather
    # than reading the differently named ShadowRealm-OS vendor helper automatically.
    # Dispatch only our own firmware path; never replace another OS's file.
    vendor=root/"boot/efi/EFI/ShadowRealm-OS/grub.cfg"
    if vendor.is_file():
        entry=root/"boot/efi/boot/grub/grub.cfg"
        marker="# ShadowRealm-OS signed-GRUB compatibility entry"
        if entry.exists() and not entry.read_text().startswith(marker):
            return ("EFI configuration conflict", "Use a dedicated EFI partition; an existing boot configuration was preserved.")
        entry.parent.mkdir(parents=True,exist_ok=True)
        entry.write_text(marker+"\\nif [ \\"$fw_path\\" = \\"($root)/EFI/ShadowRealm-OS\\" ]; then\\n configfile ($root)/EFI/ShadowRealm-OS/grub.cfg\\nfi\\n")
    for image in (root/"boot").glob("initrd.img-*"):
        image.chmod(0o600)
    username=libcalamares.globalstorage.value("username")
    if isinstance(username,str) and username and "/" not in username and username not in (".",".."):
        shortcut=root/"home"/username/"Desktop/Install ShadowRealm-OS.desktop"
        if shortcut.resolve().is_relative_to(root/"home") and shortcut.is_file() and "Exec=shadowrealm-os-install" in shortcut.read_text():
            shortcut.unlink()
            try: shortcut.parent.rmdir()
            except OSError: pass
    return None
''',
    }.items():
        base = 'usr/lib/calamares/modules/'+name+'/'
        put(root, base+'module.desc', f'---\ntype: job\nname: {name}\ninterface: python\nscript: main.py\n')
        put(root, base+'main.py', body)
        compile(body, name, 'exec')
    put(root, 'usr/bin/shadowrealm-os-install-guidance', (a.source/'shadow-install-guidance').read_text(), 0o755)
    put(root, 'usr/bin/shadowrealm-os-install', '''#!/bin/sh
set -eu
if [ ! -f /run/live/medium/live/filesystem.squashfs ]; then
 echo 'Start the ShadowRealm-OS installer from the live USB or ISO.' >&2
 exit 1
fi
if [ -n "${DISPLAY:-}" ] && [ -x /usr/bin/shadowrealm-os-install-guidance ]; then
 /usr/bin/shadowrealm-os-install-guidance || exit 0
fi
runtime_dir=${XDG_RUNTIME_DIR:-/tmp}
exec 9>"$runtime_dir/shadowrealm-os-installer.lock"
flock -n 9 || exit 0
restore() {
 xhost -si:localuser:root >/dev/null 2>&1 || true
 if [ -f /etc/fstab.shadowrealm-os-live ]; then sudo mv /etc/fstab.shadowrealm-os-live /etc/fstab; fi
}
trap restore EXIT HUP INT TERM
if [ -f /etc/fstab ] && [ ! -e /etc/fstab.shadowrealm-os-live ]; then
 sudo mv /etc/fstab /etc/fstab.shadowrealm-os-live
fi
xhost +si:localuser:root >/dev/null
export QT_AUTO_SCREEN_SCALE_FACTOR=1
pkexec /usr/bin/calamares --config /etc/shadowrealm-os/calamares -stylesheet /usr/share/shadowrealm-os/installer.qss
''', 0o755)
    put(root, 'etc/polkit-1/rules.d/45-shadowrealm-os-live-installer.rules', '''// The live session already grants local sudo without a password.
// Authorize only the installer action, only from its active local session.
polkit.addRule(function(action, subject) {
    if (action.id === "com.github.calamares.calamares.pkexec.run" && subject.local && subject.active) {
        try {
            if (polkit.spawn(["/usr/bin/test", "-f", "/run/live/medium/live/filesystem.squashfs"]) === "") {
                return polkit.Result.YES;
            }
        } catch (error) { }
    }
});
''')
    entry = '[Desktop Entry]\nType=Application\nName=Install ShadowRealm-OS\nComment=Install ShadowRealm-OS on a selected disk\nExec=shadowrealm-os-install\nTryExec=/usr/bin/calamares\nIcon=/usr/share/pixmaps/shadowrealm-os-logo.png\nTerminal=false\nCategories=System;\n'
    put(root, 'usr/share/applications/org.shadowrealm_os.install.desktop', entry)
    # Seed before xfdesktop starts; late file creation can leave duplicate live-overlay icons.
    put(root, 'etc/skel/Desktop/Install ShadowRealm-OS.desktop', entry, 0o755)
    diverted = ['etc/xdg/autostart/calamares-desktop-icon.desktop', 'usr/share/applications/calamares-install-debian.desktop', 'usr/share/applications/debian-installer-launcher.desktop']
    for path in diverted:
        put(root, path, '[Desktop Entry]\nType=Application\nName=ShadowRealm-OS installer entry managed separately\nExec=true\nHidden=true\nNoDisplay=true\n')
    pre = '#!/bin/sh\nset -e\n'
    post = '#!/bin/sh\nset -e\nif [ "$1" = remove ] || [ "$1" = purge ] || [ "$1" = abort-install ]; then\n'
    for path in diverted:
        path = '/'+path
        pre += f'dpkg-divert --package shadowrealm-os-installer-settings --add --rename --divert {path}.debian {path}\n'
        post += f' dpkg-divert --package shadowrealm-os-installer-settings --remove --rename --divert {path}.debian {path}\n'
    post += 'fi\n'
    put(root, 'DEBIAN/preinst', pre, 0o755)
    put(root, 'DEBIAN/postrm', post, 0o755)
    put(root, 'usr/share/doc/shadowrealm-os-installer-settings/copyright', (a.source/'LICENSE').read_text()+'\nDebian-derived installer configuration retains the following notices:\n'+(a.source/'calamares-settings-COPYRIGHT').read_text())
    put(root, 'DEBIAN/control', f'''Package: shadowrealm-os-installer-settings
Version: {version}
Section: admin
Priority: optional
Architecture: all
Maintainer: ShadowRealm-OS contributors <packages@shadowrealm-os.invalid>
Depends: calamares, calamares-settings-debian, shadowrealm-os-artwork (>= 0.2.28), pkexec, sudo, x11-xserver-utils, util-linux, grub2-common, grub-pc-bin, grub-efi-amd64-bin, cryptsetup-initramfs, keyutils, isolinux, syslinux-common
Description: ShadowRealm-OS graphical live installer and offline boot configuration
''')
    from package_files import prepare_package
    prepare_package(root)
    subprocess.run(['dpkg-deb','--root-owner-group','--build',str(root),str(a.output/f'shadowrealm-os-installer-settings_{version}_all.deb')],check=True)
