# Beyond / CRUD visual system

ReelEngine makes short technical lessons for working Indian backend developers. The creative target is roughly 70% immersive visualization, 20% diagram clarity and 10% editorial energy. 3Blue1Brown, ByteByteGo and Fireship are creative references for those qualities. The Beyond / CRUD layouts, illustrations, marks and motion are original.

## Composition

`design-system.json` owns the portrait palette, type roles, safe regions and motion timing. The foundation is midnight navy over charcoal. Cards sit on a muted blue surface. Cyan marks requests and information, mint marks successful results, amber marks waiting, rose marks failure and violet marks code or caption emphasis. Plain-language state labels and broken paths preserve meaning without color.

Use Inter ExtraBold for headings, Inter Medium for supporting text, Inter SemiBold for captions and JetBrains Mono for code. The bundled font files include SIL Open Font License 1.1 notices. The renderer keeps primary content inside the configured stage and subtitle regions at 1080 × 1920. [Inter](https://rsms.me/inter/) · [JetBrains Mono](https://www.jetbrains.com/lp/mono/)

The cover places the series mark and episode number above one curiosity-driven title. A technical illustration from the episode fills the lower panel. The title and panel fit within a centered thumbnail crop. Reuse the local template for the series. Evaluate any photographic treatment across the collection before adopting it.

## Motion and editing

Open on the production contradiction. Introduce entities in the order the explanation needs them and show a corrected execution before the trade-offs and quiz. Keep labels readable throughout transitions. Give the audience thinking time before the reveal.

- A beat can request `focus` for a short stage push-in. Related scenes use short stage-only dissolves. A code beat dissolves into a following flow over 0.24 seconds. Titles and captions cut on the frame clock.
- Flow components support progressive node reveal, curved directional tracks, active-entity emphasis, event timeline marks, arrival pulses and a short reveal on changed numeric values. A waiting request stops short of its destination, and consecutive waits on different routes can remain visible together. Show lock release as a separate `released` event when it changes the visible state. A request resuming on the same route moves from the stopped position under an execution label. Apply state changes on event completion.
- Use `cue` on every event in a speech-anchored beat. Zero-based cue indices select recognized narration intervals. Each event's `start` and `end` fractions then apply within that cue. Legacy unanchored events use whole-beat timing.
- The `code` component displays inert source text. Per-cue `highlights` map narration cues to zero-based line numbers. Keep code short enough to read on a phone.
- Use optional beat `emphasis` for a few spoken terms. Burned captions and the SRT share the same audio-derived frame boundaries. The progress rail stays below the subtitles.
- The quiz prediction beat hides the scene takeaway until the answer appears.

## Narration and export

`production-voice.json` sets Kokoro Heart at 0.98× with a 0.16-second beat gap and pronunciation overrides. Author deliberate holds for a diagram state or quiz. Match the calm engineering delivery of the approved audition. The production mix is narration only. Let topic complexity determine the runtime within the media gate.

Render locally with Pillow, Kokoro, whisper.cpp and FFmpeg. Deliver 1080 × 1920 H.264/AAC at 30 fps with a matching SRT, cover, caption, sources and reports. Automated media checks, independently sourced technical review, sampled motion assessment and listening or phone review measure different aspects of quality. Record each result against the exact package and keep publishing manual.
