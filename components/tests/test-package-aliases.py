import importlib.util,tempfile,unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location('package_files',Path(__file__).parents[1]/'package_files.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)

class PackageAliases(unittest.TestCase):
 def test_aliases_share_storage_only_within_matching_content_and_mode(self):
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);icons=root/'usr/share/icons/Test/48x48/apps';icons.mkdir(parents=True)
   a=icons/'a.png';b=icons/'b.png';c=icons/'c.png';d=icons/'d.png'
   for p in (a,b,c):p.write_bytes(b'pixel-data')
   d.write_bytes(b'other-data');c.chmod(0o755)
   self.assertEqual(module.deduplicate_icons(root),len(b'pixel-data'))
   self.assertEqual(a.stat().st_ino,b.stat().st_ino)
   self.assertNotEqual(a.stat().st_ino,c.stat().st_ino)
   self.assertEqual(d.read_bytes(),b'other-data')
   self.assertEqual(module.deduplicate_icons(root),0)

if __name__=='__main__':unittest.main()
