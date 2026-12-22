# Contract: tRPC Procedures

**Location**: `packages/trpc/server/routers/viewer/accountMove/_router.ts` (mounted as `viewer.accountMove`) and `packages/trpc/server/routers/viewer/admin/accountMoves/_router.ts` (mounted as `viewer.admin.accountMoves`). Each procedure has a `*.schema.ts` (Zod input) and a `*.handler.ts` that calls a DI container getter. Handlers contain no business logic and no Prisma.

Every procedure goes through `accountMoveEnabledMiddleware`, which throws `TRPCError NOT_FOUND` when the `account-move` flag is off. The `errorConversionMiddleware` converts `ErrorWithCode` to `TRPCError`. Outputs are DTOs from `packages/lib/dto/accountMove/` and never contain `credential.key`, token hashes, encrypted fields, move codes (except `revealMoveCode`) or raw bundle URLs.

## DTOs (summarised)

```ts
type AccountExportStatusDto = "PENDING" | "BUILDING" | "READY" | "FAILED";
interface AccountExportDto {
  uid: string; status: AccountExportStatusDto; sizeBytes: number | null;
  createdAt: string; expiresAt: string; readyAt: string | null; failureCode: string | null;
  bundleLink: string | null;          // full link, owner-only, null unless READY
  hasAppSecrets: boolean;             // whether a move code is needed for apps
  downloads: { count: number; last: Array<{ at: string; via: "LINK" | "OWNER"; ipAddress: string }> }; // last 20
  tokenSharingWarning: true;          // UI shows the provider-token-rotation warning (edge case)
}

type ImportWayInDto = "SETTINGS" | "SIGNUP" | "ADMIN" | "CALCOM";
type ImportStatusDto = "ANALYZING" | "PREVIEW_READY" | "ANALYSIS_FAILED" | "QUEUED" | "RUNNING"
  | "COMPLETED" | "COMPLETED_WITH_WARNINGS" | "FAILED" | "SKIPPED" | "ABANDONED";
type StepNameDto = "PROFILE" | "SCHEDULES" | "EVENT_TYPES" | "APPS" | "BOOKINGS" | "IMAGES" | "WEBHOOKS";

interface ImportPreviewDto {
  source: { instanceUrl: string; exportedAt: string; generator: string; formatVersion: 1 };
  profile: { changes: Array<{ field: string; from: string | null; to: string | null }>; usernameOutcome: "applied" | "kept_existing" | "alternative"; username: string | null };
  sections: Record<Exclude<StepNameDto, "PROFILE">, { create: number; update: number; skip: number; rename: number }>;
  items: Array<{ section: StepNameDto; ref: string; label: string; action: "create" | "update" | "skip" | "rename"; reasonCode?: ReportCode; newSlug?: string }>; // paginated client-side, capped 5,000
  apps: { requiresMoveCode: boolean; list: Array<{ appId: string; available: boolean }> };
  warnings: Array<{ code: ReportCode; ref?: string }>;
}

interface StepReportDto { name: StepNameDto; status: "PENDING" | "RUNNING" | "SUCCEEDED" | "FAILED";
  created: number; updated: number; skipped: number; durationMs: number | null;
  warnings: ReportEntry[]; conflicts: ReportEntry[]; renamed: Array<{ from: string; to: string }>; failureCode?: string }
interface ReportEntry { code: ReportCode; ref?: string; label?: string }

interface FetchDiagnosticsDto { httpStatus: number | null; contentType: string | null;
  classification: "sign_in_page" | "proxy_error" | "not_found" | "expired_or_invalid_link" | "html_page"
    | "not_a_bundle" | "too_large" | "timeout" | "blocked_destination" | "dns_failure" | "tls_error" | "too_many_redirects";
  bodyExcerpt: string | null;  // ≤1 KB plain text; null for blocked destinations (FR-034)
  hintKey: string }            // i18n key, e.g. "account_move_hint_link_returned_web_page"

interface AccountImportDto { uid: string; wayIn: ImportWayInDto; sourceType: "UPLOAD" | "LINK" | "CALCOM";
  sourceDisplay: string;       // masked link (D9) | uploaded file name | Cal.com base URL
  status: ImportStatusDto; target: { userId: number; email: string; name: string | null } | null;
  startedBy: { userId: number; email: string } | null;
  createdAt: string; finishedAt: string | null; canRerun: boolean; rerunNeedsSource: boolean; rerunNeedsApiKey: boolean;
  preview: ImportPreviewDto | null; steps: StepReportDto[]; diagnostics: FetchDiagnosticsDto | null;
  recommendations: Array<"reenable_2fa" | "reconnect_apps" | "review_webhooks"> }
```

`ReportCode` is a closed list: `slug_renamed`, `event_type_updated`, `booking_owned_by_other`, `slot_already_booked`, `event_type_missing`, `reconnect_needed`, `app_not_available`, `move_code_missing`, `move_code_wrong`, `image_skipped`, `webhook_url_not_allowed`, `webhook_secret_not_imported`, `ooo_redirect_not_imported`, `username_taken`, `unknown_file_ignored`, `ignored_field`, `two_factor_not_carried`, `credential_shared_warning`.

## `viewer.accountMove` (authedProcedure; scoped to `ctx.user.id`)

| Procedure | Type | Input | Output | Notes |
|-----------|------|-------|--------|-------|
| `export.get` | query | — | `AccountExportDto \| null` | The active export. |
| `export.create` | mutation | — | `{ export: AccountExportDto; moveCode: string }` | Replaces any active export atomically (FR-007), creates the export, generates the move code (returned **once** here) and dispatches `buildExport({ exportId })`. Rate limited per user (5/hour). |
| `export.revealMoveCode` | mutation | — | `{ moveCode: string }` | Owner-only and `READY`/`BUILDING` only. Audit-logged without the value. |
| `export.delete` | mutation | — | `{ ok: true }` | Deletes the file, nulls the token and code, and makes the link invalid immediately. |
| `import.createDraft` | mutation | `{ source: { type: "upload"; fileId: string } \| { type: "link"; url: string (≤2048) } }` | `{ importUid }` | `wayIn: SETTINGS`, target = self. Dispatches `analyzeImport({ importId })`. A link is stored encrypted and masked. |
| `import.get` | query | `{ uid }` | `AccountImportDto` | Visible to the starter or the target user (sign-up case). |
| `import.list` | query | — | `AccountImportDto[]` (no preview items) | Imports started by me, or targeting me. |
| `import.checkMoveCode` | mutation | `{ uid, moveCode }` | `{ valid: boolean }` | Verifier check only. Rate limited (10/min per user). Nothing is stored. |
| `import.confirm` | mutation | `{ uid, moveCode?: string }` | `{ ok: true }` | Requires `PREVIEW_READY` and that the caller is the starter. With a valid code, unwraps the app and webhook secrets and stages them encrypted with the instance key (R6). A wrong or absent code is allowed, and apps are then reported as reconnect needed (US1-7). Throws `AccountMoveImportAlreadyRunning` (FR-022). Dispatches `runImport({ importId })`. |
| `import.rerun` | mutation | `{ uid, moveCode?: string }` | `{ ok: true }` | Permission: the starter (or the target user for sign-up imports). Throws `AccountMoveSourceExpired` when the file has been purged, and `AccountMoveCalComKeyRequired` for Cal.com imports (the client then calls the Cal.com route again). Increments `rerunCount`. |
| `import.abandon` | mutation | `{ uid }` | `{ ok: true }` | Only before confirm. Deletes the stored file. |

## `viewer.admin.accountMoves` (authedAdminProcedure)

| Procedure | Type | Input | Output | Notes |
|-----------|------|-------|--------|-------|
| `list` | query | `{ limit ≤100, cursor?, wayIn?, status?, search? }` | `{ items: AccountImportDto[] (no preview items), nextCursor }` | All imports on the instance. Links are masked (US7-2). |
| `get` | query | `{ uid }` | `AccountImportDto` | |
| `rerun` | mutation | `{ uid }` | `{ ok: true }` | Admins re-run without a move code, using the staged secrets if they are still present. |
| `adminImport.createDrafts` | mutation | `{ sources: Array<{ type: "upload"; fileId } \| { type: "link"; url }> (1..100) }` | `{ batchId, importUids: string[] }` | `wayIn: ADMIN`. One draft per bundle, analysed independently. Fetches use the trusted-sources context. |
| `adminImport.getBatch` | query | `{ batchId }` | `{ items: Array<AccountImportDto & { sourceRole: "USER" \| "ADMIN"; sourceLocked: boolean; emailExists: boolean }> }` | Per-account choices (US5-2). |
| `adminImport.confirmBatch` | mutation | `{ batchId, accounts: Array<{ importUid; include: boolean; grantAdmin: boolean (default false); locked: boolean; moveCode?: string }> }` | `{ queued: number; skipped: Array<{ importUid; code }> }` | Each account is created independently. If the email exists, the entry is `SKIPPED` (`AccountMoveEmailExists`) and nothing is changed. The set-password email is sent after each run. A failure in one bundle does not affect the others. |
| `trustedSources.list` | query | — | `TrustedMoveSourceDto[]` | |
| `trustedSources.add` | mutation | `{ host: string, port?: number (1..65535), note?: string ≤200 }` | `TrustedMoveSourceDto` | Rejects metadata hosts, link-local addresses, wildcards and schemes. |
| `trustedSources.remove` | mutation | `{ id }` | `{ ok: true }` | |

## Error codes (added to `packages/lib/errorCodes.ts`)

| ErrorCode | HTTP / TRPC | i18n key |
|-----------|-------------|----------|
| `AccountMoveDisabled` | 404 / NOT_FOUND | — |
| `AccountMoveExportNotFound` | 404 | `account_move_export_not_found` |
| `AccountMoveInvalidBundle` | 422 / BAD_REQUEST | `account_move_invalid_bundle` |
| `AccountMoveUnsupportedVersion` | 422 | `account_move_unsupported_version` |
| `AccountMoveBundleTooLarge` | 413 / PAYLOAD_TOO_LARGE | `account_move_bundle_too_large` |
| `AccountMoveFetchBlocked` | 400 | `account_move_fetch_blocked_ask_admin` / `…_upload_instead` |
| `AccountMoveFetchFailed` | 502 | `account_move_fetch_failed` (+ diagnostics) |
| `AccountMoveImportAlreadyRunning` | 409 / CONFLICT | `account_move_import_already_running` |
| `AccountMoveSourceExpired` | 410 | `account_move_source_expired_upload_again` |
| `AccountMoveCalComKeyRequired` | 400 | `account_move_calcom_key_required` |
| `AccountMoveCalComInvalidKey` | 400 | `account_move_calcom_invalid_key` |
| `AccountMoveEmailExists` | 409 | `account_move_signup_email_exists_sign_in` |
| `AccountMoveForbidden` | 403 / FORBIDDEN | `account_move_forbidden` |
