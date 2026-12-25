# Contract: tRPC procedures

All procedures require the `account-move` flag (else `FORBIDDEN`/hidden). Inputs are Zod schemas in `packages/trpc/server/routers/viewer/accountMove/*.schema.ts`. Errors originate as `ErrorWithCode` in services.

## `viewer.accountMove` (authedProcedure; own account only)
| Procedure | Type | Input | Output |
|-----------|------|-------|--------|
| `export.create` | mutation | – | `{ exportId }` (replaces any active export; queues task) |
| `export.get` | query | – | `{ status, sizeBytes?, expiresAt?, linkUrl? } \| null` |
| `export.delete` | mutation | – | `{ ok }` |
| `import.preview` | mutation | `{ source: {type:"upload", uploadId} \| {type:"link", url} }` | `{ importId, preview: { counts, conflicts[], apps[] } }` (link is fetched via OutboundFetcher; failure → error carrying `httpStatus` + permitted excerpt) |
| `import.confirm` | mutation | `{ importId }` | `{ importId, status }` |
| `import.get` | query | `{ importId }` | `{ status, wayIn, source, report }` — owner or admin only |
| `import.rerun` | mutation | `{ importId, calcomApiKey? }` | `{ status }` — owner (startedBy) or admin; Cal.com imports require the key again |
| `calcom.preview` | mutation | `{ apiKey, baseUrl? = "https://api.cal.com/v2" }` | same as `import.preview`; key is not persisted |

## `viewer.admin` (authedAdminProcedure)
| Procedure | Input | Output |
|-----------|-------|--------|
| `accountMove.preview` | `{ sources: ({type:"upload",uploadId}\|{type:"link",url})[] }` | per-source preview or error |
| `accountMove.importAccounts` | `{ importIds: string[] }` | per-bundle `{ importId, status: "created"\|"skipped-email-exists"\|"failed", message }` |
| `accountMove.list` | `{ cursor?, limit }` | paginated imports: way in, source, status, report summary |
| `accountMove.rerun` | `{ importId }` | `{ status }` |

Non-admins calling admin procedures → `UNAUTHORIZED`. Report `excerpt` is stripped for non-admins when `destinationIsPublic=false`.
