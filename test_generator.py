"""Run without opening an audio device with python -m unittest."""

import unittest

import numpy as np
import sounddevice as sd

from generator import PRESETS, Engine, wave


class StereoTests(unittest.TestCase):
    def setUp(self):
        self.engine = Engine()
        self.engine.config = ((1000, 0.1, 0, 0), (500, 0.2, 0, 0))

    def render(self, n=1024):
        out = np.empty((n, 2), dtype=np.float32)
        self.engine.callback(out, n, None, False)
        return out

    def test_frequency_level_and_continuity(self):
        data = np.vstack([self.render() for _ in range(3)])
        for i, (hz, level, _, _) in enumerate(self.engine.config):
            reference = level * np.sin(2 * np.pi * hz * np.arange(len(data)) / 48000)
            np.testing.assert_allclose(data[240:, i], reference[240:], atol=1e-6)

    def test_quadrature(self):
        x, y, p = PRESETS["XY Circle"]
        self.engine.config = ((x, 0.5, 0, 0), (y, 0.5, p, 0))
        data = self.render()[240:]
        np.testing.assert_allclose((data**2).sum(axis=1), 0.25, atol=1e-6)

    def test_waveforms(self):
        for i in range(4):
            self.assertLessEqual(np.abs(wave(np.linspace(-2, 3, 2001), i)).max(), 1)

    def test_mute_and_stop(self):
        self.render()
        self.engine.config = ((1000, 0, 0, 0), (500, 0.2, 0, 0))
        self.assertTrue(np.all(self.render()[240:, 0] == 0))
        self.engine.mute = True
        out = np.empty((1024, 2))
        with self.assertRaises(sd.CallbackStop):
            self.engine.callback(out, len(out), None, False)
        self.assertTrue(np.all(out[240:] == 0))

    def test_retuning_one_channel_preserves_the_other(self):
        self.render()
        self.engine.config = ((500, 0.1, 90, 0), (500, 0.2, 0, 0))
        data = self.render(512)
        angle = 2 * np.pi * 500 * np.arange(1024, 1536) / 48000
        np.testing.assert_allclose(data[:, 1], 0.2 * np.sin(angle), atol=1e-6)
        np.testing.assert_allclose(data[240:, 0], 0.1 * np.cos(angle[240:]), atol=1e-6)
