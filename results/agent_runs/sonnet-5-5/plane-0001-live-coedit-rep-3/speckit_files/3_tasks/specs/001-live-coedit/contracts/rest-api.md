# REST Contracts (apps/api, session-cookie auth unless noted)

Base: `/api/workspaces/<slug>/`. All endpoints return 404 when `FEATURE_COEDIT` is off for the workspace (except `live-access`, which keeps current behavior and adds `coedit_enabled`).

## GET `pages/<page_id>/live-access/?action=view|edit` (existing, extended)
200 `{project_id, read_only, coedit_enabled}`; 404 for denial/non-existent (identical bodies); 400 bad action.

## GET `pages/<page_id>/changes/?since=<int>&limit=<1..200>` (FR-036–039)
- Read-only; no other methods (405).
- 200 `{ changes: [{seq, update (base64), user_id, created_at}], next_since, has_more }` ordered by `seq`.
- 200 `{ reset_required: true }` when `since < compacted_seq`.
- 400 `{error:"invalid_since"}` for non-integer, negative, or `since > last_seq`.
- 401 unauthenticated; 404 identical for missing page and no read access. Access evaluated per request on the primary DB.

## Versions
- GET `projects/<pid>/pages/<page_id>/versions/` (existing) — adds `kind`, `contributors`, `created_by`.
- POST `projects/<pid>/pages/<page_id>/versions/<id>/restore/` — edit permission required (403 otherwise); proxies to live restore with `LIVE_SERVER_SECRET_KEY`; 202 `{version_id}` (the pre-restore version).

## Embeds
POST `embeds/resolve/` body `{ host_page_id, refs: [{type, id}] (≤50) }` → `{ results: [{type, id, state, ...}] }`. Per-viewer; `state:"unavailable"` carries no other fields. Depth/cycle handled by the caller passing `path` ids; server rejects depth >3.

## Export
- POST `pages/<page_id>/export/pdf/` `{template_id?}` → PDF stream (served via live service). Errors: 413 size/page limit, 504 timeout, 429 concurrency; message codes documented in live-protocol.md.
- GET published `/api/public/anchor/<anchor>/download/` (apps/space) → PDF of published content only.

## Export templates (workspace admin only; enterprise plan)
GET/POST `export-templates/`, GET/PATCH/DELETE `export-templates/<id>/`. 400 with per-field errors when schema validation fails; 403 non-admin; 402/403 non-enterprise.

## Internal (service auth: header `x-api-key: LIVE_SERVER_SECRET_KEY`)
- POST `internal/coedit-audit/` `{event, actor_id, page_id, metadata}` → 201.
- POST `internal/pages/<page_id>/updates/` `{updates:[{update, user_id}]}` → appends `PageUpdateLog` rows, returns last `seq`.
