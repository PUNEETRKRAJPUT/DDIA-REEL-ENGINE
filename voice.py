"""Local, replaceable narration providers. No network or paid API calls."""

import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path


class VoiceError(RuntimeError):
    pass


def load_pronunciations(path):
    if path is None:
        return {}
    return checked_pronunciations(json.loads(Path(path).read_text(encoding="utf-8")))


def checked_pronunciations(data):
    if not isinstance(data, dict) or any(
        not isinstance(k, str) or not k or not isinstance(v, str) or not v
        for k, v in data.items()
    ):
        raise ValueError("Pronunciations must be a JSON object of nonempty strings")
    return data


def spoken_text(text, pronunciations):
    # Literal replacements are deliberately data only, never executable code.
    for original, replacement in pronunciations.items():
        text = text.replace(original, replacement)
    return text


class EspeakVoice:
    def __init__(self, executable, voice="en-us", speed=155):
        self.executable, self.voice, self.speed = executable, voice, speed

    def synthesize(self, text, destination):
        subprocess.run(
            [self.executable, "-v", self.voice, "-s", str(self.speed), "-w", str(destination), text],
            check=True, stdout=subprocess.DEVNULL,
        )
        return Path(destination)


class DirectoryVoice:
    def __init__(self, directory):
        self.directory = Path(directory)

    def synthesize(self, text, destination, key):
        source = self.directory / f"{key}.wav"
        if not source.is_file():
            raise VoiceError(f"Missing narration phrase: {source}")
        return source


class KokoroVoice:
    def __init__(self, model, voices, *, voice_id="am_michael", speed=1.07,
                 cache_dir=None, pronunciations=None):
        if not 0.8 <= speed <= 1.3:
            raise ValueError("Kokoro speed must be between 0.8 and 1.3")
        self.model = Path(model).expanduser().resolve()
        self.voices = Path(voices).expanduser().resolve()
        for path in (self.model, self.voices):
            if not path.is_file():
                raise VoiceError(f"Local voice file missing: {path}")
        self.voice_id, self.speed = voice_id, speed
        self.pronunciations = pronunciations or {}
        self.cache_dir = Path(cache_dir or Path.home() / ".cache/reelengine/audio").expanduser()
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self._engine = None
        # Model identity prevents a cache hit after a model or voice bundle changes.
        self._model_identity = [self._identity(p) for p in (self.model, self.voices)]

    @staticmethod
    def _identity(path):
        stat = path.stat()
        return [str(path), stat.st_size, stat.st_mtime_ns]

    def _cache_key(self, text):
        payload = ["kokoro-onnx-v1", self._model_identity, self.voice_id, self.speed,
                   spoken_text(text, self.pronunciations)]
        return hashlib.sha256(json.dumps(payload, ensure_ascii=False).encode()).hexdigest()

    def synthesize(self, text, destination):
        cache = self.cache_dir / (self._cache_key(text) + ".wav")
        if cache.is_file() and cache.stat().st_size > 44:
            return cache
        if self._engine is None:
            try:
                from kokoro_onnx import Kokoro
                import soundfile as sf
            except ImportError as exc:
                raise VoiceError("Install requirements-voice.txt in the project environment") from exc
            self._engine = Kokoro(str(self.model), str(self.voices))
            self._soundfile = sf
            if self.voice_id not in self._engine.get_voices():
                raise VoiceError(f"Unknown Kokoro voice: {self.voice_id}")
        lang = "en-gb" if self.voice_id.startswith("bm_") else "en-us"
        samples, sample_rate = self._engine.create(
            spoken_text(text, self.pronunciations), voice=self.voice_id,
            speed=self.speed, lang=lang,
        )
        if not len(samples) or sample_rate <= 0:
            raise VoiceError("Kokoro returned empty audio")
        with tempfile.NamedTemporaryFile(dir=self.cache_dir, suffix=".wav", delete=False) as tmp:
            tmp_path = Path(tmp.name)
        try:
            self._soundfile.write(tmp_path, samples, sample_rate)
            os.replace(tmp_path, cache)
        finally:
            tmp_path.unlink(missing_ok=True)
        return cache
