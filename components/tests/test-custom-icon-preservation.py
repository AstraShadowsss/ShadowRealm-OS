import ast,hashlib,json,tempfile,unittest,re
from pathlib import Path

source=Path(__file__).parents[1]/'shadowrealm-os-desktop.py'
node=next(n for n in ast.parse(source.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='custom_icon_names')
scope={'Path':Path,'json':json,'hashlib':hashlib,'re':re}
exec(compile(ast.Module(body=[node],type_ignores=[]),str(source),'exec'),scope)

class CustomIconPreservation(unittest.TestCase):
 def test_saved_app_aliases_survive_factory_refresh(self):
  with tempfile.TemporaryDirectory() as temporary:
   home=Path(temporary);state=home/'.local/state/shadowrealm-os/icon-rebuild-v3';(state/'custom-logos').mkdir(parents=True)
   identity='org.example.Editor.desktop';(state/'custom-logos'/(identity+'.png')).write_bytes(b'saved-artwork')
   (state/'installed.json').write_text(json.dumps({'app_aliases':{identity:['editor-window-icon']},'original_icons':{identity:'vendor-editor'},'original_aliases':['vendor-editor']}))
   token=hashlib.sha256(identity.encode()).hexdigest()[:20]
   protected=scope['custom_icon_names'](home)
   self.assertTrue({'sr-menu-'+token,'sr-unified-'+token,'editor-window-icon','vendor-editor'}<=protected)
   self.assertNotIn('folder',protected)

if __name__=='__main__':unittest.main()
