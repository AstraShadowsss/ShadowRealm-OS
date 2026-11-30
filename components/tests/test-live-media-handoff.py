import os,subprocess,tempfile,unittest
from pathlib import Path
SOURCE=Path(__file__).parents[1]/'shadowrealm-os-live-media-console'

class LiveHandoff(unittest.TestCase):
 def run_helper(self,live,args):
  with tempfile.TemporaryDirectory() as temporary:
   root=Path(temporary);(root/'cmdline').write_text('boot=live components' if live else 'root=UUID=test')
   console=root/'console';console.write_text('original console')
   (root/'bin').mkdir();sleep=root/'bin/sleep';sleep.write_text('#!/bin/sh\nprintf "%s\\n" "$1" >> "'+str(root/'sleeps')+'"\n');sleep.chmod(0o755)
   script=root/'helper';text=SOURCE.read_text().replace('/proc/cmdline',str(root/'cmdline')).replace('/dev/console',str(console)).replace('/usr/bin/plymouth','/bin/true').replace('/usr/share/consolefonts/',str(root/'fonts')+'/');script.write_text(text)
   subprocess.run(['sh',str(script),*args],env={**os.environ,'PATH':str(root/'bin')+':'+os.environ['PATH']},check=True)
   return console.read_text(),(root/'sleeps').read_text().splitlines() if (root/'sleeps').exists() else []
 def test_early_phase_waits_for_unmount_without_removal_prompt(self):
  text,sleeps=self.run_helper(True,[]);self.assertIn('unmounted',text);self.assertNotIn('Remove your',text);self.assertEqual(sleeps,[])
 def test_final_restart_handoff_has_bounded_wait(self):
  text,sleeps=self.run_helper(True,['--final','reboot']);self.assertIn('Remove your USB',text);self.assertIn('restart in 20 seconds',text);self.assertEqual(sleeps,['2','20'])
 def test_final_poweroff_uses_correct_action(self):
  text,sleeps=self.run_helper(True,['--final','poweroff']);self.assertIn('power off in 20 seconds',text);self.assertEqual(sleeps,['2','20'])
 def test_installed_system_is_untouched(self):
  text,sleeps=self.run_helper(False,['--final','reboot']);self.assertEqual(text,'original console');self.assertEqual(sleeps,[])
if __name__=='__main__':unittest.main()
