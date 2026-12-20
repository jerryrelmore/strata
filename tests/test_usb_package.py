import shutil
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from strata import VERSION, config, exhibitions
import usb_package as usb


class UsbPackageTests(unittest.TestCase):
    def test_legacy_relative_windows_folder_and_relocation(self):
        with tempfile.TemporaryDirectory() as t:
            base = Path(t) / 'USB one'
            photo = base / 'Collections' / 'Site A' / 'image.jpg'
            photo.parent.mkdir(parents=True)
            photo.touch()
            data = config.DEFAULTS.copy()
            data['image_dirs'] = [r'Collections\Site A', 'Collections/Site A']
            config.save(base, data)
            exhibitions.write(base, {'playlists': {}, 'favorites': [exhibitions.path_ref(base, photo)]})
            self.assertEqual(config.roots(base, config.load(base)), [photo.parent.resolve()])
            moved = Path(t) / 'Second USB location'
            shutil.copytree(base, moved)
            self.assertEqual(config.roots(moved, config.load(moved)), [(moved / 'Collections' / 'Site A').resolve()])
            ref = exhibitions.read(moved)['favorites'][0]
            self.assertEqual(ref, 'Collections/Site A/image.jpg')
            self.assertTrue(exhibitions.resolve_ref(moved, ref).is_file())

    def test_guide_embeds_actual_screenshots(self):
        with tempfile.TemporaryDirectory() as t:
            usb.write_manual(t)
            html = (Path(t) / 'START HERE.html').read_text(encoding='utf-8')
            self.assertEqual(html.count('data:image/png;base64,'), 5)
            self.assertIn('START EXHIBITION.exe', html)
            self.assertIn('START-EXHIBITION', html)
            self.assertNotIn('src="screenshots/', html)

    def archives(self, root, mismatch=False):
        for platform, exe, archive_type in [
            ('Windows-x64', usb.WINDOWS, 'zip'), ('Linux-x64', usb.LINUX, 'gztar')
        ]:
            label = f'Strata-{VERSION}-{platform}'
            package = root / label
            package.mkdir()
            for name in usb.DATA:
                (package / name).mkdir()
            (package / 'Configuration' / 'settings.json').write_bytes(b'{}\r\n' if platform == 'Windows-x64' else b'{}\n')
            (package / 'Collections' / 'test.jpg').write_bytes(b'different' if mismatch and platform == 'Windows-x64' else b'demo')
            (package / 'Branding' / 'README.txt').write_text('logo optional')
            for name in usb.COMMON:
                (package / name).write_text('common')
            (package / exe).write_bytes(platform.encode())
            (package / exe).chmod(0o755)
            for name in usb.NOTICES:
                if name == 'Third-party licenses':
                    (package / name).mkdir()
                    (package / name / 'test.txt').write_text(platform)
                else:
                    (package / name).write_text(platform)
            archive = Path(shutil.make_archive(str(root / label), archive_type, root, label))
            if platform.startswith('Windows'):
                windows = archive
            else:
                linux = archive
        return windows, linux

    @unittest.skipUnless(__import__('os').name == 'posix', 'Assembly is performed on Linux')
    def test_combined_archive(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            win, lin = self.archives(root)
            with patch.object(usb, 'smoke_usb') as smoke:
                archive = usb.assemble(win, lin, root / 'release', smoke=True, source_archive=win)
                smoke.assert_called_once()
                self.assertEqual(smoke.call_args.args[0].name, usb.LINUX)
            with zipfile.ZipFile(archive) as z:
                files = set(z.namelist())
                self.assertIn('Strata/' + usb.WINDOWS, files)
                self.assertIn('Strata/' + usb.LINUX, files)
                self.assertIn('Strata/START HERE.html', files)
                self.assertIn(f'Strata/Source/Strata-{VERSION}-source.zip', files)
                self.assertEqual([p for p in files if p.endswith('/test.jpg')], ['Strata/Collections/test.jpg'])
                self.assertTrue(z.getinfo('Strata/' + usb.LINUX).external_attr >> 16 & 0o111)
                for platform in ('Windows-x64', 'Linux-x64'):
                    self.assertIn(f'Strata/Licenses/{platform}/dependency-inventory.json', files)
                self.assertEqual(z.read('Strata/' + usb.WINDOWS), b'Windows-x64')
                self.assertEqual(z.read('Strata/' + usb.LINUX), b'Linux-x64')
            with self.assertRaises(FileExistsError):
                usb.assemble(win, lin, root / 'release')

    @unittest.skipUnless(__import__('os').name == 'posix', 'Assembly is performed on Linux')
    def test_reject_different_exhibition_data(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            win, lin = self.archives(root, mismatch=True)
            with self.assertRaisesRegex(ValueError, 'package data disagree'):
                usb.assemble(win, lin, root / 'release')
            self.assertEqual(list((root / 'release').iterdir()), [])
