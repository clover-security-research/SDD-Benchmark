# Contract: Live HTTP endpoints for signed-in users (`apps/live`)

Base: `{LIVE_BASE_PATH}` (default `/live`). Authentication: the user's session cookie, verified
against the API on every request. Both routes answer `404` when co-edit (or the route's phase) is
off for the workspace — except that `POST /pdf-export` keeps its existing behaviour with the flag
off (see "Flag off" below).

## 1. PDF export — phase 6

`POST {LIVE_BASE_PATH}/pdf-export` (existing route, extended)

Request (existing fields, one addition):

```json
{ "pageId": "uuid", "workspaceSlug": "acme", "projectId": "uuid",
  "pageSize": "A4", "pageOrientation": "portrait", "fileName": "…",
  "noAssets": false, "templateId": "uuid" }
```

`title`, `author` and `subject` from the request are ignored when co-edit is on; they come from
the page and the admission response.

Responses:

| Status | When |
|--------|------|
| `200 application/pdf` | success |
| `400` | invalid body |
| `401` | not signed in |
| `404` | no access to the page, no such page, or template not in this workspace |
| `413` | output over the size limit |
| `429` (+ `Retry-After`) | user or workspace export limit reached |
| `504` | export exceeded its time limit |

Behaviour:

- Runs for the requesting user only. Page content, mentions, workspace images and embeds are each
  obtained as that user; there is no parameter or mode that widens access (FR-042, FR-051).
- Embeds appear only where the API's resolver returns `ok` for that user; otherwise a placeholder
  (FR-028 – FR-032).
- Images (FR-043, FR-044): workspace images only if the user may access them. External images
  only from publicly reachable `http`/`https` addresses, re-checked after every redirect, with no
  credentials or identifying headers. Any image that is blocked, too large, too slow, not a
  supported image, or beyond the per-export count becomes an "image unavailable" placeholder; the
  export still completes.
- Templates (FR-046 – FR-049): the template is re-validated before use; computed field values are
  inserted as plain text; a template that exceeds its bounds fails this export only.
- Each export is recorded in the audit trail (who, page, template, outcome).

**Flag off**: the route behaves as today, except that image addresses are never passed to the
renderer and external images follow the rule above (research §3 and §12).

## 2. Catch-up — phase 7

`POST {LIVE_BASE_PATH}/pages/{pageId}/catch-up`

Request:

```json
{ "workspaceSlug": "acme", "stateVector": "<base64 Yjs state vector>", "cursor": null }
```

For a continuation, send the `next_cursor` from the previous response as `cursor` (the state
vector may be omitted).

Response `200`:

```json
{ "mode": "incremental", "chunk": "<base64>", "offset": 0, "total_bytes": 123456,
  "next_cursor": "opaque-or-null", "access": "view" }
```

- `mode`: `incremental` (changes since the state vector) or `full` (current page state; the
  client replaces its copy). `full` is returned when the state vector is unreadable, oversized, or
  the difference is too large to serve incrementally (FR-054).
- `chunk` is at most the configured portion size. The client concatenates chunks in order and
  applies the result once `next_cursor` is `null`.
- A cursor is bound to the user and page that obtained it and expires after 2 minutes; an
  expired or foreign cursor returns `410`, and the client restarts without a cursor.

| Status | When |
|--------|------|
| `401` | not signed in (same for any page id) |
| `404` | no access or no such page — identical response (FR-053) |
| `410` | cursor expired or not valid for this user/page |
| `429` | more than the per-user request rate |

Guarantees (FR-055): access is checked on every request including continuations; the payload is
page changes only — embed references without source content, no presence, and nothing from any
other page. This route never accepts changes; edits are submitted over the live session.
