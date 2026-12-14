import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch, call

import cv2

import app
import face_store
import model_files


class PlatformTest(unittest.TestCase):
    def test_windows_camera_fallback(self):
        first, second = Mock(), Mock()
        first.grab.return_value = False
        with patch("app.sys.platform", "win32"), patch.object(
                cv2, "VideoCapture", side_effect=[first, second]) as create:
            self.assertIs(app.open_camera(2), second)
        self.assertEqual(create.call_args_list,
                         [call(2, cv2.CAP_DSHOW), call(2, cv2.CAP_MSMF)])
        first.release.assert_called_once()
        second.release.assert_not_called()

    def test_mac_camera(self):
        with patch("app.sys.platform", "darwin"), patch.object(cv2, "VideoCapture") as create:
            app.open_camera(1)
            create.assert_called_once_with(1, cv2.CAP_AVFOUNDATION)

    def test_relative_paths_and_legacy(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(Path, "home", return_value=Path(tmp)):
            legacy = Path(tmp) / "Library/Application Support/cnn-face-demo/sface-2021dec.npz"
            legacy.parent.mkdir(parents=True)
            legacy.touch()
            with patch("face_store.sys.platform", "darwin"):
                self.assertEqual(face_store.default_db(), legacy)
            with patch("face_store.sys.platform", "win32"):
                self.assertEqual(face_store.default_db(), app.ROOT / "data" / legacy.name)
            self.assertEqual(model_files.FOLDER, app.ROOT / "models")

    def test_reject_incomplete_model(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(model_files, "FOLDER", Path(tmp)), \
                patch.object(model_files, "urlopen", return_value=io.BytesIO(b"truncated")):
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                model_files.download()
            self.assertEqual(list(Path(tmp).iterdir()), [])

    @patch("model_files.sleep")
    def test_interrupted_download(self, _sleep):
        for status in (206, 200):
            with self.subTest(status=status), tempfile.TemporaryDirectory() as tmp:
                part = Path(tmp) / "model.part"
                first = io.BytesIO()
                first.read = Mock(side_effect=[b"abc", TimeoutError()])
                second = io.BytesIO(b"def" if status == 206 else b"abcdef")
                second.status = status
                second.getheader = Mock(return_value="bytes 3-5/6")
                with patch.object(model_files, "urlopen", side_effect=[first, second]) as fetch:
                    model_files.download_part("https://example.org/model", part)
                self.assertEqual(fetch.call_args.args[0].get_header("Range"), "bytes=3-")
                self.assertEqual(part.read_bytes(), b"abcdef")
