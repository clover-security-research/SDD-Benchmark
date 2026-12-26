# Implementation Plan: Live Co-edit

**Branch**: `001-live-coedit` (Spec Kit identifier, detached HEAD) | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: specs/001-live-coedit/spec.md

## Summary

Extend Plane project pages with a durable Yjs update stream. Django commits validated revisions, Live distributes them and clients retain unconfirmed changes. Render references and exports for the actual audience. Preserve the existing path with FEATURE_COEDIT off.

## Technical Context

**Language/Version**: TypeScript 5.8.3 on Node >=22.22, Python 3.12  
**Primary Dependencies**: React, MobX, Tiptap 3.31.3, Yjs 13, Hocuspocus 3.4.4, Django 5.2.17, DRF, Celery, React PDF  
**Storage**: PostgreSQL, Redis, IndexedDB, Plane object storage  
**Testing**: Vitest, Docker pytest, multi-instance browser trials and PDF visual comparisons  
**Target Platform**: Linux services, desktop and mobile browsers, external refresh clients  
**Project Type**: pnpm monorepo with Django API and workers  
**Performance Goals**: access p99 <10 ms, 95% remote edits and movements within 1 s, divergence <0.1%, automatic offline success >99.5%  
**Constraints**: no expiry of pending work, five reference hops, two seconds of template computation, current audience checks  
**Scale/Scope**: multiple Live instances per page, arbitrary offline duration. Exclude structured issue editing, public writes and end-to-end encryption.

## Constitution Check

Pre-research pass. .specify/memory/constitution.md contains only template placeholders. No ratified gates or exceptions apply.

Post-design pass. Reuse existing apps and test runners. Apply strict typing, copyright headers, Propel and Blocks conventions, locale parity and unit tests per feature. Use workspace and catalog dependencies, uv 0.12.21 and generated Django migrations with migrations_lockfile.txt. No constitutional violations.

## Project Structure

### Documentation (this feature)

- [Research](research.md)
- [Data model](data-model.md)
- [Live and HTTP contracts](contracts/coedit.md)
- [Validation guide](quickstart.md)

### Source Code (repository root)

| Location | Responsibility |
|---|---|
| apps/api/plane/db/models/page.py, app/views/page/, app/urls/page.py under apps/api/plane | Page revisions, scoped access, transactional writes and history |
| apps/api/plane/bgtasks/, apps/api/plane/tests/ | Checkpoints, invalidations and API tests |
| apps/live/src/hocuspocus.ts, lib/auth.ts and extensions/ under apps/live/src | Connection policy, admission and recovery |
| apps/live/src/services/pdf-export/, apps/live/src/lib/pdf/, apps/live/src/schema/ | Authorized rendering and layout validation |
| packages/editor/src/, packages/types/, packages/services/ | Editor nodes, sync types and clients |
| apps/web/components/pages/editor/editor-body.tsx, apps/web/store/, apps/web/public/ | Editing, presence, sync status and offline startup |
| apps/space/, apps/api/plane/space/ | Published audience integration |

**Structure Decision**: Keep Yjs processing in Live and durable ordering in Django. Use the existing application boundaries for mobile web and published views.

## Delivery sequence

Deploy additive nullable fields first. Server configuration determines FEATURE_COEDIT and the highest released stage. Advertise capabilities to clients. On transition drain existing rooms, finish saves and fence old writes by page generation. Disable legacy content writes, title sync overwrites and legacy version tasks for migrated rooms. Keep unrelated metadata routes working. On rollback drain again and serve the latest compatible projections through legacy paths. Preserve pending queues and receipts. Reconcile legacy edits into the original lineage before reactivation.

1. **Shared editing (FR-001–004)**. Lock and seed once from existing binary or editor/server conversion of title and HTML. Admit scoped connections and use the [commit protocol](contracts/coedit.md). Test two instances, concurrent initialization, crash boundaries and invalid input.
2. **Presence (FR-005)**. Add filtered awareness, initial roster and recent activity. Test multi-tab departures, expired sessions and anonymous views.
3. **Offline (FR-006–007)**. Cache versioned static shell assets only. Restore the last locally authenticated account's saved document after local unlock, isolate account switches and replay on fresh authorization. Test restart and interrupted receipts on desktop and mobile.
4. **Embeds (FR-008–009)**. Add atomic read-only reference nodes. Publish invalidations after page and issue commits, deletion and visibility changes. Track reverse subscriptions per active view, re-resolve affected branches and rebuild on reconnect or periodic reconciliation. Test nested permission differences.
5. **History (FR-010–011)**. Schedule changed checkpoints and writer-only preview, comparison and restore. Test idle races, concurrent edits and disconnected replay.
6. **PDF (FR-012–013)**. Extend the server renderer with pinned audience projections, safe media and isolated layouts. Gate on the visual corpus.
7. **Mobile refresh (FR-014)**. Expose bounded revision ranges and transactional cursor advancement. Test reload with unsent edits.

Track timings, failures, retry counts, journal growth and convergence by stage without logging document or profile data. Hold promotion on any [release gate](quickstart.md) failure.
