# Architecture and decisions

## Current local pipeline

`pilot.py` contains the original, hand-authored replication-lag script, explicit scene states, reusable Pillow drawing primitives, an animated event marker, phrase-timed subtitles, and the 1080 × 1920 H.264/AAC render. Read responses and replica catch-up reveal their new state only after the animated event arrives. Phrase boundaries use clean cuts because blending text-heavy states produced ghosted words in the rendered video. The old `--audio-dir` path remains available.

`voice.py` defines three replaceable local sources: eSpeak, a directory of externally produced WAVs, and Kokoro-82M through `kokoro-onnx`. Kokoro is selected explicitly with `--provider kokoro`. Its model and voice bundle live outside Git. Generated phrase WAVs are cached by spoken text, voice, speed, and model-file identity. A JSON pronunciation map changes the spoken input only; subtitles retain the original script. The provider performs no network request at runtime.

`qa.py` checks format, duration, decode, caption coverage and reading speed, and loudness. `pilot.py` writes a private package beside the MP4: SRT, thumbnail, Instagram caption, source links, learning objectives, quality report and $0 API cost report. The report deliberately leaves three qualitative review attestations false.

`budget.py` is an offline SQLite reservation ledger with $5 total and $1 per-reel pilot ceilings. It is not connected to a live API. Unknown outcomes remain charged. No key handling, request retry, pricing lookup, or paid batch execution exists yet.

## Voice choice

The target machine is an M2 MacBook Air with 16 GB RAM. Kokoro-82M via ONNX Runtime generated local male voice samples successfully. The provisional pilot uses `am_michael` because the model author rates it among the stronger English male presets; the Hindi male voices do not establish reliable Indian English pronunciation. Apple `Aman` was sampled but its output licensing for commercial publishing was not independently established. Perceptual voice quality and technical pronunciation still need listening review.

Kokoro model and voice weights: Apache 2.0, per the [official model card](https://huggingface.co/hexgrad/Kokoro-82M). The [kokoro-onnx wrapper](https://github.com/thewh1teagle/kokoro-onnx) is MIT. Keep license notices and model provenance if distributing a packaged runtime.

## Animation decision

The Pillow renderer stays in place for the pilot. It gives deterministic state diagrams and can render fully offline. We evaluated Remotion as a future alternative for richer reusable motion. Its [free license covers individuals and teams of up to three](https://www.remotion.dev/docs/license/faq), but [it is source-available under a proprietary license](https://www.remotion.dev/docs/terms). A second renderer would add setup and parity work before the pilot is creatively validated. Revisit after a phone-screen review of the current reel.

## Next architecture increment

Move `LESSON` into a validated, data-only episode schema with scene types and state transitions. Build one additional episode to prove reuse, then add source/claim review records and local subtitle alignment beyond phrase boundaries. Future API integration must default off, estimate and reserve worst-case spend before a request, cache by request identity, cap output tokens, bound retries, and require explicit activation. Do not execute generated Python or JavaScript from episode data.
