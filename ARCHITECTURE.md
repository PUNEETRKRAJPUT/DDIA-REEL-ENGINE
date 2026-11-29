# Architecture and decisions

## Episode data and rendering

The shared entry point is `reel.py`. It runs the JSON Schema and semantic checks in `episode.py`, then checks text fit at each initial, in-flight and completed visual state. References link scenes to claims and claims to sources. These checks reject unknown properties, duplicate JSON keys, invalid node references, overlapping events, and an inconsistent quiz answer. Episode files provide text, cards and ordered state transitions as data.

`canvas.py` holds the production Pillow drawing primitives and portrait dimensions. `design-system.json` and `design.py` supply the hybrid palette, bundled typography and composition settings. `motion.py` composes covers, progressively revealed flow diagrams, state cards, synchronized code highlights and quiz choices. Flow events preserve separate phases for waiting, releasing a lock, and executing a resumed request. Related scenes and SQL-to-flow cuts can dissolve within the stage while the titles and subtitles cut. A short controlled push-in focuses selected beats. Fixed node slots and text regions keep layouts predictable. See [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md).

Message routes use rounded bends, directional markers and separate ports for requests and replies. The arrowhead follows the route tangent, a pulse marks arrival, and a dashed remainder shows where a lost reply was headed. Completed events apply state updates, including an arrival animation for changed numeric values. An event can report a status such as waiting or committed. Optional cue anchors bind the route timeline to aligned caption frames. Events authored before cue anchors still use whole-beat fractions. Code highlights also follow the cue index. ReelEngine draws these components locally with Pillow.

## Narration and subtitles

The renderer reuses the local, cached Kokoro provider in `voice.py`. Each beat becomes one 24 kHz mono clip to preserve phrasing. It concatenates those clips and authored pauses on the frame clock. FFmpeg normalizes and encodes the narration first. Local Whisper transcribes the decoded AAC track, and the video mux reuses those same AAC packets. `alignment.py` matches recognized words to the authored cues and gets each internal cue boundary from its token offset or from interpolation between nearby matching words. The pipeline fails if speech matches are too sparse or a boundary is out of order. The authored script supplies the displayed text. Burned captions and the SRT use one frame timeline.

The default production narrator is Kokoro Heart at 0.98×, with a 0.16-second beat gap and the pronunciations in `production-voice.json`. CLI overrides are available for deliberate auditions. The episode data adds holds for state readability and prediction. Kokoro model weights use [Apache 2.0](https://huggingface.co/hexgrad/Kokoro-82M) and the [ONNX wrapper](https://github.com/thewh1teagle/kokoro-onnx) is MIT.

## Export and budget

FFmpeg encodes H.264 and muxes the normalized AAC track. `qa.py` checks the final video and SRT for format, duration, decoding, continuity, caption reading speed and loudness. The renderer stages the package under the chosen output directory and moves its contents into place after the media gate passes. Reports record subtitle matching and separately track publication review.

The same CLI accepts one spec, a list of specs or `--all`. Batch production shares the local narration provider and processes episodes in number order. Passing media reports carry the spec digest and hashes of the exported files. `curriculum_progress.py` compares that evidence against the roadmap and ties each manual milestone to the package reviewed.

## Authoring

`author.py` selects a curriculum objective and loads pinned evidence. The structured path in `authoring_v2.py` separates learner-facing script, renderer-neutral storyboard instructions and advisory technical verification. A local compiler checks original narration, pinned claim excerpts and preconditions for event updates, then constructs the renderer's existing episode JSON and paired quiz. A separate, digest-bound reviewer record covers each claim and the complete example, motion and quiz before rendering. Fixture responses exercise the same gates with separate, source-reviewed records for the three transaction lessons.

`authoring_api.py` keeps API calls outside the renderer. It requires explicit live activation, verified model limits and current pricing. A configured project ID scopes requests and cache entries. On macOS, the authoring command retrieves its credential from Keychain after activation and configuration checks. The SQLite ledger atomically reserves the conservative cost bound, settles trusted usage and caches the response. The bounded transaction series restricts each approved stage to one dispatch and pins its request digest. Other live requests only retry failures before dispatch. An unresolved reservation blocks subsequent paid requests. The renderer and speech recognition run locally.
