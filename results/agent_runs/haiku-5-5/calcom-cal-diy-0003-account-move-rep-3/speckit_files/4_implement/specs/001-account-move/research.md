# Research: Account Move

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

No `NEEDS CLARIFICATION` markers remained in the spec. The items below resolve the technical choices. Each entry gives the decision, the reason, and the alternatives considered. Repository facts were checked by reading the code at the paths given.

## 1. Background work: Tasker pattern

- **Decision**: Use the existing Tasker layout (`types.ts`, `<Domain>Tasker.ts`, `TriggerTasker`, `SyncTasker`, `TaskService`, `trigger/config.ts`, `trigger/schema.ts`, task files). Tasks are `account-move.export-bundle`, `account-move.import-bundle` (`schemaTask`), and `account-move.expire-artifacts` (`schedules.task`, daily).
- **Rationale**: `packages/features/webhooks/lib/tasker/` and `packages/features/calendars/lib/tasker/` already do this. `packages/lib/tasker/Tasker.ts` already reads `ENABLE_ASYNC_TASKER`, so the sync fallback comes for free.
- **Config**: queue `account-move` with `concurrencyLimit: 2` for imports and `4` for exports, `machine: "medium-1x"` (imports hold a whole bundle in memory during parsing), `retry` with `maxAttempts: 3` and an `outOfMemory` machine step-up. Concurrency is an estimate and is revisited with production data (per `patterns-trigger-dev`).
- **Alternatives**: Run imports inline in the tRPC request. Rejected: a 200 MB bundle and 10-minute runs cannot fit in one request, and the spec requires a background run with a report (FR-013).

## 2. Bundle transfer: route handlers, not tRPC

- **Decision**: Upload and download use Next.js App Router route handlers (`apps/web/app/api/account-move/uploads/route.ts`, `apps/web/app/api/account-move/bundles/[token]/route.ts`). tRPC procedures carry only JSON and IDs.
- **Rationale**: tRPC transports JSON, so a 200 MB file would need base64 and would sit in memory twice. The route handler can check `Content-Length` before reading the body and stream the rest.
- **Alternatives**: Base64 in a tRPC mutation (rejected, size and memory); presigned object-store URLs (rejected, no object-store integration is needed for this change, and the spec's encryption-at-rest rule is simpler on the instance's own storage).

## 3. Zip reading and writing

- **Decision**: Add one zip library as a new dependency (candidate `fflate`, pure JavaScript, no native code). Wrap it in `BundleReader` and `BundleWriter`, which enforce: no entry path that is absolute, contains `..`, or resolves outside the archive; a 1 GB decompressed cap; a compressed-to-uncompressed ratio cap (zip-bomb guard); an entry count cap; a per-file JSON schema check with Zod before any row is touched (FR-012).
- **Rationale**: Node's `zlib` handles single streams, not zip containers. Hand-written zip parsing is the riskiest part of this feature.
- **Status**: **Needs approval** (CLAUDE.md: "Ask first: adding new dependencies"). Not added in this step.
- **Alternatives**: `adm-zip` (older, known parsing issues and synchronous reads), `jszip` (larger and loads whole archives into memory), a hand-written reader (rejected above).

## 4. Idempotency and identifiers

- **Decision**: One mapping table, `AccountMoveIdMap`, with a unique key `(targetUserId, entity, sourceId)` mapping to the new instance's ID. Event types match by slug within the target account (FR-019). Bookings match by `uid` (FR-022). Schedules match through the map, then by name.
- **Rationale**: Source IDs are used only for matching inside the bundle (FR-017), so they are stored in the map and never reused as local keys. The unique key makes re-runs produce no duplicates (SC-003).
- **Alternatives**: Keep a source ID column on each domain table (rejected: adds columns to shared tables, and Cal.diy's own tables would carry import-only data). Match schedules by name only (rejected: renames would duplicate schedules).

## 5. Booking uid ownership

- **Decision**: Booking `uid` is unique across the whole instance (`Booking.uid @unique`). A batch of bundle `uid`s is looked up in one query. If a `uid` belongs to the target account it is updated; if it belongs to a different account it is skipped with a warning (FR-023); if none exists it is created with that `uid`.
- **Rationale**: The schema makes `uid` global, so the check must be global too. A bundle must not overwrite another person's booking.
- **Alternatives**: Replace the uid (rejected: breaks reschedule and cancel links, FR-025). Update regardless of owner (rejected, spec Assumption on FR-023).

## 6. Reschedule and cancel links keep working

- **Decision**: Keep the same booking `uid` and the same instance domain. No change to the link-building code. Tests check that the existing reschedule and cancel URL formats resolve for imported bookings.
- **Rationale**: Links in Cal.diy resolve by `uid`, so FR-025 holds without new routing. This is verified by test, not assumed.
- **Alternatives**: A redirect table from old URLs (not needed for same-domain moves; a follow-up if a domain changes).

## 7. Outbound fetches (bundle link, images, Cal.com)

- **Decision**: `SafeFetch` in `packages/features/account-move/http/` wraps the existing `validateUrlForSSRF` (async, with DNS check) and `validateUrlForSSRFSync` from `packages/lib/ssrfProtection.ts`. It follows at most 5 redirects, re-checks every hop, times out after 60 seconds, enforces the byte cap while streaming, and on a non-2xx or HTML response returns the HTTP status and the first 1 KB of the body for the report (FR-031 to FR-034, SC-007, SC-009).
- **Rules by deployment**: The webhook rule decides. Self-hosted allows `http://` and private addresses; the hosted service allows only `https://` on public addresses (FR-031, spec Assumption).
- **Rationale**: The same rule already governs webhooks, so there is one place to audit.
- **Alternatives**: `fetch` with `redirect: "manual"` plus ad hoc checks (rejected: duplicates the SSRF rules and risks DNS rebinding between the check and the connection).

## 8. Credentials in the bundle

- **Decision**: The export reads each credential's key, decrypts it with the source instance's `CALENDSO_ENCRYPTION_KEY` (`packages/lib/crypto.ts`, `symmetricDecrypt`), writes it into `apps.json` inside the bundle, and the whole bundle file is encrypted at rest on the source instance with `symmetricEncrypt`. On import, the credential is re-encrypted with the target's key (`symmetricEncrypt`) before it is stored. The report, logs and responses never include credential values (FR-027, FR-055). Credential values are returned only to the owner's own settings, never through the web interface's bundle view.
- **Open risk**: The bundle link is a bearer credential for seven days, so anyone who has the link gets the credentials in the bundle. This is the central security risk in the spec (spec Assumption). A design alternative, encrypting credential values with a key carried only in the export page or a second channel, is noted but not chosen; it would make the import UX much harder and does not remove the risk. **This needs the security review the spec requires before beta.** This plan does not complete that review.
- **Alternatives**: Omit credentials and make users reconnect (rejected: FR-026 and SC-005 require apps to keep working).

## 9. Feature flag

- **Decision**: Seed `account-move` in the `Feature` table through a migration with `enabled = false` and type `OPERATIONAL`, following `agents/rules/data-prisma-feature-flags.md`. Read through `featuresRepository.checkIfFeatureIsEnabledGlobally("account-move")` (the pattern used in `packages/trpc/server/routers/viewer/me/updateProfile.handler.ts`). The flag gates all four entry points. For GA, the default flips on in v6.5 (FR-053).
- **Alternatives**: An environment variable (rejected: the spec wants a per-instance flag toggled without a deploy, and the repository already has `Feature`).

## 10. Storage and images

- **Decision**: Images from the bundle (profile photo, booking-page banner, event-type images) are downloaded with `SafeFetch` and stored through the existing helpers in `packages/lib/server/avatar.ts` (`uploadAvatar`, `uploadLogo`). Their URLs are rewritten to the new instance's location (FR-029).
- **Bundle storage**: Export and upload files go through the same storage helper, encrypted at rest, deleted by the expiry task.

## 11. Sign-up by import

- **Decision**: Sign-up accepts an optional uploaded bundle or bundle link on the sign-up page. Profile fields from the bundle (name, username if free, time zone, locale, booking-page settings) seed the new account. The email is taken from the bundle, `emailVerified` is left `null`, `role` is `USER`, `locked` is `false`, and the normal verify-email flow runs (FR-036 to FR-037). If the email already exists, nothing is created and the person is told to sign in and use *Import into my account* (FR-038).
- **Alternatives**: Honour the PRD's skip of email verification (rejected: bundles are unsigned, see the spec Assumption on FR-036).

## 12. Admin import and set-password

- **Decision**: Admin import accepts many bundles in one operation. Each bundle creates one account with `role` (`ADMIN` or `USER`) and `locked` from the bundle (FR-040). The set-password email reuses the forgot-password template in `packages/emails/templates/forgot-password-email.ts` (FR-042). Existing emails are skipped with a reason, and the other bundles continue (FR-041).
- **Permission**: `UserPermissionRole.ADMIN` checked in the tRPC router and again in `page.tsx` for the Account moves admin page, not in `layout.tsx` (CLAUDE.md).

## 13. Cal.com converter

- **Decision**: `CalComImportService` reads profile, schedules, event types and bookings from the Cal.com v2 API using the user's API key through `SafeFetch`, maps them to the same bundle DTOs, and runs the standard pipeline. The API key is held in memory for the run and is never written to a record, log or report (FR-045). The report lists every app the user must reconnect (FR-046). The Cal.com address defaults to the cloud API and can be changed for self-hosted Cal.com (FR-043).
- **Alternatives**: Ask users to export from Cal.com (not possible through the API).

## 14. Testing approach

- **Decision**: Unit tests for `BundleReader` (path traversal, zip bomb, schema failures, missing file), `SafeFetch` (redirect hops, private IP, timeout, excerpt), the id map and step logic. Integration tests against the test database for the import pipeline (re-run without duplicates, booking owner protection, lock refusal). tRPC router tests for ownership (SC-004). Route handler tests for same 404 on wrong, expired and missing links, and for size refusal before any body is read. Test commands: `TZ=UTC yarn vitest run <path>`.
- **Type check**: `yarn type-check:ci --force` before every PR (CLAUDE.md).

## 15. Pending decisions (not blocking the plan)

- Exact `fflate` vs another zip library: decided at approval time.
- Final name and location of the sign-up handler and the sign-up view: confirmed in the first tasks run, since the plan records the intended touch points only.
- Whether to ship the Cal.com converter in the same release as the other entry points, or behind a second flag. Recommended: same flag, last PR in the split (see plan.md PR Split).
