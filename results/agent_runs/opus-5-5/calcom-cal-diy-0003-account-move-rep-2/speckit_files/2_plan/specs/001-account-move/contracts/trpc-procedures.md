# Contract: tRPC Procedures

**Feature**: 001-account-move.

**Router**: a new top-level viewer sub-router `accountMove`, in `packages/trpc/server/routers/viewer/accountMove/_router.tsx`. Registering it takes three steps:

1. Register it in `packages/trpc/server/routers/viewer/_router.tsx`.
2. Add `"accountMove"` to the endpoint list in `packages/trpc/react/shared.ts`.
3. Add `apps/web/pages/api/trpc/accountMove/[trpc].ts`.

Each procedure has a `*.schema.ts` / `*.handler.ts` pair. Handlers are thin: they check the flag, apply the rate limit, and call a service from the DI container.

When the `account-move` flag is off, every handler throws `NOT_FOUND`. Services raise `ErrorWithCode`; `errorConversionMiddleware` converts it.

No response ever contains credential keys, link tokens (except `getExport.bundleLink` for the owner), move codes (except the one-time `createExport` response), API keys or unredacted source URLs.

## User procedures (`authedProcedure`)

| Procedure | Type | Input (Zod) | Output | Rules |
|---|---|---|---|---|
| `createExport` | mutation | `{}` | `{ exportUid, status: "PENDING", moveCode: string, expiresAt }` | Replaces any existing export of the caller (FR-011). The move code is returned **only here**, once (FR-007). Rate limit `core` `accountMove:export:{userId}`. Enqueues `account-move.run-export`. |
| `getExport` | query | `{}` | `null \| { exportUid, status, sizeBytes?, sectionCounts?, createdAt, readyAt?, expiresAt, bundleLink?: string }` | Caller's own export only. `bundleLink` is present only when `READY`. |
| `deleteExport` | mutation | `{}` | `{ ok: true }` | Deletes the blob, sets status `DELETED`, and the link stops working immediately (FR-011). |
| `createImportFromUpload` | mutation | `{ uploadId: uuid, uploadToken: string }` | `{ importUid }` | `wayIn = SETTINGS`, target = caller (FR-033). The upload must be complete, owned by the caller and unattached. Status `VALIDATING`; enqueues intake. |
| `createImportFromLink` | mutation | `{ link: z.string().url().max(2048) }` | `{ importUid }` | Same as above with `sourceKind = LINK`. The link is stored encrypted and redacted. |
| `getImport` | query | `{ importUid }` | `{ importUid, wayIn, status, sourceKind, sourceUrlRedacted?, preview?, report?, moveCodeState, createdAt, startedAt?, finishedAt?, canRerun: boolean }` | Visible to the target user or an instance admin (FR-034). Anyone else gets `NOT_FOUND`. |
| `verifyMoveCode` | mutation | `{ importUid, moveCode: z.string().max(64) }` | `{ valid: boolean }` | Lets the UI warn before confirming. Rate limit `core` `accountMove:moveCode:{userId}`. Nothing is stored. |
| `confirmImport` | mutation | `{ importUid, moveCode?: string }` | `{ importUid, status: "QUEUED" }` | Requires `AWAITING_CONFIRMATION` and target = caller. Unwraps the bundle key with the move code, re-seals the app secrets with the instance key, sets `moveCodeState`, and enqueues `account-move.run-import`. Refused with `CONFLICT` if another import for this account is `QUEUED` or `RUNNING` (FR-028). |
| `rerunImport` | mutation | `{ importUid }` | `{ importUid, status: "QUEUED" \| "VALIDATING" }` | Target user or admin. Requires `COMPLETED` or `FAILED`. Uses the stored blob. If the blob has expired and `sourceKind = LINK`, it re-downloads (`VALIDATING`); otherwise it fails with `PRECONDITION_FAILED` and `code: "new_link_required"`. |
| `listMyImports` | query | `{ cursor?: number, limit?: 1..50 }` | `{ items: ImportListItem[], nextCursor? }` | Imports where `targetUserId = caller`. |

`ImportListItem = { importUid, wayIn, status, sourceKind, sourceUrlRedacted?, createdAt, finishedAt?, counts?: { created, updated, skipped, conflicts, warnings } }`

## Admin procedures (`authedAdminProcedure`)

| Procedure | Type | Input | Output | Rules |
|---|---|---|---|---|
| `adminCreateImports` | mutation | `{ sources: Array<{ uploadId, uploadToken } \| { link }> }` (1..50) | `{ batchId, imports: Array<{ importUid }> }` | `wayIn = ADMIN` and `startedByUserId = admin`; one import per source; target null until confirmation. Each import goes through intake → `AWAITING_CONFIRMATION`. |
| `adminGetBatch` | query | `{ batchId }` | `{ imports: Array<{ importUid, status, preview?, report? }> }` | The preview shows `wasInstanceAdmin`, `wasLocked`, `emailAlreadyExists` and username availability. |
| `adminConfirmImports` | mutation | `{ batchId, items: Array<{ importUid, include: boolean, grantAdmin: boolean (default false), moveCode?: string }> }` | `{ results: Array<{ importUid, outcome: "queued" \| "skipped_email_exists" \| "skipped_by_admin" \| "rejected", reason? }> }` | For each included bundle: if the email exists, skip with a reason and continue with the others (US4-AS4). Otherwise create the user from the profile allowlist plus the bundle email, with `locked` from the bundle, `role = ADMIN` only when `grantAdmin`, and `emailVerified = null`. Then send "Set your password" and queue the import. Each account is created in its own transaction, so one failure does not roll back the others. |
| `adminListImports` | query | `{ cursor?, limit?: 1..100, status?, wayIn? }` | `{ items: Array<ImportListItem & { targetUser?: { id, email, username }, startedBy?: { id, email } }>, nextCursor? }` | All imports on the instance (FR-034, US4-AS6). Source links are shown redacted. |
| `adminRerunImport` | mutation | `{ importUid }` | same as `rerunImport` | Any import. |

## Errors (codes surfaced to UI, translated in `common.json`)

| Code | When |
|---|---|
| `account_move_disabled` → `NOT_FOUND` | Flag off |
| `bundle_too_large` | Packed or unpacked size over the limit |
| `bundle_invalid` / `bundle_unsupported_version` | Bad ZIP, missing manifest, wrong version |
| `bundle_download_failed` | Download error. The report holds `download.status` and `download.excerpt` (≤1 KB, plain text) and a redacted URL. |
| `outbound_url_refused` | Link rejected by the outbound rules |
| `import_already_running` → `CONFLICT` | One import per account |
| `new_link_required` → `PRECONDITION_FAILED` | Re-run after the stored copy has expired, with no re-downloadable link |
| `email_exists` | Sign-up or admin with an existing email |
