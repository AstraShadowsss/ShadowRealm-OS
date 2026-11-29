"""Build coordinated palette variants from the existing Neon geometry."""
import base64
import colorsys
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import re
import shutil
import subprocess
import tarfile
import xml.etree.ElementTree as ET
from pathlib import Path

_rendered = {}


def render_svg(svg):
    data = svg.encode()
    key = hashlib.sha256(data).digest()
    if key not in _rendered:
        result = subprocess.run(['rsvg-convert'], input=data, capture_output=True)
        if result.returncode:
            raise RuntimeError('rsvg-convert failed: ' + result.stderr.decode('utf-8', 'replace').strip())
        _rendered[key] = result.stdout
    return _rendered[key]


def embedded_image(source, limit=3_000_000):
    """Return (mime, base64) for an SVG image href that librsvg can parse.

    librsvg 2.60 aborts with "premature end of data" once a single inline
    payload grows past a few megabytes, which a 1920x1080 PNG easily does.
    Re-encode opaque artwork and fall back to JPEG for anything oversized.
    """
    import io
    from PIL import Image
    with Image.open(source) as image:
        frame = image.convert('RGBA')
        opaque = frame.getchannel('A').getextrema() == (255, 255)
    if opaque:
        frame = frame.convert('RGB')
    buffer = io.BytesIO()
    frame.save(buffer, 'PNG', optimize=True)
    png = buffer.getvalue()
    if len(png) * 4 // 3 <= limit:
        return 'image/png', base64.b64encode(png).decode()
    if not opaque:
        backdrop = Image.new('RGB', frame.size, (0, 0, 0))
        backdrop.paste(frame, mask=frame.getchannel('A'))
        frame = backdrop
    buffer = io.BytesIO()
    frame.save(buffer, 'JPEG', quality=95, optimize=True)
    return 'image/jpeg', base64.b64encode(buffer.getvalue()).decode()


def professional_folder_svg(source, palette):
    from PIL import Image
    with Image.open(source) as image:
        width, height = image.size
    channels = [int(palette['accent'][i:i+2], 16)/255 for i in (1, 3, 5)]
    transfer = ''.join(f'<feFunc{role} type="table" tableValues="{c*.35} {c*.5+.5}"/>'
                       for role, c in zip('RGB', channels))
    encoded = base64.b64encode(source.read_bytes()).decode()
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}"><defs><filter id="folder"><feColorMatrix type="saturate" values="0"/><feComponentTransfer>{transfer}</feComponentTransfer></filter></defs><image width="{width}" height="{height}" href="data:image/png;base64,{encoded}" filter="url(#folder)"/></svg>'


def recolor_text(text, palette):
    def rgb(value):
        return tuple(int(value[i:i + 2], 16) / 255 for i in (1, 3, 5))

    def replace(match):
        value = match.group()
        if len(value) == 4:
            value = '#' + ''.join(c * 2 for c in value[1:])
        source = rgb(value)
        hue, light, saturation = colorsys.rgb_to_hls(*source)
        if saturation < .12 and light > .85:
            target = rgb(palette['foreground'])
        elif light < .15:
            base = rgb(palette['background'])
            target = tuple(min(1., c + max(0., light - .045)) for c in base)
        elif saturation < .12:
            return match.group()
        else:
            key = 'accent' if .35 <= hue <= .65 else 'secondary'
            h, target_light, s = colorsys.rgb_to_hls(*rgb(palette[key]))
            adjusted = target_light + (light - .5) * .65
            target = colorsys.hls_to_rgb(h, max(.12, min(.92, adjusted)), s)
        return '#' + ''.join(f'{round(c * 255):02x}' for c in target)

    return re.sub(r'#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b', replace, text)


def render_png(source, target, palette):
    # Apply the same cyan/magenta palette matrix used by the branding builder.
    from PIL import Image
    with Image.open(source) as image:
        width, height = image.size
    c = [int(palette['accent'][i:i + 2], 16) / 255 for i in (1, 3, 5)]
    m = [int(palette['secondary'][i:i + 2], 16) / 255 for i in (1, 3, 5)]
    matrix = ' '.join(' '.join(map(str, [1-c[i], 1-m[i], c[i]+m[i]-1, 0, 0])) for i in range(3)) + ' 0 0 0 1 0'
    mime, encoded = embedded_image(source)
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}"><defs><filter id="palette" color-interpolation-filters="sRGB"><feColorMatrix values="{matrix}"/></filter></defs><image width="{width}" height="{height}" filter="url(#palette)" href="data:{mime};base64,{encoded}"/></svg>'
    target.write_bytes(render_svg(svg))


def wallpaper_palette(palette):
    return dict(palette, accent=palette.get('wallpaper_accent', palette['accent']),
                secondary=palette.get('wallpaper_secondary', palette['secondary']))


def render_wallpaper(source, target, palette):
    palette = wallpaper_palette(palette)
    if palette.get('family') == 'WhiteSilverGold':
        from PIL import Image
        with Image.open(source) as image:
            width, height = image.size
        mime, data = embedded_image(source)
        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">
<defs><filter id="silver"><feColorMatrix type="saturate" values="0"/></filter>
<filter id="gold" color-interpolation-filters="sRGB"><feColorMatrix type="saturate" values="0"/><feComponentTransfer>
<feFuncR type="table" tableValues="0 .20 .65 .95 1"/><feFuncG type="table" tableValues="0 .16 .48 .82 1"/><feFuncB type="table" tableValues="0 .05 .12 .40 1"/>
</feComponentTransfer></filter><linearGradient id="fade"><stop offset=".15" stop-color="black"/><stop offset=".85" stop-color="white"/></linearGradient>
<mask id="blend"><rect width="100%" height="100%" fill="url(#fade)"/></mask></defs>
<image width="{width}" height="{height}" href="data:{mime};base64,{data}" filter="url(#gold)"/>
<g mask="url(#blend)"><image width="{width}" height="{height}" href="data:{mime};base64,{data}" filter="url(#silver)"/></g></svg>'''
        target.write_bytes(render_svg(svg))
        return
    if not palette.get('wallpaper_light'):
        render_png(source, target, palette)
        return
    from PIL import Image
    with Image.open(source) as image:
        width, height = image.size
    def rgb(value):
        return [int(value[i:i+2], 16)/255 for i in (1, 3, 5)]
    background, ink = rgb('#f5f7fa'), rgb('#556274')
    primary, secondary = rgb(palette['accent']), rgb(palette['secondary'])
    matrix = ' '.join(' '.join(map(str, [ink[i]-primary[i], ink[i]-secondary[i],
                         primary[i]+secondary[i]-ink[i]-background[i], 0, background[i]]))
                      for i in range(3)) + ' 0 0 0 1 0'
    mime, encoded = embedded_image(source)
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}"><defs><filter id="light" color-interpolation-filters="sRGB"><feColorMatrix values="{matrix}"/></filter></defs><image width="{width}" height="{height}" href="data:{mime};base64,{encoded}" filter="url(#light)"/></svg>'
    target.write_bytes(render_svg(svg))


def recolor_svg(text, palette):
    if 'id="plate"' in text and 'id="rim"' in text:
        from shadow_icon_style import signature_dock_svg
        return signature_dock_svg(text,palette)
    text = recolor_text(text, palette)
    if 'data:image/' not in text:
        return text
    root = ET.fromstring(text)
    namespace = '{http://www.w3.org/2000/svg}'
    defs = ET.SubElement(root, namespace + 'defs')
    filter_node = ET.SubElement(defs, namespace + 'filter',
                               {'id': 'sr-palette-image', 'color-interpolation-filters': 'sRGB'})
    c = [int(palette['accent'][i:i + 2], 16) / 255 for i in (1, 3, 5)]
    m = [int(palette['secondary'][i:i + 2], 16) / 255 for i in (1, 3, 5)]
    matrix = ' '.join(' '.join(map(str, [1-c[i], 1-m[i], c[i]+m[i]-1, 0, 0])) for i in range(3)) + ' 0 0 0 1 0'
    ET.SubElement(filter_node, namespace + 'feColorMatrix', {'values': matrix})
    for image in root.iter(namespace + 'image'):
        if not image.get('filter'):
            image.set('filter', 'url(#sr-palette-image)')
    return ET.tostring(root, encoding='unicode')


def render_wallpaper_master(source, target, palette):
    palette = wallpaper_palette(palette)
    from PIL import Image
    with Image.open(source) as image:
        width, height = image.size
    filters = []
    for role in ('accent', 'secondary'):
        color = [int(palette[role][i:i + 2], 16) / 255 for i in (1, 3, 5)]
        if palette.get('wallpaper_light'):
            matrix = ' '.join(f'0 {0.45-c} {c-0.96} 0 0.96' for c in color) + ' 0 0 0 1 0'
        else:
            neutral = .2 if palette.get('wallpaper_palette') == 'Neon' else 1.0
            matrix = ' '.join(f'0 {(1-c)*neutral} {c} 0 0' for c in color) + ' 0 0 0 1 0'
        filters.append(f'<filter id="{role}" color-interpolation-filters="sRGB"><feColorMatrix values="{matrix}"/></filter>')
    encoded = base64.b64encode(source.read_bytes()).decode()
    image = f'<image width="{width}" height="{height}" href="data:image/png;base64,{encoded}"'
    stops = '<stop offset=".45" stop-color="black"/><stop offset=".55" stop-color="white"/>' if palette.get('wallpaper_palette') == 'Neon' else '<stop stop-color="black"/><stop offset="1" stop-color="white"/>'
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">
<defs>{''.join(filters)}<linearGradient id="blend">{stops}</linearGradient><mask id="fade"><rect width="100%" height="100%" fill="url(#blend)"/></mask></defs>
{image} filter="url(#accent)"/>
<g mask="url(#fade)">{image} filter="url(#secondary)"/></g></svg>'''
    target.write_bytes(render_svg(svg))


def professional_wallpaper(style, palette):
    background, accent, secondary = palette['background'], palette['accent'], palette['secondary']
    definitions = f'''<defs><linearGradient id="paper" x2="1" y2="1"><stop stop-color="{background}"/><stop offset="1" stop-color="white"/></linearGradient>
<linearGradient id="ribbon" x2="1" y2="1"><stop stop-color="{accent}"/><stop offset="1" stop-color="{secondary}"/></linearGradient>
<radialGradient id="light"><stop stop-color="{secondary}" stop-opacity=".18"/><stop offset="1" stop-color="{secondary}" stop-opacity="0"/></radialGradient></defs>'''
    if style == 'Misty-Ridges':
        shapes = f'''<circle cx="1420" cy="320" r="370" fill="url(#light)"/>
<path d="M0 765 330 580 560 700 840 500 1180 720 1450 550 1920 740V1080H0Z" fill="{secondary}" opacity=".16"/>
<path d="M0 870 420 750 740 835 1100 655 1450 800 1920 690V1080H0Z" fill="{accent}" opacity=".20"/>
<path d="M0 980Q420 790 810 930T1600 900L1920 865V1080H0Z" fill="{accent}" opacity=".36"/>'''
    elif style == 'Coastal-Layers':
        shapes = '''<path d="M-100 920C420 180 850 1320 2020 40L2070 500C980 1530 470 650-100 1200Z" fill="url(#ribbon)" opacity=".22"/>
<path d="M-100 800C540 150 910 1230 2020-70" fill="none" stroke="url(#ribbon)" stroke-width="90" opacity=".45"/>
<path d="M-100 630C530 80 980 1100 2020-150" fill="none" stroke="url(#ribbon)" stroke-width="15" opacity=".35"/>
<path d="M-100 900C430 300 1000 1400 2020 100" fill="none" stroke="white" stroke-width="6" opacity=".8"/>'''
    else:
        contours = []
        for radius in range(110, 1250, 34):
            contours.append(f'<ellipse cx="1450" cy="520" rx="{radius}" ry="{radius*.63}" transform="rotate(-24 1450 520)" fill="none" stroke="{accent}" stroke-opacity=".19" stroke-width="2"/>')
        shapes = '<circle cx="1450" cy="520" r="510" fill="url(#light)"/>' + ''.join(contours)
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1080">{definitions}<rect width="1920" height="1080" fill="url(#paper)"/>{shapes}</svg>'


def professional_walk(source, target, palette):
    from PIL import Image
    with Image.open(source) as image:
        width, height = image.size
    def hls(value):
        return colorsys.rgb_to_hls(*(int(value[i:i+2], 16)/255 for i in (1, 3, 5)))
    hue, _, saturation = hls(palette['accent'])
    original_hue, _, original_saturation = hls('#326d59')
    degrees = (hue-original_hue)*360
    saturation = min(1.4, saturation/original_saturation)
    encoded = base64.b64encode(source.read_bytes()).decode()
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}"><defs><filter id="accent"><feColorMatrix type="hueRotate" values="{degrees}"/><feColorMatrix type="saturate" values="{saturation}"/></filter></defs><image width="{width}" height="{height}" href="data:image/png;base64,{encoded}" filter="url(#accent)"/></svg>'
    target.write_bytes(render_svg(svg))


def write_progress_assets(branding, modes):
    if not branding.is_dir():
        return
    for palette in modes.values():
        colors = wallpaper_palette(palette)
        primary, secondary = colors['accent'], colors['secondary']
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="360" height="6"><defs><linearGradient id="fill"><stop stop-color="{primary}"/><stop offset="1" stop-color="{secondary}"/></linearGradient></defs><rect width="360" height="6" rx="3" fill="url(#fill)"/></svg>'
        (branding / f"Progress-Fill-{palette['wallpaper_palette']}.png").write_bytes(render_svg(svg))


def clone_tree(source, target, palette):
    if not source.is_dir():
        return
    target.mkdir(parents=True, exist_ok=True)
    def copy_one(original):
        donor = palette.get('source_family', 'Neon')
        relative = str(original.relative_to(source)).replace(donor, palette['family'])
        destination = target / relative
        if original.is_symlink():
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.unlink(missing_ok=True)
            destination.symlink_to(str(original.readlink()).replace(donor, palette['family']))
        elif original.is_dir():
            destination.mkdir(parents=True, exist_ok=True)
        elif original.name != 'icon-theme.cache':
            destination.parent.mkdir(parents=True, exist_ok=True)
            if original.suffix == '.png':
                sibling = original.with_suffix('.svg')
                if palette.get('unbranded') and 'places' in original.parts and original.stem.startswith(('folder', 'user-home')):
                    destination.write_bytes(render_svg(professional_folder_svg(original, palette)))
                elif sibling.is_file():
                    svg = recolor_svg(sibling.read_text(), palette)
                    destination.write_bytes(render_svg(svg))
                else:
                    render_png(original, destination, palette)
            else:
                try:
                    text = original.read_text()
                except UnicodeError:
                    shutil.copy2(original, destination)
                else:
                    text = text.replace('ShadowRealm-OS-' + donor, palette.get('theme_name', 'ShadowRealm-OS-' + palette['family']))
                    if palette.get('light'):
                        text = text.replace('gtk-contained-dark.css', 'gtk-contained.css')
                    sibling = original.with_suffix('.png')
                    if original.suffix == '.svg' and sibling.is_file() and palette.get('unbranded') and 'places' in original.parts and original.stem.startswith(('folder', 'user-home')):
                        destination.write_text(professional_folder_svg(sibling, palette))
                    else:
                        destination.write_text(recolor_svg(text, palette) if original.suffix == '.svg'
                                               else recolor_text(text, palette))
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(copy_one, sorted(source.rglob('*'))))


def build_variants(root, source, include_icons=True):
    root, source = Path(root).resolve(), Path(source).resolve()
    palettes = json.loads((source / 'theme-palettes.json').read_text())
    desktop = root / 'usr/share/shadowrealm-os/desktop'
    for mode, palette in palettes.items():
        family = palette['family']
        theme_name = palette.get('theme_name', 'ShadowRealm-OS-' + family)
        donor = palette.get('source_family', 'Neon')
        if include_icons:
            for group in ('icons', 'themes'):
                clone_tree(root / f'usr/share/{group}/ShadowRealm-OS-{donor}',
                           root / f'usr/share/{group}/{theme_name}', palette)
            theme = root / f'usr/share/themes/{theme_name}'
            controls = f'''
    @define-color accent_color {palette['accent']};
@define-color theme_bg_color {palette['background']};
    @define-color theme_fg_color {palette['foreground']};
    @define-color theme_base_color {palette['background']};
    @define-color theme_text_color {palette['foreground']};
    @define-color theme_selected_bg_color mix({palette['background']}, {palette['accent']}, 0.25);
    @define-color theme_selected_fg_color {palette['foreground']};
    window, dialog, .background, headerbar, .titlebar,
    entry, textview, textview text, treeview.view, iconview.view,
    menu, .menu, popover {{ background-color: {palette['background']}; color: {palette['foreground']}; }}
    button {{ background: {palette['background']}; color: {palette['foreground']}; border-color: {palette['accent']}; }}
    button:hover, button:checked, button:active,
    menuitem:hover, selection, *:selected {{ background: mix({palette['background']}, {palette['accent']}, 0.25); color: {palette['foreground']}; border-color: {palette['secondary']}; box-shadow: inset 0 -2px {palette['accent']}; }}
    check, radio {{ background: {palette['background']}; border: 1px solid {palette['accent']}; color: {palette['foreground']}; }}
    check:checked, radio:checked {{ background: {palette['accent']}; color: {palette['background']}; }}
    window label, dialog label, headerbar label, button label,
    menuitem label, .dim-label, textview text, treeview.view {{ color: {palette['foreground']}; }}
    @define-color theme_unfocused_fg_color {palette['foreground']};
    @define-color theme_unfocused_text_color {palette['foreground']};
    @define-color wm_title {palette['foreground']};
    @define-color wm_unfocused_title {palette['foreground']};
    '''
            for toolkit in ('gtk-3.0', 'gtk-4.0'):
                css = theme / toolkit / 'gtk.css'
                if css.is_file():
                    css.write_text(css.read_text() + controls)
            clone_tree(desktop / 'runtime/icons' / palette.get('source_mode', 'neon'), desktop / 'runtime/icons' / mode, palette)
        walls = desktop / 'wallpapers'
        if walls.exists() and not palette.get('unbranded'):
            for original in sorted(walls.glob('ShadowRealm-OS-Neon-*.png')):
                render_wallpaper(original, walls / original.name.replace('Neon', family), palette)
        if walls.exists() and palette.get('variant_of') == 'professional':
            walk = walls / 'ShadowRealm-OS-Professional-Circuit-Walker.png'
            if walk.is_file():
                professional_walk(walk, walls / f'ShadowRealm-OS-{family}-Circuit-Walker.png', palette)
        backgrounds = root / 'usr/share/backgrounds/shadowrealm-os'
        if not palette.get('unbranded'):
            for original in sorted(backgrounds.glob('*/ShadowRealm-OS-Neon.png')):
                render_wallpaper(original, original.with_name(f'ShadowRealm-OS-{family}.png'), palette)
        elif palette.get('variant_of') == 'professional':
            walk = backgrounds / 'circuit-walker/ShadowRealm-OS-Professional.png'
            if walk.is_file():
                professional_walk(walk, walk.with_name(f'ShadowRealm-OS-{family}.png'), palette)
        branding = root / 'usr/share/shadowrealm-os/branding'
        for original in sorted(branding.glob('*-Neon.png')):
            render_png(original, original.with_name(original.name.replace('Neon', family)), wallpaper_palette(palette))
    modes_file = desktop / 'appearance-modes.json'
    modes = {}
    if modes_file.is_file():
        modes = json.loads(modes_file.read_text())
        for mode, palette in palettes.items():
            entry = dict(modes[palette.get('source_mode', 'neon')])
            entry.update(palette)
            name = palette.get('theme_name', 'ShadowRealm-OS-' + palette['family'])
            entry.update(theme=name, icons=name, wm=name, wallpaper_palette=palette['family'],
                         wallpaper='ShadowRealm-OS-' + palette['family'] +
                         '-seated-city.png')
            if palette.get('unbranded'):
                entry['wallpaper'] = palette['family'] + '-Satin-Bloom.png'
            modes[mode] = entry
        modes_file.write_text(json.dumps(modes, indent=2) + '\n')
    else:
        with tarfile.open(source / 'shadowrealm-os-desktop-defaults-source.tar.gz') as archive:
            member = next(m for m in archive if m.name.endswith('/appearance-modes.json'))
            modes = json.loads(archive.extractfile(member).read())
        for mode, palette in palettes.items():
            # Merge into the shipped record instead of replacing it: the shipped
            # entry carries theme, icon, window-manager, widget and wallpaper
            # fields that the artwork build still needs.
            template = modes.get(mode) or modes.get(palette.get('source_mode', 'neon')) or {}
            entry = dict(template)
            entry.update(palette, wallpaper_palette=palette['family'])
            name = palette.get('theme_name', 'ShadowRealm-OS-' + palette['family'])
            # Each generated palette has its own theme and icon directory.  Do
            # not inherit the template's identifiers: setdefault would make
            # every variant point at the donor theme and its palette colors
            # (for example, Neon resolving to Purple & Black).
            entry.update(theme=name, icons=name, wm=name)
            modes[mode] = entry
    modes['professional'].update(accent_label='Emerald', widget_background='#172521',
                                 widget_foreground='#edf3ef', widget_accent='#9ec6b7',
                                 widget_secondary='#b8d6c9', wallpaper='Professional-Satin-Bloom.png')
    if modes_file.is_file():
        modes_file.write_text(json.dumps(modes, indent=2) + '\n')
    apply_control_finish(root)
    apply_window_finish(root, modes)
    apply_unified_interaction_finish(root, modes)
    if modes_file.is_file():
        modes_file.write_text(json.dumps(modes, indent=2) + '\n')
    write_progress_assets(root / 'usr/share/shadowrealm-os/branding', modes)
    for mode, palette in modes.items():
        if not palette.get('unbranded'):
            continue
        family = palette['wallpaper_palette']
        professional_masters = Path(__file__).resolve().parent.parent / 'branding/professional-masters'
        if not professional_masters.is_dir():
            professional_masters = source / 'professional-masters'
        for style in ('Satin-Bloom', 'Flowing-Glass', 'Sculpted-Silk'):
            original = professional_masters / (style + '.png')
            if not original.is_file():
                raise FileNotFoundError(original)
            targets = []
            if desktop.is_dir():
                targets.append(desktop / 'wallpapers' / f'{family}-{style}.png')
            if backgrounds.is_dir():
                targets.append(backgrounds / 'professional' / f'{family}-{style}.png')
            for target in targets:
                target.parent.mkdir(parents=True, exist_ok=True)
                if mode == 'professional':
                    shutil.copy2(original, target)
                else:
                    professional_walk(original, target, palette)
        for old_style in ('Misty-Ridges', 'Coastal-Layers', 'Dune-Contours'):
            (desktop / 'wallpapers' / f'{family}-{old_style}.png').unlink(missing_ok=True)
            (backgrounds / 'professional' / f'{family}-{old_style}.png').unlink(missing_ok=True)
        (desktop / 'wallpapers' / f'ShadowRealm-OS-{family}-Circuit-Walker.png').unlink(missing_ok=True)
        (backgrounds / 'circuit-walker' / f'ShadowRealm-OS-{family}.png').unlink(missing_ok=True)
    masters = source.parent / 'branding/wallpaper-masters'
    if not masters.is_dir():
        masters = source / 'wallpaper-masters'
    if masters.is_dir():
        for original in sorted(masters.glob('*.png')):
            name = original.stem.replace(' ', '-')
            for mode, palette in modes.items():
                if palette.get('unbranded'):
                    continue
                family = palette['wallpaper_palette']
                targets = []
                if desktop.is_dir():
                    targets.append(desktop / 'wallpapers' / f'ShadowRealm-OS-{family}-{name}.png')
                if backgrounds.is_dir():
                    targets.append(backgrounds / name.lower() / f'ShadowRealm-OS-{family}.png')
                for target in targets:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    if mode == 'purple-black':
                        shutil.copy2(original, target)
                    else:
                        render_wallpaper_master(original, target, palette)
    seated = source.parent / 'branding/background-seated.png'
    if not seated.is_file():
        seated = source / 'background-seated.png'
    if seated.is_file():
        for mode, palette in modes.items():
            if palette.get('unbranded'):
                continue
            family = palette['wallpaper_palette']
            targets = []
            if desktop.is_dir():
                targets.append(desktop / 'wallpapers' / f'ShadowRealm-OS-{family}-seated-city.png')
            if backgrounds.is_dir():
                targets.append(backgrounds / 'seated-city' / f'ShadowRealm-OS-{family}.png')
            for target in targets:
                target.parent.mkdir(parents=True, exist_ok=True)
                if mode == 'neon':
                    shutil.copy2(seated, target)
                else:
                    override = source.parent / 'branding/palette-overrides' / family / 'seated-city.png'
                    if not override.is_file():
                        override = source / 'palette-overrides' / family / 'seated-city.png'
                    if override.is_file():
                        shutil.copy2(override, target)
                    else:
                        render_wallpaper(seated, target, palette)
    wraith = source.parent / 'branding/wraith-master.png'
    if wraith.is_file():
        for mode, palette in modes.items():
            if palette.get('unbranded'):
                continue
            family = palette['wallpaper_palette']
            targets = []
            if desktop.is_dir():
                targets.append(desktop / 'wallpapers' / f'ShadowRealm-OS-{family}-full-artwork.png')
            if backgrounds.is_dir():
                targets.append(backgrounds / 'full-artwork' / f'ShadowRealm-OS-{family}.png')
            for target in targets:
                target.parent.mkdir(parents=True, exist_ok=True)
                render_wraith(wraith, target, palette)
    apply_wallpaper_finish(root, source, modes)
    # The brand family names the circular menu mark (ShadowRealm-OS-Circular-
    # <family>.png).  Generated palettes carry it, but the shipped base modes
    # only carry wallpaper_palette, so derive it for every record before icons
    # and the artwork reproducibility guard index the table by family.
    for record in modes.values():
        if not record.get('family'):
            record['family'] = (record.get('wallpaper_palette')
                                or record.get('icons', '').removeprefix('ShadowRealm-OS-')
                                or record.get('theme', '').removeprefix('ShadowRealm-OS-'))
    if modes_file.is_file():
        modes_file.write_text(json.dumps(modes, indent=2) + '\n')
    if include_icons:
        from professional_icons import build_professional_icons
        build_professional_icons(root, modes, source)
        if modes_file.is_file():
            modes_file.write_text(json.dumps(modes, indent=2) + '\n')
            # Keep the packaged catalog aligned with all generated palettes;
            # otherwise the four Professional variants are installed without
            # a catalog entry and release checks cannot validate their icons.
            catalog = {}
            for mode in modes:
                folder = desktop / 'runtime/icons' / mode
                catalog[mode] = sorted({
                    p.stem.removeprefix('shadow-')
                    for p in folder.glob('shadow-*.svg')
                    if not p.stem.startswith('shadow-panel-')
                })
            (desktop / 'icon-catalog.json').write_text(json.dumps(catalog, indent=2) + '\n')
    apply_xfwm4_window_finish(root, modes)
    for record in modes.values():
        if not record.get('unbranded'):
            continue
        frame=root/'usr/share/themes'/record['wm']/'xfwm4/themerc'
        if frame.is_file():
            text=frame.read_text()
            for key,value in [('active_text_color',record['foreground']),('inactive_text_color',record['foreground']),('title_shadow_active','false'),('title_shadow_inactive','false')]:
                text=re.sub(r'^'+key+r'=.*$',key+'='+value,text,flags=re.M)
            frame.write_text(text)
    return modes


def render_wraith(source, target, palette):
    """Keep the charcoal master intact while rendering colored emission."""
    if palette['wallpaper_palette'] == 'RedBlack':
        shutil.copy2(source, target)
        return
    from PIL import Image
    with Image.open(source) as image:
        width, height = image.size
    palette = wallpaper_palette(palette)
    filters = []
    for role in ('accent', 'secondary'):
        color = [int(palette[role][i:i+2], 16)/255 for i in (1,3,5)]
        matrix = ' '.join(f'{c} {1-c} 0 0 0' for c in color) + ' 0 0 0 1 0'
        filters.append(f'<filter id="{role}" color-interpolation-filters="sRGB"><feColorMatrix values="{matrix}"/></filter>')
    data = base64.b64encode(source.read_bytes()).decode()
    element = f'<image width="{width}" height="{height}" href="data:image/png;base64,{data}"'
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}"><defs>{''.join(filters)}<linearGradient id="fade"><stop offset=".25" stop-color="black"/><stop offset=".75" stop-color="white"/></linearGradient><mask id="blend"><rect width="100%" height="100%" fill="url(#fade)"/></mask></defs>{element} filter="url(#accent)"/><g mask="url(#blend)">{element} filter="url(#secondary)"/></g></svg>'''
    target.write_bytes(render_svg(svg))


def apply_wallpaper_finish(root, source, modes):
    """Render coordinated wallpaper lighting, then apply approved art masters."""
    from PIL import Image
    desktop = root / 'usr/share/shadowrealm-os/desktop/wallpapers'
    backgrounds = root / 'usr/share/backgrounds/shadowrealm-os'
    overrides = source.parent / 'branding/palette-overrides'
    if not overrides.is_dir():
        overrides = source / 'palette-overrides'
    for mode, palette in modes.items():
        family = palette['wallpaper_palette']
        (desktop / f'ShadowRealm-OS-{family}-Circuit-Walker.png').unlink(missing_ok=True)
        (backgrounds / 'circuit-walker' / f'ShadowRealm-OS-{family}.png').unlink(missing_ok=True)
        if palette.get('unbranded'):
            for old in desktop.glob(f'ShadowRealm-OS-{family}-*.png'):
                old.unlink()
            for old in backgrounds.glob(f'*/ShadowRealm-OS-{family}.png'):
                old.unlink()
        strength = 1.0 if palette.get('unbranded') or family in ('BlackWhite','WhiteSilverGold') else 1.65
        targets = list(desktop.glob(f'ShadowRealm-OS-{family}-*.png'))
        targets += list(backgrounds.glob(f'*/ShadowRealm-OS-{family}.png'))
        for target in targets:
            style = (target.stem.removeprefix(f'ShadowRealm-OS-{family}-')
                     if target.parent == desktop else target.parent.name)
            if style.lower() == 'full-artwork' and (source.parent / 'branding/wraith-master.png').is_file():
                continue
            override = overrides / family / (style + '.png')
            if not override.is_file():
                override = next((p for p in (overrides / family).glob('*.png')
                                 if p.stem.casefold() == style.casefold()), override)
            if override.is_file():
                shutil.copy2(override, target)
                continue
            if strength == 1.0:
                continue
            with Image.open(target) as image:
                width, height = image.size
            data = base64.b64encode(target.read_bytes()).decode()
            svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">
<defs><filter id="chroma" color-interpolation-filters="sRGB"><feColorMatrix type="saturate" values="{strength}"/></filter></defs>
<image width="{width}" height="{height}" href="data:image/png;base64,{data}" filter="url(#chroma)"/></svg>'''
            target.write_bytes(render_svg(svg))




def apply_window_finish(root, modes):
    """Set common GTK window chrome across every generated appearance mode.

    XFWM4 frame imagery is separate: this covers GTK-managed/client-side chrome,
    buttons, hover colors and visible borders for the existing theme families.
    """
    for mode, record in modes.items():
        theme_name = record.get('theme', 'ShadowRealm-OS-' + record.get('family', 'Neon'))
        theme = root / 'usr/share/themes' / theme_name
        primary = record.get('accent')
        secondary = record.get('secondary', primary)
        bg = record.get('background')
        fg = record.get('foreground')
        if not all(isinstance(v,str) and len(v)==7 and v[0]=='#'
                   and all(c in '0123456789abcdefABCDEF' for c in v[1:])
                   for v in [primary, secondary, bg, fg]):
            continue
        # Window edge uses secondary for Neon, otherwise the theme's principal
        # accent. Never infer a palette from a matching hex code.
        chrome = record.get('window_chrome') or (secondary if mode=='neon' else primary)
        bottom = record.get('window_bottom') or primary
        if not all(isinstance(v,str) and len(v)==7 and v[0]=='#' for v in (chrome,bottom)):
            continue
        record['window_chrome']=chrome
        record['window_bottom']=bottom
        # Scoped so desktop panels and ordinary button layouts aren't restyled.
        css = f"""
/* ShadowRealm R5 window style */
@define-color sr_window_chrome {chrome};
@define-color sr_window_bottom {bottom};
@define-color sr_window_bg {bg};
@define-color sr_window_fg {fg};
window.csd, dialog.csd {{ border: 1px solid @sr_window_chrome; border-bottom: 2px solid @sr_window_bottom; border-radius: 11px; }}
headerbar, .titlebar {{ background-image: none; border-bottom: 1px solid alpha(@sr_window_chrome,0.36); }}
headerbar button.titlebutton, headerbar windowcontrols button {{
    min-width: 24px; min-height: 24px; padding: 0; border-radius: 5px;
    background-image: none; background-color: mix(@sr_window_bg,@sr_window_fg,0.10);
    border: 1px solid alpha(@sr_window_chrome,0.8); box-shadow: none;
}}
headerbar button.titlebutton:hover, headerbar windowcontrols button:hover {{
    background-color: mix(@sr_window_bg,@sr_window_bottom,0.20);
    border-color: @sr_window_bottom; box-shadow: none;
}}
headerbar button.titlebutton:active, headerbar windowcontrols button:active {{
    background-color: mix(@sr_window_bg,@sr_window_bottom,0.30);
}}
headerbar button.titlebutton.close, headerbar windowcontrols button.close {{ color: @sr_window_fg; }}
headerbar button.titlebutton.minimize, headerbar windowcontrols button.minimize,
headerbar button.titlebutton.maximize, headerbar windowcontrols button.maximize {{ color: @sr_window_bottom; }}
/* End ShadowRealm R5 window style */
"""
        for toolkit in ('gtk-3.0','gtk-4.0'):
            file = theme / toolkit / 'gtk.css'
            if file.is_file():
                current=file.read_text()
                start=current.find('/* ShadowRealm R5 window style */')
                if start != -1:
                    end=current.find('/* End ShadowRealm R5 window style */',start)
                    if end==-1:
                        raise ValueError(f'Incomplete existing style in {file}')
                    end+=len('/* End ShadowRealm R5 window style */')
                    current=current[:start]+current[end:]
                file.write_text(current.rstrip()+'\n'+css)


# ShadowRealm shared XFWM4 frame rendering v1

def _sr_xfwm4_mix(a, b, fraction):
    """Blend two validated #RRGGBB colors, returning a solid XPM pixel color."""
    aa = [int(a[i:i+2], 16) for i in (1, 3, 5)]
    bb = [int(b[i:i+2], 16) for i in (1, 3, 5)]
    return '#' + ''.join(f'{round(x * (1-fraction) + y * fraction):02x}' for x, y in zip(aa, bb))


def _sr_xfwm4_valid_color(s):
    return isinstance(s, str) and re.fullmatch(r'#[0-9a-fA-F]{6}', s) is not None


def _sr_xfwm4_render_frame(template, colors):
    """Replace only XPM palette entries, never the pixel grid or geometry."""
    return re.sub(r'(?m)^("[^"\n]*?\s+c\s+)(#[0-9a-fA-F]{6})("[,]?)$',
                  lambda m: m.group(1) + colors.get(m.group(2).lower(), m.group(2)) + m.group(3), template)


def apply_xfwm4_window_finish(root, modes, components_root=None):
    """Generate matching XFWM4 V2 frames for each appearance mode.

    Uses the checked-in V2 XPM geometry as the single source of truth.
    Called AFTER professional icon generation, which can regenerate WM assets.
    Does not affect system-installed themes unless the build root explicitly
    points to a staging tree that will later be installed by packaging.
    """
    components_root = Path(components_root) if components_root else Path(__file__).resolve().parent
    master = components_root / 'xfwm4-v2-reference' / 'xfwm4'
    if not (master / 'themerc').is_file():
        raise FileNotFoundError(f'XFWM4 V2 source artwork not found: {master}')
    assets = sorted(master.glob('*.xpm'))
    if len(assets) < 50:
        raise ValueError(f'Incomplete XFWM4 master artwork: {master} ({len(assets)} XPM files)')
    used = set()
    for mode, rec in modes.items():
        wm = rec.get('wm')
        if not isinstance(wm, str) or not wm.startswith('ShadowRealm-OS-') or '/' in wm or '\\' in wm:
            raise ValueError(f'Unexpected XFWM4 theme name for {mode!r}: {wm!r}')
        if wm in used:
            raise ValueError(f'Multiple appearance modes share XFWM4 destination {wm!r}')
        used.add(wm)
        bg, fg, accent = (rec.get(k) for k in ('background', 'foreground', 'accent'))
        chrome = rec.get('window_chrome') or (rec.get('secondary', accent) if mode == 'neon' else accent)
        bottom = rec.get('window_bottom') or accent
        if not all(_sr_xfwm4_valid_color(x) for x in (bg, fg, accent, chrome, bottom)):
            raise ValueError(f'Invalid window/frame palette in {mode!r}')
        rec['window_chrome'] = chrome
        rec['window_bottom'] = bottom
        # The visible full-frame art uses dark backing, a bold chrome outline,
        # and an independent bottom accent. Light palettes retain light backing.
        frame_bg = _sr_xfwm4_mix(bg, '#000000', .12 if rec.get('light') else .38)
        button_bg = _sr_xfwm4_mix(bg, '#000000', .03 if rec.get('light') else .13)
        button_hover = _sr_xfwm4_mix(button_bg, bottom, .19)
        button_press = _sr_xfwm4_mix(button_bg, bottom, .30)
        title_inner = _sr_xfwm4_mix(frame_bg, chrome, .20)
        inactive = _sr_xfwm4_mix(frame_bg, fg, .35)
        inactive_text = _sr_xfwm4_mix(bg, fg, .55)
        ink = '#ffffff' if not rec.get('light') else '#242932'
        # Literal keys are known source master colors, never a fuzzy color match.
        colors = {
            '#090813': frame_bg, '#181326': button_bg,
            '#d739e1': chrome, '#00d5e9': bottom,
            '#ece7f9': ink, '#8e84a5': inactive_text,
            '#5f4b6e': inactive, '#4b5f6f': inactive,
            '#3f284d': title_inner, '#311d40': button_hover,
            '#572363': button_press,
            # Older menu/stick/shade image palettes preserved in V2 reference:
            '#080710': frame_bg, '#f12be4': chrome,
            '#00edff': bottom, '#5a3966': title_inner,
            '#f6ecff': ink,
        }
        dest = root / 'usr/share/themes' / wm / 'xfwm4'
        dest.mkdir(parents=True, exist_ok=True)
        for asset in assets:
            text = asset.read_text(encoding='ascii')
            rendered = _sr_xfwm4_render_frame(text, colors)
            if '#d739e1' in rendered.lower() and chrome.lower() != '#d739e1':
                raise ValueError(f'XPM palette replacement failed in {asset}')
            (dest / asset.name).write_text(rendered, encoding='ascii', newline='\n')
        # Keep the actual XFWM4 controls and titlebar behavior from the master.
        config = (master / 'themerc').read_text(encoding='utf-8')
        for key, value in {
            'active_text_color': fg,
            'inactive_text_color': inactive_text,
            'title_shadow_active': 'false',
            'title_shadow_inactive': 'false',
        }.items():
            if re.search(rf'(?m)^{re.escape(key)}=', config):
                config = re.sub(rf'(?m)^{re.escape(key)}=.*$', key+'='+value, config)
            else:
                config += '\n'+key+'='+value
        (dest / 'themerc').write_text(config.rstrip()+'\n', encoding='utf-8')

# End ShadowRealm shared XFWM4 frame rendering v1

# ShadowRealm unified GTK interaction generator v1
def _sr_unified_rules(mode, rec):
    bg=rec["background"]; fg=rec["foreground"]; accent=rec["accent"]; chrome=rec["window_chrome"]; bottom=rec["window_bottom"]
    return '\n/* ShadowRealm unified interaction v1 */\n@define-color sr_ui_bg @@BG@@;\n@define-color sr_ui_fg @@FG@@;\n@define-color sr_ui_accent @@ACCENT@@;\n@define-color sr_ui_chrome @@CHROME@@;\n@define-color sr_ui_bottom @@BOTTOM@@;\n/* Preserve theme frames; make common interactive elements Messenger-like. */\nwindow button:not(.titlebutton):not(.flat), dialog button:not(.titlebutton):not(.flat),\nwindow.background button:not(.titlebutton):not(.flat) {\n    background-image:none;\n    background-color:mix(@sr_ui_bg,@sr_ui_fg,0.08);\n    border:1px solid alpha(@sr_ui_accent,0.58);\n    border-radius:7px;\n    box-shadow:none;\n}\nwindow button:not(.titlebutton):not(.flat):hover,\ndialog button:not(.titlebutton):not(.flat):hover,\nwindow.background button:not(.titlebutton):not(.flat):hover {\n    background-color:mix(@sr_ui_bg,@sr_ui_accent,0.17);\n    border-color:@sr_ui_accent;\n    box-shadow:none;\n}\nwindow button:not(.titlebutton):not(.flat):active,\nwindow button:not(.titlebutton):not(.flat):checked,\ndialog button:not(.titlebutton):not(.flat):checked {\n    background-color:mix(@sr_ui_bg,@sr_ui_accent,0.24);\n    border-color:@sr_ui_accent;\n}\nwindow entry:focus, window searchentry:focus, window textview:focus,\nwindow spinbutton:focus, window combobox:focus,\nwindow notebook > header > tabs > tab:checked,\nwindow treeview.view:selected, window row:selected,\nwindow .view:selected, window selection {\n    border-color:@sr_ui_accent;\n    outline-color:alpha(@sr_ui_accent,0.8);\n}\nwindow notebook > header > tabs > tab:checked {\n    box-shadow:inset 0 -2px @sr_ui_accent;\n}\n/* CSD windows are distinct from XFWM4-managed SSD windows. */\nwindow.csd { border:1px solid @sr_ui_chrome; border-bottom:2px solid @sr_ui_bottom; border-radius:10px; }\nheaderbar windowcontrols button, headerbar button.titlebutton {\n    min-width:22px; min-height:22px; padding:0;\n    border:1px solid alpha(@sr_ui_chrome,0.85);\n    border-radius:4px;\n    background-image:none;\n    background-color:mix(@sr_ui_bg,@sr_ui_fg,0.10);\n    box-shadow:none;\n}\nheaderbar windowcontrols button:hover, headerbar button.titlebutton:hover {\n    background-color:mix(@sr_ui_bg,@sr_ui_accent,0.20);\n    border-color:@sr_ui_accent;\n}\n/* End ShadowRealm unified interaction v1 */\n'.replace("@@BG@@",bg).replace("@@FG@@",fg).replace("@@ACCENT@@",accent).replace("@@CHROME@@",chrome).replace("@@BOTTOM@@",bottom)


# ShadowRealm unified GTK interaction generator v1
def apply_unified_interaction_finish(root, modes):
    from pathlib import Path
    for mode, rec in modes.items():
        if not all(isinstance(rec.get(k), str) for k in ('accent','background','foreground')):
            continue
        theme = rec.get('theme')
        if not theme or '/' in theme or '\\' in theme: continue
        file = root/'usr/share/themes'/theme/'gtk-3.0/gtk.css'
        if not file.is_file(): continue
        rules = _sr_unified_rules(mode, rec)
        text = file.read_text()
        start = text.find('/* ShadowRealm unified interaction v1 */')
        if start >= 0:
            end = text.find('/* End ShadowRealm unified interaction v1 */',start)
            if end < 0: raise ValueError('Incomplete unified CSS in '+str(file))
            text = text[:start]+text[end+len('/* End ShadowRealm unified interaction v1 */'):]
        file.write_text(text.rstrip()+'\n'+rules)

def apply_control_finish(root):
    """Use consistent panel/tab geometry and explicit light-theme text contrast."""
    for theme in (root / 'usr/share/themes').glob('ShadowRealm-OS-*'):
        for toolkit in ('gtk-3.0','gtk-4.0'):
            target=theme/toolkit/'gtk.css'
            if not target.is_file():continue
            text=target.read_text()
            if '/* ShadowRealm control finish */' in text:continue
            text+='\n/* ShadowRealm control finish */\n.xfce4-panel button, .xfce4-panel .tasklist button, .xfce4-panel .pager button { border-radius: 7px; }\nnotebook > header > tabs > tab { border-radius: 7px 7px 0 0; }\n'
            if theme.name=='ShadowRealm-OS-White-Silver-Gold':
                text+='label, entry, textview text, treeview.view, iconview.view, combobox label, menuitem label { color: #242932; }\n.dim-label { color: #38404b; opacity: .88; }\nbutton:disabled label, entry:disabled { color: #626873; }\ntooltip, tooltip label { background-color: #242932; color: #ffffff; }\n'
            text+="/* End ShadowRealm control finish */\n"
            target.write_text(text)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('root', type=Path)
    parser.add_argument('source', type=Path)
    parser.add_argument('--wallpapers-only', action='store_true')
    args = parser.parse_args()
    build_variants(args.root, args.source, include_icons=not args.wallpapers_only)
