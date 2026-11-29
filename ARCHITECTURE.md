# Architecture and decisions

## Episode data and rendering

The shared entry point is `reel.py`. It runs the JSON Schema and semantic checks in `episode.py`, then checks text fit at each initial, in-flight and completed visual state. References link scenes to claims and claims to sources. These checks reject unknown properties, duplicate JSON keys, invalid node references, overlapping events, and an inconsistent quiz answer. Episode files provide text, cards and ordered state transitions as data.

`canvas.py` holds the Pillow drawing primitives and portrait dimensions extracted from the legacy pilot. `motion.py` composes a shared stage with state cards, animated message routes, dropped messages, and quiz choices. A packet arrival changes its destination state. A lost response stops visibly short of the caller. Scene changes use a clean cut and a short marker sweep, so adjacent captions never overlap visually. The quiz holds its answer until the prediction beat has passed. Both episodes go through the same entry point and component set. Scene layouts have fixed node slots and text regions to make rendering predictable.

Message routes use rounded bends and separate ports for requests and replies. The arrowhead follows the route tangent, an arrival pulse marks delivery, and a dashed remainder marks the part of a lost reply's route it never reached. An event can use a short in-transit label before revealing its outcome. The visual hierarchy takes inspiration from the route tracing and Signal Flow preset in [Archify](https://github.com/tt-a1i/archify). ReelEngine draws these components locally with Pillow.

## Narration and subtitles

The renderer reuses the local, cached Kokoro provider in `voice.py`. Each beat becomes one 24 kHz mono clip to preserve phrasing. It concatenates those clips and authored pauses on the frame clock. FFmpeg normalizes and encodes the narration first. Local Whisper transcribes the decoded AAC track, and the video mux reuses those same AAC packets. `alignment.py` matches recognized words to the authored cues and gets each internal cue boundary from its token offset or from interpolation between nearby matching words. The pipeline fails if speech matches are too sparse or a boundary is out of order. The authored script supplies the displayed text. Burned captions and the SRT use one frame timeline.

Kokoro model weights are [Apache 2.0](https://huggingface.co/hexgrad/Kokoro-82M) and the [ONNX wrapper](https://github.com/thewh1teagle/kokoro-onnx) is MIT. The current voice is `am_michael`. See the prior pilot history in QUALITY.md for the voice comparison.

## Export and budget

FFmpeg encodes H.264 and muxes the normalized AAC track. `qa.py` checks the final video and SRT for format, duration, decoding, continuity, caption reading speed and loudness. The renderer stages the package under the chosen output directory and moves its contents into place after the media gate passes. Reports record subtitle matching and separately track publication review.

The same CLI accepts one spec, a list of specs or `--all`. Batch production shares the local narration provider and processes episodes in number order. Passing media reports carry the spec digest and hashes of the exported files. `curriculum_progress.py` compares that evidence against the roadmap and ties each manual milestone to the package reviewed.

## Authoring

`author.py` selects a curriculum objective, loads pinned evidence and validates a generated episode. The advisory verifier returns claim-by-claim evidence. A separate, digest-bound reviewer record covers each claim and the complete example, motion and quiz before the authoring command can invoke the renderer. Fixture runs simulate that reviewer step separately and always produce a draft.

`authoring_api.py` keeps API calls outside the renderer. It requires explicit live activation, verified model limits and current pricing. A configured project ID scopes requests and cache entries. On macOS, the authoring command retrieves its credential from Keychain after the activation and configuration checks. The persistent SQLite ledger atomically reserves the conservative cost bound, settles trusted usage and caches the response. Retries are bounded and limited to failures before dispatch. An unresolved reservation blocks subsequent paid requests. The renderer and speech recognition still run locally.
