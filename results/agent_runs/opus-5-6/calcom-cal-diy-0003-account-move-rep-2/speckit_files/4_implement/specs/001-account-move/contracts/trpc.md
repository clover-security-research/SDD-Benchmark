# Contract: tRPC Procedures

Router `viewer.accountMove` in `packages/trpc/server/routers/viewer/accountMove/`, with an endpoint file in `apps/web/pages/api/trpc/accountMove/` and an entry in `packages/trpc/react/shared.ts`. Each procedure has its own `.schema.ts` and `.handler.ts`; handlers only call services.

All procedures first pass `accountMoveEnabled` (flag off → `NOT_FOUND`). Secrets are sent only in mutations, never in queries, because query input ends up in URLs. Responses never contain secrets, except where marked ★.

## Export: `authedProcedure`, impersonation → `FORBIDDEN`

| Procedure | Input | Output |
|-----------|-------|--------|
| `export.get` | – | `{ status, sizeBytes, readyAt, expiresAt, summary, link★ }` or null. `link` for the owner only |
| `export.identity` | – | `{ hasPassword }`: whether the dialog asks for the password or for a recent sign-in |
| `export.create` | `{ password?, totpCode? }` | `{ status, moveCode★ }`, the only time the code is returned |
| `export.delete` | – | `{ ok }` |

`export.create` errors: `REAUTH_REQUIRED` (sign in again), `INCORRECT_PASSWORD`, `SECOND_FACTOR_REQUIRED`, `INCORRECT_TWO_FACTOR_CODE`, `TOO_MANY_REQUESTS`.

## Import: `authedProcedure`, impersonation → `FORBIDDEN` on mutations

| Procedure | Input | Output |
|-----------|-------|--------|
| `import.createUpload` | `{ sizeBytes }` | `{ importId, chunkBytes }` |
| `import.createFromLink` | `{ url }` | `{ importId }` |
| `import.createFromCalcom` | `{ apiKey, baseUrl? }` | `{ importId }` |
| `import.setMoveCode` | `{ importId, moveCode \| null }` | `{ unlocked, total }` |
| `import.get` | `{ importId }` | Status, source host, preview, `previewHash`, steps, report, `canRerun`, `needs: ("move_code" \| "api_key" \| "bundle")[]` |
| `import.confirm` | `{ importId, previewHash, keepBothSlugs }` | `{ status }` |
| `import.rerun` | `{ importId, moveCode? }` | `{ status }` |
| `import.deleteSource` | `{ importId }` | `{ ok }` |
| `import.list` | `{ cursor? }` | The user's own imports |

**Access** (FR-055): target user, starter or instance admin. Anyone else gets `NOT_FOUND`, the same as for an unknown ID. `import.confirm` returns `CONFLICT` if the preview changed or another import is running. A Cal.com import is re-run through `createFromCalcom`.

## Admin: `accountMoveAdminProcedure` ([research R9](../research.md#r9-accounts-and-roles))

| Procedure | Input | Output |
|-----------|-------|--------|
| `admin.createBatch` | – | `{ batchId }` |
| `admin.addUpload` / `admin.addLink` | `{ batchId, sizeBytes }` / `{ batchId, url }` | `{ importId }` |
| `admin.setMoveCode` | `{ importId, moveCode }` | `{ unlocked, total }` |
| `admin.getBatch` | `{ batchId }` | Rows: name, email, username, counts, `wasAdmin`, `wasLocked`, `emailInUse`, problems, `previewHash` |
| `admin.confirmBatch` | `{ batchId, rows: [{ importId, previewHash, include, grantAdmin, updateExisting, username? }] }` | Per-row result |
| `admin.list` | `{ cursor?, status?, wayIn? }` | All imports: way in, host or "upload", status, date, account |
| `admin.rerun` | `{ importId, moveCode? }` | `{ status }` |

- A batch can only be changed or confirmed by the admin who made it.
- `grantAdmin` together with an existing account is a `BAD_REQUEST`.
- Rows are independent: one bad row never stops others.
