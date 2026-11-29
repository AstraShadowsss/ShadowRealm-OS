import hashlib,json,runpy,tempfile,unittest
from pathlib import Path
module=runpy.run_path(str(Path(__file__).parents[1]/'shadowrealm-os-desktop.py'))

class ManagedRuntime(unittest.TestCase):
 def test_packaged_copies_migrate_while_custom_code_and_links_stay(self):
  with tempfile.TemporaryDirectory() as tmp:
   home=Path(tmp)/'home';payload=Path(tmp)/'payload';source=payload/'runtime/bin';source.mkdir(parents=True)
   programs=home/'.local/share/shadow-link/bin';programs.mkdir(parents=True)
   old=b'#!/bin/sh\\necho old-packaged\\n'
   for name in ['old-owned','current-owned','custom','empty','custom-link','shadow-link']:(source/name).write_bytes(b'#!/bin/sh\\necho new-packaged\\n')
   (programs/'old-owned').write_bytes(old);(programs/'current-owned').write_bytes((source/'current-owned').read_bytes())
   edited=b'#!/bin/sh\\necho my-custom-command\\n';(programs/'custom').write_bytes(edited)
   (programs/'empty').touch();custom=home/'my-helper';custom.write_bytes(edited);(programs/'custom-link').symlink_to(custom)
   (programs/'shadow-link').write_bytes(b'legacy split launcher')
   (payload/'managed-runtime-hashes.json').write_text(json.dumps({'old-owned':[hashlib.sha256(old).hexdigest()]}))
   module['link_managed_programs'](home,payload)
   for name in ['old-owned','current-owned','empty','shadow-link']:self.assertEqual((programs/name).resolve(),source/name)
   self.assertFalse((programs/'custom').is_symlink());self.assertEqual((programs/'custom').read_bytes(),edited)
   self.assertEqual((programs/'custom-link').resolve(),custom)
   backups=list((home/'.local/state/shadowrealm-os/runtime-backups').glob('*'));self.assertEqual(len(backups),1);self.assertEqual(backups[0].read_bytes(),b'legacy split launcher')
   module['link_managed_programs'](home,payload);self.assertEqual((programs/'custom').read_bytes(),edited)

if __name__=='__main__':unittest.main()
