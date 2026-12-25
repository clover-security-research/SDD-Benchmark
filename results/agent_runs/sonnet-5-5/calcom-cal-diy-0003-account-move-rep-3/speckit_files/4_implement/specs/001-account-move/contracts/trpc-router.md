# Contract: tRPC router `viewer.accountMove` (`packages/trpc/server/routers/viewer/accountMove/`)

All procedures: authenticated, feature-flag checked, errors via `ErrorWithCode`.

| Procedure | Type | Input | Output | Notes |
|-----------|------|-------|--------|-------|
| `export.create` | mutation | – | `{ exportId }` | Replaces previous active export; queues task; rate limited |
| `export.get` | query | – | `{ status, expiresAt, sizeBytes?, downloadUrl?, bundleLink? }` | Link/token returned only to the owner (FR-008) |
| `export.delete` | mutation | – | `{ ok }` | File and link stop working immediately |
| `import.preview` | mutation | `{ upload: base64/uploadId } \| { bundleUrl }` | `{ importId, preview }` | Validates, stores source, no data change |
| `import.confirm` | mutation | `{ importId }` | `{ importId }` | Queues import task (way in `SETTINGS`); target = caller |
| `import.calcomPreview` | mutation | `{ apiKey, baseUrl? }` | `{ importId, preview }` | Key used in-request only; never persisted (FR-028) |
| `import.get` | query | `{ importId }` | `{ status, currentStep, report }` | Only starter, created account, or admin (FR-031) |
| `import.rerun` | mutation | `{ importId, apiKey? }` | `{ importId }` | Starter / created account / admin; Cal.com requires key again |
| `admin.list` | query | pagination | `[{ id, wayIn, sourceDisplay, sourceKind, status, startedBy, createdAt }]` | Admin only; never includes tokens |
| `admin.preview` | mutation | `{ items: [{ upload } \| { bundleUrl }] }` | `{ batchId, previews[] }` | Admin only |
| `admin.confirm` | mutation | `{ batchId }` | `{ importIds[] }` | One task per bundle; creates new accounts only; "Set your password" email |

Large uploads use a dedicated multipart route handler (`/api/account-move/upload`, authenticated) returning an `uploadId`, because tRPC JSON bodies are unsuitable for up to 200 MB; the tRPC procedures take `uploadId`.

Sign-up by import is not tRPC (unauthenticated) — see [http-endpoints.md](./http-endpoints.md).
