# ReelEngine project instructions

- Build original, technically accurate reels for working Indian backend engineers. Use the shared declarative engine for new lessons and keep the legacy pilot available.
- Use the [Beyond / CRUD design system](DESIGN_SYSTEM.md) and the permanent Kokoro Heart profile in `production-voice.json`. Keep technical motion tied to narration and state changes. Validate a full pilot before rolling a visual redesign out to the curriculum.
- Spend $0 during local development. Do not make OpenAI or other paid API calls. A future paid integration requires explicit activation, verified prices and credits, and the existing budget gates.
- Keep the book, extracted book text, credentials, model weights, private notes, audio caches, and generated production files out of Git. Put local outputs in `drafts/` and model files in `~/.cache/reelengine/`.
- Never reproduce protected passages or illustrations. Use original explanations and cite public primary technical documentation for claims.
- Preserve the Python renderer while evaluating improvements. Do not execute arbitrary code from an episode specification.
- Run the software tests and media audit after relevant changes. Automated media checks are necessary but do not certify narration naturalness, motion quality, or educational value.
- Instagram publishing is manual. Do not enable unattended paid batch production.
- Keep README.md, QUALITY.md, HANDOFF.md, ARCHITECTURE.md, and DESIGN_SYSTEM.md current. Record measured results and remaining limits honestly.
