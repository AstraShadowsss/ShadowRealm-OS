#!/usr/bin/python3
"""Install ShadowRealm-OS defaults for an individual desktop account."""
import hashlib
import re
import importlib.util
import json
import fcntl
import tempfile
import time
import os
import shutil
import subprocess
import sys
from pathlib import Path

PAYLOAD = Path("/usr/share/shadowrealm-os/desktop")
COMMANDS = {
    "search": ("local-file-search.py", "--gui"),
    "clock": ("gnome-clocks",),
    "control-center": ("shadow-link", "--control-center"),
    "appearance": ("shadow-appearance",),
    "network": ("shadow-link", "--network"),
    "shield": ("shadow-link", "--shield"),
    "audio": ("shadow-link", "--audio"),
    "account": ("shadow-account",),
    "software": ("shadow-software",),
    "terminal": ("shadow-terminal",),
    "files": ("shadow-files",),
    "browser": ("shadow-browser",),
    "bluetooth": ("shadow-link", "--bluetooth"),
    "menu": ("shadow-link", "--menu"),
    "widgets": ("shadow-link", "--widgets"),
    "widget-settings": ("shadow-link", "--widget-settings"),
    "session": ("shadow-xfce-session",),
    "display-scale": ("shadow_display_scale.py", "--apply"),
    "first-run": ("shadow-first-run",),
    "welcome": ("shadow-first-run", "--force"),
}


def copy_asset_data(source, temporary, links=None):
    """Preserve package hardlinks without linking writable profiles to /usr."""
    details = source.stat()
    key = (details.st_dev, details.st_ino)
    prior = links.get(key) if links is not None else None
    if prior:
        anchor, identity = prior
        try:
            current = anchor.stat()
            if not anchor.is_symlink() and (current.st_dev, current.st_ino) == identity:
                Path(temporary).unlink(missing_ok=True)
                os.link(anchor, temporary)
                return key
        except OSError:
            pass
    shutil.copy2(source, temporary)
    return key


def remember_asset_link(source_key, destination, links):
    if links is not None:
        details = destination.stat()
        links[source_key] = (destination, (details.st_dev, details.st_ino))


def share_existing_default(source, destination, links):
    if links is None or destination.is_symlink() or not destination.is_file():
        return
    details = source.stat()
    if details.st_nlink < 2 or details.st_size != destination.stat().st_size:
        return
    key = (details.st_dev, details.st_ino)
    prior = links.get(key)
    if prior:
        try:
            if os.path.samefile(prior[0], destination):return
        except OSError:
            pass
    if source.read_bytes() != destination.read_bytes():
        return
    if prior:
        fd, temporary = tempfile.mkstemp(prefix=".shadow-share-", dir=destination.parent)
        os.close(fd)
        try:
            copy_asset_data(source, temporary, links)
            os.replace(temporary, destination)
        finally:
            Path(temporary).unlink(missing_ok=True)
    remember_asset_link(key, destination, links)


def copy_file_default(source, destination, links=None):
    if os.path.lexists(destination):
        share_existing_default(source, destination, links)
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=".shadow-default-", dir=destination.parent)
    os.close(fd)
    try:
        key = copy_asset_data(source, temporary, links)
        try:
            os.link(temporary, destination)
            remember_asset_link(key, destination, links)
        except FileExistsError:
            pass
    finally:
        Path(temporary).unlink(missing_ok=True)


def copy_defaults(source, target, links=None):
    for path in sorted(source.rglob("*")):
        if source.name == "runtime" and path.relative_to(source).parts[0] == "bin":
            continue
        if path.is_symlink():
            continue
        dest = target / path.relative_to(source)
        if path.is_dir():
            dest.mkdir(parents=True, exist_ok=True)
        else:
            copy_file_default(path, dest, links)


def write_default(path, text):
    if os.path.lexists(path):
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("x", encoding="utf-8") as file:
            file.write(text)
    except FileExistsError:
        pass


def refresh_corridor_wallpapers(home, payload):
    manifest = payload / "corridor-wallpaper-previous.json"
    marker = home / ".local/state/shadowrealm-os/corridor-wallpapers-v2"
    target = home / "Pictures/Backgrounds"
    if marker.exists() or not manifest.is_file() or not target.resolve().is_relative_to(home.resolve()):
        return
    for name, previous_hash in json.loads(manifest.read_text()).items():
        source = payload / "wallpapers" / name
        existing = target / name
        if existing.is_symlink() or not existing.is_file() or not source.is_file():
            continue
        known_hashes = previous_hash if isinstance(previous_hash, list) else [previous_hash]
        if hashlib.sha256(existing.read_bytes()).hexdigest() not in known_hashes:
            continue
        with tempfile.NamedTemporaryFile(dir=target, delete=False) as temp:
            temporary = Path(temp.name)
        try:
            shutil.copy2(source, temporary)
            os.replace(temporary, existing)
        finally:
            temporary.unlink(missing_ok=True)
    write_default(marker, "1\n")


def _refresh_css_finish(home, system_share, start, end):
    for shipped in (system_share / "themes").glob("ShadowRealm-OS-*/gtk-*/gtk.css"):
        local = home / ".themes" / shipped.relative_to(system_share / "themes")
        if (not local.is_file() or local.is_symlink() or
                not local.resolve().is_relative_to(home.resolve())):
            continue
        factory = shipped.read_text()
        if start not in factory:
            continue
        fragment = start + factory.partition(start)[2].partition(end)[0] + end
        text = local.read_text()
        if start in text and end in text:
            before, _, rest = text.partition(start)
            text = before + fragment + rest.partition(end)[2]
        else:
            text += "\n" + fragment + "\n"
        if text == local.read_text():
            continue
        with tempfile.NamedTemporaryFile(dir=local.parent, delete=False) as temp:
            temporary = Path(temp.name)
            temp.write(text.encode("utf-8"))
            os.chmod(temp.name, 0o644)
        try:
            os.replace(temporary, local)
        finally:
            temporary.unlink(missing_ok=True)


def refresh_control_finish(home, system_share):
    start = "/* ShadowRealm control finish */"
    end = "/* End ShadowRealm control finish */"
    _refresh_css_finish(home, system_share, start, end)


def refresh_unified_finish(home, system_share):
    start = "/* ShadowRealm unified interaction v1 */"
    end = "/* End ShadowRealm unified interaction v1 */"
    _refresh_css_finish(home, system_share, start, end)


def refresh_xfwm4_frames(home, system_share):
    """Keep factory window frames following the installed artwork.

    Xfwm prefers ~/.themes over /usr/share/themes. The desktop seeds a local
    theme copy for editable GTK styles, but the Xfwm subtree is factory-owned.
    A symlink makes artwork upgrades take effect on the next Xfwm reload
    instead of leaving the old local frame in place.
    """
    for source in sorted((system_share / "themes").glob("ShadowRealm-OS-*/xfwm4")):
        theme = home / ".themes" / source.parent.name
        if (source.is_symlink() or not source.is_dir() or
                theme.is_symlink() or not theme.is_dir()):
            continue
        destination = theme / "xfwm4"
        if destination.is_symlink() and destination.resolve() == source.resolve():
            continue
        if destination.is_symlink() or destination.is_file():
            destination.unlink()
        elif destination.is_dir():
            shutil.rmtree(destination)
        destination.symlink_to(source, target_is_directory=True)


MENU_ICON_NAMES = {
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


def refresh_factory_menu_icons(home, system_share):
    """Refresh only the brand menu aliases in the per-user icon themes."""
    manifest = home / ".local/share/shadow-link/appearance-modes.json"
    if not manifest.is_file():
        return
    modes = json.loads(manifest.read_text())
    for record in modes.values():
        icons = record.get("icons")
        if not isinstance(icons, str):
            continue
        source_root = system_share / "icons" / icons
        target_root = home / ".local/share/icons" / icons
        if not source_root.is_dir():
            continue
        for name in MENU_ICON_NAMES:
            for source in source_root.rglob(name + ".*"):
                if (not source.is_file() or source.is_symlink() or
                        "apps" not in source.parts):
                    continue
                target = target_root / source.relative_to(source_root)
                target.parent.mkdir(parents=True, exist_ok=True)
                if target.is_symlink() or (target.is_file() and target.read_bytes() == source.read_bytes()):
                    continue
                temporary = target.with_name(target.name + ".factory-new")
                try:
                    shutil.copy2(source, temporary)
                    os.replace(temporary, target)
                finally:
                    temporary.unlink(missing_ok=True)


def custom_icon_names(home):
    """Keep saved Studio overrides separate from replaceable factory assets."""
    directory=Path(home)/'.local/state/shadowrealm-os/icon-rebuild-v3'
    try:state=json.loads((directory/'installed.json').read_text())
    except (OSError,ValueError):state={}
    protected=set()
    for logo in (directory/'custom-logos').glob('*.png'):
        identity=logo.stem
        if not re.fullmatch(r'[A-Za-z0-9_.+-]+',identity):continue
        token=hashlib.sha256(identity.encode()).hexdigest()[:20]
        protected.update({'sr-menu-'+token,'sr-unified-'+token})
        protected.update(state.get('app_aliases',{}).get(identity,[]))
        original=state.get('original_icons',{}).get(identity)
        if original in state.get('original_aliases',[]):protected.add(original)
    return protected


def link_managed_programs(home, payload):
    """Migrate unchanged packaged copies; preserve edited scripts and custom links."""
    programs = home / ".local/share/shadow-link/bin"
    programs.mkdir(parents=True, exist_ok=True)
    if not programs.resolve().is_relative_to(home.resolve()):
        return
    try:
        history = json.loads((payload / "managed-runtime-hashes.json").read_text())
    except (OSError, ValueError):
        history = {}
    for source in (payload / "runtime/bin").iterdir():
        if not source.is_file():
            continue
        target = programs / source.name
        if target.is_symlink() or (target.exists() and not target.is_file()):
            continue
        if target.is_file():
            data = target.read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            known = {hashlib.sha256(source.read_bytes()).hexdigest(), *history.get(source.name, [])}
            if data and digest not in known:
                if source.name != "shadow-link":
                    continue
                backup = home / ".local/state/shadowrealm-os/runtime-backups" / (digest + "-shadow-link")
                backup.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                copy_file_default(target, backup)
        temporary = programs / ("." + source.name + ".managed-new")
        temporary.unlink(missing_ok=True)
        try:
            temporary.symlink_to(source)
            os.replace(temporary, target)
        finally:
            temporary.unlink(missing_ok=True)


def reclaim_asset_aliases(home, payload, system_share, links):
    modes = json.loads((payload / "appearance-modes.json").read_text())
    trees = [(payload / "runtime/icons", home / ".local/share/shadow-link/icons")]
    trees.extend((system_share / "icons" / mode["icons"], home / ".local/share/icons" / mode["icons"]) for mode in modes.values())
    for source, target in trees:
        if not target.is_dir():continue
        for original in source.rglob("*"):
            if original.is_symlink() or not original.is_file() or original.stat().st_nlink < 2:continue
            destination = target / original.relative_to(source)
            if destination.parent.resolve().is_relative_to(home.resolve()):
                share_existing_default(original, destination, links)


def _provision_unlocked(home, payload=PAYLOAD, system_share=Path("/usr/share")):
    base = home / ".local/share/shadow-link"
    cfg = home / ".config/shadowrealm-os"
    marker = home / ".local/state/shadowrealm-os/desktop-defaults-v1"
    link_managed_programs(home, payload)
    asset_links = {}
    # Package-owned assets have a separate version from user settings. Refresh
    # only shipped filenames; never replace unrelated user wallpapers or icons.
    asset_marker = home / ".local/state/shadowrealm-os/icon-catalog-v10"
    artwork_version=system_share/'shadowrealm-os/branding/artwork-version'
    runtime_version=payload/'runtime-version'
    asset_version='schema-10\n'+(runtime_version.read_text().strip() if runtime_version.is_file() else 'legacy-runtime')+'\n'+(artwork_version.read_text().strip() if artwork_version.is_file() else 'legacy-artwork')+'\n'
    if not asset_marker.is_file() or asset_marker.read_text() != asset_version:
        reclaim_asset_aliases(home, payload, system_share, asset_links)
    def record_assets():
        asset_marker.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=asset_marker.parent,delete=False) as temp:
            temp.write(asset_version.encode());temporary=Path(temp.name)
        try:os.replace(temporary,asset_marker)
        finally:temporary.unlink(missing_ok=True)
    if marker.is_file() and (not asset_marker.is_file() or asset_marker.read_text()!=asset_version):
        protected_icons=custom_icon_names(home)
        def refresh_owned(source, destination):
            for original in source.rglob("*"):
                if original.is_symlink() or not original.is_file():
                    continue
                if original.suffix in ('.svg','.png') and original.stem in protected_icons:
                    continue
                dest = destination / original.relative_to(source)
                if not dest.parent.resolve().is_relative_to(home.resolve()):
                    continue
                dest.parent.mkdir(parents=True, exist_ok=True)
                fd, temporary = tempfile.mkstemp(prefix=".shadow-assets-", dir=dest.parent)
                os.close(fd)
                try:
                    source_key = copy_asset_data(original, temporary, asset_links)
                    os.replace(temporary, dest)
                    remember_asset_link(source_key, dest, asset_links)
                finally:
                    Path(temporary).unlink(missing_ok=True)
        for source, destination in (
            (payload / "runtime/icons", base / "icons"),
            (payload / "wallpapers", home / "Pictures/Backgrounds"),
        ):
            refresh_owned(source, destination)
        modes = json.loads((payload / "appearance-modes.json").read_text())
        for mode, record in modes.items():
            for category, local, name in (
                ("icons", home / ".local/share/icons", record["icons"]),
                ("themes", home / ".themes", record["theme"]),
            ):
                refresh_owned(system_share / category / name, local / name)
            record["logo"] = str(base / "icons" / mode / Path(record["logo"]).name)
            record["wallpaper"] = str(home / "Pictures/Backgrounds" / Path(record["wallpaper"]).name)
        (base / "appearance-modes.json").write_text(json.dumps(modes, indent=2) + "\n")
        selected = cfg / "appearance-mode"
        if selected.exists() and selected.read_text().strip() == "blue-white":
            selected.write_text("black-white\n")
        # Remove every old factory icon family, not only BlueWhite.  The user
        # keeps one family per current palette; unrelated personal themes are
        # never touched because only these factory-owned names are selected.
        current_icons = {record["icons"] for record in modes.values()}
        current_themes = {record["theme"] for record in modes.values()}
        for root in (home / ".local/share/icons", home / ".themes"):
            for old in root.glob("ShadowRealm-OS-*"):
                allowed = current_icons if root.name == "icons" else current_themes
                if old.is_dir() and not old.is_symlink() and old.name not in allowed:
                    shutil.rmtree(old)
        for old in (base / "icons").iterdir():
            if old.is_dir() and not old.is_symlink() and old.name not in modes and old.name != "current":
                shutil.rmtree(old)
        for retired in (home / ".themes/ShadowRealm-OS-BlueWhite",
                        home / ".local/share/icons/ShadowRealm-OS-BlueWhite"):
            if retired.is_dir() and not retired.is_symlink():
                shutil.rmtree(retired)
        for retired in (home / "Pictures/Backgrounds").glob("ShadowRealm-OS-BlueWhite-*.png"):
            retired.unlink()
        for cache in list((home / ".local/share/icons").glob("ShadowRealm-OS-*/icon-theme.cache")):
            cache.unlink(missing_ok=True)
        current = base / "icons/current"
        if current.is_symlink() and os.readlink(current) == "blue-white":
            current.unlink()
            current.symlink_to("black-white")
        record_assets()
    professional = Path("ShadowRealm-OS-Professional/gtk-3.0/gtk.css")
    local_theme = home / ".themes" / professional
    shipped_theme = system_share / "themes" / professional
    # Update copies of the previous factory stylesheet. Keep local edits.
    factory_hash = "fc2a4d0085f1dc9a3ce46303082ab1b77497e61b81172b67b4c8c763fe25faa7"
    if (local_theme.is_file() and shipped_theme.is_file() and
            local_theme.resolve().is_relative_to(home.resolve())):
        installed = local_theme.read_bytes()
        updated = shipped_theme.read_bytes()
        if installed != updated and hashlib.sha256(installed).hexdigest() == factory_hash:
            with tempfile.NamedTemporaryFile(dir=local_theme.parent, delete=False) as temp:
                temp.write(updated)
                os.chmod(temp.name, 0o644)
            try:
                os.replace(temp.name, local_theme)
            finally:
                Path(temp.name).unlink(missing_ok=True)
    refresh_control_finish(home, system_share)
    refresh_unified_finish(home, system_share)
    if marker.is_file():
        refresh_corridor_wallpapers(home, payload)
        return base
    copy_defaults(payload / "runtime", base, asset_links)
    copy_defaults(payload / "wallpapers", home / "Pictures/Backgrounds", asset_links)
    modes = json.loads((payload / "appearance-modes.json").read_text())
    for mode, record in modes.items():
        name = record["icons"]
        copy_defaults(system_share / "icons" / name, home / ".local/share/icons" / name, asset_links)
        name = record["theme"]
        copy_defaults(system_share / "themes" / name, home / ".themes" / name, asset_links)
        record["logo"] = str(base / "icons" / mode / Path(record["logo"]).name)
        record["wallpaper"] = str(home / "Pictures/Backgrounds" / Path(record["wallpaper"]).name)
        if not Path(record["logo"]).is_file() or not Path(record["wallpaper"]).is_file():
            raise RuntimeError(f"Missing artwork for {mode}.")
    write_default(base / "appearance-modes.json", json.dumps(modes, indent=2) + "\n")
    write_default(cfg / "appearance-mode", "neon\n")
    current = base / "icons/current"
    if not os.path.lexists(current):
        current.symlink_to((cfg / "appearance-mode").read_text().strip(), target_is_directory=True)
    write_default(marker, "1\n")
    record_assets()
    return base


def profile_ready(home, action, payload=PAYLOAD, system_share=Path("/usr/share")):
    """A current profile can launch while background icons are being rendered."""
    state = home / ".local/state/shadowrealm-os"
    base = home / ".local/share/shadow-link"
    versions = [payload / "runtime-version",
                system_share / "shadowrealm-os/branding/artwork-version"]
    try:
        values = [path.read_text().strip() for path in versions]
        assets = "schema-10\n" + "\n".join(values) + "\n"
        finish = "factory-finish-1\n" + "\n".join(values) + "\n"
        if not (state / "desktop-defaults-v1").is_file():return False
        if not (base / "appearance-modes.json").is_file():return False
        if (state / "icon-catalog-v10").read_text() != assets:return False
        if (state / "factory-finish-v1").read_text() != finish:return False
        command = COMMANDS.get(action, ("",))[0]
        if (payload / "runtime/bin" / command).is_file():
            return (base / "bin" / command).is_file()
        return True
    except (OSError, UnicodeError):
        return False


def provision(home, payload=PAYLOAD, system_share=Path("/usr/share")):
    state = home / ".local/state/shadowrealm-os"
    state.mkdir(parents=True, exist_ok=True)
    with (state / "provision.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        base = _provision_unlocked(home, payload, system_share)
        # These are factory-owned surfaces, so keep them synchronized even when
        # the profile marker already exists. Xfwm otherwise keeps using the
        # old local xfwm4 frame after an artwork-only upgrade.
        versions = [payload / "runtime-version",
                    system_share / "shadowrealm-os/branding/artwork-version"]
        finish_version = "factory-finish-1\n" + "\n".join(
            path.read_text().strip() if path.is_file() else "legacy" for path in versions) + "\n"
        finish_marker = state / "factory-finish-v1"
        if not finish_marker.is_file() or finish_marker.read_text() != finish_version:
            refresh_control_finish(home, system_share)
            refresh_unified_finish(home, system_share)
            refresh_xfwm4_frames(home, system_share)
            refresh_factory_menu_icons(home, system_share)
            with tempfile.NamedTemporaryFile(dir=state, delete=False) as stamp:
                stamp.write(finish_version.encode())
                temporary = Path(stamp.name)
            try:
                os.replace(temporary, finish_marker)
            finally:
                temporary.unlink(missing_ok=True)
        repair_source = payload / "runtime/bin/shadow_shortcut_icons.py"
        if repair_source.is_file():
            repair_spec = importlib.util.spec_from_file_location("shadow_shortcut_icons", repair_source)
            repair_module = importlib.util.module_from_spec(repair_spec)
            repair_spec.loader.exec_module(repair_module)
            repair_module.repair(home)
        helper = payload / "runtime/bin/shadow_palette.py"
        mode_file = home / ".config/shadowrealm-os/appearance-mode"
        manifest = base / "appearance-modes.json"
        if helper.is_file() and mode_file.is_file() and manifest.is_file():
            spec = importlib.util.spec_from_file_location("shadow_palette", helper)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            mode = mode_file.read_text().strip()
            records = json.loads(manifest.read_text())
            if mode in records:
                module.write_active_palette(mode_file.parent, mode, records[mode])
        return base


def seed_wallpaper(home, base, *, early=False):
    marker = home / ".local/state/shadowrealm-os/desktop-wallpaper-v1"
    if marker.is_file():
        return True
    from shadow_appearance_desktop import query, set_wallpaper, wallpaper_properties

    properties = wallpaper_properties()
    defaults = []
    for prop in properties:
        current = query("xfce4-desktop", prop)
        if not current or Path(current).is_relative_to("/usr/share/backgrounds/xfce") or Path(current).is_relative_to("/usr/share/desktop-base"):
            defaults.append(prop)
    if defaults:
        selection = home / ".config/shadowrealm-os/appearance-mode"
        mode = selection.read_text().strip() if selection.is_file() else "neon"
        manifest = (PAYLOAD if early else base) / "appearance-modes.json"
        modes = json.loads(manifest.read_text())
        wallpaper = Path(modes[mode]["wallpaper"])
        if early:
            wallpaper = PAYLOAD / "wallpapers" / wallpaper.name
        set_wallpaper(wallpaper, defaults, style=3)
    if properties:
        write_default(marker, "1\n")
    return bool(properties)


def launch_widgets(home, payload=PAYLOAD):
    # The separate first-login action still provisions the complete account.
    # Live status panels need their launcher and logo, not the theme catalog.
    base = home / ".local/share/shadow-link"
    runtime = payload / "runtime"
    copy_file_default(runtime / "logo.png", base / "logo.png")
    local_bin = base / "bin"
    package_bin = runtime / "bin"
    binary = local_bin / "shadow-link"
    if not binary.is_file():
        binary = package_bin / "shadow-link"
    os.environ["PATH"] = os.pathsep.join(
        [str(local_bin), str(package_bin), os.environ.get("PATH", "/usr/bin:/bin")]
    )
    os.execv(binary, [str(binary), "--widgets"])


def ensure_icon_watcher(home):
    script = Path('/usr/lib/shadowrealm-os/icon-studio/engine/rebuild.py')
    if not script.is_file():
        return
    state = home / '.local/state/shadowrealm-os/icon-rebuild-v3'
    state.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        with (state / 'watch.lock').open('a') as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                return
        descriptor = os.open(state / 'watch.log', os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        with os.fdopen(descriptor, 'ab') as log:
            subprocess.Popen([sys.executable, str(script), '--watch'], stdin=subprocess.DEVNULL,
                             stdout=log, stderr=log, start_new_session=True)
    except OSError as error:
        print(f'Icon watcher will retry at the next launch: {error}', file=sys.stderr)


def main():
    if os.geteuid() == 0:
        raise SystemExit("Start ShadowRealm-OS Desktop as your regular account.")
    action = sys.argv[1] if len(sys.argv) == 2 else ""
    if action == "sync-widgets":
        home = Path.home()
        mode = home / ".config/shadowrealm-os/appearance-mode"
        sys.path.insert(0, str(PAYLOAD / "runtime/bin"))
        from shadow_whole_theme import set_widgets
        set_widgets(mode.is_file() and mode.read_text().strip().startswith("professional"),
                    home / ".local/share/shadow-link")
        return
    if action not in COMMANDS and action != "prepare":
        raise SystemExit("Choose a valid ShadowRealm-OS desktop action.")
    if action == "widgets":
        launch_widgets(Path.home())
        return
    if action == "prepare":
        # The packaged wallpaper is already usable while the profile's
        # wallpapers, themes and icons are being copied into the home folder.
        # Display discovery may still be unavailable at this point.
        sys.path.insert(0, str(PAYLOAD / "runtime/bin"))
        try:
            seed_wallpaper(Path.home(), PAYLOAD, early=True)
        except (OSError, ValueError, KeyError, RuntimeError, subprocess.SubprocessError) as error:
            print(f"Desktop wallpaper startup will retry after setup: {error}", file=sys.stderr)
    home = Path.home()
    base = home / ".local/share/shadow-link" if action != "prepare" and profile_ready(home, action) else provision(home)
    ensure_icon_watcher(Path.home())
    sys.path.insert(0,str(PAYLOAD / 'runtime/bin'))
    from shadow_icon_style import migrate_icon_families
    migrate_icon_families(base)
    if action == "prepare":
        # Keep Print consistent with the installed screenshot application.
        # Preserve deliberately chosen shortcuts on existing accounts.
        sys.path.insert(0, str(base / 'bin'))
        from shadow_appearance_desktop import query, set_property
        shortcut_marker = Path.home() / '.local/state/shadowrealm-os/screenshot-default-v1'
        if not shortcut_marker.exists():
            binding = query('xfce4-keyboard-shortcuts', '/commands/custom/Print')
            if not binding or 'xfce4-screenshooter' in binding:
                set_property('xfce4-keyboard-shortcuts', '/commands/custom/Print', '/usr/bin/shutter -s')
            write_default(shortcut_marker, '1\n')
        for attempt in range(30):
            try:
                if seed_wallpaper(Path.home(), base):
                    break
            except (RuntimeError, subprocess.SubprocessError):
                pass
            time.sleep(0.5)
        # Installation is offered only in the temporary live session.
        if Path('/run/live/medium/live/filesystem.squashfs').is_file():
            shortcut = Path.home() / 'Desktop/Install ShadowRealm-OS.desktop'
            # Trust only the unchanged launcher supplied by the installed package.
            # Xfce 4.20 checks a content SHA256, not GNOME's boolean alone.
            import hashlib
            packaged = Path('/usr/share/applications/org.shadowrealm_os.install.desktop')
            if packaged.is_file():
                content = packaged.read_bytes()
                write_default(shortcut, content.decode('utf-8'))
                if shortcut.read_bytes() == content:
                    shortcut.chmod(0o755)
                    for attribute, value in [('metadata::trusted', 'true'),
                        ('metadata::xfce-exe-checksum', hashlib.sha256(content).hexdigest())]:
                        subprocess.run(['gio', 'set', '-t', 'string', str(shortcut), attribute, value],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return
    command, *args = COMMANDS[action]
    binary = base / "bin" / command
    if not binary.is_file():
        installed=shutil.which(command)
        if not installed:raise SystemExit(f"The application '{command}' is not installed.")
        binary=Path(installed)
    os.environ["PATH"] = str(base / "bin") + ":" + os.environ.get("PATH", "/usr/bin:/bin")
    if binary.suffix == ".py":
        os.execv(sys.executable, [sys.executable, str(binary), *args])
    os.execv(binary, [str(binary), *args])


if __name__ == "__main__":
    main()
