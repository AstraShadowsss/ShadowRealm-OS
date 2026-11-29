"""Keep bare panel/status glyphs on the approved Neon geometry in every palette."""
from pathlib import Path
from io import BytesIO
from functools import lru_cache
import colorsys,json,re,subprocess
from PIL import Image

SIZES=(16,24,32,48,64,96,128,256)
STATE_PREFIXES=('nm-','network-','audio-volume-','bluetooth','battery-')
WIRED={'nm-device-wired','nm-status-wired','nm-device-wired-symbolic','network-wired','network-wired-symbolic'}
BLUETOOTH={'bluetooth':'bluetooth','bluetooth-active':'bluetooth','bluetooth-symbolic':'bluetooth','bluetooth-active-symbolic':'bluetooth','bluetooth-disabled':'bluetooth-off','bluetooth-disabled-symbolic':'bluetooth-off'}

def _colors(palette):
    a=tuple(bytes.fromhex(palette['accent'][1:]));b=tuple(bytes.fromhex(palette['secondary'][1:]))
    @lru_cache(maxsize=65536)
    def transform(rgb):
        h,s,v=colorsys.rgb_to_hsv(*(x/255 for x in rgb))
        # Neutral details and red/yellow warning states retain their meaning.
        if s<.2 or v<.08 or not .40<=h<=.95:return rgb
        t=max(0,min(1,(h-.5)/(.87-.5)))
        return tuple(round(x*(1-t)+y*t) for x,y in zip(a,b))
    return transform

def vector(data,key,palette):
    if key=='neon':return data
    transform=_colors(palette)
    def color(match):
        value=match[0][1:]
        if len(value)==3:value=''.join(c*2 for c in value)
        return '#'+bytes(transform(tuple(bytes.fromhex(value)))).hex()
    return re.sub(r'#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b',color,data.decode()).encode()

def raster(svg,size):
    return subprocess.run(['rsvg-convert','-w',str(size),'-h',str(size)],input=svg,capture_output=True,check=True).stdout

def _inputs(root):
    desktop=root/'usr/share/shadowrealm-os/desktop';runtime=desktop/'runtime/icons'
    masters={p.stem:p.read_bytes() for p in (runtime/'neon').glob('shadow-panel-*.svg')}
    assert len(masters)>=80,'Missing approved panel masters'
    return runtime,masters

def generate(root,source,modes):
    root=Path(root);source=Path(source);runtime,masters=_inputs(root)
    palettes=json.loads((source/'icon-studio/engine/palettes.json').read_text())
    neon_theme=root/'usr/share/icons'/modes['neon']['icons']
    native={p.relative_to(neon_theme):p.read_bytes() for category in ('status','devices') for p in neon_theme.glob('*/'+category+'/*.png') if p.stem.startswith(STATE_PREFIXES) and p.stem not in WIRED}
    for key,mode in modes.items():
        palette=palettes[key];theme=root/'usr/share/icons'/mode['icons'];folder=runtime/key
        transform=_colors(palette)
        for relative,data in native.items():
            target=theme/relative;target.parent.mkdir(parents=True,exist_ok=True)
            if key=='neon':continue
            with Image.open(BytesIO(data)) as im:
                image=im.convert('RGBA')
                image.putdata([(*transform(pixel[:3]),pixel[3]) for pixel in image.getdata()])
                image.save(target)
        for name,master in masters.items():
            svg=vector(master,key,palette);images={n:raster(svg,n) for n in SIZES}
            (folder/(name+'.svg')).write_bytes(svg)
            (folder/(name+'.png')).write_bytes(raster(svg,24))
            for alias in (name,'shadowrealm-os-release-'+name):
                locations=list(theme.glob('*/*/'+alias+'.*'))
                locations.append(theme/'scalable/status'/(alias+'.svg'))
                locations.extend(theme/f'{n}x{n}/status'/(alias+'.png') for n in SIZES)
                for target in set(locations):
                    target.parent.mkdir(parents=True,exist_ok=True)
                    if target.suffix=='.svg':target.write_bytes(svg)
                    elif target.suffix=='.png':
                        match=re.fullmatch(r'(\d+)x\d+',target.parent.parent.name)
                        n=int(match[1]) if match else 24
                        target.write_bytes(images[n] if n in images else raster(svg,n))
        for name,role in BLUETOOTH.items():
            svg=vector(masters['shadow-panel-'+role],key,palette)
            (theme/'scalable/status'/(name+'.svg')).write_bytes(svg)
            for n in SIZES:(theme/f'{n}x{n}/status'/(name+'.png')).write_bytes(raster(svg,n))
        (theme/'icon-theme.cache').unlink(missing_ok=True)
        print('Canonical bare panel glyphs and connection states:',key,len(masters),flush=True)

def validate_palette(root,source,modes,key):
    root=Path(root);source=Path(source);runtime,masters=_inputs(root)
    palette=json.loads((source/'icon-studio/engine/palettes.json').read_text())[key]
    theme=root/'usr/share/icons'/modes[key]['icons']
    for name,master in masters.items():
        expected=vector(master,key,palette)
        assert (runtime/key/(name+'.svg')).read_bytes()==expected,('Panel geometry/color',key,name)
        for alias in (name,'shadowrealm-os-release-'+name):
            assert (theme/'scalable/status'/(alias+'.svg')).read_bytes()==expected,('Panel alias',key,alias)
    for name,role in BLUETOOTH.items():
        assert (theme/'scalable/status'/(name+'.svg')).read_bytes()==vector(masters['shadow-panel-'+role],key,palette),('Bluetooth state',key,name)
