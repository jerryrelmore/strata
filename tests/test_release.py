import subprocess, tempfile, unittest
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

    def test_dmg_retry_then_verify(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); stage=root/'stage'; stage.mkdir(); output=root/'Strata.dmg'
            attempts=[]
            def create(command, **kwargs):
                candidate=Path(command[-1]); attempts.append(candidate)
                candidate.write_bytes(b'partial' if len(attempts)==1 else b'complete')
                busy=len(attempts)==1
                return subprocess.CompletedProcess(command, 1 if busy else 0,
                    stdout='hdiutil: create failed - Resource busy' if busy else 'created')
            with patch.object(build_native.subprocess,'run',side_effect=create), patch.object(build_native,'run') as verify, patch.object(build_native.time,'sleep') as sleep:
                build_native.create_dmg(stage,'Strata',output)
                sleep.assert_called_once_with(5)
                verify.assert_called_once_with('hdiutil','verify',attempts[-1],timeout=600)
            self.assertEqual(output.read_bytes(),b'complete')
            self.assertNotEqual(attempts[0],attempts[1])
            self.assertFalse(attempts[0].exists())

    def test_dmg_busy_exhaustion(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); output=root/'Strata.dmg'
            busy=subprocess.CompletedProcess(['hdiutil'],1,stdout='Resource busy')
            with patch.object(build_native.subprocess,'run',return_value=busy) as create, patch.object(build_native.time,'sleep') as sleep, patch.object(build_native,'run') as verify:
                with self.assertRaises(subprocess.CalledProcessError):
                    build_native.create_dmg(root,'Strata',output)
                self.assertEqual(create.call_count,5)
                self.assertEqual([c.args[0] for c in sleep.call_args_list],[5,10,20,40])
                verify.assert_not_called()
            self.assertFalse(output.exists())

    def test_dmg_permanent_error_not_retried(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); output=root/'Strata.dmg'
            failure=subprocess.CompletedProcess(['hdiutil'],1,stdout='Permission denied')
            with patch.object(build_native.subprocess,'run',return_value=failure) as create, patch.object(build_native.time,'sleep') as sleep:
                with self.assertRaises(subprocess.CalledProcessError):
                    build_native.create_dmg(root,'Strata',output)
                create.assert_called_once()
                sleep.assert_not_called()
            self.assertFalse(output.exists())

    def test_dmg_failed_verification_not_published(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); output=root/'Strata.dmg'
            def create(command, **kwargs):
                Path(command[-1]).write_bytes(b'invalid')
                return subprocess.CompletedProcess(command,0,stdout='created')
            with patch.object(build_native.subprocess,'run',side_effect=create), patch.object(build_native,'run',side_effect=subprocess.CalledProcessError(1,['hdiutil','verify'])):
                with self.assertRaises(subprocess.CalledProcessError):
                    build_native.create_dmg(root,'Strata',output)
            self.assertFalse(output.exists())
