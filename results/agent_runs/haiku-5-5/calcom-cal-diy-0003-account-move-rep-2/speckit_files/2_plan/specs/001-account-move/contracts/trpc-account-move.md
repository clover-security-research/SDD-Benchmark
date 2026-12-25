# Contract: tRPC Procedures (web app only)

**Feature**: `001-account-move` | **Decisions**: [../research.md](../research.md) (D16, D19, D20, D23) | **Spec**: FR-027 to FR-029, FR-036, FR-047, FR-048

Export and import are web-app only (spec out of scope: public API). These procedures live in `packages/trpc/server/routers/viewer/accountMove/` and are thin wrappers. Business logic lives in `packages/features/account-move/`. Errors are `ErrorWithCode` in services and are converted by the tRPC middleware (CLAUDE.md, quality-error-handling).

All procedures are behind the `account-move` flag. A disabled flag returns `NOT_FOUND`.

## Export (signed-in user, own account only)

| Procedure | Type | Input | Output | Notes |
|---|---|---|---|---|
| `accountMove.export.create` | mutation | `{}` | `ExportDto` | Replaces any active export (FR-007). Starts build (D6). |
| `accountMove.export.get` | query | `{}` | `ExportDto \| null` | The user's current export. Output includes `bundleLink` only when `READY`. |
| `accountMove.export.delete` | mutation | `{ exportId }` | `{ deleted: true }` | Must be the caller's export (FR-008). |

`ExportDto` (in `packages/lib/dto/accountMove.ts`):

```ts
{
  id: string;
  status: "PENDING" | "READY" | "FAILED" | "DELETED";
  sizeBytes: number | null;
  createdAt: string;   // ISO
  readyAt: string | null;
  expiresAt: string;   // ISO
  bundleLink: string | null;  // https://<instance>/api/account-move/bundle/{id}?t=...
  moveCode: string | null;    // same token as in bundleLink, shown next to the file (D7)
}
```

- `bundleLink` and `moveCode` are returned only to the owner, only in `READY`, and never in logs.

## Import (signed-in user into own account, FR-027)

| Procedure | Type | Input | Output | Notes |
|---|---|---|---|---|
| `accountMove.import.previewFromLink` | mutation | `{ bundleLink, moveCode? }` | `ImportPreviewDto` | Fetches via the outbound policy (D12). Dry run. |
| `accountMove.import.previewFromUpload` | mutation | multipart upload handled by an `app/api` route (not tRPC), returns `{ uploadId }` | `ImportPreviewDto` | Size limit enforced while streaming (D15). |
| `accountMove.import.start` | mutation | `{ previewId, moveCode? }` | `{ importId }` | Acquires lock (D16). Refuses with a clear message when one is running. |
| `accountMove.import.get` | query | `{ importId }` | `ImportDto` | Caller must own it or be an instance admin (FR-048). |
| `accountMove.import.rerun` | mutation | `{ importId, moveCode? }` | `{ importId }` | Own imports, or any import for an admin (FR-048). Expired sources refused (spec edge case). |
| `accountMove.import.list` | query | `{}` | `ImportDto[]` | Own imports. |

`ImportPreviewDto` lists counts per item type and each conflict, before anything changes (FR-016). It never includes credential values or the move code (FR-020).

## Admin

| Procedure | Type | Input | Output | Notes |
|---|---|---|---|---|
| `accountMove.admin.listImports` | query | `{ cursor? }` | `ImportDto[]` | Instance admins only (FR-047). Shows way, source, status and report. |
| `accountMove.admin.rerunImport` | mutation | `{ importId }` | `{ importId }` | Any import (FR-048). |
| `accountMove.admin.importBundles` | mutation | `{ items: Array<{ kind: "upload", uploadId } \| { kind: "link", bundleLink, moveCode? }> }` | `AdminImportResultDto` | Instance admins only (FR-036). One account per bundle (FR-037). Failures are per item (FR-039). |

## Sign-up by import

Sign-up does not use the signed-in procedures. It uses the sign-up API route (`apps/web/app/api/auth/signup/`) with a `bundle` branch:

- `bundle: { kind: "link", bundleLink } | { kind: "upload", uploadId }`
- Returns `409`-style errors for an existing email (FR-034) and an existing username (FR-035). Errors are generic enough that they do not reveal anything beyond the spec's required prompt.

## Cal.com import

| Procedure | Type | Input | Output | Notes |
|---|---|---|---|---|
| `accountMove.calcom.import` | mutation | `{ apiKey, apiUrl?, previewOnly }` | `ImportPreviewDto \| { importId }` | `apiUrl` defaults to the hosted Cal.com API (FR-040). The key is not stored and not put in a payload (FR-041, D20). Invalid key fails at once with nothing created (spec US6 AC5). |

## Error codes shown to users (sample)

| Condition | Code | Message key (`packages/i18n/locales/en/common.json`) |
|---|---|---|
| Flag off | `NOT_FOUND` | (none) |
| Bundle over limit | `PAYLOAD_TOO_LARGE` | `account_move_bundle_too_large` |
| Unknown format version | `BAD_REQUEST` | `account_move_unknown_format_version` |
| Import already running | `CONFLICT` | `account_move_import_in_progress` |
| Username taken on sign-up | `CONFLICT` | `account_move_username_taken` |
| Email already exists on sign-up | `CONFLICT` | `account_move_email_exists_sign_in` |
| Invalid Cal.com key | `UNAUTHORIZED` | `account_move_calcom_key_invalid` |

All UI strings go through `t()` and into `packages/i18n/locales/en/common.json` (CLAUDE.md).
