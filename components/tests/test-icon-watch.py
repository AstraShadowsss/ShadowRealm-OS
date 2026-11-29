import hashlib,importlib.util,subprocess,sys,tempfile,time,unittest
from pathlib import Path
from gi.repository import GLib
source=Path(__file__).parents[1]/'icon-studio/engine/watch.py'
spec=importlib.util.spec_from_file_location('icon_watch',source);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)

class ApplicationWatch(unittest.TestCase):
 def test_install_update_remove_and_future_flatpak_export(self):
  with tempfile.TemporaryDirectory() as temporary:
   root=Path(temporary);native=root/'applications';native.mkdir()
   flatpak=root/'flatpak/exports/share/applications';calls=root/'calls'
   def snapshot():
    values=[str(p)+p.read_text() for folder in (native,flatpak) if folder.exists() for p in sorted(folder.glob('*.desktop'))]
    return hashlib.sha256('\n'.join(values).encode()).hexdigest()
   code='from pathlib import Path; p=Path('+repr(str(calls))+'); p.open("a").write("scan\\n")'
   watcher=module.IconWatcher(snapshot,[native,flatpak],[sys.executable,'-c',code],debounce_ms=80,poll_seconds=1)
   def wait(predicate,timeout=5):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
     while GLib.MainContext.default().pending():GLib.MainContext.default().iteration(False)
     if predicate():return
     time.sleep(.01)
    self.fail('Timed out waiting for a debounced icon scan')
   def count():return len(calls.read_text().splitlines()) if calls.exists() else 0
   watcher.start()
   try:
    wait(lambda:count()==1 and watcher.process is None)
    app=native/'native.desktop'
    for n in range(3):app.write_text('[Desktop Entry]\nName=Native '+str(n))
    wait(lambda:count()==2 and watcher.process is None)
    flatpak.mkdir(parents=True);export=flatpak/'org.example.Flatpak.desktop';export.write_text('[Desktop Entry]\nName=Flatpak')
    wait(lambda:count()==3 and watcher.process is None)
    app.write_text('[Desktop Entry]\nName=Updated native')
    wait(lambda:count()==4 and watcher.process is None)
    app.unlink();export.unlink()
    wait(lambda:count()==5 and watcher.process is None)
    end=time.monotonic()+2
    while time.monotonic()<end:
     GLib.MainContext.default().iteration(False);time.sleep(.01)
    self.assertEqual(count(),5,'Unchanged applications must not cause a scan loop')
   finally:watcher.stop()

if __name__=='__main__':unittest.main()
