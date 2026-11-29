"""Seed captured GTK themes, window borders and appearance assets.

Package builders apply these snapshots before the final canonical icon pass.
The canonical renderer then synchronizes all factory icon aliases and raster
sizes; applying a captured icon tree after that pass would restore stale art.

frozen-system-themes.tar.gz supplies system GTK and Xfwm4 files.
frozen-appearance.tar.gz supplies captured user GTK overrides and icon inputs.
User theme links point to the packaged system Xfwm4 borders.
"""
from pathlib import Path
import re
import shutil
import tarfile
import tempfile

SNAPSHOT = 'frozen-appearance.tar.gz'
SYSTEM_SNAPSHOT = 'frozen-system-themes.tar.gz'

MAPPING = (
    ('.local/share/icons', 'usr/share/icons'),
    ('.themes', 'usr/share/themes'),
    ('.local/share/shadow-link/icons',
     'usr/share/shadowrealm-os/desktop/runtime/icons'),
)


def _extract(archive, destination):
    with tarfile.open(archive, 'r:gz') as snapshot:
        try:
            snapshot.extractall(destination, filter='fully_trusted')
        except TypeError:  # Python < 3.12
            snapshot.extractall(destination)


def overlay(root, source):
    source = Path(source)
    root = Path(root)
    appearance = source / SNAPSHOT
    system = source / SYSTEM_SNAPSHOT
    for archive in (appearance, system):
        if not archive.is_file():
            raise SystemExit('Frozen appearance snapshot is missing: ' + str(archive))
    # /tmp is a small tmpfs in the build environment; the snapshots are
    # hundreds of megabytes, so stage them on the build disk instead.
    scratch = '/var/tmp' if Path('/var/tmp').is_dir() else None
    with tempfile.TemporaryDirectory(prefix='shadowrealm-frozen-', dir=scratch) as temporary:
        base = Path(temporary)
        _extract(system, base / 'system')
        _extract(appearance, base / 'user')

        # Real window borders and the base GTK themes.
        system_themes = base / 'system/usr/share/themes'
        if system_themes.is_dir():
            target = root / 'usr/share/themes'
            target.mkdir(parents=True, exist_ok=True)
            for entry in system_themes.iterdir():
                destination = target / entry.name
                if entry.is_dir():
                    shutil.copytree(entry, destination, dirs_exist_ok=True,
                                    symlinks=True)
                else:
                    shutil.copy2(entry, destination)

        for source_path, target_path in MAPPING:
            folder = base / 'user' / source_path
            if not folder.is_dir():
                continue
            target = root / target_path
            target.mkdir(parents=True, exist_ok=True)
            for entry in folder.iterdir():
                if entry.name == 'current':
                    continue
                destination = target / entry.name
                if not entry.is_dir():
                    shutil.copy2(entry, destination)
                    continue
                if source_path != '.themes':
                    shutil.copytree(entry, destination, dirs_exist_ok=True,
                                    symlinks=True)
                    continue
                # ~/.themes/<theme>/xfwm4 is an absolute link back to the
                # system theme.  Keep the real system border files and copy
                # only the user's GTK/index overrides.
                destination.mkdir(parents=True, exist_ok=True)
                for item in entry.iterdir():
                    if item.is_symlink():
                        continue
                    if item.is_dir():
                        shutil.copytree(item, destination / item.name,
                                        dirs_exist_ok=True, symlinks=True)
                    else:
                        shutil.copy2(item, destination / item.name)
    # The captured runtime tree can still hold older glossy dock copies while
    # the approved flat artwork lives in the icon themes.  Make the runtime
    # dock SVGs mirror the theme art so the shipped look is unambiguous.
    runtime_root = root / 'usr/share/shadowrealm-os/desktop/runtime/icons'
    for theme in (root / 'usr/share/icons').glob('ShadowRealm-OS-*'):
        mode = re.sub(r'(?<!^)(?=[A-Z])', '-',
                      theme.name.removeprefix('ShadowRealm-OS-')).lower()
        runtime = runtime_root / mode
        if not runtime.is_dir():
            continue
        for svg in (theme / 'scalable/apps').glob('orbital-dock-*.svg'):
            (runtime / svg.name).write_bytes(svg.read_bytes())
    for cache in (root / 'usr/share/icons').glob('ShadowRealm-OS-*/icon-theme.cache'):
        cache.unlink(missing_ok=True)
