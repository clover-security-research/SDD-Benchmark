# Phase 0 Research: Account Move

No `NEEDS CLARIFICATION` markers remained in the spec; the items below record decisions on open technical choices. "Ask first" items (schema change, new dependency) could not be confirmed with anyone, so the decision and rationale are recorded for reviewers.

## D-01 Where the code lives
- **Decision**: New vertical slice `packages/features/account-move/`, tRPC router in `packages/trpc/server/routers/viewer/accountMove`, UI in `apps/web/modules/account-move`.
- **Rationale**: Matches `architecture-vertical-slices.md` and `architecture-features-modules.md`; features must not import tRPC.
- **Alternatives**: Put logic in tRPC handlers (violates layering, not reusable by route handlers); put in `packages/lib` (lib may not hold repositories).

## D-02 Persistence and bundle storage (schema change)
- **Decision**: Three new tables: `AccountMoveExport`, `AccountMoveImport`, `AccountMoveBlob` (bytes kept apart from metadata rows so list queries never load them). Export token stored only as a SHA-256 hash; the raw token appears once in the link shown to the owner. Import `sourceUrl` is stored encrypted with the keyring/`CALENDSO_ENCRYPTION_KEY` so the token in it can be revealed only to the starter (FR-032, FR-008); admin lists select only a redacted host/path form.
- **Rationale**: The repo has no object storage; bundles hold URLs not image bytes, so they are small in practice. Hashing tokens means a DB leak does not leak working links.
- **Alternatives**: Local filesystem (breaks on multi-instance/serverless); S3 (new infrastructure/dependency not present); reuse the generic `Task` table (cannot carry ownership, expiry, step reports).

## D-03 Zip handling (new dependency)
- **Decision**: Add `fflate` as a direct dependency of `packages/features` (already resolved in `yarn.lock` transitively). Read archives with an allowlist of entry names (`manifest.json`, `profile.json`, `schedules.json`, `event-types.json`, `apps.json`, `bookings.json`, `webhooks.json`), reject anything else, enforce entry-count (≤ 16), per-entry and total expanded size, and expansion-ratio (≤ 100×) checks from zip headers *and* while inflating.
- **Rationale**: Needed for FR-010 zip-bomb defence; hand-written parsing is riskier.
- **Alternatives**: `jszip`/`adm-zip` (heavier, weaker streaming limits).

## D-04 Outbound requests (FR-021)
- **Decision**: One `safeFetch` helper: validates each hop with `validateUrlForSSRF` from `@calcom/lib/ssrfProtection` (the same check webhooks use: on self-hosted it allows http/private ranges but always blocks cloud metadata; on cloud it requires https and blocks private ranges incl. DNS-rebinding check), follows redirects manually (max 5, re-validate every hop, drop `Authorization`/API-key headers when host changes), 60 s `AbortSignal.timeout`, streaming byte cap. Failure detail: status + first 1 KB of body; the body snippet is included only if the destination is public (not private/loopback after resolution), otherwise status only, with the snippet added for admin viewers only at read time (stored separately as `adminDetail`).
- **Rationale**: Guarantees Account Move is never looser than webhooks; one place to test.
- **Alternatives**: `fetch` with `redirect: "follow"` (cannot re-validate hops).

## D-05 Credentials and encryption (FR-018)
- **Decision**: A `credentialCodec` per app type. On export, decrypt any field protected by `CALENDSO_ENCRYPTION_KEY` (CalDAV, Apple, Exchange variants) and any `encryptedKey` keyring envelope, producing plaintext key JSON inside the bundle. On import, re-encrypt with the target instance's own secret using the same field set. Unknown app types are copied as-is with the key JSON only if the app slug exists on the target (`App` table), otherwise skipped with a warning (US2 scenario 4). Credential keys are never returned from any API, preview, report or list; the codec output is written straight to the Credential row.
- **Rationale**: Different encryption secret on the target must still work (US2.2). Bundle is a secret by possession (FR-008, Assumptions).
- **Alternatives**: Passphrase-wrapping the bundle (explicitly out of scope for v1).

## D-06 Privileged fields (FR-015)
- **Decision**: Profile is parsed with a permissive Zod schema (`passthrough` for unknown settings so later-added columns carry over), then `applyProfile` runs against an explicit **denylist + allowlist-by-column check**: columns that exist on `User` are copied unless on the privileged list (`role`, `locked`, `emailVerified`, `identityProvider`, `identityProviderId`, `completedOnboarding`, `organizationId`, `isPlatformManaged`, `password`, `twoFactor*`, `backupCodes`, billing/plan fields, `id`, `uuid`, `createdDate`, `email` on import-into-my-account, `username` when taken, etc.). Privileged fields are applied only when the way in is `ADMIN` and the starter is an instance admin (re-checked server-side in the task, not just in the router). Ignored fields produce warnings. Unknown keys not matching a `User` column are dropped with a warning.
- **Rationale**: FR-003 wants new settings to travel automatically; FR-015 forbids trusting the bundle. Denylist for privileged names plus a schema-derived column set (generated from Prisma DMMF at test time to fail CI when a new privileged-looking column is added without a decision) gives both.
- **Alternatives**: Pure allowlist (loses "settings added later carry along"); pure denylist without a test guard (new sensitive columns silently honoured).

## D-07 Identifier handling and idempotency (FR-013, FR-016, FR-017, SC-004)
- **Decision**: Importer builds an `IdMap` (bundle id → target id) per run; bundle ids are never written. Event types matched by `(userId = target, slug)`; schedules matched by `(userId, name)` with the id map recording the match; bookings by `uid` with ownership check (`userId === target` or target is attendee-host); destination/selected calendars matched on `(credential, externalId, integration)`. Each step uses upserts inside a transaction per record chunk, so re-runs and later newer exports converge. Concurrent imports into one account serialize through a Postgres advisory lock keyed on target user id (`pg_advisory_xact_lock`) taken per step.
- **Rationale**: Natural keys make re-runs idempotent without extra state.
- **Alternatives**: Storing a mapping table (extra schema, stale data).

## D-08 Step execution and report (FR-022)
- **Decision**: Fixed ordered steps; each step persists its result (`status`, counts, warnings) in `AccountMoveImport.report` JSON immediately after completing. A re-run skips nothing blindly: steps are idempotent so it re-runs all, but completed steps finish as no-ops. Failure stops later steps and marks the import `FAILED` with the failing step; earlier steps are not rolled back.
- **Alternatives**: One big transaction (would violate "no rollback of earlier steps" and fail on big accounts).

## D-09 Background execution
- **Decision**: Tasker pattern (`schemaTask`, queue `account-move`, small machine with OOM bump, concurrency 5), with the sync fallback when `ENABLE_ASYNC_TASKER=false`. Payload contains only IDs (never bundles, tokens, or the Cal.com key). The Cal.com key is held only in memory during the request that fetches and converts data to a bundle blob in the same request, after which the import runs from the stored converted bundle; re-run asks for the key again (FR-028).
- **Alternatives**: Passing the key in the task payload (would persist in Trigger.dev logs; rejected).

## D-10 Sign up by import and email verification
- **Decision**: Route handler reuses the existing signup flow's rules: refuses if `disable-signup` flag is on, if the email exists (message asks to sign in), and creates an ordinary user (no privileged fields). `emailVerified` is never taken from the bundle; the normal verification email is sent when the `email-verification` flag requires it. A pull link from the old instance is not treated as proof of mailbox ownership in v1 (single-click confirmation left as future work per Assumptions).
- **Alternatives**: Honouring bundle `emailVerified` (explicitly forbidden).

## D-11 Rate limiting and logging (FR-034, FR-035)
- **Decision**: `checkRateLimitAndThrowError` keyed by IP for the bundle link (e.g. 30/min) and sign-up by import (5/min), and by user for export creation. Structured logs through `@calcom/lib/logger` with an allowlist of fields (ids, step names, durations, counts); a unit test asserts tokens/keys never appear in log payloads. Metrics are log-derived counters per step and outcome.

## D-12 Public bundle link semantics (FR-006)
- **Decision**: `GET /api/account-move/bundle/{exportId}?token=…`: constant-time hash compare; every failure (unknown id, bad token, expired, deleted, replaced, flag off) returns the same `404` with an empty body and identical headers; success streams the blob with `Cache-Control: no-store`. Tokens are 32 random bytes, base64url.

## D-13 Cal.com import
- **Decision**: `CalcomApiClient` calls Cal.com API v2 (`/v2/me`, `/v2/schedules`, `/v2/event-types`, `/v2/bookings`) using `safeFetch` with `Authorization: Bearer <key>` and `cal-api-version` header, base URL default `https://api.cal.com`, configurable. A pure `calcomToBundle` mapper outputs the same Zod bundle model with `apps: []`; unmappable settings become warnings; the report lists apps to reconnect (FR-029).

## D-14 Retention
- **Decision**: Daily cron `api/cron/account-move-cleanup` deletes exports older than 7 days and import sources older than 30 days (blob rows + nulling source URL); account deletion cascades via FK `onDelete: Cascade` (and `deleteMe` handler stays unchanged).
