# Research: Account Move

All Technical Context unknowns resolved. Decisions were made autonomously (no reviewer available).

## R1 — Background execution
- **Decision**: Trigger.dev Tasker pattern (`AccountMoveTasker` → Trigger / Sync fallback), tasks `account-move.export` and `account-move.import`, own queue (`concurrencyLimit: 5`, `medium-1x` machine, OOM retry larger).
- **Rationale**: Repo rule (`patterns-trigger-dev.md`); Sync fallback honours `ENABLE_ASYNC_TASKER=false` for self-hosters. Matches the spec's "existing background-task runner".
- **Alternatives**: Legacy `packages/features/tasker` internal/redis tasker — rejected: no per-step timing/retry config and weaker for long jobs.

## R2 — Bundle storage
- **Decision**: `BundleStorage` interface with a DB-backed implementation (chunked `bytea` rows keyed by export/import id), size-capped by `ACCOUNT_MOVE_MAX_BUNDLE_MB`. Streaming read/write.
- **Rationale**: Repo has no generic object store (avatars live in `Avatar.data`); self-hosters need zero extra infra.
- **Alternatives**: S3 — not guaranteed configured; local disk — breaks on serverless/multi-instance. The interface allows adding S3 later.

## R3 — Zip handling
- **Decision**: Use a maintained streaming zip lib (`fflate` streaming API; verify not already a dependency first — ask before adding). Guards: reject absolute/`..`/backslash/symlink entries, allow-list file names (`manifest.json`, `profile.json`, `schedules.json`, `event-types.json`, `apps.json`, `bookings.json`, `webhooks.json`), cap per-entry and total decompressed size (e.g. 5× limit), cap entry count.
- **Rationale**: Bundle is untrusted; zip-slip and zip-bomb are the main risks.
- **Alternatives**: Tar — spec mandates zip (`.calmove`).

## R4 — Outbound fetching (FR-023–025)
- **Decision**: One `OutboundFetcher` wrapping `validateUrlForSSRF` from `packages/lib/ssrfProtection.ts`; manual redirect loop (≤5, re-validate each hop), 60 s `AbortSignal` timeout, streaming byte cap, optional DNS-pinning to the validated IP to defeat rebinding. Failure result carries `{status, excerpt}`; excerpt is first 1 KB, stored as plain text, shown to admins always and to others only when destination is public (stored with a `destinationIsPublic` flag; filtered at read time).
- **Rationale**: Existing rules already encode self-hosted-vs-cloud and always-blocked metadata endpoints (webhook rule). Reuse = FR-024 for free.
- **Alternatives**: Per-call-site fetches — rejected, violates "one fetching component".

## R5 — Profile export without secrets (FR-004)
- **Decision**: Select all `User` scalar columns via a Prisma `select` built from `Prisma.UserScalarFieldEnum` minus a **deny-list** (`password` relation, `twoFactorSecret`, `backupCodes`, `identityProvider*`, tokens, `apiKeys`, etc.), plus a unit test that fails when a new `User` column is not classified as `exported`, `denied` or `import-blocked`. A **separate import allow-list** applies to profile import.
- **Rationale**: Spec wants no hand-picked field list on export yet zero secrets; the classification test forces a conscious choice for new columns. Import is allow-list only, so new sensitive columns can never be imported by default.
- **Alternatives**: Pure deny-list on import — rejected (fail-open).

## R6 — App credential re-protection (FR-015)
- **Decision**: Credential secrets travel in `apps.json` encrypted with the *source instance* key (never plaintext). On import, attempt decrypt with the target's key; success → re-encrypt with the target key (`symmetricEncrypt` / keyring); failure → app listed as "reconnect needed". Secrets are never logged, previewed, reported, or returned by tRPC.
- **Rationale**: Works out of the box for same-key moves (typical self-hosted); safe fallback otherwise. Satisfies SC-005 ("zero secrets beyond re-protectable app connections").
- **Alternatives**: Passphrase-protected bundle — better security, deferred (out of spec scope).

## R7 — Idempotency & ownership (FR-013/014, SC-004/009)
- **Decision**: Event types matched on `(userId, slug)`; bookings matched on `uid`. Every write goes through repositories that take `targetUserId` and `where` clauses include ownership; foreign-owned `uid` → skipped + warning. All IDs in the bundle are remapped through an in-memory `idMap` per step; nothing is written using source IDs. Per-target-user advisory lock (`pg_advisory_xact_lock` on user id) serialises concurrent imports; second attempt is rejected with a clear status.
- **Rationale**: Directly implements spec decisions; map-based remap prevents crafted references from touching others' rows.

## R8 — No side effects on booking import (FR-017/018)
- **Decision**: Bookings are written by a dedicated `BookingsStep` using repositories directly (not `handleNewBooking`/`handleConfirmation`), so no email/SMS/webhook/calendar code path is reachable. Webhooks created with `active=false`. Unit test asserts the step module imports none of the emails/webhook/calendar-event modules.
- **Alternatives**: Reuse booking handlers with a "silent" flag — rejected, too many side effect branches.

## R9 — Sign-up email verification (FR-021)
- **Decision**: Instance setting `ACCOUNT_MOVE_TRUSTED_SOURCES` (comma-separated origins). Email is marked verified only if the **pull link's origin**, as observed by the server, is in that allow-list. The manifest's `sourceInstanceUrl` and the bundle's verified flag are never used, and uploaded files never grant verification. Otherwise the normal verification email is sent.
- **Rationale**: Origin of a pull link is observed by the server, not forgeable by bundle contents.

## R10 — Admin import (FR-020)
- **Decision**: tRPC `admin.accountMove.importAccounts` under `authedAdminProcedure`; creates user (role/locked from bundle), then runs the shared import with `target=newUser, allowPrivilegedProfile=true`; sends the existing password-reset ("Set your password") email via `passwordResetRequest`. Per-bundle failures do not stop the batch.

## R11 — Cal.com import (FR-022)
- **Decision**: `CalComConverter` calls Cal.com API v2 (`/me`, `/schedules`, `/event-types`, `/bookings`) through `OutboundFetcher`, key only in the `Authorization` header. Conversion runs inline in the tRPC mutation (paginated, with caps) and the result is stored as an upload source; the key is never put in a task payload, DB row or log. Re-run asks for the key again.
- **Alternatives**: Task payload carrying key — rejected (FR-022).

## R12 — Feature flag & config
- **Decision**: `account-move` in `AppFlags` + seed migration (`enabled=false`); checked in tRPC middleware and each page.tsx. `ACCOUNT_MOVE_MAX_BUNDLE_MB` read in a single `getAccountMoveConfig()`; added to `.env.example` and `environment.d.ts`.

## R13 — Retention
- **Decision**: Daily cron route `api/cron/account-move-cleanup` (existing cron convention, `CRON_API_KEY`) deletes exports >7 days, sources >30 days. Bundle-link route also checks `expiresAt` so it is correct between cron runs.

## R14 — Metrics (FR-029)
- **Decision**: Structured logger events (`logger.getSubLogger({prefix:["account-move"]})`) with step timings; counters stored via existing analytics where present, otherwise derived from `AccountImport`/`AccountExport` rows (way in, timestamps, rerun count) — no new metrics infra.
