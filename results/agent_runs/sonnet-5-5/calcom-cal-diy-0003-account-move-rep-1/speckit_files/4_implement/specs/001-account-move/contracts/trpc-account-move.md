# Contract: tRPC `viewer.accountMove` (web-only; no public API in v1)

All procedures first check the `account-move` flag (flag off → `NOT_FOUND`). Errors originate as `ErrorWithCode` in services. Responses are Zod-validated DTOs; **no credential content, link secret hash, or API key is ever returned**.

## Authenticated user (`authedProcedure`)

| Procedure | Input | Output |
|---|---|---|
| `exportGet` | – | `{ status, createdAt, expiresAt, sizeBytes, counts, failureReason? } \| null` |
| `exportCreate` | – | `{ exportId, status: "PENDING" }` (replaces previous active export) |
| `exportDelete` | – | `{ ok: true }` |
| `exportLink` | – | `{ url }` (owner only; secret re-derived from `secretEnc`) |
| `exportDownload` | – | handled by authenticated route `GET /api/account-move/export/download` (stream) |
| `importPrepare` | `{ source: { kind: "link", url } \| { kind: "uploadId", id } }` | `{ importId, preview }` (validates and previews; nothing written) |
| `importPrepareCalCom` | `{ apiKey, baseUrl? }` | `{ importId, preview }` (key used in-request only) |
| `importConfirm` | `{ importId }` | `{ status: "RUNNING" }` (rejects with conflict if another import runs) |
| `importGet` | `{ importId }` | `ReportDto` (excerpts filtered per FR-024) |
| `importRerun` | `{ importId, apiKey? }` | `{ status }` (`apiKey` required when way = `CALCOM`; own imports only, admins any) |
| `importList` | – | caller's imports |

Upload transport: the browser uploads the `.calmove` file to `POST /api/account-move/upload` (see http-routes) which returns `uploadId`; size is enforced while streaming, not after.

## Admin (`authedAdminProcedure`, role ADMIN)

| Procedure | Input | Output |
|---|---|---|
| `adminImportPrepare` | `{ sources: ({kind:"link",url}\|{kind:"uploadId",id})[] }` | `{ items: { importId, preview, emailExists }[] }` |
| `adminImportConfirm` | `{ importIds: string[] }` | `{ started: number }` |
| `adminList` | pagination | all imports: way, source (link/upload), status, report summary |

## Errors (ErrorWithCode → TRPCError)
`BadRequest` invalid/oversized/unsupported bundle; `Forbidden` non-admin or not owner; `NotFound` flag off or unknown id; `Conflict` concurrent import; `BadRequest` with `reason: "email_exists"` for sign-up.
