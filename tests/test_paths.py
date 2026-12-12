import tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from strata import paths, config, exhibitions

class PortableTests(unittest.TestCase):
    def test_windows_layout(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'START EXHIBITION.exe';self.assertEqual(paths.executable_root(p,'win32'),Path(t).resolve())
    def test_mac_bundle_layout(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'START EXHIBITION.app'/'Contents'/'MacOS'/'START EXHIBITION';self.assertEqual(paths.executable_root(p,'darwin'),Path(t).resolve())
    def test_readonly_fallback(self):
        with tempfile.TemporaryDirectory() as t:
            b=Path(t)/'usb'; b.mkdir(); (b/'Configuration').mkdir(); original=b/'Configuration'/'settings.json';original.write_text('{"caption_field":"Artist"}');local=Path(t)/'local'
            with patch.object(paths.tempfile,'NamedTemporaryFile',side_effect=PermissionError),patch.object(paths,'local_data_root',return_value=local):
                self.assertEqual(config.load(b)['caption_field'],'Artist');config.save(b,{'caption_field':'UserComment'});self.assertEqual(config.load(b)['caption_field'],'UserComment');self.assertIn('Artist',original.read_text());self.assertTrue(paths.config_dir(b).is_relative_to(local));exhibitions.write(b,{'playlists':{},'favorites':['Collections/a.jpg']});self.assertEqual(exhibitions.read(b)['favorites'],['Collections/a.jpg'])
    def test_relative_collections(self):
        with tempfile.TemporaryDirectory() as t:
            base=Path(t);self.assertEqual(config.roots(base,{'image_dirs':['Collections','Collections/a/..']}),[base.resolve()/'Collections'])
    def test_icon_formats(self):
        for fmt,size in [('png',1024),('ico',256),('icns',1024)]:
            with Image.open(paths.asset('strata.'+fmt)) as im:self.assertEqual(im.width,size);im.load()
