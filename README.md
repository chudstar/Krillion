# OpenKrillion 🦐

An independent, open-source daily rare-answer trivia game. Play at **[openkrillion.com](https://openkrillion.com)**.

This Vercel edition moves the complete server-authoritative game service to Rust while keeping the existing browser presentation in its original JavaScript modules. That split is intentional: the Rust service owns timing, matching, scoring, run ownership, rate limits, review statistics, and persistence; the browser files continue to provide the exact existing canvas/ocean, animations, sound, accessibility, and interaction behavior rather than introducing a risky UI rewrite.

Seven prompts, 25 seconds each. Familiar answers float; rare answers descend. The game retains the three-second preview, seven-round dive, six rarity tiers, answer correction/rejection, pause/resume, daily and practice modes, results, review, sharing, settings, dive buddies, and browser logbook.

**Source:** [openkrillion.com-service](https://github.com/VulcanEon/openkrillion.com-service). Application code and original procedural assets are MIT licensed. This project is independent of, and not affiliated with, [krillion.io](https://krillion.io). See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for separate treatment of reference data, fonts, and provider icons.

## What's new in the Rust edition

- The API is implemented in Rust using Vercel's `vercel_runtime` and the official Vercel Rust Functions runtime.
- Eleven Rust function entry points expose the existing `/api/*` route surface. The release profile disables cross-crate LTO and uses 16 code-generation units with `opt-level = 1` to reduce cold-build/link time on constrained deployment builders.
- Production persistence uses Turso/libSQL, because Vercel function filesystems are not persistent. Local development can use a SQLite file.
- The build generates static English/Chinese homepages, privacy/about pages, agent documents, sitemap, and robots file into `public/` for Vercel's CDN.
- The question bank now has **15,887 prompts**: the seven original questions and 997 earlier curated categories are retained, with **16 new curated topic questions** and **14,867 objective challenge variations** added. The bank contains **533,549 canonical accepted-answer entries** plus **1,502 safe, unambiguous answer aliases**. Every added prompt has 20–35 canonical answers; the derived challenge layer uses 24–35. The new seed topics include rivers, minerals, novels, scientific instruments, mythology, languages, ancient cities, volcanoes, clouds, space missions, historic ships, battles, and textiles. The challenge layer draws from an expanded set of topical answer pools and applies objectively checkable spelling, letter, length, and word-count filters.
- Several of the original answer pools were expanded where additional valid answers existed. Common alternate names and short forms are now accepted as aliases, but an alias is only added when it does not collide with another answer in that prompt.
- The answer-correction matcher was already present, so its matching behavior was left unchanged. A Rust regression test now covers `albrrt Einstein` resolving to the canonical `Albert Einstein`; the existing browser confirmation behavior is retained.
- Daily sample selection is stable for everyone on a given date, and it draws seven prompts from the full 15,887-question bank. Practice mode now uses a distinct run ID as its deterministic random seed, so each new practice dive gets its own seven-question selection while a running dive remains stable when resumed. With a pool this large, daily repeats are very unlikely; the game still keeps the same seven-round format.

The bank's rarity tiers are editorial game-balancing estimates, not measured player-frequency statistics. They are used only when the local sample bank is active. When reference synchronization is enabled and succeeds, the external daily puzzle and its original tier assignments remain authoritative.

## Requirements

- Node.js 24+ and npm for asset/site generation.
- Rust stable (edition 2024) and Cargo for local Rust tests and compilation.
- Vercel CLI for local Vercel emulation and deployment.
- A Turso/libSQL database and auth token for production persistence.

## Run locally

```sh
npm ci
npm run build
cargo test
npx vercel dev
```

Open the local URL printed by `vercel dev`. When Turso credentials are absent during local development (including `vercel dev`), the Rust service creates a local SQLite database at `data/openkrillion.db` (or the path set by `LOCAL_DATABASE_PATH`). The local database file is ignored by Git.

The included question bank is playable without external puzzle credentials. Optionally, `REFERENCE_SYNC=true` enables synchronization of the current public daily puzzle from the reference endpoints. No player answers are sent to the reference service.

## Architecture

```text
Browser (existing JavaScript modules)
  Canvas ocean · animation · Web Audio · interface
                 |
                 v
Vercel static CDN + Rust Functions
  /api/today  /api/start  /api/answer  /api/next
  /api/pause  /api/state  /api/review  /api/feedback
  /api/admin/sync  /api/cron/sync  /api/health
                 |
                 v
          Turso / libSQL
  puzzles · runs · answers · rate_limits · feedback
```

The server remains authoritative. The `ok_player` cookie is HttpOnly, SameSite=Lax, and Secure over HTTPS. Answers are hidden until the dive is completed. Daily results and practice are separate; population comparisons use this service's completed daily dives, not the original game's player statistics. A small timed-submission network grace period does not allow late manual requests to revive a round.

## Deploy to Vercel

Vercel currently documents its native Rust Functions runtime as **Beta**. This project uses that official runtime rather than the legacy community builder. The eleven API binaries are kept below Vercel's documented twelve-function Hobby limit for direct, non-framework function deployments.

1. Push this project to a Git repository and import it into Vercel. The repository has a `vercel.json` build/output configuration and Rust functions in `api/`.
2. Create a Turso database and obtain its database URL and auth token.
3. Add these Vercel production environment variables:

   | Variable | Required | Purpose |
   |---|---:|---|
   | `TURSO_DATABASE_URL` | Yes | Persistent production database URL (`libsql://...`) |
   | `TURSO_AUTH_TOKEN` | Yes | Database authentication token |
   | `CRON_SECRET` | Recommended | Protects the scheduled `/api/cron/sync` endpoint |
   | `ADMIN_TOKEN` | Optional | Protects manual `POST /api/admin/sync` |
   | `REFERENCE_SYNC` | Optional | Set to `true` to use reference daily questions when available |

4. Deploy. Vercel runs `npm run build`, serves `public/` as static output, and compiles the Rust binaries from the root `Cargo.toml`.

CLI deployment:

```sh
npx vercel link
npx vercel env add TURSO_DATABASE_URL production
npx vercel env add TURSO_AUTH_TOKEN production
npx vercel env add CRON_SECRET production
npx vercel --prod
```

The Rust service initializes the required schema on first database connection. Optional build-time analytics and webmaster verification settings are `GA4_ID`, `CLARITY_ID`, `GSC_VERIFY`, and `BING_VERIFY`; set these in the Vercel build environment to retain the original integrations. The SQL history is also retained in `migrations/`. The Vercel cron calls `/api/cron/sync` once daily at 05:05 UTC, matching the original scheduled reference refresh. `REFERENCE_SYNC=true` additionally enables request-time synchronization when the daily snapshot is not yet cached; the current date is always calculated in `America/New_York`. The public site works from the expanded local bank if reference synchronization is disabled or unavailable.

**Important:** do not deploy without `TURSO_DATABASE_URL` and `TURSO_AUTH_TOKEN`. Vercel preview and production functions require remote persistent storage; the local SQLite fallback is enabled only when `VERCEL_ENV=development` or when running outside Vercel.

## Environment reference

Copy `.env.example` as a guide; do not commit real secret values.

- `TURSO_DATABASE_URL`, `TURSO_AUTH_TOKEN`: production persistence.
- `LOCAL_DATABASE_PATH`: optional local SQLite database path.
- `REFERENCE_SYNC=true`: also attempt request-time reference synchronization when a current-day snapshot is missing. The protected daily Vercel cron continues to refresh reference data on its schedule.
- `ADMIN_TOKEN`: Bearer token for `POST /api/admin/sync`.
- `CRON_SECRET`: Bearer token used by Vercel Cron for `GET /api/cron/sync`.

The old Cloudflare Worker, D1, and R2 runtime is no longer used by this edition. Static assets are served directly by Vercel; persistent game data and cached puzzle snapshots live in Turso/libSQL.

## Regenerate the local question bank

The reproducible generator preserves the original and curated question sets, then rebuilds the derived challenge layer:

```sh
npm run bank:generate
```

## Validation

```sh
cargo test
npm test
npm run check
npm run check:bank
npm run build
npm run check
npm run check:bank
```

The Rust unit tests cover New York daylight-saving resets, answer normalization/aliases/typo matching, seven-prompt daily selection, per-run randomized practice selection, and the 20–35 answer requirement for newly added categories. Node tests audit prompt counts, duplicate answers, tiers, static pages, and localized documents. Browser-specific audits remain available through `npm run test:browser`, `npm run test:audio`, `npm run test:mobile`, and `npm run test:art` when the local browser tooling is installed.

## Project scope

This is an independent reconstruction of the classic seven-question experience, not the original source code. The ocean, boat, pixel buddies, UI, and sounds are independently implemented. Archive/themed packs, original player distributions, paid features, accounts, and multiplayer are outside this release. Contributions and bug reports are welcome; please avoid including credentials or private player data in issues.
