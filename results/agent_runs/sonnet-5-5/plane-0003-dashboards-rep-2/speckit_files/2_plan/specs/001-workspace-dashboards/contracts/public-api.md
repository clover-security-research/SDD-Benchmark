# Contract: Public and embed API (anonymous)

Base: `/api/public/dashboards/` (Space/anonymous routes in `plane.space`). No cookies; no CSRF-sensitive state; throttled per IP and per share (FR-041).

| Method & path | Auth | Response |
|---|---|---|
| `GET /p/<anchor>/` | anchor | Dashboard shell: name, layout, public widgets |
| `GET /p/<anchor>/widgets/<wid>/` | anchor | One widget's public data |
| `GET /e/<embed_token>/` | signed token | Same as above for embeds |
| `GET /e/<embed_token>/widgets/<wid>/` | signed token | |
| `POST /unsubscribe/` | signed `{digest_id, recipient_id}` token | `204`; idempotent; affects only that recipient |

## Public widget shape (separate serializer, allow-list)
```json
{ "id": "...", "type": "bar", "title": "…", "position": {"x":0,"y":0,"w":6,"h":4},
  "series": [{"label": "In progress", "value": 12}],
  "total": 12 }
```
- Table: `{"type":"table","row_count":37}` only.
- External: `{"type":"external","value":42.5,"unit":"ms","sparkline":[…]}`; no URL, header or error.
- Assignee grouping labels are replaced with `Assignee 1…N`.
- Project labels appear only for `exposed_project_ids`; otherwise `Project N`.
- No owner IDs, emails, workspace internals, `version`, or `config`.

## Failure behaviour
Invalid, expired, revoked, rotated, disabled-by-workspace/instance and owner-ineligible all return the **same** `404` body, so clients cannot probe the cause. `429` on throttling.

## Revocation
Verification = signature/`exp` + Redis share state (30 s TTL, explicitly invalidated on every state change). See research R5. Revocation is effective within 1 minute.

## Embed headers
The embed route (`/e/...` page in Space) is served with `Content-Security-Policy: frame-ancestors *`; public page route denies framing. Responses carry `Cache-Control: no-store` for the API; the page assets are cacheable.
