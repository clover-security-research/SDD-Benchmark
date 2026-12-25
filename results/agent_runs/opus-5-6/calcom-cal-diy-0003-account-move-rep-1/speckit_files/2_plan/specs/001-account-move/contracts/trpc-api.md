# Contract: tRPC Router `viewer.accountMove`

Location: `packages/trpc/server/routers/viewer/accountMove/`, with one handler and one schema file per procedure. Register it in `viewer/_router.tsx`, add `"accountMove"` to `ENDPOINTS` in `packages/trpc/react/shared.ts`, and add `apps/web/pages/api/trpc/accountMove/[trpc].ts`.

All procedures use `authedProcedure` plus a flag check, or `authedAdminProcedure` where marked **admin**. Handlers check input, call a service and return DTOs from `packages/lib/dto/`. No response contains a bundle, an app connection, a token hash or a full bundle link, except `export.getLink`.

## Export

All of these answer `FORBIDDEN` when `session.user.impersonatedBy` is set.

| Procedure | Input | Output |
|---|---|---|
| `export.get` (query) | | `null` or `{ status, byteSize, createdAt, expiresAt, downloadCount, lastDownloadedAt, failureCode }` |
| `export.create` (mutation) | | Same. Replaces an existing export. At most 5 per hour |
| `export.getLink` (mutation) | | `{ url }`. A mutation, so that it is never cached or batched into a GET address |
| `export.delete` (mutation) | | `{ ok: true }` |

There is no export id in any input, so a user can only reach their own.

## Import

| Procedure | Input | Output |
|---|---|---|
| `import.list` (query) | cursor | The user's own imports |
| `import.get` (query) | `{ importId }` | Status, preview, report, `canRerun`, `bundleKeptUntil` |
| `import.confirm` (mutation) | `{ importId, previewDigest, slugChoices: Record<ref, "update" \| "keepBoth"> }` | `{ status }` |
| `import.rerun` (mutation) | `{ importId }` | `{ status }` |
| `import.deleteBundle` (mutation) | `{ importId }` | `{ ok: true }`. Starter only. Also cancels an unconfirmed import |

**Who can use an import** (`AccountImportAccessService`, used by every procedure):

| | View report | Confirm | Run again | Delete bundle |
|---|---|---|---|---|
| Starter | yes | yes | yes | yes |
| Owner of an account created by sign-up import | yes | n/a | yes | yes |
| Instance admin | yes | own only | yes | own only |
| Anyone else, including the owner of an admin-imported account | `NOT_FOUND` | `NOT_FOUND` | `NOT_FOUND` | `NOT_FOUND` |

An admin who started an import and later lost the role can no longer view, confirm or re-run it.

**`confirm` and `rerun` errors**

| Code | Meaning |
|---|---|
| `CONFLICT` / `PREVIEW_OUTDATED` | The digest differs, for example because a new slug conflict appeared. A new preview is made |
| `CONFLICT` / `IMPORT_RUNNING` | Another import runs on that account |
| `PRECONDITION_FAILED` / `BUNDLE_GONE` | The stored bundle was deleted or is older than 30 days |

## Admin

All **admin**.

| Procedure | Input | Output |
|---|---|---|
| `admin.listImports` (query) | cursor, filters `wayIn`, `status` | Way in, source origin, person, starter, status, dates |
| `admin.getBatch` (query) | `{ batchId }` | Preview per person, with `claimsInstanceAdmin`, `claimsLocked`, conflicts and rejections |
| `admin.confirmBatch` (mutation) | `{ batchId, items: [{ importId, previewDigest, username?, approveInstanceAdmin: boolean }] }` | Result per person |
| `admin.listTrustedSources` (query) | | `{ id, origin, createdAt, createdBy }[]` |
| `admin.addTrustedSource` (mutation) | `{ origin }` | The entry |
| `admin.removeTrustedSource` (mutation) | `{ id }` | `{ ok: true }` |

- `approveInstanceAdmin` has no default in the interface and is sent for each person. The server ignores it with a logged warning if the bundle makes no such claim.
- Bundles in the same batch with the same email: the first is used, the others are skipped.
- Items not listed in `confirmBatch` stay unconfirmed and expire.
