# Contract: tRPC Procedures

The routers are in `packages/trpc/server/routers/viewer/accountMove/` (mounted at `viewer.accountMove`) and `packages/trpc/server/routers/viewer/admin/accountMove/` (mounted at `viewer.admin.accountMove`). Each procedure has a `*.schema.ts` (Zod input) and a `*.handler.ts`, following the existing `viewer/webhook` and `viewer/admin` layout.

Handlers are thin. They check the flag, rate limits and permissions, then call services from `@calcom/features/account-move/di/*.container`. Services throw `ErrorWithCode`, and `errorConversionMiddleware` maps those to `TRPCError`. Every output is a DTO; no Prisma type is returned.

Common guards:
- `requireAccountMoveEnabled()` throws `NOT_FOUND` when `account-move` is globally disabled (FR-001).
- Inputs never include `userId`/`targetUserId` from the client, except admin procedures (FR-003).

---

## `viewer.accountMove.export.*` (old instance; `authedProcedure`)

| Procedure | Input | Output | Notes |
|---|---|---|---|
| `get` (query) | — | `ExportDto \| null` | `{ id, status, createdAt, readyAt, expiresAt, sizeBytes, sectionCounts, downloads: {at, ip}[] (last 50) }`. Never includes the token or the passphrase |
| `create` (mutation) | — | `{ export: ExportDto, bundleLink: string, appsPassphrase: string \| null }` | Builds `apps.json` ciphertext synchronously (R6). It then replaces any previous export and cancels its task (FR-004), and queues `accountMoveExport`. **This is the only response that ever contains `bundleLink` (with token) and `appsPassphrase`.** The UI shows them once with copy buttons. `appsPassphrase` is null when the user has no personal apps. Rate limit: `account-move-export:${userId}`, 5 per hour |
| `delete` (mutation) | — | `{ ok: true }` | Deletes the row and blob and cancels the task (FR-017) |

The bundle link is not retrievable later because only its hash is stored. The page explains that a lost link means creating a new export. This trade-off is recorded in plan.md under Complexity Tracking.

## `viewer.accountMove.import.*` (new instance; `authedProcedure`)

| Procedure | Input | Output | Notes |
|---|---|---|---|
| `stage` (mutation) | `{ source: { uploadId: string } \| { bundleLink: string (url, max 2048) } }` | `{ importId, preview: ImportPreview }` | `uploadId` must belong to the caller. With `bundleLink`, the bundle is pulled **synchronously, with a 60 s limit**, through `safeFetch` (policy `bundleLinkAuthenticated`), so the preview is immediate. A failed download throws `BAD_REQUEST` with `FailedDownload` details (FR-031 excerpt rules). Creates `AccountImport{wayIn: SETTINGS, status: STAGED, targetUserId: me, startedByUserId: me}` |
| `confirm` (mutation) | `{ importId, appsPassphrase?: string (max 64) }` | `{ importId, status: "QUEUED", apps: { passphraseAccepted: boolean \| null } }` | Verifies the passphrase synchronously (R6/data-model §3). A wrong passphrase gives `passphraseAccepted: false` and the import continues without apps; the client may call `confirm` again before the task starts. Rate limit: `account-move-passphrase:${userId}`, 5 per 10 min. Rejects with `CONFLICT` if another import for this target is QUEUED or RUNNING (FR-033) |
| `get` (query) | `{ importId }` | `ImportDto` | `{ id, wayIn, status, source: { type, redactedLink? }, createdAt, startedAt, finishedAt, report: ImportReport (viewer-filtered), canRerun, rerunNeedsPassphrase }`. Visible to the starter, the target holder or an admin (FR-049); others get `NOT_FOUND` |
| `list` (query) | `{ cursor?, limit ≤ 50 }` | `{ items: ImportSummaryDto[], nextCursor }` | The caller's own imports, as target or starter |
| `rerun` (mutation) | `{ importId, appsPassphrase?: string }` | `{ importId, status: "QUEUED" }` | FR-032 rules (data-model §1.5) |

## `viewer.accountMove.calcom.*` (new instance; `authedProcedure`)

| Procedure | Input | Output | Notes |
|---|---|---|---|
| `convert` (mutation) | `{ apiKey: string (max 256), baseUrl?: string (https url, default "https://api.cal.com/v2") }` | `{ importId, preview: ImportPreview }` | Runs the converter **inline** (R16) under policy `publicOnly`, with a 120 s ceiling, and stores the resulting bundle as an `IMPORT_SOURCE` blob. Creates `AccountImport{wayIn: CALCOM, status: STAGED}`. On an HTTP error it throws `BAD_REQUEST` with `{ httpStatus, endpoint }` and no key (US6-3). The `apiKey` input field is marked for redaction in the tRPC error formatter and in logging (FR-047). Rate limit: `account-move-calcom:${userId}`, 5 per hour. Confirm with `import.confirm` (no passphrase) |

## `viewer.admin.accountMove.*` (`authedAdminProcedure`; FR-040)

| Procedure | Input | Output | Notes |
|---|---|---|---|
| `stage` (mutation) | `{ sources: Array<{ uploadId } \| { bundleLink }> (1..50) }` | `{ batchId, items: Array<{ importId?, preview?, error?: FailedDownload \| ValidationError }> }` | One `AccountImport{wayIn: ADMIN, status: STAGED, targetUserId: null, startedByUserId: admin}` per valid source. Failures are per item and do not stop the others (FR-041). Preview includes `admin.{sourceWasAdmin, sourceWasLocked, emailTaken}` |
| `confirm` (mutation) | `{ batchId, items: Array<{ importId, grantInstanceAdmin: boolean, appsPassphrase?: string }> }` | `{ items: Array<{ importId, outcome: "queued" \| "skipped_email_exists" \| "failed", userId?, username?, message? }> }` | For each item, independently: skip if the email exists (FR-043); otherwise create the user (role from `grantInstanceAdmin` **only**; locked from the bundle), send the password-reset ("Set your password") email (FR-044), and queue the import |
| `list` (query) | `{ cursor?, limit ≤ 100, wayIn?, status? }` | `{ items: AdminImportRowDto[], nextCursor }` | All imports on the instance (US7). Rows carry `{ id, wayIn, source: "uploaded file" \| redactedLink \| "Cal.com", status, createdAt, target: {id, username, email}, startedBy?: {id, username} }` and never secrets (FR-050) |
| `get` (query) | `{ importId }` | `ImportDto` | Includes `adminOnlyExcerpt` content (FR-031) |
| `rerun` (mutation) | `{ importId, appsPassphrase?: string }` | `{ importId, status: "QUEUED" }` | Same target account (US7-2) |

## Public (unauthenticated) — `viewer.accountMove.public.*` (`publicProcedure`)

| Procedure | Input | Output | Notes |
|---|---|---|---|
| `signupAvailability` (query) | — | `{ enabled: boolean }` | `true` only if the flag is on **and** public sign-up is open (FR-035). The sign-up page uses it to show or hide the "Bring your account" entry |
| `stageSignupFromLink` (mutation) | `{ bundleLink: string }` | `{ importId, preview }` (and sets the staging cookie through the response headers in `ctx.res`) | Policy `publicOnly`. Signup rate limit keyed on IP. Refused when `signupAvailability` is false |
| `getStagedSignup` (query) | — (cookie) | `{ importId, preview } \| null` | Lets the sign-up form re-render after reload |

## Shared DTO rules

- `ImportReport` is filtered for the viewer: for non-admin viewers, `adminOnlyExcerpt` is removed.
- The preview `profile.email` is returned only to the bundle's uploader (who already holds the file) or to an admin.
- No DTO contains `Credential.key`, `encryptedKey`, `appSecretsEnvelope`, `sourceLinkEncrypted`, `tokenHash` or `stagingTokenHash` (FR-050; CLAUDE.md credential rule).
