# Contract: tRPC procedures

Routers: `viewer.accountMove` (signed-in users) and `viewer.admin.accountMove` (instance admins, `authedAdminProcedure`). Handlers are thin; they call services from `@calcom/features/account-move` obtained through DI containers. Services throw `ErrorWithCode`, which the existing middleware converts.

Rules that hold for every procedure
- The global `account-move` flag is checked first; when off → `NOT_FOUND`.
- No output type contains credential keys, link secrets (other than the owner's own bundle link in `export.get`), stored bundles or API keys (FR-024, FR-044, FR-048).
- Procedures marked *no impersonation* fail with `FORBIDDEN` when the session is impersonated.
- Additions only; no existing procedure changes shape.

## DTOs

Defined in `packages/lib/dto/` per the repository's DTO rule; enums are string-literal unions.

```ts
type AccountMoveExportDto = {
  status: "PENDING" | "BUILDING" | "READY" | "FAILED";
  createdAt: string;
  expiresAt: string;
  sizeBytes: number | null;
  counts: Record<"schedules" | "eventTypes" | "apps" | "bookings" | "webhooks", number> | null;
  bundleLink: string | null;      // only when READY, only for the owner
  failureReason: string | null;
};

type SectionPlanDto = { create: number; update: number; skip: number };

type AccountMoveImportPreviewDto = {
  sections: Record<"profile" | "schedules" | "eventTypes" | "apps" | "bookings" | "images" | "webhooks", SectionPlanDto>;
  eventTypesUpdatedInPlace: { slug: string; title: string }[];   // FR-014
  appsToReconnect: { appSlug: string; eventTypeSlugs: string[] }[];
  usernameOutcome: "KEPT" | "TAKEN_FROM_BUNDLE" | "GENERATED";
  notices: { code: string; message: string }[];                   // e.g. two-step sign-in must be set up again
};

type AccountMoveAdminBundleSummaryDto = {
  importUid: string;
  email: string | null;
  username: string | null;
  willBeAdmin: boolean;
  willBeLocked: boolean;
  problem: { code: string; message: string } | null;   // invalid bundle, e-mail already has an account, fetch failed
};

type AccountMoveStepReportDto = {
  step: "PROFILE" | "SCHEDULES" | "EVENT_TYPES" | "APPS" | "BOOKINGS" | "IMAGES" | "WEBHOOKS";
  status: "PENDING" | "RUNNING" | "COMPLETED" | "FAILED" | "SKIPPED";
  created: number; updated: number; skipped: number;
  warnings: { code: string; message: string; ref?: string }[];
  warningsOmitted: number;
  failure: { code: string; message: string; httpStatus?: number; excerpt?: string } | null;  // excerpt is plain text
  durationMs: number | null;
};

type AccountMoveImportDto = {
  uid: string;
  wayIn: "SETTINGS" | "SIGNUP" | "ADMIN" | "CALCOM";
  status: "STAGED" | "QUEUED" | "RUNNING" | "COMPLETED" | "FAILED" | "SKIPPED" | "EXPIRED";
  source: { type: "UPLOAD" | "LINK" | "CALCOM"; display: string };   // "upload", or the masked link
  sourceAvailable: boolean;
  targetUser: { id: number; username: string | null; email: string } | null;
  createdAt: string; startedAt: string | null; finishedAt: string | null;
  preview: AccountMoveImportPreviewDto | null;
  steps: AccountMoveStepReportDto[];
  canRerun: boolean;
  requiresApiKeyForRerun: boolean;   // true for CALCOM
};
```

## `viewer.accountMove`

| Procedure | Kind | Input | Output | Notes |
|-----------|------|-------|--------|-------|
| `export.get` | query | — | `AccountMoveExportDto \| null` | own export only |
| `export.create` | mutation | — | `AccountMoveExportDto` | *no impersonation*; replaces any existing export, including one in progress (FR-008); queues `buildExport`; rate-limited per user |
| `export.delete` | mutation | — | `{ success: true }` | *no impersonation*; removes file and link at once |
| `import.stageFromLink` | mutation | `{ bundleLink: string (url) }` | `{ importUid } ` or error `FETCH_FAILED` with `{ reason, status?, excerpt? }` | *no impersonation*; pulls with the outbound policy; nothing on the account changes (Story 2.9); rate-limited per user |
| `import.stageFromCalcom` | mutation | `{ apiKey: string, baseUrl?: string (url) }` | `{ importUid }` or `FETCH_FAILED` as above | *no impersonation*; `apiKey` is used for this request only and is excluded from logs; default `baseUrl` is the public Cal.com API |
| `import.get` | query | `{ importUid }` | `AccountMoveImportDto` | starter, target owner or admin; otherwise `NOT_FOUND` |
| `import.listMine` | query | `{ cursor?, limit? }` | `{ items: AccountMoveImportDto[], nextCursor }` | imports started by or targeting the session user |
| `import.confirm` | mutation | `{ importUid }` | `AccountMoveImportDto` | `STAGED → QUEUED`; `CONFLICT` when another import for the target is queued or running (FR-028) |
| `import.discard` | mutation | `{ importUid }` | `{ success: true }` | staged imports only |
| `import.rerun` | mutation | `{ importUid, apiKey?: string }` | `AccountMoveImportDto` | rights per FR-047; `apiKey` required for `CALCOM`; `PRECONDITION_FAILED` with code `SOURCE_GONE` when the stored source has expired; resumes after the last completed step |

Uploads are staged through `POST /api/account-move/imports/upload` ([http-endpoints.md](./http-endpoints.md)) and then use `import.get` / `import.confirm`.

## `viewer.admin.accountMove`

All on `authedAdminProcedure`; non-admins get the standard refusal (Story 5.4).

| Procedure | Kind | Input | Output | Notes |
|-----------|------|-------|--------|-------|
| `batch.create` | mutation | — | `{ batchId }` | |
| `batch.addLinks` | mutation | `{ batchId, bundleLinks: string[] (1–50) }` | `AccountMoveAdminBundleSummaryDto[]` | each link staged independently; a failed pull is a row with `problem` |
| `batch.get` | query | `{ batchId }` | `AccountMoveAdminBundleSummaryDto[]` | includes uploads staged with `wayIn=admin` (FR-039) |
| `batch.remove` | mutation | `{ batchId, importUid }` | `{ success: true }` | before start |
| `batch.start` | mutation | `{ batchId }` | `{ started: number, skipped: number }` | queues every valid staged import; existing e-mail → `SKIPPED` with reason (FR-041) |
| `list` | query | `{ cursor?, limit?, status?, wayIn? }` | `{ items: AccountMoveImportDto[], nextCursor }` | all imports on the instance, sources masked (FR-049) |
| `rerun` | mutation | `{ importUid, apiKey?: string }` | `AccountMoveImportDto` | same behaviour as `import.rerun` |

The feature switch itself is the existing `viewer.admin.toggleFeatureFlag` with slug `account-move`.

## Background jobs (internal contract)

| Job | Payload | Idempotency |
|-----|---------|-------------|
| `account-move.build-export` | `{ exportId: number, tokenNonceHash: string }` | stops when the export row is gone or its nonce changed; sends the "export ready" e-mail once (no link in the e-mail) |
| `account-move.run-import` | `{ importId: number }` | starts at the first step that is not completed; safe to deliver more than once |

Payloads carry ids only.
