import ast,os,runpy,tempfile as temporary_tools,tempfile,unittest
from pathlib import Path
m=runpy.run_path(str(Path(__file__).parents[1]/'shadowrealm-os-desktop.py'))
class ProfileAssets(unittest.TestCase):
 def test_package_aliases_share_profile_storage_but_not_system_files(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);src=root/'source';dst=root/'home';src.mkdir();(src/'one.svg').write_bytes(b'factory icon');os.link(src/'one.svg',src/'two.svg')
   m['copy_defaults'](src,dst,{})
   self.assertTrue(os.path.samefile(dst/'one.svg',dst/'two.svg'));self.assertFalse(os.path.samefile(src/'one.svg',dst/'one.svg'))
   new=dst/'changed';new.write_bytes(b'custom');os.replace(new,dst/'one.svg');self.assertEqual((dst/'two.svg').read_bytes(),b'factory icon');self.assertEqual((src/'one.svg').read_bytes(),b'factory icon')
 def test_partial_profile_reclaims_unchanged_aliases_and_preserves_edits(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);src=root/'source';dst=root/'home';src.mkdir();dst.mkdir();(src/'a').write_bytes(b'factory')
   for name in ['b','c']:os.link(src/'a',src/name)
   for name in ['a','b']:(dst/name).write_bytes(b'factory')
   (dst/'c').write_bytes(b'custom')
   m['copy_defaults'](src,dst,{})
   self.assertTrue(os.path.samefile(dst/'a',dst/'b'));self.assertEqual((dst/'c').read_bytes(),b'custom');self.assertFalse(os.path.samefile(dst/'a',dst/'c'))
 def test_icon_studio_edit_does_not_change_shared_sibling(self):
  source=Path(__file__).parents[1]/'icon-studio/engine/rebuild.py'
  function=next(node for node in ast.parse(source.read_text()).body if isinstance(node,ast.FunctionDef) and node.name=='write')
  namespace={'Path':Path,'tempfile':temporary_tools,'os':os};exec(compile(ast.Module(body=[function],type_ignores=[]),str(source),'exec'),namespace)
  with tempfile.TemporaryDirectory() as t:
   a=Path(t)/'a.svg';b=Path(t)/'b.svg';a.write_bytes(b'factory');os.link(a,b);namespace['write'](a,b'custom');self.assertEqual(a.read_bytes(),b'custom');self.assertEqual(b.read_bytes(),b'factory')
if __name__=='__main__':unittest.main()
