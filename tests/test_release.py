import tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from strata import VERSION,PUBLISHER,LICENSE_ID,paths
from release_metadata import windows_version
import build_native

class ReleaseTests(unittest.TestCase):
    def test_publisher(self):
        self.assertEqual(PUBLISHER,'Deep Time Software'); self.assertEqual(LICENSE_ID,'GPL-3.0-or-later')
        self.assertIn('GNU GENERAL PUBLIC LICENSE',paths.asset('LICENSE.txt').read_text(encoding='utf8'))
    def test_version_resource(self):
        with tempfile.TemporaryDirectory() as t:
            resource=windows_version(Path(t)/'version.txt').read_text(encoding='utf8')
            self.assertIn('Deep Time Software',resource);self.assertIn(VERSION+'.0',resource);self.assertIn('START EXHIBITION.exe',resource)
    def test_linux_target(self):
        with patch.object(build_native.sys,'platform','linux'),patch.object(build_native.platform,'machine',return_value='x86_64'):
            self.assertEqual(build_native.target(),'Linux-x64')
