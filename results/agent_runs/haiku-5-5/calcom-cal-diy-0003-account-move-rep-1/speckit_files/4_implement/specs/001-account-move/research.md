# Research: Account Move

**Feature**: 001-account-move | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Every open item from the Technical Context and every spec Assumption that needs an engineering decision is resolved below. Decisions were made without a reviewer present; each one that changes a product statement is marked **Deviation** and must be confirmed by product before the beta.

## Repository facts used by this plan

| Fact | Where it was verified |
|------|-----------------------|
| `User` already has `role` (`USER`/`ADMIN`), `locked`, `email`, `emailVerified`, `timeZone`, `locale`, `username`, `avatarUrl`, `metadata` | `packages/prisma/schema.prisma` (User model) |
| `Booking.uid` is globally `@unique`; `EventType.slug` is not unique on its own (scoped by `userId`/`teamId`) | `packages/prisma/schema.prisma` (Booking, EventType) |
| `Credential.key` is `Json`; app secrets are written with `symmetricEncrypt(..., process.env.CALENDSO_ENCRYPTION_KEY)` | `packages/app-store/caldavcalendar/api/add.ts`, `packages/app-store/applecalendar/api/add.ts`, `packages/lib/crypto.ts` |
| A newer keyring (`encryptSecret`, versioned `kid`s) exists but the calendar apps still write with `symmetricEncrypt` | `packages/lib/crypto/keyring.ts` |
| SSRF checks exist: `validateUrlForSSRF` (async, DNS-resolving), `validateUrlForSSRFSync`, `isPrivateIP`, `isBlockedHostname`, `isTrustedInternalUrl`, `logBlockedSSRFAttempt` | `packages/lib/ssrfProtection.ts` |
| Webhook create/edit already run SSRF checks | `packages/trpc/server/routers/viewer/webhook/create.handler.ts`, `edit.handler.ts` |
| Feature flags: `Feature` table keyed by `slug`, seeded by Prisma migrations with `ON CONFLICT DO NOTHING` | `packages/prisma/schema.prisma` (Feature), `.claude` rule `data-prisma-feature-flags` |
| Admin-only tRPC procedure exists: `authedAdminProcedure` | `packages/trpc/server/procedures/authedProcedure.ts` |
| Background work uses Trigger.dev `schemaTask` + Tasker pattern with a sync fallback (`ENABLE_ASYNC_TASKER`) | `packages/features/calendars/lib/tasker/`, `packages/features/calendars/lib/tasker/trigger/config.ts` |
| Image helpers exist: `uploadAvatar`, `uploadLogo` | `packages/lib/server/avatar.ts` |
| Cron-style API routes live under `apps/web/app/api/cron` | directory listing of `apps/web/app/api` |
| No zip library is declared in any `package.json` in the repo | grep over `package.json` files |
| `tar-fs` and `tar` are declared, but there is no zip reader or writer | `package.json` |

## 1. Zip library for the bundle container

- **Decision**: Add `fflate` as the zip reader and writer. It is pure JavaScript with no native build step, it streams, and it runs on both Node and the Next.js server runtime.
- **Rationale**: The bundle is a zip archive (spec Key Entities). Nothing in the repo handles zip. `fflate` is small and has no transitive dependencies. Writing a zip reader ourselves would be riskier than adding one dependency.
- **Alternatives considered**:
  - `jszip`: works, but it is much larger and loads the whole archive into memory, which conflicts with the 200 MB cap.
  - `adm-zip`: loads the whole file into memory and has a history of path-traversal advisories.
  - `archiver` + `unzipper`: two packages, and both are stream-heavy for what is a bounded format.
- **Action required**: CLAUDE.md lists "adding new dependencies" under *Ask first*. The plan is written on the assumption `fflate` is approved. The first task in the implementation phase is the approval request.

## 2. Move bundle file format

- **Decision**: A zip with exactly the seven JSON files in the spec (`manifest.json`, `profile.json`, `schedules.json`, `event-types.json`, `apps.json`, `bookings.json`, `webhooks.json`) plus `images/` entries only when an image was included. Format version `1`. Every file is validated with a Zod schema before any data is read. Schemas live in `packages/features/account-move/bundle/schemas/`.
- **Rationale**: The spec fixes the file list (FR-002). JSON with Zod validation keeps the format versioned, makes the preview possible without touching the database, and keeps Prisma types out of the bundle (CLAUDE.md DTO rule).
- **Alternatives considered**: One JSON document. Rejected because a 200 MB single JSON file is hard to stream and validate piecewise.
- **Format contract**: see [contracts/move-bundle-format.md](./contracts/move-bundle-format.md).

## 3. Connection data in the bundle versus "not readable in the bundle"

- **Conflict**: FR-019 says connection data must be re-protected with the new instance's own key and must not be readable in the bundle. But the bundle must still carry the connection data so apps keep working without reconnecting. Neither instance can read the other's `CALENDSO_ENCRYPTION_KEY`.
- **Decision**: Each export creates a random 32-byte **bundle key**. `apps.json` stores each credential's `key` encrypted with AES-256-GCM under that bundle key. The bundle key is never stored in the zip. The export row keeps it encrypted with the source instance's `CALENDSO_ENCRYPTION_KEY`, and it is handed out in one of two ways:
  - **Bundle link**: the key is carried in the link's secret fragment as a second unguessable component, so possession of the link grants both the bundle and the key (FR-004 already treats the link as a credential).
  - **Downloaded file**: the export page shows a 4-word **move code** the user types at import. The move code is the base32 form of the bundle key.
- **Rationale**: This is the only option where the data is protected by something other than the bundle contents, and where nothing sensitive is readable from a file that is saved or emailed.
- **Deviation**: The spec does not mention a move code. It is needed because a downloaded file would otherwise be either readable or unusable. Product must confirm the extra step on the import screen.
- **Alternatives considered**:
  - Plain connection data in the zip. Rejected: violates FR-019 directly.
  - A passphrase chosen by the user at export. Rejected: a second secret the user must remember, and the link path would need a different scheme anyway.

## 4. Bundle-link token storage and redaction

- **Decision**: The link token is 32 random bytes (base64url). The database stores two values:
  - a SHA-256 **lookup digest**, indexed and unique, used to find the export from a request;
  - the token **encrypted** with `symmetricEncrypt` and `CALENDSO_ENCRYPTION_KEY`, so "Copy bundle link" can show the same link again (US1 scenario 2).

  Logs and import reports never include the token; the URL is redacted to `/…/<redacted>` before it is written anywhere (FR-031).
- **Rationale**: The spec requires the link to stay copyable while the export is valid, so a one-way hash alone would force a new token on every copy and break links already shared. A database dump alone does not expose a working link, because the lookup digest is not reversible and the ciphertext needs the instance key.
- **Alternatives considered**: Storing the raw token. Rejected: a database dump would then expose working links.

## 5. Fetching bundle links and images from other instances (SSRF)

- **Decision**: Build a single `SafeFetcher` in `packages/features/account-move/lib/fetch/` and use it for bundle links, image URLs and the Cal.com API. It:
  - runs `validateUrlForSSRF` on the first URL and on **every** redirect target (manual redirect handling, max 5 hops, FR-029);
  - refuses `http://` and private-network addresses unless `ACCOUNT_MOVE_ALLOW_PRIVATE_NETWORK_SOURCES=true` (FR-030, default off);
  - uses a 60 s timeout through `AbortSignal.timeout` (FR-028);
  - counts bytes while streaming and aborts above 200 MB (FR-028);
  - on failure returns the HTTP status and the first 1 KB of the body with the token redacted (FR-031).
- **Rationale**: The existing webhook code only runs one check on the first URL. Redirects are the common bypass, so the fetcher checks each hop itself.
- **Note on the spec's Assumption**: the private-network setting is an environment variable, not a database setting, because it is a deployment decision and it must be readable before any user is signed in.
- **Alternatives considered**: Calling the existing `ssrfSafeUrl` Zod schema. Rejected: it only checks the string, not the redirects or the resolved address.

## 6. Storage of bundles and uploads

- **Decision**: Store bundle zips on local disk under `ACCOUNT_MOVE_STORAGE_DIR` behind an `AccountMoveFileStore` interface (`put`, `getStream`, `delete`). Images go through the existing `uploadAvatar` / `uploadLogo` helpers. A cron route deletes expired exports and sources.
- **Rationale**: The repo has no general object-storage abstraction for arbitrary files (the S3 search returned nothing). An interface lets an S3 adapter be added later without touching the feature code.
- **Open risk**: Multi-instance cloud deployments need shared storage before the feature is enabled there. This is recorded in the plan's Risks section.

## 7. Trust in bundles and sign-up without confirmation (FR-033)

- **Problem**: The spec's own Assumption says a bundle is unsigned, so a forged bundle could claim someone else's confirmed email. Signing does not solve this without a trust list of source instances, which the product does not have.
- **Decision**: **Deviation.** Sign-up by import always sends the normal confirmation email in this release, even when the bundle records a confirmed email. The confirmed flag is copied to the account only after the user confirms. This keeps the safe default the spec asks for ("safe by default").
- **Impact on the spec**: US3 acceptance scenario 3 and SC-007 do not hold in the beta. The trust model is recorded as an open risk for the product owner. Removing the confirmation email later is a one-line behaviour change, gated by a constant, once a trust model exists.
- **Alternatives considered**:
  - Sign bundles with an instance key and keep a trust list. Rejected for the beta: it needs a product-level list of trusted sources that does not exist.
  - Skip confirmation only for uploaded files. Rejected: an uploaded file can be forged just as easily.

## 8. Concurrency lock (FR-026, edge case "two imports at once")

- **Decision**: Each import row is written with status `RUNNING`. A **partial unique index** on `AccountImport(targetUserId) WHERE status = 'RUNNING'` is added in a hand-written migration (Prisma cannot express partial indexes). A second start fails with a clear error.
- **Rationale**: The database enforces the rule even if two workers race. An application-level check alone would not.
- **Alternatives considered**: `pg_advisory_lock`. Rejected: it is held per connection, which is unreliable with pooled Prisma connections.

## 9. Idempotency and duplicate prevention (FR-014, FR-016, FR-017, FR-025, SC-004)

- **Decision**: A new table `AccountMoveLink` maps `(sourceInstance, entityType, sourceId)` to `targetId` and `importId`. It records what each import created. Re-runs look up the link instead of guessing from slugs or uids.
  - **Event types**: if a link exists for the source id, update in place. If no link exists but the slug is taken by an unrelated event type, rename with `-2`, `-3`, and so on.
  - **Bookings**: `uid` is globally unique, so the spec's "identifier already belongs to a different account" rule is enforced by checking `Booking.userId` before any write. A booking owned by the target, or linked to an earlier import of this account, is updated. Any other owner means skipped with a report reason.
- **Rationale**: A mapping table is the only reliable way to know that a row was created by an earlier import, which the spec requires in FR-014.

## 10. Feature switch (FR-042)

- **Decision**: A `Feature` row with slug `account-move`, seeded `enabled = false` by a migration using `INSERT … ON CONFLICT ("slug") DO NOTHING`. The beta keeps it off. Turning it on by default for v6.5 is a later data change, not a code change.
- **Rationale**: Matches the repo's existing flag mechanism and the seeding rule in `data-prisma-feature-flags`.

## 11. Background work (export creation and import execution)

- **Decision**: Export creation and import execution each become a Tasker (`AccountMoveExportTasker`, `AccountMoveImportTasker`) with a `TriggerTasker` and a `SyncTasker`, following `packages/features/calendars/lib/tasker/`. Queue `account-move`, concurrency 2, machine `small-2x`, with the standard OOM retry.
- **Rationale**: Exporting 200 MB and importing bookings take too long for a request. The repo already has this pattern and its sync fallback covers self-hosted instances without Trigger.dev.

## 12. Cal.com import (US5)

- **Decision**: A `CalComSourceReader` in `packages/features/account-move/lib/calcom/` reads profile, schedules, event types and bookings through the Cal.com API v1 or v2 (chosen by the URL). It converts them into the same bundle structure, then the normal preview and confirm steps run. The API key lives only in memory for the request, is never logged, and is never saved (FR-039).
- **Open question**: The exact Cal.com API version to target was not pinned in the spec. The plan picks the version the repo's existing Cal.com-facing code uses; this is confirmed in the first implementation task.

## 13. Out of scope confirmations

- No API v2 endpoints (FR-045). The bundle-link endpoint is a web-app route under `apps/web/app/`, not part of `apps/api/v2`.
- No webhook history, API keys or OAuth clients (FR-008, FR-043).
- No Calendly, SavvyCal or Google appointment import (FR-044).
- **Decision (T087, recorded during implementation)**: Only the Cal.com v2 API is supported. The `cal-api-version` values are the same ones pinned in `packages/platform/constants/api.ts`: `2024-06-14` for `/v2/me` and `/v2/event-types`, `2024-06-11` for `/v2/schedules`, `2024-08-13` for `/v2/bookings`. v1 is not supported, so the URL does not choose the version.
- **Verification gap**: The endpoint paths and response shapes were written from the Cal.com v2 API as this repo uses it. They have not been checked against a live Cal.com instance, and the recorded fixtures in `tests/calcom/` are hand-written. A live check is still needed before release.
- **Mapping rule**: Fields Cal.com does not expose are left null or at the schema default (for example buffers and minimum notice are 0). They are never guessed. Connected apps are read from event-type `integrations:*` locations and listed for reconnection in the report.
- **Transport rule**: The key is sent as a Bearer header on the first hop only. Keyed requests set `maxRedirects: 0`, so a redirect fails closed instead of forwarding the key.
