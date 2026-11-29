# ReelEngine Studio

Studio runs on the same machine as the ReelEngine checkout. The browser can browse the curriculum, play and download packages, inspect their production evidence, and queue one local batch at a time. Each page reads the corresponding ReelEngine data from disk.

## Launch

From the repository root, install these dependencies into the existing ReelEngine Python environment once.

```sh
python -m pip install -r requirements-studio.txt
```

Start Studio on [127.0.0.1:8765](http://127.0.0.1:8765/) with:

```sh
python -m studio
```

If ReelEngine uses the existing Kokoro virtual environment on this Mac, use `"$HOME/.cache/reelengine/tts-venv/bin/python" -m studio`. On a new machine, follow the root README to install the engine, FFmpeg, whisper.cpp, and the Kokoro and Whisper files. Studio supports a different loopback port with `--port`. Use Ctrl+C to stop a foreground launch.

## Workflow

- **Curriculum** shows the current sprint and all 14 proposed modules. The progress counts represent lessons in the roadmap. The module objectives and prerequisites come from `curriculum/README.md`.
- **Library** opens the current verified variant by default. The version filter shows older and obsolete variants. Studio checks passing media reports, artifact hashes and the exact spec digest. Historical packages can still be played when the original storyboard revision is unavailable.
- **Episode workspace** shows the narration, storyboard, quiz, references, costs, and QA for the selected rendition. The player has native fullscreen, English subtitle and seek controls. MP4, cover and SRT downloads use dedicated asset routes.
- **Production** accepts tracked production specs for local validation and rendering. Select several episodes for a batch. The worker calls the existing `reel.py` entry point and saves new packages in `drafts/studio-production`. Queue history and bounded sanitized logs stay in `drafts/studio-runtime`. Cancelling a job stops its local process group. Studio marks jobs interrupted by a restart as failed, so the creator can decide whether to queue them again.
- **Review & publishing** asks for technical and playback notes before recording review. Approval and a manually published HTTPS URL follow in order. Each variant keeps its existing `curriculum-reviews.json` alongside the output packages. Studio writes these records through the shared milestone code. A changed package needs a fresh review. Offline source reviews and automated media checks are shown as evidence alongside the publication milestones.
- **API usage** reads `private/ledger.sqlite` in read-only mode. It shows settled and unresolved spend, recorded token counts and the remaining local pilot allowance. The settled figure is based on the verified token and media rates in the ledger. It is not a provider invoice or credit balance.

Studio binds to IPv4 loopback. Only the configured localhost Host values and same-origin JSON writes with the Studio intent header are accepted. The browser supplies episode IDs and validated actions. The server resolves known paths and calls fixed engine commands with a scrubbed environment. Studio has no API activation, Keychain access, or publishing controls that contact an external platform.

## Tests and design

```sh
python -m unittest discover
python reel.py --all --validate
```

The Studio tests use a temporary workspace to exercise host and origin checks, asset allowlists and byte ranges, the read-only ledger, queue cancellation and the package-digest review cycle. [PRODUCT.md](../PRODUCT.md) and [DESIGN.md](../DESIGN.md) are the Impeccable design context. [AUDIT.md](AUDIT.md) records the design verification.
