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

The existing offline proof of concept produces a narrated replication-lag reel. Rich animation components, neural voice, precise subtitles, evidence-backed review, curriculum tracking, and budget controls are not yet production-ready. Do not enable bulk or API production until those are validated.

## Milestones

1. Import and reproduce the offline starter.
2. Build a polished, zero-API-cost pilot with original animated diagrams.
3. Compare licensed local neural voices and verify subtitle alignment.
4. Add curriculum prerequisites, sources, technical review and approval state.
5. Implement opt-in API access with a durable spending ledger, cost ceilings, caching and bounded retries. Pilot budget: at most $5 total, subject to explicit approval and actual available grant.
6. Validate five pilot videos with working engineers before batch production.

## Public repository boundaries

Only original source code, original examples and public reference links belong here. Keep the reference EPUB/PDF, extracted text, keys, private notes, audio caches and generated draft videos outside version control. Never commit a real API key. No automatic posting.

## Running on the creator's computer

The intended workflow is to clone this repository, install the documented local dependencies, render a draft and review the MP4. Installation instructions will be updated as the engine is imported. The creator's local SSH configuration is not required for the connected GitHub integration.

Independent educational project; not affiliated with the book's authors or publisher.
