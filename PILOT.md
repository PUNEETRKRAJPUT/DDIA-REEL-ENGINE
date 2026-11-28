# Offline pilot

Original lesson for working backend engineers: a successfully updated delivery address is followed by a stale replica read. The source reference is DDIA second edition, Chapter 6, specifically asynchronous replication, replication lag, and reading your own writes. See also https://www.postgresql.org/docs/current/warm-standby.html. The lesson assumes an asynchronous single-primary topology and no concurrent address changes or failover. The position 42 marker is illustrative, not an actual PostgreSQL LSN.

## Run

See README.md for the neural voice setup. The original eSpeak path remains available with `--provider espeak`; an external voice can provide 14 WAVs named `01-01.wav` through `07-02.wav` through `--audio-dir`. No API call or posting occurs at runtime.

## Scope

Native 1080x1920, 30 fps, programmatic cards, moving request markers, state-based diagrams, phrase-timed subtitles and loudness normalization. Draft only. The code renders one hand-authored lesson; it is not a general automated curriculum generator. The neural model is downloaded separately and cached outside Git. Manual review and posting only.

Original source only. Never commit the EPUB, its extracted text, API credentials, voice model weights, or private production drafts.
