# Contract: Embeds

**Feature**: `001-live-coedit` | **Covers**: FR-021..FR-027, User Story 3 | **Services**: `apps/api` (resolver endpoint), `apps/live` (live refresh), `packages/editor` (node)

## 1. Embed node in the page document

TipTap node `pageEmbed` (new, `packages/editor/src/extensions/page-embed/`), modelled on `work-item-embed`.

```json
{
  "type": "pageEmbed",
  "attrs": { "targetType": "page" | "issue", "targetId": "uuid" }
}
```

Insertion rule (FR-021): the inserting user must have view access to the target. The API checks on the resolve call; the editor also disables insertion for targets it cannot see.

## 2. Resolve embeds

`POST /api/workspaces/{slug}/projects/{project_id}/pages/{page_id}/embeds/resolve/`

Request:

```json
{
  "depth": 0,
  "ancestors": ["page-uuid"],
  "embeds": [
    { "key": "k1", "targetType": "page", "targetId": "uuid" },
    { "key": "k2", "targetType": "issue", "targetId": "uuid" }
  ]
}
```

Rules:
- `embeds` max 50 per request. Extra embeds (beyond the first 50 in document order) are returned as `limit_reached` (FR-026).
- `depth` starts at 0 for the containing page. Resolution stops at depth 3; deeper embeds return `nesting_limit` (FR-024).
- `ancestors` carries the chain of page ids being resolved. An embed whose target is already in `ancestors` returns `circular_reference`; the page still loads (FR-025).
- Access is evaluated for the **requesting user**, against the **target**, not the container alone (FR-023). The server, not the client, applies this.

Response `200`:

```json
{
  "results": {
    "k1": { "state": "content", "title": "string", "html": "string", "children": { "...": "..." } },
    "k2": { "state": "content", "title": "string", "status": "string", "description_html": "string" },
    "k3": { "state": "no_access" },
    "k4": { "state": "unavailable" },
    "k5": { "state": "nesting_limit" },
    "k6": { "state": "circular_reference" },
    "k7": { "state": "limit_reached" }
  }
}
```

State rules:

| State | When | Content fields |
|---|---|---|
| `content` | Target viewable and present | Current title, text or issue fields (page: `html`; issue: title, status, description) |
| `no_access` | Viewer cannot read target (FR-023) | None: no title, text or media |
| `unavailable` | Target deleted, archived, or missing (FR-027) | None |
| `nesting_limit` | Depth would exceed 3 (FR-024) | None |
| `circular_reference` | Target is in `ancestors` (FR-025) | None |
| `limit_reached` | Beyond the first 50 embeds (FR-026) | None |

Errors:
- `400` if `embeds` exceeds 50 entries in the request body itself (the client must split the list; the resolver applies the page limit server-side).
- `403` if the caller cannot view the containing page.

## 3. Live refresh (FR-022, SC-009)

- Page targets: when the target's in-memory Yjs document changes in `apps/live`, the live server sends `stateless` `{"type":"embed_stale","targetType":"page","targetId":"uuid"}` to every open document that embeds it. Clients re-resolve. Latency target: under 5 s.
- Issue targets: the API notifies `apps/live` on issue save; the live server sends the same message type with `"targetType": "issue"`.
- Fallback: a client re-resolves visible embeds every 5 s while the page is open.

## 4. Export

Export resolves embeds with the same service and access rules (FR-039). See `export.md`.

## 5. Feature flag

When `LIVE_COEDIT_ENABLED` is `false`, the resolve endpoint returns `403 feature_disabled`, and the editor does not offer the embed command (FR-014).
