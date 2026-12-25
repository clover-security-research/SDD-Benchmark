# Contract: Live (Hocuspocus) server

## WebSocket handshake
`wss://<host>/live/collaboration?documentType=project_page&workspaceSlug=<slug>[&offlineSince=<epoch_s>][&offlineReviewed=1]`
Document name = page id (UUID). Token = JSON `{id, cookie}` (existing). Authentication order: token → `/users/me/` identity match → `live-access?action=view` → editor-cap check. `readOnly` is set from `read_only`. Client-provided author/permission fields are ignored (FR-004/005).

## Close codes (`types/admin-commands.ts`, additive)
| Code | Reason | Client behaviour |
|---|---|---|
| 4401 | AUTH_FAILED / access denied | stop, show access error |
| 4403 | PERMISSION_REVOKED (recheck or push) | stop edits, keep local copy, notify |
| 4408 | RATE_LIMITED | back off |
| 4409 | TOO_MANY_EDITORS | reconnect read-only |
| 4413 | MESSAGE_TOO_LARGE / DOCUMENT_TOO_LARGE | notify |
| existing FORCE_CLOSE codes unchanged |

## Stateless messages (JSON, server→client unless noted)
- `{type:"read-only", reason}` – edits are refused.
- `{type:"update-rejected", reason:"permission"|"size"|"rate"}` – client keeps local changes.
- `{type:"offline-review-required", offlineSince}`.
- `{type:"seq", seq}` – last durable update seq (catch-up cursor).
- `{type:"presence-count", count}` – guests only.
- `{type:"restored", versionId, by:{display_name}, at}` – restore applied (UI toast).
- `{type:"embed-source-changed", pageId}` – hint for embed refresh.
Client→server stateless messages are validated against a zod schema; unknown types are dropped.

## Awareness schema (server enforced)
`{ user:{name:string≤80, avatar?:url≤2048, color:#rrggbb}, cursor?:{anchor,head}, selection?:..., section?:string≤120 }`. `id`/`email` fields are stripped; name/avatar overwritten from verified context.

## Internal HTTP (header `live-server-secret-key`, existing middleware)
- `POST /live/internal/pages/{id}/restore` `{versionId, requestedBy}` → 200 `{restoreVersionId}` | 409 | 404.
- `POST /live/internal/pages/{id}/revoke` `{userId?}` → closes matching connections on all nodes (via Redis admin channel).
- `POST /live/pdf-export` (existing, cookie auth) body gains optional `templateId`; 400 invalid, 401, 403/404 access, 429 workspace concurrency, 504 timeout; response `application/pdf`.
