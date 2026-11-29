import importlib.util,tempfile,unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location('shortcut_icons',Path(__file__).parents[1]/'shadow_shortcut_icons.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)

class ShortcutRepair(unittest.TestCase):
 def test_scoped_idempotent_repair_keeps_actions_and_custom_icons(self):
  with tempfile.TemporaryDirectory() as folder:
   home=Path(folder);desktop=home/'Desktop';desktop.mkdir()
   text='[Desktop Entry]\nName=Appearance\nExec=shadow-appearance\nIcon=application-x-executable\n\n[Desktop Action Other]\nIcon=application-x-executable\nExec=true\n'
   target=desktop/'Appearance.desktop';target.write_text(text);target.chmod(0o755)
   custom=desktop/'Custom.desktop';custom.write_text(text.replace('Icon=application-x-executable','Icon=my-custom-art',1))
   other=desktop/'Other.desktop';other.write_text(text.replace('Exec=shadow-appearance','Exec=another-program',1))
   self.assertEqual(module.repair(home),1)
   changed=target.read_text();self.assertIn('Icon=shadowrealm-os-dock-theme',changed)
   self.assertIn('[Desktop Action Other]\nIcon=application-x-executable',changed)
   self.assertEqual(target.stat().st_mode&0o777,0o755)
   self.assertEqual(custom.read_text(),text.replace('Icon=application-x-executable','Icon=my-custom-art',1))
   self.assertEqual(other.read_text(),text.replace('Exec=shadow-appearance','Exec=another-program',1))
   self.assertEqual(module.repair(home),0)
   self.assertEqual((home/'.local/state/shadowrealm-os/shortcut-icon-repair/Desktop/Appearance.desktop').read_text(),text)

if __name__=='__main__':unittest.main()
