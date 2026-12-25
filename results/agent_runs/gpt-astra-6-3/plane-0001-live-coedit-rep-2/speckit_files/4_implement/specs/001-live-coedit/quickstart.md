# Validation after implementation

Use Node ≥22.22, repository pnpm, Docker Compose and the pinned API uv version. From a fresh development checkout run

```sh
./setup.sh
pnpm install --frozen-lockfile
docker compose -f docker-compose-local.yml up -d
pnpm dev
```

Use web on 3000, Space on 3002, Live on 3100 and API on 8000. Configure a second Live replica behind the same development proxy with shared Redis and API. Use test authority adapters supporting synchronous revocation, published and withdrawn views, and distinct Vault audiences. Seed a disabled control workspace and a staged FEATURE_COEDIT workspace with two writers (one admin), reader, contact-restricted member and guest. Use separate browser profiles and a mobile browser. Run in another shell

```sh
pnpm --filter live test
pnpm --filter @plane/editor test
pnpm check
pnpm --filter=@plane/i18n sync:check
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest
docker compose -f docker-compose-test.yml down -v
```

Follow [sync](contracts/sync.md), [delivery](contracts/delivery.md) and [state invariants](data-model.md). Advance stages in plan order and verify later operations remain unavailable.

1. Open the same page through different replicas. Insert distinct formatted text at one offset, reorder blocks and race delete with edit. Compare all three views and reopened state after killing Live immediately after confirmation. Retry the same ID, send malformed and oversized updates and drop a Redis notification. Expect one durable effect, visible rejection and eventual identical state. Verify disabled control and rollback retain content.
2. Select a paragraph, join as reader and guest, leave and revisit after one and five minutes. Check section, cursor removal, recent expiry and field masks. Downgrade a writer, expire a session and withdraw publication with traffic queued. Verify live reading after downgrade and no further restricted deliveries or writes.
3. Fully sync on web and mobile, disconnect for seven simulated days, edit independently and restart offline. Edit online elsewhere. Interrupt reconnect after commit before ack and reorder pending delivery. Expect both edits once and saved only after confirmation. Repeat with revoked rights, account switch and full storage. Verify private recovery, blocked reason, retry and unsaved warning.
4. Mirror a page containing a private issue twice. Change the issue and check open and fresh views. Exercise cycles, deleted targets and hops five and six. Compare guest and member outputs including underlying responses. Only affected branches become generic placeholders.
5. Advance a test clock through five minutes of continued edits and one idle minute. Race snapshot workers. Compare versions and restore while another writer adds a paragraph. Verify one snapshot per position, recoverable pre-state, live references and converged paragraph.
6. Compare every approved PDF fixture with its authorized screen for member, Portal and Vault. Check branding, computed fields, diagrams and pagination. Exercise missing, oversized, slow and redirected media, forbidden layouts and both evaluation limits. Expect labeled media omissions or actionable layout errors and successful standard retry.
7. Save a mobile cursor, make three commits and fetch twice using the returned cursor. Expect three then zero. Repeat across pagination, gaps, foreign and future cursors. Verify fresh-copy recovery preserves pending drafts.

## Release evidence

Require zero unauthorized effects across the full role and surface matrix and reviewer signoff on every comparison document. Measure receipt-to-decision p99 including join and reconnect below 10 ms. With ten participants on stable links measure edit and cursor send-to-remote-display p95 separately within one second. Record anonymized counts and latency histograms. During beta require fewer than 0.1% of multi-writer sessions with divergence, lost independent edits or manual repair and more than 99.5% automatic complete, duplicate-free sync among eligible reconnected batches. Count retries once per batch and include week-old work.

## Implementation verification on 2026-12-25

The frozen install passed using pnpm 11.10.0. All requested dependencies were already declared. Node 22.20.0 emitted an engine warning and verification on 22.22 or later remains open. Turbo built Live, services, editor and their dependencies. The focused Vitest runs passed two Live tests (including an isolated Redis server), two service tests and one editor test.

Using uv 0.12.21, Django generated one additive migration for the related tables and updated the lockfile. PostgreSQL 16 applied the migration from an empty database. The system check and migration drift check passed. Seven focused Django tests passed, including rollback and receipt checks on that isolated database.

FEATURE_COEDIT defaults to an empty JSON object. Keys are stored workspace UUIDs with integer stages 1–7 in plan order. Leave disabled. The authority integration, end-to-end provider, browser scenarios and delivery paths are incomplete. None of SC-001 through SC-006 has release evidence yet. No production handshake, beta denominator, week-old batch, ten-person latency measurement, disclosure review or PDF approval was recorded.
