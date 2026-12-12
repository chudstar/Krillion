# Release acceptance — 2026-10-17

> Historical QA record: this document describes the earlier Cloudflare D1/R2 deployment tested on this date. The current code in this archive supersedes that runtime and persistence layer with Rust Functions on Vercel and Turso/libSQL. See the root [README](../README.md) for the current architecture and deployment instructions; the browser presentation and its gameplay interactions remain in the original JavaScript modules.

Live site: https://openkrillion.com

This release implements the home scene and complete classic seven-round flow. It includes three-second previews, 25-second server answer windows, rejection/correction, six rarity scores, depth animation, synthesized audio, surfacing, results, review, sharing, practice, settings, wardrobe, and a local logbook. No iframe is used.

## Verified

- Existing GitHub and Cloudflare accounts; domain active in the owner's Cloudflare zone.
- Dedicated remote D1, local SQLite D1 emulation, private R2 snapshots, and an allowlisted public R2 OG asset.
- Production reference snapshot for 2026-10-17, dive 94: seven prompts and 4,108 prepared answers. Changes upstream may change this count.
- Ten passing Node/SQLite integration checks, including expired server windows, ownership, duplicate scoring, pause, DST, reference validation, and docs/SEO invariants.
- Independent installation/build/test in the sanitized public checkout.
- Desktop 1440×1000 and mobile 390×844 browser flow. Seven-round production practice game completed with 505 points; 390×480 input dock remains within the viewport. Production pause/resume returns HTTP 200.
- All four public text documents return UTF-8 text for GET and HEAD; full text composes the other three. Five AI links have localized English/Chinese questions, matching canonical document references, and safe native-link attributes.
- Expandable guide: 1,982 English words. Full initial homepage HTML: 2,496 words, exact `krillion` token 112 times, 4.49% density under the build's declared tokenizer. No user-agent-dependent content.
- Canonical/title/description/keywords/H1, VideoGame schema, OG 1200×630, favicon, apple icon, robots and sitemap. `www` redirects to the apex with 301. Unknown paths and private snapshot media paths return 404.
- Plausible at analytics.howtosurvive.ai received a real pageview; GA4 and Clarity displayed a current visitor. Game event payloads exclude typed answers; Clarity input masking is enabled.
- Google domain ownership verified by DNS TXT. Sitemap status **Success**, three discovered pages.
- Bing site ownership verified by meta tag. Sitemap submitted; initial status **Processing**. Submission is not a guarantee of indexing or ranking.

## Deliberate boundaries

This is an independent implementation. Art and audio were recreated; they are not the original site's files. Pixel-perfect equivalence, original population statistics, complete historical question archives, themed packs, accounts, and paid features are not claimed. Runtime public reference data retains its original rights; MIT covers this implementation and its own procedural assets. If reference synchronization is unavailable for a new day, the sample bank is clearly labeled.

The original site-style footer remains available, with the additional AI documentation module in the expandable guide. Long explanatory content is user-accessible while the initial view remains the game.

## Fidelity follow-up

A second pass compared the homepage, all seven answer/descent/landing screens, timer warning, surfacing and results with the reference. Geometry, transitions, six tier effects, synthesized sound envelopes and mobile layouts were recalibrated. A shared seven-input sequence produced 295 on both sites. Full mobile flow also checks the third long question at a 390×480 viewport. Fifteen sound cues plus mute were rendered and checked for audible output, clipping, decay and double-pulse timing. Detailed before/after differences and explicit limits: [fidelity-audit.md](fidelity-audit.md).

## Art and audio refinement

The next pass redraws left-facing shrimp/fish and two other marine companions from reproducible original pixel geometry; recalibrates the boat profile/scale and three cached depth scenery layers; adds formation swimming, per-tier chip tilt, orbit dispersal and landed bubbles; and corrects linear audio attack and visibility handling. Desktop/mobile full flows, a gold-timing scenario, 22 art samples and 15 sound events pass. See [art-polish.md](art-polish.md) for concrete differences and limits.

## Question bank expansion — 2026-12-11

- Expanded the local playable bank to 1,004 prompts (seven original prompts plus 997 added categories).
- The newest batch contributes 616 distinct categories; all 997 added categories contain 20–35 accepted answer entries each.
- The bank contains 25,709 accepted answer entries. The game still serves seven rounds per dive and selects from the expanded bank dynamically.
- Added an idempotent `scripts/expand_question_bank.py` generator and wired it into `scripts/make_bank.py` so bank regeneration preserves the complete expanded catalogue.
- Updated README, Rust bank expectations, Node tests, and both bank/project audits for the expanded catalogue.
- Verified: `npm test` (6/6), `npm run check:bank`, `npm run check`, and Python syntax validation pass.
- Environment limitation: `npm run build` could not run because the `sharp` package is unavailable in this offline environment; `cargo test` could not run because Cargo/Rust are not installed here. These are unverified build steps, not passing checks.

## December 11, 2026 — massive unpredictability expansion

- Preserved the previous 1,004 prompts and added 11,758 derived spelling/letter/length/word-count challenge prompts for a total of 12,762 questions.
- The resulting bank contains 431,641 accepted answer entries. Every added prompt has 20–35 accepted answers; the newest layer has 24–35.
- Added `scripts/expand_unpredictable_bank.py` and `npm run bank:generate` for deterministic regeneration; the original 997 additions and the new generated layer are preserved in the generator chain.
- Daily samples remain date-stable across players, but now select from all 12,762 categories. Practice dives use a unique run-ID seed so each new practice run receives a different seven-prompt selection and remains stable when resumed.
- Cached the parsed question bank in each Rust function instance to avoid reparsing the large JSON file on every request.
- Updated Node/Rust project audits and the README for the new bank size and selection behavior.


## December 11, 2026 — 12,867-prompt unpredictability expansion

- Preserved all 1,004 prompts from the previous archive and added 11,863 derived challenge prompts, for 12,867 total prompts and 435,364 accepted answer entries.
- The 11,863 newest prompts each have 24–35 accepted answers; all added prompts in the complete bank have 20–35.
- The newest layer derives objective letter, spelling, exact-length, and word-count challenges from the curated answer pools. These are additional playable prompt variants, not unrelated new subject areas.
- Practice selection is seeded by each run ID, so separate practice runs receive different question sets while a resumed run stays consistent. The daily challenge remains date-stable and shared.
- Updated README, Node tests, Rust test expectations, and both audits for the new bank size.
- Validation in this environment: Node tests and project/bank audits pass. Rust compilation and the image-dependent site build remain unverified because Cargo/Rust and the `sharp` package are unavailable.


## December 11, 2026 — Vercel cold-build and answer-bank expansion

- The supplied Vercel log ended after the npm static build generated its routes and public documents. That is the handoff point before Vercel compiles the eleven Rust function binaries. The Cargo release profile was changed from `lto = "thin"`, `codegen-units = 1`, `opt-level = 3` to `lto = false`, `codegen-units = 16`, `opt-level = 1` to remove an expensive LTO link pass and allow more parallel code generation. The build script now prints an explicit handoff message. A fresh Vercel deployment is still required to confirm the remote build completes.
- Expanded the bank from 12,867 to **15,887 prompts**, with **533,549 canonical answer entries** and **1,502 unambiguous accepted aliases**. Preserved the 7 original questions and 997 earlier curated additions; added 16 more curated seed questions and regenerated 14,867 challenge questions from broader subject pools.
- Expanded original answer pools where additional valid answers existed. Added a deterministic `scripts/expand_next_bank.py` stage and `scripts/enrich_answers.py`; `npm run bank:generate` now rebuilds all layers idempotently.
- Reviewed the existing server-side typo matcher and browser correction flow. The one-edit example `albrrt Einstein` resolves to `Albert Einstein` under the existing edit-distance allowance; the matching algorithm and existing confirmation UX were not changed. Added a Rust regression assertion for this exact example.
- Verified in this environment: `npm test` (7/7), `npm run check:bank`, `npm run check`, and the deterministic bank generator. Rust compilation / `cargo test` and a fresh Vercel deployment could not be run here because the Rust toolchain is not installed and Vercel credentials/build infrastructure are unavailable.

- Tightened the release profile to `opt-level = 1` as the API work is mainly database/network I/O; this reduces optimization work further while retaining basic production optimization. The Vercel-side Rust build is still unverified because this workspace has no Rust toolchain or Vercel credentials.
