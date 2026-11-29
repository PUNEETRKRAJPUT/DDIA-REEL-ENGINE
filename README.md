# DDIA ReelEngine

Local video production for backend engineers, especially in India. The lessons use original scenarios inspired by *Designing Data-Intensive Applications* and cite public technical references.

## Open ReelEngine Studio

With the existing engine environment active, install Studio's Python dependencies once and launch it with one command.

```sh
python -m pip install -r requirements-studio.txt
python -m studio
```

Open [ReelEngine Studio on localhost](http://127.0.0.1:8765/). See [Studio setup and operations](studio/README.md) for the existing Kokoro environment, renderer controls, version selection, and review behavior.

## Render an episode

Use Python 3.12, FFmpeg, whisper.cpp, and the local Kokoro and Whisper model files. If you already have the narration environment and models, install only `jsonschema==4.26.0` in that environment.

For a new Mac setup, run these commands once:

```sh
brew install ffmpeg whisper.cpp
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-engine.txt
mkdir -p ~/.cache/reelengine
curl -fL --retry 3 -o ~/.cache/reelengine/kokoro-v1.0.onnx https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/kokoro-v1.0.onnx
curl -fL --retry 3 -o ~/.cache/reelengine/voices-v1.0.bin https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/voices-v1.0.bin
curl -fL --retry 3 -o ~/.cache/reelengine/ggml-base.en.bin https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base.en.bin
```

Expected SHA-256 for the Kokoro v1.1 assets:

- Model `beb0d1848dee9a49da392cc3df26958d46cfa35d321edf434f52949153f0df3a`
- Voices `bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d`

Use your existing environment's Python in place of `.venv/bin/python` if applicable:

```sh
.venv/bin/python -m unittest -v
.venv/bin/python reel.py episodes/replication-lag.json --validate
.venv/bin/python reel.py episodes/replication-lag.json
.venv/bin/python reel.py episodes/payment-idempotency.json
```

`reel.py` also accepts multiple paths or discovers all episode specs. It runs in episode number order, reports failed inputs, and returns a nonzero exit code if any episode fails. All rendering and alignment run locally.

```sh
.venv/bin/python reel.py --all --validate
.venv/bin/python reel.py --all
.venv/bin/python reel.py episodes/lost-update.json episodes/message-redelivery.json
.venv/bin/python curriculum_progress.py
```

`--validate` checks schema, references and layout without loading audio models. Production uses Kokoro Heart at 0.98× from `production-voice.json`. Use `--model`, `--voices`, `--whisper-model`, `--voice-id`, `--speed` or `--pronunciations` for explicit local overrides. Pronunciation overrides change the spoken text only. `--output` changes the package directory. See [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md) for the shared cover, typography and motion rules.

Each render writes a package to `drafts/<episode-id>/`. It contains a 1080 × 1920 H.264/AAC MP4 at 30 FPS, a matching SRT, thumbnail, Instagram caption, sources and claims, learning objectives, quality report, and API cost report. The quality gate targets 60–180 seconds. Publishing is manual after listening and phone review.

## Author with AI

Run `python author.py plan` to find the next uncovered objective. [AUTHORING.md](AUTHORING.md) documents the separate generation, evidence review and render stages, including a full offline fixture and the gated pilot setup.

## Author an episode

Start from either JSON in `episodes/` and use the [version 1 schema](episodes/episode.schema.json). Set a unique lowercase ID, title, objectives, assumptions, sources and claims. Each scene has a title, takeaway and beats. A beat joins its authored caption cues into a single narrated clip. Keep the caption breaks short and natural.

- `cards` arranges two or three state or comparison cards.
- `flow` arranges nodes in fixed slots and animates events on separate request and reply paths. Event times are fractions of the narrated beat. The optional `pending` label describes the event in transit. Use `label` for its outcome. `updates` replaces node snapshots at arrival. A dropped event stops short and can update the caller to show a timeout.
- `quiz` pairs a prediction beat with a reveal containing the same prompt and choices, a zero-based answer and an explanation. Use `hold` for prediction time.

The runtime renders only the declared types and never executes spec content. `pilot.py` remains available for the legacy replication demo. Public Git files contain original materials and reference links. Keep the book, credentials, generated media, drafts and caches outside Git.

## Track curriculum progress

The [roadmap data](curriculum/roadmap.json) tracks planned lessons and matches each ID to a JSON spec in `episodes/`. The tracker verifies the current render package and reports progress using the same `--output` directory as the renderer. Review milestones are manual. Run `mark ID reviewed --note "…"` after playback and content review, then `mark ID approved --note "…"` after approval. Once the reel is manually posted, `mark ID published --note "…" --url "https://…"` records its public link.

See [HANDOFF.md](HANDOFF.md) for measured results, [QUALITY.md](QUALITY.md) for release gates, and [ARCHITECTURE.md](ARCHITECTURE.md) for renderer details. ReelEngine is independent of the book's authors and publisher.
