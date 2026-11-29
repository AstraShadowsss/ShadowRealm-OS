"""Keep executable scripts portable when package sources come from Windows."""
import os
from pathlib import Path
import stat
import tempfile
import hashlib
import re
import subprocess


def deduplicate_icons(root):
    """Store identical aliases once per package, without crossing ownership."""
    root=Path(root)
    anchors={}
    saved=0
    for directory in (root/'usr/share/icons',root/'usr/share/shadowrealm-os/desktop/runtime/icons'):
        if not directory.is_dir():continue
        for path in sorted(directory.rglob('*')):
            if path.is_symlink() or path.suffix not in ('.svg','.png') or not path.is_file():continue
            details=path.stat()
            key=(details.st_size,stat.S_IMODE(details.st_mode),hashlib.sha256(path.read_bytes()).digest())
            prior=anchors.get(key)
            if prior is None:
                anchors[key]=path
                continue
            if os.path.samefile(prior,path):continue
            temporary=path.with_name(path.name+'.package-link')
            try:
                os.link(prior,temporary)
                os.replace(temporary,path)
                saved+=details.st_size
            finally:temporary.unlink(missing_ok=True)
    return saved


def normalize_scripts(roots):
    changed = []
    for root in map(Path, roots):
        paths = [root] if root.is_file() else root.rglob('*')
        for path in paths:
            if path.is_symlink() or not path.is_file():
                continue
            with path.open('rb') as stream:
                if stream.read(2) != b'#!':
                    continue
            original = path.read_bytes()
            normalized = original.replace(b'\r\n', b'\n')
            if normalized == original:
                continue
            details = path.stat()
            fd, temporary = tempfile.mkstemp(prefix='.script-new-', dir=path.parent)
            try:
                with os.fdopen(fd, 'wb') as stream:
                    stream.write(normalized)
                    stream.flush()
                    os.fsync(stream.fileno())
                os.chmod(temporary, stat.S_IMODE(details.st_mode))
                if hasattr(os, 'geteuid') and os.geteuid() == 0:
                    os.chown(temporary, details.st_uid, details.st_gid)
                os.replace(temporary, path)
            finally:
                Path(temporary).unlink(missing_ok=True)
            changed.append(str(path))
    return changed


def prepare_package(root):
    """Make shared package data readable even under a private build umask."""
    root = Path(root)
    changed = normalize_scripts([root])
    root.chmod(0o755)
    for directory in (root/'usr', root/'etc/xdg', root/'DEBIAN'):
        if not directory.is_dir() or directory.is_symlink():
            continue
        directory.chmod(0o755)
        for path in directory.rglob('*'):
            if path.is_symlink():
                continue
            if path.is_dir():
                path.chmod(0o755)
            elif path.is_file():
                executable = bool(stat.S_IMODE(path.stat().st_mode) & 0o111)
                path.chmod(0o755 if executable else 0o644)
    deduplicate_icons(root)
    control=root/'DEBIAN/control'
    if control.is_file():
        size=subprocess.check_output(['du','-sk','--exclude=DEBIAN',str(root)],text=True).split()[0]
        text=re.sub(r'^Installed-Size:.*\n?','',control.read_text(),flags=re.M)
        maintainer=Path(__file__).with_name('MAINTAINER')
        if maintainer.is_file():
            text=re.sub(r'^Maintainer:.*$',lambda _: 'Maintainer: '+maintainer.read_text().strip(),text,flags=re.M)
        control.write_text(text.rstrip()+'\nInstalled-Size: '+size+'\n')
    return changed


if __name__ == '__main__':
    import sys
    print('Normalized executable scripts:', len(normalize_scripts(sys.argv[1:])))
