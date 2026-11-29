"""Compatibility alias names and SR logo encoding; see icon_consistency for rendering."""
import base64,io
import tarfile
from pathlib import Path
from PIL import Image

SIZES = (16, 24, 32, 48, 64, 96, 128, 256)

ALIASES = {
    "user-home": "home",
    "folder-home": "home",
    "go-home": "home",
    "gnome-fs-home": "home",
    "user-trash": "trash",
    "user-trash-empty": "trash",
    "gnome-fs-trash-empty": "trash",
    "trashcan_empty": "trash",
    "user-trash-full": "trash-full",
    "gnome-fs-trash-full": "trash-full",
    "trashcan_full": "trash-full",
    "folder": "folder-new",
    "folder-open": "folder-new",
    "folder-new": "folder-new",
    "folder-desktop": "folder-new",
    "folder-documents": "folder-new",
    "folder-download": "folder-new",
    "folder-downloads": "folder-new",
    "folder-music": "folder-new",
    "folder-pictures": "folder-new",
    "folder-videos": "folder-new",
    "folder-template": "folder-new",
    "folder-templates": "folder-new",
    "folder-public": "folder-new",
    "folder-publicshare": "folder-new",
    "folder-remote": "folder-new",
    "shadow-menu": "app-menu",
    "shadowrealm-os-release-shadow-menu": "app-menu",
    "shadowrealm-os-dock-menu": "app-menu",
    "shadowrealm-os-app-menu": "app-menu",
    "shadow-dock-launcher": "app-menu",
    "preferences-system": "settings",
    "preferences-desktop": "settings",
    "applications-system": "settings",
    "applications-internet": "network",
    "network-workgroup": "network",
    "applications-graphics": "image-viewer",
    "applications-multimedia": "media",
    "applications-office": "editor",
    "applications-utilities": "terminal",
    "applications-games": "launcher",
    "applications-development": "terminal",
    "applications-accessories": "widgets",
    "system-software-update": "updates",
    "system-software-install": "updates",
    "shadow-software": "updates",
    "system-help": "help",
    "system-users": "users",
    "user-info": "users",
    "shadow-account": "users",
    "network-wired": "network",
    "nm-device-wired": "network",
    "network-wireless": "network",
    "audio-volume-high": "audio",
    "audio-volume-medium": "audio",
    "utilities-terminal": "terminal",
    "system-file-manager": "files",
    "web-browser": "browser",
    "system-search": "search",
    "preferences-desktop-theme": "theme",
    "computer": "disk",
    "drive-harddisk": "disk",
    "drive-harddisk-system": "disk",
    "filesystem-root": "disk",
    "network-server": "network",
    "user-bookmarks": "folder-new",
    "user-desktop": "folder-new",
    "inode-directory": "folder-new",
}

BRAND_NAMES = {
    "start-here",
    "start-here-symbolic",
    "distributor-logo",
    "shadowrealm-os-logo",
    "shadow-menu",
    "shadowrealm-os-release-shadow-menu",
    "shadowrealm-os-dock-menu",
    "shadowrealm-os-app-menu",
    "shadow-dock-launcher",
    "orbital-dock-menu",
    "orbital-dock-launcher",
    "shadowrealm-os-release-orbital-dock-launcher",
    "shadowrealm-os-dock-launcher",
}

def _brand_svg(png):
    with Image.open(io.BytesIO(png)) as image:
        width, height = image.size
    encoded = base64.b64encode(png).decode("ascii")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}"><image width="{width}" height="{height}" '
            f'href="data:image/png;base64,{encoded}"/></svg>').encode()


def seed_branding(root,source):
    """Read the shared circular masters without copying the artwork payload."""
    destination=Path(root)/'usr/share/shadowrealm-os/branding'
    destination.mkdir(parents=True,exist_ok=True)
    with tarfile.open(Path(source)/'shadowrealm-os-artwork-source.tar.gz',mode='r|gz') as archive:
        for member in archive:
            name=Path(member.name).name
            if member.isfile() and name.startswith('ShadowRealm-OS-Circular-') and name.endswith('.png'):
                target=destination/name
                if not target.exists():target.write_bytes(archive.extractfile(member).read())
    if not (destination/'ShadowRealm-OS-Circular-Neon.png').is_file():
        raise ValueError('Artwork input is missing the circular Neon SR master')
