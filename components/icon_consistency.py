"""Final icon pass: Studio masters, consistent aliases and native-size rasters."""
from pathlib import Path
import base64,configparser,hashlib,json,re,shlex,sys,subprocess
from concurrent.futures import ThreadPoolExecutor

SIZES=(16,24,32,48,64,96,128,256)
PREFIXES=('shadowrealm-os-release-orbital-dock-','shadowrealm-os-release-shadow-','shadowrealm-os-release-','shadowrealm-os-system-','shadowrealm-os-app-','shadowrealm-os-dock-','orbital-dock-','shadowos-','shadow-')
ROLES={'appearance':'theme','software':'updates','account':'users','accounts':'users','messenger':'email','messenger-app':'email','menu':'app-menu','experience':'login','welcome':'help','first-run':'help','widget-settings':'widgets','display-scale':'display','wallpaper':'theme','dock-settings':'settings'}
WINDOW_ALIASES={'Thunar':'files','thunar':'files','org.xfce.Thunar':'files','org.xfce.thunar':'files','org.xfce.filemanager':'files','xfce4-appearance-settings':'theme','xfce4-settings-manager':'control-center','xfce4-settings-editor':'settings','xfce4-taskmanager':'task-manager','org.xfce.taskmanager':'task-manager','xfce4-display-settings':'display','xfce4-keyboard-settings':'keyboard','xfce4-mouse-settings':'mouse','xfce4-power-manager-settings':'power','xfce4-wm-settings':'settings','xfce4-wm-tweaks-settings':'settings','xfce4-workspaces-settings':'workspace'}

def raster(svg,size):
    return subprocess.run(['rsvg-convert','-w',str(size),'-h',str(size)],input=svg,capture_output=True,check=True).stdout

def role_for_name(name,glyphs):
    if name.startswith(('shadow-panel-','shadowrealm-os-release-shadow-panel-')):return None
    for prefix in PREFIXES:
        if name.startswith(prefix):name=name[len(prefix):];break
    name=ROLES.get(name,name)
    return name if name in glyphs else None

def app_roles(root,glyphs):
    result={}
    catalog=Path(__file__).with_name('system-app-icons.json')
    if catalog.is_file():
        for identity,entry in json.loads(catalog.read_text()).items():
            role=entry['role']
            if role not in glyphs:raise ValueError('Unknown catalog glyph: '+role)
            names={'sr-menu-'+hashlib.sha256(identity.encode()).hexdigest()[:20],'sr-unified-'+hashlib.sha256(identity.encode()).hexdigest()[:20]}
            if entry.get('icon','').startswith(('shadow-','shadowrealm-','orbital-dock-')):names.add(entry['icon'])
            for name in names:
                if re.fullmatch(r'[A-Za-z0-9_.+-]+',name):result[name]=role
    for path in (root/'usr/share/applications').glob('*.desktop'):
        cfg=configparser.ConfigParser(interpolation=None,strict=False);cfg.optionxform=str
        try:cfg.read(path);fields=cfg['Desktop Entry'];args=shlex.split(fields.get('Exec',''))
        except (OSError,ValueError,KeyError,configparser.Error):continue
        if not args:continue
        command=Path(args[0]).name;role=None
        if command in ('shadowrealm-os-desktop','shadow-link') and len(args)>1:role=args[1].removeprefix('--')
        elif command.startswith(('shadow-','shadowrealm-os-')):role=command.removeprefix('shadowrealm-os-').removeprefix('shadow-')
        if command=='shadowrealm-icon-studio':role='image-viewer'
        role=ROLES.get(role,role)
        if role not in glyphs:continue
        names={'sr-menu-'+hashlib.sha256(path.name.encode()).hexdigest()[:20],'sr-unified-'+hashlib.sha256(path.name.encode()).hexdigest()[:20]}
        if fields.get('Icon','').startswith(('shadow-','shadowrealm-','orbital-dock-')):names.add(fields['Icon'])
        for name in names:
            if re.fullmatch(r'[A-Za-z0-9_.+-]+',name):result[name]=role
    return result

def finalize(root,source,modes):
    root=Path(root);source=Path(source);engine=source/'icon-studio/engine'
    sys.path.insert(0,str(engine));import render
    import canonical_icons
    reference=json.loads((engine/'palettes.json').read_text());glyphs={p.stem for p in (engine/'glyphs').glob('*.svg')}
    assert set(reference)==set(modes),'Studio and desktop palette IDs differ'
    app_aliases=app_roles(root,glyphs);counts={}
    for key,record in modes.items():
        palette=dict(record,**{k:reference[key][k] for k in ('accent','secondary')})
        theme=root/'usr/share/icons'/record['icons'];runtime=root/'usr/share/shadowrealm-os/desktop/runtime/icons'/key
        jobs={name:role for name,role in canonical_icons.ALIASES.items() if role in glyphs};jobs.update(WINDOW_ALIASES);jobs.update(app_aliases)
        for role in glyphs:
            for prefix in ('shadow-','orbital-dock-','shadowrealm-os-app-','shadowrealm-os-dock-','shadowrealm-os-system-','shadowrealm-os-release-orbital-dock-'):jobs[prefix+role]=role
        for p in theme.glob('*/apps/*'):
            role=role_for_name(p.stem,glyphs)
            if role:jobs[p.stem]=role
        jobs={name:role for name,role in jobs.items() if name not in canonical_icons.BRAND_NAMES}
        masters={role:render.icon(palette,role=role) for role in set(jobs.values())}
        cache={}
        vendor_masters={}
        for path in (theme/'scalable/apps').glob('*.svg'):
            if not path.stem.startswith(('sr-menu-','sr-unified-')) or path.stem in jobs:continue
            data=path.read_bytes();embedded=re.search(rb'(?:href|xlink:href)="data:image/png;base64,([^\"]+)"',data)
            if embedded:data=render.icon(palette,logo=base64.b64decode(embedded[1],validate=True))
            vendor_masters[path]=data
        vendors=list(vendor_masters.values())
        vectors={hashlib.sha256(data).digest():data for data in [*masters.values(),*vendors]}
        work=[(token,size,data) for token,data in vectors.items() for size in SIZES]
        def convert(item):
            token,size,data=item;return (token,size),raster(data,size)
        with ThreadPoolExecutor(max_workers=4) as pool:cache.update(pool.map(convert,work))
        def png(data,size):
            token=(hashlib.sha256(data).digest(),size)
            if token not in cache:cache[token]=raster(data,size)
            return cache[token]
        for name,role in jobs.items():
            svg=masters[role];target=theme/'scalable/apps'/(name+'.svg');target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(svg)
            for size in SIZES:
                target=theme/f'{size}x{size}/apps'/(name+'.png');target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(png(svg,size))
        # Existing Places/device/action files may be loaded directly instead
        # of through the icon-theme search order. Keep those aliases current.
        for category in ('places','devices','actions'):
            for target in theme.glob('*/'+category+'/*'):
                if target.stem not in jobs or target.stem.startswith(('nm-','network-','audio-volume-','bluetooth','battery-')):continue
                svg=masters[jobs[target.stem]]
                if target.suffix=='.svg':target.write_bytes(svg)
                elif target.suffix=='.png':
                    size=re.fullmatch(r'(\d+)x\d+',target.parent.parent.name)
                    if size:target.write_bytes(png(svg,int(size[1])))
        family=record.get('family',record['icons'].removeprefix('ShadowRealm-OS-'))
        brand=root/'usr/share/shadowrealm-os/branding'/f'ShadowRealm-OS-Circular-{family}.png'
        if not brand.is_file():raise ValueError('Missing palette-specific SR mark: '+str(brand))
        brand_svg=canonical_icons._brand_svg(brand.read_bytes())
        for name in canonical_icons.BRAND_NAMES:
            target=theme/'scalable/apps'/(name+'.svg');target.write_bytes(brand_svg)
            for size in SIZES:(theme/f'{size}x{size}/apps'/(name+'.png')).write_bytes(png(brand_svg,size))
            if runtime.is_dir():
                (runtime/(name+'.svg')).write_bytes(brand_svg);(runtime/(name+'.png')).write_bytes(png(brand_svg,256))
        # Existing vendor logo masters retain their artwork; regenerate their
        # rasters instead of keeping a different icon generation at each size.
        for target in (theme/'scalable/apps').glob('*.svg'):
            if target.stem in jobs or target.stem in canonical_icons.BRAND_NAMES:continue
            if not target.stem.startswith(('sr-menu-','sr-unified-')):continue
            svg=vendor_masters.get(target,target.read_bytes());target.write_bytes(svg)
            for size in SIZES:
                path=theme/f'{size}x{size}/apps'/target.with_suffix('.png').name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(png(svg,size))
        if runtime.is_dir():
            for role,svg in masters.items():
                for prefix in ('shadow-','orbital-dock-'):
                    if prefix+role in canonical_icons.BRAND_NAMES:continue
                    (runtime/(prefix+role+'.svg')).write_bytes(svg);(runtime/(prefix+role+'.png')).write_bytes(png(svg,256))
            for path in runtime.iterdir():
                role=role_for_name(path.stem,glyphs)
                if role is None or path.stem in canonical_icons.BRAND_NAMES:continue
                if path.suffix=='.svg':path.write_bytes(masters[role])
                elif path.suffix=='.png':path.write_bytes(png(masters[role],256))
        # These were temporary Adwaita recolors from the retired theme-switch
        # painter. Stable role/app aliases replace them in current launchers.
        for path in theme.glob('*/*/shadow-switch-*'):
            if re.fullmatch(r'shadow-switch-[0-9a-f]{16}',path.stem) and path.suffix in ('.svg','.png'):path.unlink()
        # Connection-state glyphs are deliberately unplated. Do not sample a
        # white Professional plate to choose the Ethernet stroke color.
        ethernet=(source/'ethernet-status.svg').read_text().replace('#00eafb',palette['accent']).encode()
        for category in ('status','devices','apps'):
            names={'nm-device-wired','nm-status-wired','nm-device-wired-symbolic'}
            if category!='apps':names|={'network-wired','network-wired-symbolic'}
            for name in names:
                path=theme/'scalable'/category/(name+'.svg');path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(ethernet)
                for size in SIZES:
                    path=theme/f'{size}x{size}'/category/(name+'.png');path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(png(ethernet,size))
        # The theme index must advertise the resolutions we just generated.
        index=theme/'index.theme';cfg=configparser.ConfigParser(interpolation=None,strict=False);cfg.optionxform=str;cfg.read(index)
        directories=[x for x in cfg['Icon Theme'].get('Directories','').split(',') if x]
        for category in ('apps','status','devices'):
            for size in (*SIZES,'scalable'):
                folder=f'{size}x{size}/{category}' if isinstance(size,int) else f'scalable/{category}'
                if folder not in directories:directories.append(folder)
                if not cfg.has_section(folder):cfg.add_section(folder)
                cfg[folder].update({'Size':str(size if isinstance(size,int) else 48),'Context':{'apps':'Applications','status':'Status','devices':'Devices'}[category],'Type':'Fixed' if isinstance(size,int) else 'Scalable'})
                if size=='scalable':cfg[folder].update({'MinSize':'16','MaxSize':'256'})
        # Prefer vector masters so an imported per-user SVG cannot lose to an
        # older fixed-size PNG from a lower-priority theme location.
        first=['scalable/apps','scalable/status','scalable/devices']
        cfg['Icon Theme']['Directories']=','.join(first+[d for d in directories if d not in first])
        with index.open('w') as stream:cfg.write(stream)
        (theme/'icon-theme.cache').unlink(missing_ok=True);counts[key]=len(jobs)
        print('Canonical icon aliases:',key,len(jobs),flush=True)
    from panel_icon_consistency import generate
    generate(root,source,modes)
    return counts

def validate(root,source,modes):
    """Check glyphs, palette colors and native-size aliases, not just filenames."""
    from PIL import Image
    from io import BytesIO
    root=Path(root);source=Path(source);engine=source/'icon-studio/engine';sys.path.insert(0,str(engine));import render
    references=json.loads((engine/'palettes.json').read_text());glyphs={p.stem for p in (engine/'glyphs').glob('*.svg')}
    import canonical_icons
    assert set(references)==set(modes),'Palette catalog mismatch'
    sampled=glyphs
    def pixels(data):
        with Image.open(BytesIO(data)) as image:return image.size,image.convert('RGBA').tobytes()
    for key,record in modes.items():
        from panel_icon_consistency import validate_palette
        validate_palette(root,source,modes,key)
        palette=dict(record,accent=references[key]['accent'],secondary=references[key]['secondary']);theme=root/'usr/share/icons'/record['icons'];runtime=root/'usr/share/shadowrealm-os/desktop/runtime/icons'/key
        for role in glyphs:
            expected=render.icon(palette,role=role)
            for prefix in ('shadow-','orbital-dock-','shadowrealm-os-app-','shadowrealm-os-dock-','shadowrealm-os-system-'):
                if prefix+role in canonical_icons.BRAND_NAMES:continue
                path=theme/'scalable/apps'/(prefix+role+'.svg');assert path.read_bytes()==expected,('Wrong vector master',key,path.name)
            if role in sampled:
                for size in SIZES:
                    expected_pixels=pixels(raster(expected,size))
                    for prefix in ('shadow-','orbital-dock-','shadowrealm-os-app-','shadowrealm-os-dock-','shadowrealm-os-system-'):
                        if prefix+role in canonical_icons.BRAND_NAMES:continue
                        path=theme/f'{size}x{size}/apps'/(prefix+role+'.png')
                        assert pixels(path.read_bytes())==expected_pixels,('Wrong native-size raster',key,size,path.name)
                if runtime.is_dir():
                    for prefix in ('shadow-','orbital-dock-'):
                        if prefix+role in canonical_icons.BRAND_NAMES:continue
                        assert (runtime/(prefix+role+'.svg')).read_bytes()==expected,('Wrong runtime master',key,prefix,role)
                        assert pixels((runtime/(prefix+role+'.png')).read_bytes())==pixels(raster(expected,256)),('Wrong runtime raster',key,prefix,role)
        wired=(source/'ethernet-status.svg').read_text().replace('#00eafb',palette['accent']).encode()
        for name in ('nm-device-wired','nm-status-wired','nm-device-wired-symbolic'):
            assert (theme/'scalable/status'/(name+'.svg')).read_bytes()==wired,('Wrong wired glyph',key,name)
        family=record.get('family',record['icons'].removeprefix('ShadowRealm-OS-'))
        brand=canonical_icons._brand_svg((root/'usr/share/shadowrealm-os/branding'/f'ShadowRealm-OS-Circular-{family}.png').read_bytes())
        brand_pixels={size:pixels(raster(brand,size)) for size in SIZES}
        for name in canonical_icons.BRAND_NAMES:
            assert (theme/'scalable/apps'/(name+'.svg')).read_bytes()==brand,('Wrong brand master',key,name)
            for size in SIZES:
                assert pixels((theme/f'{size}x{size}/apps'/(name+'.png')).read_bytes())==brand_pixels[size],('Wrong brand raster',key,size,name)
            if runtime.is_dir():
                assert (runtime/(name+'.svg')).read_bytes()==brand,('Wrong runtime brand',key,name)
                assert pixels((runtime/(name+'.png')).read_bytes())==brand_pixels[256],('Wrong runtime brand raster',key,name)
        print('PASS Studio vectors, eight raster sizes, dock aliases and RJ45:',key,flush=True)
