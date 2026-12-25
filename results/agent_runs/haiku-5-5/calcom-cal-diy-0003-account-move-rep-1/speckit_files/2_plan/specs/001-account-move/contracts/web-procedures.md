# Contract: Web Procedures and Pages

**Scope**: The tRPC procedures and pages the web app exposes for Account Move. Procedures live in `packages/trpc/server/routers/viewer/accountMove/` and are wired into the viewer router. Each procedure is a thin adapter: it validates input with Zod, calls a service from `packages/features/account-move/`, and maps errors with `ErrorWithCode` converted by `errorConversionMiddleware`. No `TRPCError` is thrown from the feature package (CLAUDE.md, quality-error-handling).

No procedure returns a Prisma row. Each returns a DTO from `packages/lib/dto/` or from the feature's `dto/` folder, and never `credential.key`.

## Export (User Story 1)

| Procedure | Kind | Input | Output | Access |
|-----------|------|-------|--------|--------|
| `accountMove.export.get` | query | none | `AccountExportDto \| null` (the caller's current export, without token or key) | `authedProcedure`, own account only |
| `accountMove.export.create` | mutation | none | `AccountExportDto` with status `PENDING` | `authedProcedure`; rejected when feature switch is off |
| `accountMove.export.delete` | mutation | `{ exportId }` | `{ ok: true }` | `authedProcedure`, owner only |
| `accountMove.export.getBundleLink` | mutation | `{ exportId }` | `{ url }` where `url` contains the token and key fragment. Decrypted from `tokenCiphertext` on each call; the same link is returned until the export is deleted or replaced | owner only, export `READY` |

`export.create` replaces any active export (FR-006). The notification email is sent from the task when the export becomes `READY` (FR-007).

## Import (User Stories 2, 3, 5)

| Procedure | Kind | Input | Output | Access |
|-----------|------|-------|--------|--------|
| `accountMove.import.previewUpload` | mutation | `multipart` file (max 200 MB) | `ImportPreviewDto` | signed-in user (settings) or anonymous when the sign-up way is used |
| `accountMove.import.previewLink` | mutation | `{ url, moveCode? }` | `ImportPreviewDto` | same |
| `accountMove.import.start` | mutation | `{ importId, confirmedWarnings: boolean }` | `{ importId, status }` | the user who created the preview |
| `accountMove.import.rerun` | mutation | `{ importId }` | `{ importId, status }` | the target account's owner, or an instance admin |
| `accountMove.import.getReport` | query | `{ importId }` | `ImportReportDto` | target owner or instance admin |
| `accountMove.import.cancelPreview` | mutation | `{ importId }` | `{ ok: true }` | creator, only while `PREVIEW` |
| `accountMove.import.fromCalCom` | mutation | `{ apiKey, calcomUrl? }` | `ImportPreviewDto` | signed-in user. The key is used only inside this call (FR-039) |

Rules:
- `previewLink` and `fromCalCom` take the link or key from the request body only, never the URL. Logs use the redacted form.
- `start` fails with `ErrorWithCode` code `IMPORT_ALREADY_RUNNING` when the partial unique index rejects a second run (FR-026).
- `start` runs the import through the Tasker. With the async tasker off, it runs inline.

## Admin import (User Story 4)

| Procedure | Kind | Input | Output | Access |
|-----------|------|-------|--------|--------|
| `accountMove.admin.previewBatch` | mutation | `{ sources: Array<{ kind: "upload" \| "link", ref, moveCode? }> }` | `{ batchId, previews: ImportPreviewDto[] }` | `authedAdminProcedure` |
| `accountMove.admin.startBatch` | mutation | `{ batchId }` | `{ batchId, importIds[] }` | `authedAdminProcedure`. A failing bundle does not stop the others (FR-037) |
| `accountMove.admin.listImports` | query | `{ cursor?, status? }` | paginated `AccountImportListItemDto[]` | `authedAdminProcedure` (FR-041) |

Admin import sets `role` and `locked` only through this procedure path (FR-013). Every other procedure ignores those fields in the bundle.

## Pages

| Route | Purpose | Permission check location |
|-------|---------|---------------------------|
| `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/account-move/page.tsx` | Export and import under the user's settings | `page.tsx` (CLAUDE.md: never in `layout.tsx`) |
| `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/account-move/import/[importId]/page.tsx` | Preview and report | `page.tsx`; owner check |
| `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/account-move/page.tsx` | Admin import and list | `page.tsx`; redirects non-admins (FR-035) |
| `apps/web/app/(use-page-wrapper)/signup/` (existing sign-up page) | "Moving from another Cal.diy or Cal.com? Bring your account." link below the form (FR-032). Hidden when sign-up is closed | link only; the existing sign-up handler is unchanged |

Route group paths were checked against the existing `apps/web/app` tree.

## Translations

Every user-facing string goes in `packages/i18n/locales/en/common.json` (CLAUDE.md). Keys are grouped under `account_move_*`.
