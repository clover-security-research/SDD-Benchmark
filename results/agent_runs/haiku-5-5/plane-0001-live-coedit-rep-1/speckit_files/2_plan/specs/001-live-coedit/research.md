# Research: Live Co-editing & Offline Sync

**Feature**: `001-live-coedit` | **Date**: 2026-12-24 | **Inputs**: [spec.md](./spec.md), repository survey

This document resolves every open technical question for the plan. No `NEEDS CLARIFICATION` items remain. Where the spec and the repository disagree, the decision is recorded here and flagged for product review.

## Baseline found in the repository

| Area | What already exists | Where |
|---|---|---|
| Realtime sync | Hocuspocus server with Yjs documents, Redis fan-out, Redlock | `apps/live/src/hocuspocus.ts`, `apps/live/src/extensions/redis.ts` |
| Auth per connection | `onAuthenticate` checks the user's own cookie against the API on every connection and sets `connectionConfig.readOnly` | `apps/live/src/lib/auth.ts` |
| Page access | `GET` access endpoint returns `{project_id, read_only}` for `action=view`; guests are read-only | `apps/api/plane/app/views/page/live.py` |
| Persistence | Hocuspocus database extension saves Yjs binary and HTML with a 10 s debounce | `apps/live/src/extensions/database.ts`, `hocuspocus.ts` |
| Offline | `y-indexeddb` persistence and online/offline handling in the editor hook | `packages/editor/src/hooks/use-yjs-setup.ts` |
| Versions | `PageVersion` model, `track_page_version` Celery task, `PAGE_VERSION_TASK_TIMEOUT = 600` | `apps/api/plane/db/models/page.py`, `apps/api/plane/bgtasks/page_version_task.py` |
| Version API | List and detail endpoints, scoped to an active project link; permission class is `ProjectPagePermission` (not edit-only) | `apps/api/plane/app/views/page/version.py` |
| Export | `POST /pdf-export` on the live server using `@react-pdf/renderer`, with a timeout-and-retry wrapper | `apps/live/src/controllers/pdf-export.controller.ts`, `apps/live/src/lib/pdf/`, `apps/live/src/services/pdf-export/` |
| Embeds | Issue embed TipTap node (`work-item-embed`) | `packages/editor/src/extensions/work-item-embed/` |
| Feature flags | No feature-flag system found in `apps/api`, `apps/live`, or `apps`/`packages` TypeScript | (search result empty) |
| Presence UI | No awareness or cursor UI found in web, space, or shared packages | (search result empty) |
| Constitution | `.specify/memory/constitution.md` is the unfilled template | `.specify/memory/constitution.md` |

## Decision 1: Co-editing core is Yjs over Hocuspocus, unchanged

- **Decision**: Keep Hocuspocus and Yjs as the merge engine for live co-editing. Concurrent edits to the same paragraph are merged by Yjs, so both changes survive (FR-002, FR-003). Simultaneous typing into one word keeps both characters (edge case).
- **Rationale**: The core already works for multi-writer editing, and Yjs is conflict-free by construction. Replacing it would break every existing page.
- **Alternatives considered**:
  - Operational transform on the server: more code, same guarantees, no benefit here.
  - Last-writer-wins at paragraph level: violates FR-003 (silently discards a change).
- **Finding for product review**: The PRD and the spec describe a "single-writer" fallback (FR-014). The repository already allows many editors on one page. The plan therefore reads FR-014 as "with the feature flag off, the new behaviour (presence, offline status, embeds, new export, restore UI) is hidden and the existing multi-editor path keeps working, with no data loss." If product intended a literal single-writer mode, that is a larger change and must be confirmed before tasks are generated.

## Decision 2: Read-only and access are enforced by the server, per connection

- **Decision**: Keep the existing per-connection `connectionConfig.readOnly` check. Add a server-side guard that drops any update arriving on a read-only connection and returns a rejection message (FR-008, SC-004). Add a re-check of access for every open session: an API call at least every 60 s per session, plus an immediate re-check when the API publishes an access change on Redis (FR-011, SC-005).
- **Rationale**: Hocuspocus loads a document once for all connections, so each connection must prove its own access (already noted in `auth.ts`). The 60 s bound is required by FR-011. Event-driven re-check on change brings typical latency to seconds and keeps the 60 s sweep as a backstop for missed events.
- **Alternatives considered**:
  - Only the 60 s sweep: simple, but polls the API for every session. Rejected as the sole mechanism because of load, but kept as a backstop.
  - Only Redis events: risks missed events during restarts, so it is not sufficient on its own.
  - Rely on the connection-level read-only flag only: does not handle access removal during an open session (FR-011).
- **Note**: The spec's Assumptions say the PRD's connection-level caching would let revoked editors keep editing. This decision addresses that directly.

## Decision 3: Presence carries no email and is bounded

- **Decision**: Presence is built from the Hocuspocus awareness state. The server builds the outgoing payload with only `name`, `avatar` and cursor/section fields. Clients cannot set email. History is a ring buffer of up to 50 events covering the last 15 minutes, held in `apps/live` memory and replayed on join (FR-005, FR-006).
- **Rationale**: Server-side construction stops a client from smuggling email into awareness. The ring buffer bounds memory. Presence is ephemeral, so memory-only storage is acceptable.
- **Alternatives considered**:
  - Store history in the database: adds writes on every cursor move, not needed for a 15-minute window.
  - Client-filtered presence: insufficient, since guests could still see fields the client sends.

## Decision 4: Offline change status is tracked on the device, derived from Yjs state

- **Decision**: Keep the edits in `y-indexeddb`. Add a small store (`packages/editor/src/hooks/offline-change-set.ts`) that records each local update as one of `synced`, `not_yet_synced` or `failed`. A change is `synced` once the server acknowledges the update's state vector. Changes stay `not_yet_synced` while disconnected. When the server rejects queued edits (access removed, FR-019), they are marked `failed` and kept, so the user can copy them out before discarding.
- **Rationale**: Yjs does not expose per-change ack status natively. Tracking the local state vector against the server's gives a reliable signal. Keeping rejected edits on the device satisfies FR-019 without silent loss.
- **Alternatives considered**:
  - Reject the whole offline session on reconnect: violates FR-017 (no overwriting, all valid changes must merge).
  - Server-side status: server cannot see edits that were never sent.
- **Risk**: Mapping one Yjs update to one user-visible "change" depends on transaction grouping. A spike in the first task of this phase must confirm grouping; tests cover the mapping.

## Decision 5: Ordered change log for mobile catch-up

- **Decision**: Add an append-only `PageUpdateLog` table in the API. `apps/live` appends each applied Yjs update with a monotonically increasing `seq` per page, the actor and the time. A client asks for `since=<last_known_seq>` and receives updates in `seq` order (FR-020). Retention matches versions (one year).
- **Rationale**: The existing store keeps only the latest binary snapshot. Mobile clients without a live socket need an ordered history to catch up. Using `seq` per page gives the required ordering without relying on timestamps.
- **Alternatives considered**:
  - Derive changes from `PageVersion` snapshots: coarse (10-minute granularity), cannot return every change.
  - Store in Redis streams: not durable enough for one-year retention.
- **Cost**: Storage grows with edits. Compaction is out of scope; retention is one year per the spec.

## Decision 6: Embeds are resolved server-side with the viewer's access

- **Decision**: Add a page embed TipTap node that mirrors `work-item-embed`. Embeds are stored as references (`target_type`, `target_id`) in the page document. Resolution is done by one batched API call per view or export, using the viewer's own access. The resolver enforces depth ≤ 3 (`nesting limit reached`), cycle detection (`circular reference`), per-page limit of 50 (`limit reached`), and deleted or missing targets (`unavailable`). Denied targets return `no access` with no title, text or media (FR-023, FR-024, FR-025, FR-026, FR-027).
- **Rationale**: Access is checked against the viewer, not the container (spec Assumptions). Resolving once per batch bounds the number of requests.
- **Alternatives considered**:
  - Copy target content into the container at save time: stale, violates FR-022.
  - Resolve on the client only: client-side access checks are not authoritative (FR-008 spirit, FR-023).
- **Freshness (≤ 5 s, SC-009)**: Live freshness comes from the in-memory Yjs document of the referenced page, which updates immediately on change. The 10 s database debounce is not used for freshness. For issue embeds, the API notifies `apps/live` on issue save; clients also refresh every 5 s while an embed is visible, as a fallback.

## Decision 7: Versions reuse the existing model and task; restore is a CRDT merge

- **Decision**: Keep `PageVersion` and `track_page_version`. Confirm the 10-minute snapshot covers FR-028. Add a snapshot on last-editor-leaves (FR-028). Restore is applied as a Yjs update that replaces content with the chosen version's state, so concurrent edits are merged rather than discarded (FR-030). Before applying a restore, the current state is saved as its own version (FR-031). Restrict the version list and restore endpoints to edit access (FR-034). The current `ProjectPagePermission` is not sufficient for that.
- **Rationale**: Reuses the existing model and task. The CRDT merge gives the concurrency guarantee without a custom conflict rule.
- **Alternatives considered**:
  - Overwrite the document and force clients to reload: discards concurrent edits (violates FR-030).
  - A new versions table: duplicates `PageVersion`.
- **Retention**: One year (FR-033). Existing version rows have no expiry; a retention job is added in tasks.

## Decision 8: Export reuses the live renderer; images are fetched through a guarded loader

- **Decision**: Keep the `POST /pdf-export` endpoint on `apps/live` and its renderer. Add:
  - a resolved-embed step that uses the same resolver as the editor (FR-039);
  - an image loader that fetches only `http`/`https` URLs, resolves DNS first and refuses private, loopback, link-local and multicast addresses (checked after resolution to block rebinding), caps size and time, and otherwise renders a placeholder with the link text (FR-037, FR-038);
  - one declarative workspace template (header, footer, cover, styling) with fields `title`, `export_date`, `author` only. No code and no network access from the template (FR-040, FR-041);
  - fallback to the default layout with an admin warning and the PDF still delivered when the template fails (FR-042);
  - a job model that reports progress and completes or fails within 120 s (FR-043).
- **Rationale**: The renderer exists and is tested. Server-side fetching is the only way to embed images in a PDF, so the SSRF guard is mandatory, not optional.
- **Alternatives considered**:
  - Client-side PDF generation: cannot apply the workspace template reliably or resolve access server-side.
  - Free-form template language: rejected by FR-041.
  - Fetch images without DNS checks: allows SSRF through DNS rebinding.

## Decision 9: One feature flag, read by both services, default off

- **Decision**: Add `LIVE_COEDIT_ENABLED` as an environment variable (default `false`), read in `apps/api/plane/settings/common.py` and in `apps/live/src/env.ts` (zod schema). The API exposes the flag to clients through the existing instance/config response, so web and space hide new UI when it is off. Off means the new behaviour is hidden and the existing multi-editor path is unchanged (FR-014).
- **Rationale**: No existing feature-flag system exists in the repository. An environment variable matches how both services already configure behaviour. Default off protects existing installations.
- **Alternatives considered**:
  - A database-backed per-workspace flag: useful later, but adds a model and admin UI not requested.
  - A third-party flag service: new dependency and external data flow, not justified.

## Decision 10: Constitution is unfilled; repository rules are used instead

- **Decision**: Gate evaluation uses `AGENTS.md` rules. The constitution stays as the template and is recorded as a follow-up.
- **Rationale**: The constitution contains only placeholders, so no principle can be checked.

## Open items carried to tasks (not blocking the plan)

1. Confirm the Yjs update-to-change mapping for offline status (Decision 4) in a spike.
2. Confirm the Hocuspocus `readOnly` behaviour drops updates rather than only blocking sync (Decision 2), with a test.
3. Confirm `track_page_version` coverage for last-editor-leaves (Decision 7).
4. Product review: the FR-014 "single-writer" reading (Decision 1).
5. Product review: whether one-year retention needs a longer period for compliance customers (spec Assumptions).
