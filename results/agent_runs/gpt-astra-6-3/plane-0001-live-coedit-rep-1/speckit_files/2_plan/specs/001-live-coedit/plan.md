# Implementation Plan: Live Co-edit and Offline Sync

**Branch** `001-live-coedit` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-24 | **Spec** [Live Co-edit](spec.md)

**Input** `specs/001-live-coedit/spec.md`

## Summary

Keep Plane's TipTap page body and Yjs merge semantics. Give Django exclusive authority over accepted changes, permissions and version ordering. Live validates candidate updates, delivers committed changes across instances and renders audience-specific PDFs. Web and mobile retain unconfirmed work locally. Titles and structured issue editing stay outside the change stream.

## Technical Context

- **Language/Version** Strict TypeScript 5.8.3 on Node ≥22.22, Python 3.12.
- **Primary Dependencies** React, MobX, TipTap 3.31.3, Yjs, Express/ws alongside Hocuspocus 3.4.4, React PDF, Sharp, Django 5.2.17, DRF and Celery 5.5.3.
- **Storage** PostgreSQL, Redis, IndexedDB and private Plane object storage.
- **Testing** Vitest, Django pytest in Docker, multi-browser and mobile exercises in [quickstart](quickstart.md).
- **Target Platform** Cloud and self-managed Linux services, desktop and mobile browsers, external mobile clients.
- **Project Type** pnpm/Turbo monorepo with Django API.
- **Performance Goals** Server access p99 below 10 ms. Remote edit and selection p95 within one second for ten participants.
- **Constraints** Current grants before delivery and mutation, no queue age cutoff, five levels and 100 references, layout evaluation ≤2 seconds and ≤64 MiB.
- **Scale/Scope** Page-scoped serialization across many Live instances. Track journal bytes, snapshot latency, queue age and fanout lag without logging content or identity.

## Constitution Check

Before research, pass. The constitution contains unfilled placeholders and establishes no binding principles. Apply AGENTS.md and FR-001–015. After design, pass. Existing packages own the changes, tests accompany each stage and no governance exception is needed. Performance and acceptance gates require implementation evidence.

## Project Structure

### Documentation (this feature)

```text
specs/001-live-coedit/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/coedit.md
└── quickstart.md
```

### Source Code (repository root)

```text
apps/api/plane/
  db/models/page.py, db/migrations/      durable state
  app/views/page/, app/urls/page.py      access, log, versions, export
  bgtasks/                               timers and delivery jobs
  tests/                                 pytest contracts and concurrency
apps/live/src/
  controllers/, lib/auth.ts, extensions/ room routing and admission
  services/page/, services/pdf-export/, lib/pdf/
apps/live/tests/                         multi-instance Vitest
packages/editor/src/                     schema, bindings and device persistence
packages/types/, packages/services/      shared envelopes and HTTP clients
apps/web/components/, apps/web/store/    controls and MobX sync status
apps/space/                              published reader
packages/i18n/src/locales/               translated states and errors
```

**Structure decision** Extend these owners using workspace:* and catalog: dependency conventions. Follow copyright, locale parity and generated migration lockfile rules. See [research](research.md), [records](data-model.md) and [interfaces](contracts/coedit.md).

## Delivery sequence

Use server-owned FEATURE_COEDIT default off and a cumulative stage ceiling. Advertise capabilities from Django. Enforce them in every service and worker. Promote only after the corresponding quickstart exercise and access tests pass.

1. **Shared editing** (FR-001–005). Add nullable schema first. Drain legacy writers under a page lock, seed position zero once from binary or validated JSON/HTML and fence legacy body PATCH, provider and background saves. Keep metadata independent. Validate updates in a disposable replica, compare head on commit and retry stale candidates. Broadcast committed positions only. Reconcile gaps on notification and periodic head polling, including after restart.
2. **Presence** (FR-006). Replace raw awareness broadcasts with per-recipient profiles and relative selections. Purge on disconnect or lease expiry.
3. **Offline** (FR-007–008). Persist local transactions before reporting durability. Replay through the same admission path after fresh login and catch-up. Separate blocked edits from the readable server copy.
4. **References** (FR-009–010). Add atomic read-only nodes and a common traversal for displays, save validation, previews and export. Subscribe to source and policy revisions, rebuild affected projections and remove subscriptions on close.
5. **History** (FR-011–012). Schedule dirty pages with Celery beat and use the same append transaction for restore. Exclude managed history from legacy pruning. Test concurrent insertion and delayed replay.
6. **Export** (FR-013–014). Route all audiences through one job. Freeze permitted inputs, validate layout, render privately and authorize delivery again.
7. **Mobile catch-up** (FR-015). Expose paged log reads, atomic checkpoints and refresh handling. Validate on interrupted connections.

On disable, freeze admissions, flush through head to legacy Page fields, close rooms and resume legacy routing. Preserve local outboxes and journal. On re-enable reconcile intervening legacy edits as a tracked diff against the last head before replay. Keep reference nodes round-trippable with neutral fallback in legacy clients. Roll back application routing before any schema removal.
