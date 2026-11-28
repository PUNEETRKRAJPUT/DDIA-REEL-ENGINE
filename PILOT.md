# Offline pilot (v0.2)

Original lesson for working backend engineers: a successfully updated delivery address is followed by a stale replica read. The source reference is DDIA second edition, Chapter 6, specifically asynchronous replication, replication lag, and reading your own writes. See also https://www.postgresql.org/docs/current/warm-standby.html. The lesson assumes an asynchronous single-primary topology and no concurrent address changes or failover. The position 42 marker is illustrative, not an actual PostgreSQL LSN.

## Install on macOS

    brew install ffmpeg espeak
    python3 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt
    python -m unittest -v
    python pilot.py --output drafts/replication-lag.mp4

On Debian/Ubuntu use ffmpeg and espeak-ng from the OS package manager. Use Python 3.10+ and Pillow 10.4+. No key, network call, API subscription, or posting is required at runtime.

To use a different offline speech engine, generate the 14 narration phrases from LESSON in pilot.py as WAVs named 01-01.wav through 07-02.wav and pass --audio-dir audio. Voice licensing and pronunciation need review.

## Scope

Native 1080x1920, 30 fps, programmatic cards, moving request markers, state-based diagrams, phrase-timed subtitles and loudness normalization. Draft only. The code currently renders one hand-authored lesson; it is not a general automated curriculum generator. No neural model is bundled. eSpeak is a functional placeholder, not the target narrator. No API calls are implemented in this pilot; do not add them until a budget ledger and approval gates exist. Manual review and posting only.

Original source only. Never commit the EPUB, its extracted text, API credentials, voice model weights, or private production drafts.
