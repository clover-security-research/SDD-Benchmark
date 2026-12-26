# Contract: tRPC procedures

Internal API used by the web app. Not part of the public API (v1/v2); the spec keeps public endpoints out of scope.

Routers live in `packages/trpc/server/routers/viewer/accountMove/` and `packages/trpc/server/routers/viewer/admin/accountMove/`. Handlers are thin: they authorise, then call services from `@calcom/features/account-move`. Errors raised in services are `ErrorWithCode` and are converted by the existing middleware.

## Guards applied to every procedure

| Guard | Behaviour when it fails |
|-------|-------------------------|
| `account-move` flag enabled globally | `NOT_FOUND` |
| Authenticated session (`authedProcedure`) or instance admin (`authedAdminProcedure`) | `UNAUTHORIZED` / `FORBIDDEN` |
| Not impersonated (`session.user.impersonatedBy` is empty) — all `export*` procedures, all mutations, all admin procedures | `FORBIDDEN`, code `account_move_impersonation_not_allowed` |
| Object-level access via `AccountImportAccessService` (data-model.md, access table) | `NOT_FOUND` (does not reveal that the import exists) |

No procedure accepts a user id for the target of an export or of a self-service import. No procedure returns `secretHash`, `draftTokenHash`, blob contents, app connection keys, a bundle link (except `createExport`, once), or a Cal.com key.

## `viewer.accountMove` (signed-in user)

| Procedure | Kind | Input | Output | Requirements |
|-----------|------|-------|--------|--------------|
| `getExport` | query | — | `{ export: ExportDto \| null, notIncluded: { teamEventTypes: number, managedEventTypes: number } }` | FR-003, FR-012 |
| `createExport` | mutation | `{ password?: string, totpCode?: string, includeApps: boolean }` | `{ export: ExportDto, bundleLink: string }` | FR-001, FR-002, FR-007, FR-010. Re-confirmation per research R11; failure → `UNAUTHORIZED` with the same codes `deleteMe` uses. `bundleLink` is returned only here. |
| `deleteExport` | mutation | — | `{ ok: true }` | FR-011 |
| `createImportFromLink` | mutation | `{ url: string }` | `{ importId }` | FR-014, FR-044. URL shape is checked synchronously; the pull runs in the background. The URL is not stored. |
| `createImportUpload` | mutation | `{ sizeBytes: number }` | `{ importId, partSizeBytes, partCount }` | FR-014. Refused if `sizeBytes` exceeds the limit. Parts go to the HTTP route. |
| `completeImportUpload` | mutation | `{ importId }` | `{ ok: true }` | Starts validation. |
| `createImportFromCalcom` | mutation | `{ apiKey: string, baseUrl?: string }` | `{ importId }` | FR-056–FR-058. `apiKey` is excluded from tRPC logging and never echoed. |
| `getImport` | query | `{ importId }` | `ImportDto` | FR-019, FR-040 |
| `listImports` | query | `{ cursor?, limit }` | `{ items: ImportSummaryDto[], nextCursor }` | Imports the user started or that target their account. |
| `confirmImport` | mutation | `{ importId }` | `{ ok: true }` | FR-019, FR-022. `CONFLICT` if another import is running for the account. |
| `discardImport` | mutation | `{ importId }` | `{ ok: true }` | Deletes the stored bundle. |
| `rerunImport` | mutation | `{ importId }` | `{ ok: true }` | FR-042 |

## `viewer.admin.accountMove` (instance admin)

| Procedure | Kind | Input | Output | Requirements |
|-----------|------|-------|--------|--------------|
| `listImports` | query | `{ cursor?, limit, status?, wayIn? }` | `{ items: AdminImportSummaryDto[], nextCursor }` | FR-061 |
| `getImport` | query | `{ importId }` | `ImportDto` | FR-040 |
| `rerunImport` | mutation | `{ importId }` | `{ ok: true }` | FR-042; writes `IMPORT_RERUN` with the admin as actor. |
| `createBatch` | mutation | `{ items: Array<{ kind: "link", url: string } \| { kind: "upload", sizeBytes: number }> }` (1–50 items) | `{ batchId, imports: Array<{ importId, partSizeBytes?, partCount? }> }` | FR-052 |
| `getBatch` | query | `{ batchId }` | `{ items: AdminBatchItemDto[] }` | FR-053 preview |
| `confirmBatch` | mutation | `{ batchId, approvals: Array<{ importId, grantAdminRole: boolean, grantLocked: boolean }> }` | `{ ok: true }` | FR-053–FR-055. An approval is honoured only if the bundle actually claims that state; an import without an entry gets `false`/`false`. |
| `getSettings` | query | — | `{ maxBundleSizeMb, trustedSources: Array<{ id, host, addedBy, createdAt }> }` | FR-047 |
| `updateSettings` | mutation | `{ maxBundleSizeMb }` | same as `getSettings` | FR-014 |
| `addTrustedSource` | mutation | `{ host: string }` | same | FR-047. Accepts `hostname[:port]` only. |
| `removeTrustedSource` | mutation | `{ id }` | same | |

The feature switch itself is toggled on the existing *Features* admin page (`viewer.admin.toggleFeatureFlag`).

## DTOs

Defined in `packages/lib/dto/` as plain types with string-literal unions (no Prisma types cross this boundary).

```text
ExportDto {
  id, status: "PENDING" | "BUILDING" | "READY" | "FAILED",
  includeApps, sizeBytes?, counts?, failureCode?,
  downloadCount, lastDownloadedAt?, createdAt, expiresAt
}

ImportSummaryDto {
  id, wayIn: "SETTINGS" | "SIGNUP" | "ADMIN" | "CALCOM",
  source: { kind: "UPLOAD" | "LINK" | "CALCOM", host? },
  status, currentStep?, createdAt, completedAt?, canRerun
}

AdminImportSummaryDto = ImportSummaryDto & {
  target?: { id, email, username }, startedBy?: { id, email }
}

ImportDto = ImportSummaryDto & {
  preview?: ImportPreviewDto,
  report?: ImportReportDto,
  failure?: { code, httpStatus?, excerpt? }      // excerpt: plain text, ≤ 1 KB, already redacted
}

ImportPreviewDto {
  sections: Array<{
    section: "profile" | "schedules" | "eventTypes" | "apps" | "bookings" | "images" | "webhooks",
    present: boolean,
    create: number, update: number, skip: number,
    renames?: Array<{ from, to }>,                 // event-type slugs
    items?: Array<{ label, action: "create" | "update" | "rename" | "skip", reasonCode? }>,  // capped at 200 per section
    ignored?: Array<{ field, reasonCode }>         // e.g. profile.account.role → "not_applied"
  }>
}

ImportReportDto {
  steps: Array<{
    step: "PROFILE" | "CORE" | "BOOKINGS" | "IMAGES" | "WEBHOOKS",
    status: "applied" | "failed" | "not_run",
    created, updated, skipped, durationMs,
    warnings: Array<{ code, label? }>,
    conflicts?: Array<{ kind: "booking" | "seat", uid }>   // uid from the bundle only
  }>,
  appsToReconnect: Array<{ appId, reasonCode }>,
  failedDownloads: Array<{ kind: "image", reasonCode }>,
  usernameOutcome?: "applied" | "kept_existing" | "assigned_other"
}

AdminBatchItemDto {
  importId, status,
  account?: { email, username, name },
  flags: { wouldBeAdmin: boolean, wouldBeLocked: boolean, emailInUse: boolean },
  preview?: ImportPreviewDto, failure?
}
```

Labels inside previews and reports (`label`, slugs, app ids) come from bundle data and are rendered as text only.
