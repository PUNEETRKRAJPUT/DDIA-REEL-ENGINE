# DDIA ReelEngine

Local-first educational video production engine for working backend engineers (SDE-1 and SDE-2), especially in India.

## Goal

Produce original, technically accurate short lessons about data-intensive systems. Use Designing Data-Intensive Applications as a learning reference, alongside primary technical documentation and runnable experiments. Do not reproduce the book or promise that watching reels is equivalent to reading it.

## Product decisions

- Test conversational English and Hinglish.
- Prefer a natural Indian English male narrator, subject to voice licensing and quality tests.
- Clean, minimal technical diagrams; motion supports the explanation, not decoration.
- Adapt duration to the concept (60–180 seconds or split into episodes).
- Vertical video target: 1080 × 1920, 30 FPS.
- Local rendering; manual approval and Instagram upload.
- No extra paid subscriptions or cloud infrastructure in the initial phase.

## Development status

The local replication-lag pilot now supports a cached Kokoro neural voice, clearer state diagrams, scene crossfades, phrase-timed SRT, and a complete private draft package. It remains a hand-authored episode. Human listening and phone-screen review are required before publishing. No paid API or automatic posting is enabled.

## Run locally on macOS

Use Python 3.12 and FFmpeg. For the original placeholder voice, install eSpeak or eSpeak NG. The neural pilot needs neither eSpeak executable nor an API key.

```sh
brew install ffmpeg
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-voice.txt
mkdir -p ~/.cache/reelengine
curl -fL --retry 3 -o ~/.cache/reelengine/kokoro-v1.0.onnx https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/kokoro-v1.0.onnx
curl -fL --retry 3 -o ~/.cache/reelengine/voices-v1.0.bin https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/voices-v1.0.bin
shasum -a 256 ~/.cache/reelengine/kokoro-v1.0.onnx ~/.cache/reelengine/voices-v1.0.bin
.venv/bin/python -m unittest -v
.venv/bin/python pilot.py --provider kokoro --output drafts/replication-lag-pilot.mp4
.venv/bin/python qa.py drafts/replication-lag-pilot.mp4
```

The renderer writes the MP4 plus `.srt`, `.thumbnail.png`, `.caption.txt`, `.sources.txt`, `.objectives.json`, `.qa.json`, `.cost.json` and `.report.json` sidecars in `drafts/`. All generated files and the model cache stay out of Git. Use `--voice-id`, `--speed`, `--pause-seconds`, `--cache-dir` and `--pronunciations path/to/map.json` for voice control. The pronunciation map is a JSON object such as `{"Kafka":"KAHF kah"}` and affects only speech. `--provider espeak` preserves the original renderer path; `--audio-dir` accepts external phrase WAVs.

Expected SHA-256 for the v1.1 release assets: model `beb0d1848dee9a49da392cc3df26958d46cfa35d321edf434f52949153f0df3a`; voices `bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d`.

See [HANDOFF.md](HANDOFF.md) for measured results and [QUALITY.md](QUALITY.md) for release gates.

## Public repository boundaries

Only original source code, original examples and public reference links belong here. Keep the reference EPUB/PDF, extracted text, keys, private notes, audio caches and generated draft videos outside version control. Never commit a real API key. No automatic posting.

Independent educational project; not affiliated with the book's authors or publisher.
