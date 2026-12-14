from pathlib import Path
import os
import tempfile
import unittest

import numpy as np

from face_store import DIM, SAMPLES, Gallery


class GalleryTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / 'local' / 'test.npz'
        self.g = Gallery(self.path)
        self.a, self.b, self.c = np.eye(DIM, dtype=np.float32)[:3]
        self.samples = [self.a + i * .02 * self.b for i in range(SAMPLES)]

    def test_demo(self):
        self.assertEqual(self.g.match(self.a, .5), (None, None))
        self.g.enroll("A01", self.samples)
        reopened = Gallery(self.path)
        self.assertEqual(reopened.match(self.a + .1 * self.c, .5)[0], "A01")
        self.assertIsNone(reopened.match(self.b, .5)[0])
        if os.name == "posix":
            self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)
        reopened.delete("A01")
        self.assertFalse(self.path.exists())
        self.assertEqual(Gallery(self.path).match(self.a, .5), (None, None))

    def test_threshold_and_ranking(self):
        self.g.enroll("A", [self.a] * SAMPLES)
        self.g.enroll("B", [self.b] * SAMPLES)
        query = 3 * self.b + 4 * self.c
        label, score = self.g.match(query, .55)
        self.assertEqual(label, "B")
        self.assertAlmostEqual(score, .6)
        self.assertIsNone(self.g.match(query, .65)[0])
        self.assertIsNone(self.g.match(self.a + self.b, .5)[0])
        self.g.delete("B")
        self.assertEqual(Gallery(self.path).match(self.a, 1)[0], "A")

    def test_invalid(self):
        for sample in [self.a[:3], self.a * 0, self.a * np.nan]:
            with self.assertRaises(ValueError):
                self.g.enroll("A", [sample] * SAMPLES)
        with self.assertRaises(ValueError):
            self.g.enroll("A", self.samples[:-1])
        self.assertFalse(self.path.exists())
        self.g.enroll("A", self.samples)
        with self.assertRaises(ValueError):
            self.g.enroll("A", [self.b] * SAMPLES)
        self.assertEqual(Gallery(self.path).match(self.a, .5)[0], "A")
