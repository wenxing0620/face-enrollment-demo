from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

import numpy as np

from app import Pipeline
from controls import Session
from face_store import DIM, SAMPLES, Gallery


class KeyboardTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "test.npz"
        self.ui = Session(Gallery(self.path))
        self.vector = np.ones(DIM, dtype=np.float32)

    def press(self, text):
        for ch in text:
            self.ui.key(ord(ch), self.vector)

    def test_no_face_and_group(self):
        pipeline = Pipeline.__new__(Pipeline)
        pipeline.detector = Mock()
        pipeline.recognizer = Mock()
        frame = np.zeros((240, 320, 3), dtype=np.uint8)
        self.press("ea01\r")
        for faces in (None, np.empty((0, 15)), np.zeros((2, 15))):
            pipeline.detector.detect.return_value = (1, faces)
            _, feature, message = pipeline.analyze(frame)
            self.assertTrue(message)
            self.ui.key(32, feature)
        pipeline.recognizer.alignCrop.assert_not_called()
        self.assertEqual(self.ui.samples, [])
        self.assertFalse(self.path.exists())

    def test_keys_and_restart(self):
        self.press("ea01\r" + " " * (SAMPLES - 1))
        self.assertFalse(self.path.exists())
        self.press("\x1b")
        self.assertFalse(self.ui.samples)
        self.press("ea01\r" + " " * SAMPLES)
        self.assertFalse(self.ui.key(ord("q"), None))
        self.ui = Session(Gallery(self.path))
        self.assertEqual(self.ui.gallery.match(self.vector, .5)[0], "A01")
        self.press("da01\r\x1b")
        self.assertTrue(self.path.exists())
        self.press("da01\ry")
        self.assertFalse(self.path.exists())
