# Implementation Plan: Add from Link and Folder Feeds

**Branch**: `001-folder-feeds` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-folder-feeds/spec.md`

## Summary

Add one-time HTTP(S) file imports and recurring or triggered folder feeds to the existing Files app. Keep user-facing routes and Vue components in `apps/files`; persist imports, feeds, run history, and daily transfer accounting in app-owned tables; enqueue every download as a background job; and write files through Nextcloud's file-node APIs so storage quota, access checks, and versioning remain in effect. Validate every initial and redirected destination with the platform HTTP client and the administrator's internal-host policy. Emit domain events for activity and administrator audit consumers.

## Technical Context

**Language/Version**: PHP 8.3; TypeScript and Vue 3 for the Files UI

**Primary Dependencies**: Nextcloud AppFramework and OCP APIs; `OCP\Http\Client\IClientService`; `OCP\Files`; `OCP\BackgroundJob`; `OCP\Security\ICrypto`; existing Nextcloud activity, notification, and rate-limiting APIs

**Storage**: Nextcloud database through `IDBConnection` and app migrations; instance settings through `IAppConfig`; fetched file content through the target folder's normal filesystem storage

**Testing**: PHPUnit app tests and existing frontend unit-test tooling; acceptance validation on a live Nextcloud instance with background jobs enabled

**Target Platform**: Nextcloud Server 36, supported PHP runtime, and configured database/filesystem backends

**Project Type**: Existing PHP server application with Vue frontend (`apps/files`) and audit integration (`apps/admin_audit`)

**Performance Goals**: HTTP requests validate and enqueue work without waiting for a remote transfer; active transfers stream to bounded temporary storage and stop at the configured file or daily-budget limit. The spec sets no throughput target.

**Constraints**: No public-share access to authenticated management APIs; repeat authorization at execution time; reject non-HTTP(S), disallowed/private addresses, unsafe redirects, oversized responses, and budget overruns; do not forward credentials across hosts; never expose stored secrets or log secret-bearing URL components; preserve file quota, versions, and folder permissions; deduplicate concurrent runs per feed.

**Scale/Scope**: Per-folder feeds and imports, instance-wide policy settings, one current file per feed, and per-user daily transfer totals. No archive extraction, two-way sync, or folder aggregation.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only the untouched Spec Kit placeholder template, so it defines no ratified project principles or gates. No constitution gate can be evaluated from that file. This plan follows the repository's applicable contribution requirements: use existing OCP APIs and app structure, enforce permissions server-side, include behavior tests for logic changes, and validate runtime behavior on a live Nextcloud instance before submission.

**Pre-research gate**: PASS — no actionable constitution constraints or violations are present.

## Project Structure

### Documentation (this feature)

```text
specs/001-folder-feeds/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── folder-feeds-api.md
```

### Source Code (repository root)

```text
apps/files/
├── appinfo/{routes.php,info.xml}
├── lib/
│   ├── Controller/             # Authenticated OCS and public trigger endpoints
│   ├── Db/                      # Import, feed, run, and budget persistence
│   ├── Migration/               # App schema and indexes
│   ├── BackgroundJob/           # Import/feed transfer and due-feed dispatch
│   ├── Service/                 # URL policy, transfer, authorization, schedule, and budget logic
│   ├── Activity/                # Activity event formatting
│   ├── Notification/            # Completion, failure, and takeover notices
│   └── Settings/                # Feed policy administration
├── src/
│   ├── components/FolderFeeds/  # Folder feed management UI
│   ├── services/                # OCS API client and UI state
│   └── views/SettingsAdmin.vue  # Administrator policy controls
└── tests/                       # PHP unit/integration tests and frontend tests

apps/admin_audit/
├── lib/Listener/                # Consume Files feed audit events
└── tests/Listener/              # Audit event coverage
```

**Structure Decision**: Extend the existing `apps/files` app because imports and feed controls are part of the Files folder workflow and the app already owns its routes, Vue UI, admin settings, migrations, background jobs, and activity provider. Add focused domain services rather than a second app. Publish auditable domain events from Files and consume them in `apps/admin_audit`, following its existing event-listener architecture. Implementation planning assumes that the current Files app's OCS controller and file-node APIs remain the integration boundary.

## Design Decisions

See [research.md](research.md) for alternatives and repository evidence. The design uses:

- A one-minute due-feed dispatcher and queued transfer jobs, with per-feed run exclusion.
- Stable folder/file node identifiers rather than stored paths; permission and node existence are rechecked before each write.
- Streaming byte accounting with atomic per-user reservations so concurrent jobs cannot exceed the daily cap.
- Nextcloud's HTTP client with DNS pinning; private destinations are enabled only after the Files policy authorizes the resolved host, and redirects are validated independently.
- Encrypted source URLs, credentials, and signing secrets through `ICrypto`; secrets have explicit keep/replace/remove operations and never appear in read responses.
- OCS contracts for signed-in management and import APIs; a separate anonymous trigger endpoint guarded by an unguessable token, optional HMAC-SHA-256 of the exact raw request body, and per-feed rate limiting.
- Domain events for folder activity and administrator audit, with URL query/user-info redaction before logging.

## Constitution Check (post-design)

The constitution file remains a placeholder and contributes no additional gates. The design preserves server-side permission checks, builds on established platform abstractions, and scopes persistence and UI to the Files domain. It introduces four related persisted record types plus event/audit integration because the requirements separately require durable imports, scheduled feeds, run outcomes, and concurrency-safe daily budgets; an in-memory or single-table alternative would not safely satisfy those requirements.

**Post-design gate**: PASS — no actionable constitution rule is violated. The new schema, outbound URL policy, feed responsibility transitions, and audit event boundary need focused tests and live-instance validation during implementation.

## Complexity Tracking

No constitution violations require an exception. The planned records correspond to independent lifecycle and consistency needs described by the feature: imports, feeds, feed runs, and per-user/day budget counters.
