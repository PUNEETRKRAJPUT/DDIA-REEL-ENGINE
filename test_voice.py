import tempfile
import unittest
import wave
from pathlib import Path

from voice import KokoroVoice, load_pronunciations


class FakeEngine:
    def __init__(self):
        self.calls = []

    def create(self, text, **options):
        self.calls.append((text, options))
        return [0.0] * 2400, 24000


class FakeSoundFile:
    @staticmethod
    def write(path, samples, rate):
        with wave.open(str(path), "wb") as file:
            file.setparams((1, 2, rate, 0, "NONE", "not compressed"))
            file.writeframes(b"\0\0" * len(samples))


class VoiceTests(unittest.TestCase):
    def test_cache_reuse_and_input_invalidation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            model, voices = root / "model.onnx", root / "voices.bin"
            model.write_bytes(b"model")
            voices.write_bytes(b"voices")
            engine = FakeEngine()

            def speaker(speed=1.07, pronunciations=None):
                result = KokoroVoice(model, voices, speed=speed, cache_dir=root / "cache",
                                     pronunciations=pronunciations)
                result._engine = engine
                result._soundfile = FakeSoundFile
                return result

            first = speaker(pronunciations={"Kafka": "KAHF kah"})
            path = first.synthesize("Kafka is behind", root / "unused.wav")
            self.assertTrue(path.is_file())
            self.assertEqual(first.synthesize("Kafka is behind", root / "unused.wav"), path)
            self.assertEqual(len(engine.calls), 1)
            self.assertEqual(engine.calls[0][0], "KAHF kah is behind")
            self.assertNotEqual(speaker(speed=1.12).synthesize("Kafka is behind", root / "unused.wav"), path)
            self.assertEqual(len(engine.calls), 2)
            model.write_bytes(b"changed model")
            self.assertNotEqual(speaker(pronunciations={"Kafka": "KAHF kah"}).synthesize("Kafka is behind", root / "unused.wav"), path)
            self.assertEqual(len(engine.calls), 3)

    def test_pronunciation_file_is_data_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pronunciations.json"
            path.write_text('{"Kafka": "KAHF kah"}', encoding="utf-8")
            self.assertEqual(load_pronunciations(path), {"Kafka": "KAHF kah"})
            path.write_text('["code"]', encoding="utf-8")
            with self.assertRaises(ValueError):
                load_pronunciations(path)
