# Research: Account Move

**Feature**: `001-account-move` | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

This file records the decisions taken in Phase 0. Each decision was made without a human reviewer, as the run instructions required. Items marked **Needs sign-off** must be confirmed before implementation starts.

## Codebase findings relied on

| Topic | What exists today | Where |
|---|---|---|
| Booking identity | `Booking.uid` is `@unique` and is the key used in `/booking/[uid]` and `/reschedule/[uid]` links | `packages/prisma/schema.prisma` (Booking, ~line 853) |
| Event-type slug uniqueness | `@@unique([userId, slug])` and `@@unique([teamId, slug])` | `schema.prisma` ~line 295 |
| SSRF checks | `validateUrlForSSRF` (async, DNS rebinding check), `validateUrlForSSRFSync` (Zod), `isPrivateIP`, cloud-metadata blocklist, and an `IS_SELF_HOSTED` branch | `packages/lib/ssrfProtection.ts` |
| Webhook URL checks | Create, edit and test-trigger handlers already call the SSRF helpers | `packages/trpc/server/routers/viewer/webhook/*.handler.ts` |
| Credential encryption | `symmetricEncrypt` / `symmetricDecrypt` keyed by `CALENDSO_ENCRYPTION_KEY` | `packages/lib/crypto.ts` |
| Credential storage | `Credential` has `key Json` and `encryptedKey String?` | `schema.prisma` ~line 308 |
| Avatars | Stored as bytes in an `Avatar` table, served from `/api/avatar/{objectKey}.png`. There is no S3 or blob store in the repo. | `packages/lib/server/avatar.ts` |
| Feature flags | `FeatureId = keyof AppFlags`. Global flags are rows in `Feature` (`slug` PK, `enabled`), read via `FeaturesRepository.checkIfFeatureIsEnabledGlobally`. | `packages/features/flags/config.ts`, `features.repository.ts`, `schema.prisma` ~line 1369 |
| Background work | Tasker pattern (`Tasker` base, `*TriggerTasker` async, `*SyncTasker` fallback, `ENABLE_ASYNC_TASKER`) | `packages/features/calendars/lib/tasker/`, `packages/lib/tasker/Tasker` |
| DI | `@evyweb/ioctopus` moduleLoader pattern with tokens, modules and containers | `packages/features/di/` |
| Cron routes | `apps/web/app/api/cron/*` | `apps/web/app/api/cron/` |
| Sign-up | App-router page plus `apps/web/app/api/auth/signup/handlers/{calcomSignupHandler,selfHostedHandler}.ts`. The Cal.com handler sets `emailVerified` in some paths and sends verification via `sendEmailVerification`. | `apps/web/app/(use-page-wrapper)/signup/page.tsx`, `apps/web/modules/signup-view.tsx`, `apps/web/app/api/auth/signup/` |
| Password reset email | `sendPasswordResetEmail` and `ForgotPasswordEmail` template | `packages/emails/auth-email-service.ts`, `packages/emails/templates/forgot-password-email.ts` |
| Admin users | Admin pages under `settings/(admin-layout)/admin/users` (list and `add`) | `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/users/` |
| Tests | Vitest unit tests (`*.test.ts`) and integration tests (`*.integration-test.ts`) | `packages/features/bookings/services/BookingAttendeesRemoveService.integration-test.ts` (example) |

## Decisions

### D1. Bundle container format: gzip-compressed NDJSON, no new dependency

- **Decision**: A bundle is one `.calmove` file, which is gzip (`node:zlib`) over newline-delimited JSON. The first line is the manifest. Each following line is one record tagged with its section (`profile`, `schedule`, `eventType`, `app`, `booking`, `webhook`, ...). Records are read and written as a stream (`node:readline` and `zlib` streams).
- **Rationale**: Streaming keeps a 200 MB bundle out of memory. It needs no new dependency, and CLAUDE.md requires asking before adding one. Images are stored as URLs inside the bundle, which matches FR-021, so no binary parts are needed.
- **Alternatives considered**: A zip (`jszip` or `archiver`) would need a new dependency and random access that the import does not need. A tar would also need a dependency. A single JSON document would need the whole file in memory.
- **Needs sign-off**: Only if the owner wants a zip for user-friendliness. That would add a dependency.

### D2. Bundle format versioning

- **Decision**: The manifest carries `formatVersion: 1`. The importer accepts only versions it knows and refuses any other value with a clear message (FR-013). Unknown record sections are skipped with a warning, so older importers accept newer bundles that only add sections.
- **Rationale**: Matches FR-013 and the API stability rule (add fields as optional, never break).
- **Alternatives considered**: Accept any version and try to parse. Rejected because it hides format drift.

### D3. Export link token: generated once, stored encrypted, compared in constant time

- **Decision**: On creating an export, the server generates a 32-byte random token and encodes it base64url. The token is stored encrypted with `symmetricEncrypt` under `CALENDSO_ENCRYPTION_KEY`, so the server can recreate the link and derive the credential key (D7). The link check decrypts it and compares with `crypto.timingSafeEqual`.
- **Rationale**: A stored token can be re-shown on the export page ("Copy bundle link" after reload, FR-005). A hash-only design would lose that. Encryption at rest means a database dump alone does not reveal tokens.
- **Alternatives considered**: Store a SHA-256 hash only. Rejected because the export page must show the link again. Store plaintext. Rejected for database leak exposure.
- **Needs sign-off**: The stored token is recoverable by the server. This is a deliberate trade-off to keep the link re-copyable.

### D4. Bundle link response on wrong token, missing token, or unknown export

- **Decision**: All three return the same `404` with the same body and similar timing. Expired and deleted exports also return `404`, which removes the file as a side effect (spec US1 AC4).
- **Rationale**: FR-009 and US1 AC6 require that existence is not revealed.

### D5. One active export per user, enforced in the database

- **Decision**: Creating an export runs in a transaction that marks the user's existing `PENDING` or `READY` export as `DELETED`, deletes its file, and inserts the new row. A raw-SQL partial unique index on `AccountExport(userId) WHERE status IN ('PENDING','READY')` enforces the invariant. Prisma does not express partial indexes, so the index goes in the migration SQL only.
- **Rationale**: FR-007 must hold under concurrent clicks, which an application check alone cannot guarantee.

### D6. Background work uses the Tasker pattern, with sync fallback

- **Decision**: Two task types: `accountMove.buildExport` (export build) and `accountMove.cleanupExpired` (scheduled cleanup for FR-008 and FR-049). Each has a `*TriggerTasker` and a `*SyncTasker`, selected by `ENABLE_ASYNC_TASKER`. The cleanup is also exposed as an `apps/web/app/api/cron/account-move-cleanup` route for self-hosted instances without Trigger.dev.
- **Payload rule**: Payloads carry IDs only. They never carry the export token, the Cal.com API key or any credential, because payloads are stored in Trigger.dev run logs.
- **Rationale**: Matches CLAUDE.md and the `patterns-trigger-dev` rule.

### D7. Connection credentials inside the bundle

- **Decision**: Each credential's `key` payload is encrypted inside the bundle with AES-256-GCM. The key is derived with HKDF-SHA256 from the export token (D3), with the export ID as salt. The import reads the bundle, takes the move code (the token) from the link, or from the form for an uploaded file, derives the same key, decrypts, and re-encrypts with the target's `CALENDSO_ENCRYPTION_KEY` (FR-020).
- **Consequences**:
  - A bundle link carries the token, so a link holder can decrypt credentials. This is the same trust level as the link itself.
  - An uploaded file without the move code cannot decrypt credentials. The import still runs, the apps are listed as needing reconnect, and the report says so. This is a deviation from US2 AC7, which is acceptable because the file alone must not expose connections.
  - The export page shows the move code next to the file, so the user has it at import time.
- **Alternatives considered**: Plaintext credentials in the file, rejected because a stolen file would expose calendar and payment tokens. Key stored only in the database, rejected because the target instance cannot read it.
- **Needs sign-off**: This is the main security decision in the plan. It needs review by a security owner. A deviation from spec US2 AC7 is recorded here: an uploaded file needs the move code to keep connections working.

### D8. Source-account identity for event-type matching (FR-017)

- **Decision**: A source account key is `{sourceHost}#{sourceUserId}`, where `sourceHost` comes from the manifest's source instance address. An `AccountMoveIdMap` row maps `(sourceAccountKey, entityType, sourceId)` to `targetId`. An event type is updated in place only when a map row exists for the same source account. A slug clash with any other event type is renamed to `-2`, `-3`, ... (the first free number).
- **Rationale**: Resolves the PRD conflict as the spec's assumptions record.

### D9. Booking identifiers (FR-018)

- **Decision**: The bundle's `booking.uid` is used as-is. Import checks ownership before writing:
  - no existing row → create with that `uid`;
  - existing row with `userId` equal to the target → update to match the bundle;
  - existing row owned by another account → skip and report.
- **Rationale**: `Booking.uid` is globally unique, so the check is authoritative and `/booking/[uid]` links keep resolving (SC-002).

### D10. No side effects from imported bookings (FR-022)

- **Decision**: The booking writer goes through a dedicated repository method. It never calls the booking-notification, reminder, SMS or webhook dispatchers, and it never calls calendar create-event. Calendar links are restored by writing `BookingReference` rows that point to the existing external IDs.
- **Test**: An integration test sets up spies on all those dispatchers and asserts zero calls (SC-005).

### D11. Webhooks (FR-023)

- **Decision**: Imported webhook subscriptions are created with `active: false` in every path. The URL goes through `validateUrlForSSRFSync` on import, as in the webhook create handler.

### D12. Outbound fetch policy (FR-044 to FR-046)

- **Decision**: One helper, `fetchExternalForAccountMove`, wraps `fetch` with: `validateUrlForSSRF` before each request and each redirect hop; a 60 s timeout through `AbortSignal.timeout`; a manual redirect loop with at most 5 hops, where each hop is re-validated; and a response size cap, so an error body is cut to its first 1 KB for the report.
- **Verification item**: `validateUrlForSSRF` runs a DNS private-IP check after the URL check. The self-hosted allowance in `validateUrlCore` must be checked to confirm it also skips this DNS step on self-hosted, or the self-hosted "old and new instance side by side" case (FR-044) will fail. This is a task in `tasks.md`, not a planning blocker.
- **Cloud metadata**: The existing blocklist refuses cloud metadata addresses on every instance, which satisfies FR-045.

### D13. Image handling (FR-021)

- **Decision**: Images are fetched through the same helper and stored as `Avatar` rows (profile photo and event-type images use the existing avatar store). Banner and logo use the same path. A failed fetch leaves the field empty and adds a warning to the report. Stored URLs are rewritten to the local `/api/avatar/...` path.

### D14. Storage for bundle files

- **Decision**: Bundle files are written to a directory set by the env var `ACCOUNT_MOVE_STORAGE_DIR`. The database row stores a relative path, size and SHA-256. Writes go to a temp file, then are renamed into place. Deletion removes the file and then updates the row.
- **Rationale**: The repo has no blob store, and storing up to 200 MB in Postgres is a poor fit. Avatars already use the database, but they are small.
- **Consequences**: On multi-instance deployments the directory must be shared. The plan documents this.
- **Needs sign-off**: Choice of local disk over Postgres `bytea` or a new object-storage dependency.

### D15. Size, retention and expiry

- **Decision**: The upload limit is `ACCOUNT_MOVE_MAX_BYTES` with default 200 MB. Uploads are checked by byte count while streaming, so an oversized file is refused before any data is created (FR, edge case). Exports expire 7 days after creation. Uploaded bundles and pasted-link source records expire 30 days after the import is created (FR-049).

### D16. Import concurrency (FR-026)

- **Decision**: Starting an import runs `UPDATE AccountImport ... WHERE targetUserId = ? AND status = 'RUNNING'` as a guard, or uses a row lock on the target user. A second start while one runs is refused with the "import already in progress" message.

### D17. Import engine and steps

- **Decision**: One engine, `AccountImportService`, with ordered steps: `profile`, `schedules`, `eventTypes`, `apps`, `bookings`, `webhooks`. Each step writes `{created, updated, skipped, warnings[]}` to `AccountImport.report`. Each step is idempotent through the id map and the `uid` rule, so a re-run after failure does not create duplicates (FR-025, US2 AC6).
- **Preview**: A dry-run mode computes the same plan without writes. The preview uses the same code path as apply, so the two cannot drift.
- **Way-in policy**: `SETTINGS`, `SIGNUP`, `ADMIN`, `CALCOM` differ only in the target account, the `profile` step's rules and the flags for admin and locked status (FR-028, FR-029, FR-033, FR-037).

### D18. Sign-up by import (FR-030 to FR-035)

- **Decision**: The sign-up branch creates the user from the profile fields, after checking email and username. Email confirmation: a pasted link sets `emailVerified` to now. An uploaded file leaves it unset and triggers the existing `sendEmailVerification`. The sign-up path never copies admin or locked status.

### D19. Admin import (FR-036 to FR-039)

- **Decision**: Only instance admins can run it, through a tRPC procedure guarded by the admin check, and through a page under `settings/(admin-layout)/admin/users/`. It creates one user per bundle. The user's admin and locked status are copied from the bundle. Each new user gets a password-setup email from `sendPasswordResetEmail` (the existing template, as FR-038 requires). One bundle failing does not stop the others.

### D20. Cal.com import (FR-040 to FR-043)

- **Decision**: A Cal.com adapter reads the Cal.com v2 API with the user's key, builds an in-memory bundle, and passes it to the same import engine. The key is held only in the request-scoped call and is never placed in a Tasker payload, a report, a log or a response. It is cleared after use. The Cal.com import runs synchronously in the request, which avoids storing the key in a queued payload.
- **Verification item**: The exact Cal.com endpoints and their response shapes are confirmed in `tasks.md`, which requires a live test account.
- **Report**: The report lists every app the user must reconnect (FR-043).

### D21. Feature flag

- **Decision**: Add the flag `account-move` as a `Feature` row with `enabled = false`, seeded by a migration that follows `data-prisma-feature-flags.md`. Add `account-move` to `AppFlags` so `FeatureId` accepts it. Gate the UI, API route and tRPC procedures with `checkIfFeatureIsEnabledGlobally`. Switching it on for GA is a data change, not a code change.

### D22. Logging and secrets

- **Decision**: Loggers receive only IDs, counts and error classes. Tokens, credential payloads and Cal.com keys are never passed to a logger. A redaction test asserts that `symmetricDecrypt` output, the move code and the key do not appear in captured logs or report JSON (SC-010).

### D23. Layering and module placement

- **Decision**:
  - `packages/features/account-move/`: pure domain code (bundle codec, token, services, repositories, import engine, Tasker classes, DI modules). Nothing here imports `@calcom/trpc` (CLAUDE.md and the feature-boundary rule).
  - `packages/trpc/server/routers/viewer/accountMove/`: thin tRPC routers that call services and map `ErrorWithCode` (via the middleware).
  - `apps/web/app/api/account-move/bundle/[exportId]/route.ts`: the public bundle link.
  - `apps/web/modules/account-move/`: React views and hooks that use tRPC.
  - `packages/lib/dto/accountMove.ts`: DTOs for the bundle manifest and reports (Zod).
  - `packages/emails/templates/`: export-ready email.
  - Permission checks go in `page.tsx`, not `layout.tsx`.

### D24. Verification of the Cal.com and self-hosted behaviours

- Recorded as tasks, not planning blockers: Cal.com endpoint shapes, the self-hosted DNS-check behaviour (D12), and whether an existing "webhook test" flow can be reused.

## Open items carried into tasks

1. Sign-off on D7 (credential encryption and move-code deviation from US2 AC7).
2. Sign-off on D14 (local bundle storage).
3. Approval for the schema change and the migration (CLAUDE.md "Ask first" for `schema.prisma`).
4. Verify the self-hosted DNS check in `validateUrlForSSRF` (D12).
5. Confirm the Cal.com v2 endpoints against a live account (D20).
