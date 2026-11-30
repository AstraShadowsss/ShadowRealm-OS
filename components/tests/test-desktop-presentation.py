import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import xml.etree.ElementTree as ET

COMPONENTS = Path(__file__).parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(name, COMPONENTS / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class DesktopPresentation(unittest.TestCase):
    def test_fresh_wallpaper_fills_display_but_theme_changes_keep_user_fit(self):
        module = load('shadow_appearance_desktop')
        prop = '/backdrop/screen0/monitorVirtual-1/workspace0/last-image'
        with tempfile.TemporaryDirectory() as directory:
            wallpaper = Path(directory) / 'wallpaper.png'
            wallpaper.write_bytes(b'fixture')
            with patch.object(module, 'query', return_value='4'), \
                 patch.object(module, 'set_property') as setter, \
                 patch.object(module.subprocess, 'run'):
                module.set_wallpaper(wallpaper, [prop], style=3)
                self.assertEqual(setter.call_args_list[-1].args, (
                    'xfce4-desktop', prop.replace('last-image', 'image-style'), 3, 'int'))
                setter.reset_mock()
                module.set_wallpaper(wallpaper, [prop])
                self.assertEqual(setter.call_count, 1)

    def test_panel_seed_and_display_scaler_use_the_approved_dock_size(self):
        panel = load('panel_defaults')
        scale = load('shadow_display_scale')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            panel.seed_panel(root)
            xml = ET.parse(root / 'etc/skel/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml')
            dock = xml.find("./property[@name='panels']/property[@name='panel-2']")
            self.assertEqual(int(dock.find("property[@name='size']").get('value')), 76)
            self.assertEqual(int(dock.find("property[@name='icon-size']").get('value')), 57)
            self.assertEqual(scale.BASE_PANEL_2, 76)
            self.assertEqual(scale.BASE_PANEL_2_ICON, 57)


if __name__ == '__main__':
    unittest.main()
