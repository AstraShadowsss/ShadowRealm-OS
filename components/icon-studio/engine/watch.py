"""Debounce application changes and rebuild local icons outside the UI process."""
from pathlib import Path
import os
from gi.repository import Gio, GLib

class IconWatcher:
    def __init__(self, snapshot, roots, command, debounce_ms=1800, poll_seconds=15):
        self.snapshot=snapshot;self.roots=[Path(p) for p in roots];self.command=command
        self.debounce_ms=debounce_ms;self.poll_seconds=poll_seconds
        self.last=None;self.pending=0;self.process=None;self.monitors=[];self.watched=()
        self.app_monitor=Gio.AppInfoMonitor.get()
        self.handler=self.app_monitor.connect('changed',self.changed)

    def refresh_monitors(self):
        paths=set()
        for root in self.roots:
            while not root.is_dir() and root.parent!=root:root=root.parent
            paths.add(root)
        paths=tuple(sorted(paths))
        if paths==self.watched:return
        for monitor in self.monitors:monitor.cancel()
        self.monitors=[];self.watched=paths
        for path in paths:
            try:
                monitor=Gio.File.new_for_path(str(path)).monitor_directory(Gio.FileMonitorFlags.WATCH_MOVES,None)
                monitor.connect('changed',self.changed);self.monitors.append(monitor)
            except GLib.Error:pass

    def changed(self,*_):
        if self.pending:GLib.source_remove(self.pending)
        self.pending=GLib.timeout_add(self.debounce_ms,self.refresh)

    def refresh(self):
        self.pending=0;self.refresh_monitors()
        if self.process:return False
        try:before=self.snapshot()
        except (OSError,ValueError):return False
        if before==self.last:return False
        try:
            self.process=Gio.Subprocess.new(self.command,Gio.SubprocessFlags.NONE)
            self.process.wait_async(None,self.finished,before)
        except GLib.Error as error:
            self.process=None;print('Icon refresh could not start:',error.message,flush=True)
        return False

    def finished(self,process,result,before):
        try:
            process.wait_finish(result)
            if process.get_successful():self.last=before
            else:print('Icon refresh did not complete; it will retry after an application change.',flush=True)
        except GLib.Error as error:print('Icon refresh failed:',error.message,flush=True)
        self.process=None
        # Input fingerprints exclude our managed launcher outputs.
        try:
            if self.snapshot()!=before:self.changed()
        except (OSError,ValueError):pass

    def poll(self):
        self.refresh_monitors()
        if not self.pending and not self.process:self.refresh()
        return True

    def start(self):
        self.refresh_monitors();self.changed()
        self.timer=GLib.timeout_add_seconds(self.poll_seconds,self.poll)

    def stop(self):
        if self.pending:GLib.source_remove(self.pending);self.pending=0
        if getattr(self,'timer',None):GLib.source_remove(self.timer)
        self.app_monitor.disconnect(self.handler)
        for monitor in self.monitors:monitor.cancel()
