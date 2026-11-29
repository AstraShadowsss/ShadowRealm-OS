import runpy,tempfile,unittest
from pathlib import Path

class ProfileFinishCache(unittest.TestCase):
 def test_finish_runs_once_and_retries_after_a_failed_upgrade(self):
  module=runpy.run_path(str(Path(__file__).parents[1]/'shadowrealm-os-desktop.py'))
  namespace=module['provision'].__globals__
  calls=[]
  functions=['refresh_control_finish','refresh_unified_finish','refresh_xfwm4_frames','refresh_factory_menu_icons']
  original={name:namespace[name] for name in functions+['_provision_unlocked']}
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);home=root/'home';payload=root/'payload';share=root/'share'
   payload.mkdir();version=payload/'runtime-version';version.write_text('0.2.32\n')
   artwork=share/'shadowrealm-os/branding/artwork-version';artwork.parent.mkdir(parents=True);artwork.write_text('0.2.26\n')
   namespace['_provision_unlocked']=lambda *_:home/'.local/share/shadow-link'
   for name in functions:namespace[name]=lambda *_,name=name:calls.append(name)
   try:
    namespace['provision'](home,payload,share);self.assertEqual(calls,functions)
    calls.clear();namespace['provision'](home,payload,share);self.assertEqual(calls,[])
    artwork.write_text('0.2.27\n');namespace['provision'](home,payload,share);self.assertEqual(calls,functions)
    calls.clear();version.write_text('0.2.33\n')
    def fail(*_):raise RuntimeError('interrupted finish')
    namespace[functions[0]]=fail
    with self.assertRaises(RuntimeError):namespace['provision'](home,payload,share)
    namespace[functions[0]]=lambda *_:calls.append(functions[0])
    namespace['provision'](home,payload,share);self.assertEqual(calls,functions)
   finally:namespace.update(original)

 def test_current_profile_launch_does_not_acquire_provision_lock(self):
  module=runpy.run_path(str(Path(__file__).parents[1]/'shadowrealm-os-desktop.py'))
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);home=root/'home';payload=root/'payload';share=root/'share'
   state=home/'.local/state/shadowrealm-os';state.mkdir(parents=True)
   base=home/'.local/share/shadow-link';(base/'bin').mkdir(parents=True)
   (base/'appearance-modes.json').write_text('{}')
   (payload/'runtime/bin').mkdir(parents=True);(payload/'runtime/bin/shadow-link').touch()
   (base/'bin/shadow-link').touch();(payload/'runtime-version').write_text('0.2.32')
   art=share/'shadowrealm-os/branding/artwork-version';art.parent.mkdir(parents=True);art.write_text('0.2.26')
   (state/'desktop-defaults-v1').touch()
   (state/'icon-catalog-v10').write_text('schema-10\n0.2.32\n0.2.26\n')
   (state/'factory-finish-v1').write_text('factory-finish-1\n0.2.32\n0.2.26\n')
   import fcntl
   with (state/'provision.lock').open('a') as lock:
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    self.assertTrue(module['profile_ready'](home,'menu',payload,share))
   art.write_text('0.2.27');self.assertFalse(module['profile_ready'](home,'menu',payload,share))
   art.write_text('0.2.26');(base/'bin/shadow-link').unlink()
   self.assertFalse(module['profile_ready'](home,'menu',payload,share))

 def test_unchanged_palette_does_not_notify_all_open_windows_again(self):
  module=runpy.run_path(str(Path(__file__).parents[1]/'shadow_palette.py'))
  record={'background':'#000000','foreground':'#ffffff','accent':'#00eafb','secondary':'#ff27d5'}
  with tempfile.TemporaryDirectory() as directory:
   target=Path(directory)/'active-palette.ini'
   module['write_active_palette'](directory,'neon',record);before=target.stat().st_mtime_ns
   module['write_active_palette'](directory,'neon',record);self.assertEqual(target.stat().st_mtime_ns,before)
   record['accent']='#b34dff';module['write_active_palette'](directory,'purple-black',record)
   self.assertIn('#b34dff',target.read_text())

if __name__=='__main__':unittest.main()
