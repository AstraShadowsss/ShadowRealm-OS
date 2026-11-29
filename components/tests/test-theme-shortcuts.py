import ast,subprocess,sys,tempfile,types,unittest
from pathlib import Path
from unittest.mock import Mock,patch

source=Path(__file__).parents[1]/'shadow_whole_theme.py'
nodes=[n for n in ast.parse(source.read_text()).body if isinstance(n,ast.FunctionDef) and n.name in {'matching_icons','retarget_dock_launchers'}]
import re

class ThemeShortcuts(unittest.TestCase):
 def test_professional_keeps_factory_art_and_user_overrides(self):
  with tempfile.TemporaryDirectory() as directory:
   home=Path(directory);base=home/'.local/share/shadow-link';palette=base/'icons/professional';palette.mkdir(parents=True)
   (palette/'orbital-dock-files.png').write_bytes(b'packaged-art')
   theme=home/'.local/share/icons/Test/48x48/apps';theme.mkdir(parents=True)
   protected=theme/'folder.png';protected.write_bytes(b'approved-plate')
   target=home/'Files.desktop';target.write_text('[Desktop Entry]\nExec=shadow-files\nIcon='+str(base/'icons/neon/orbital-dock-files.png')+'\n')
   custom=home/'Custom.desktop';custom.write_text('[Desktop Entry]\nExec=shadow-files\nIcon=/custom/logo.png\n');original=custom.read_text()
   imported=home/'Imported.desktop';imported.write_text('[Desktop Entry]\nExec=shadow-files\nIcon=sr-unified-test\n');imported_original=imported.read_text()
   env={'Path':Path,'re':re,'subprocess':types.SimpleNamespace(run=Mock(),DEVNULL=subprocess.DEVNULL)}
   exec(compile(ast.Module(body=nodes,type_ignores=[]),str(source),'exec'),env)
   with patch.dict(sys.modules,{'shadow_icon_style':types.SimpleNamespace(repair_icons=Mock())}),patch.object(Path,'home',return_value=home):
    env['matching_icons']({'id':'professional','icons':'Test','unbranded':True},base,[target,custom,imported])
   self.assertIn('Icon=orbital-dock-files\n',target.read_text())
   self.assertEqual(custom.read_text(),original)
   self.assertEqual(imported.read_text(),imported_original)
   self.assertEqual(protected.read_bytes(),b'approved-plate')
   self.assertFalse(list(theme.glob('shadow-switch-*')))

if __name__=='__main__':unittest.main()
