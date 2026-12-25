# Contract: Live Embeds

**Covers**: FR-024..FR-030, SC-006, US5
**Server**: `apps/api` (new `plane/app/views/page/embeds.py`); client node in `packages/editor/src/extensions/page-embed/`
**Base path**: `/api/workspaces/{slug}/projects/{project_id}/pages/{page_id}/embeds/resolve/`

The embed node is stored in the host page's content (data-model.md, "Embed Block"). The content of the referenced item is never stored in the host page.

## Node shape (client, stored in page content)

```json
{ "type": "page-embed", "attrs": { "targetType": "page", "targetId": "<uuid>" } }
```

`targetType` is `page` or `issue`. Only the same workspace is allowed (FR-024). Insertion is refused by the editor unless the inserting user can read the target at that moment (FR-024). The server re-checks on resolve.

## POST `.../embeds/resolve/` — resolve for the viewer

Request:

```json
{
  "targets": [
    { "targetType": "page", "targetId": "<uuid>" },
    { "targetType": "issue", "targetId": "<uuid>" }
  ]
}
```

- At most 50 targets per request. More returns 400 `too_many_targets`.
- The caller is the viewer. Their own access decides the result (FR-026). Nothing is resolved from the host page's author's access.

Response 200:

```json
{
  "results": [
    {
      "targetType": "page",
      "targetId": "<uuid>",
      "status": "ok",
      "content": { "description_html": "<p>...</p>", "description_json": { }, "name": "Runbook" },
      "children": [ ]
    },
    { "targetType": "page", "targetId": "<uuid>", "status": "no_access", "content": null, "children": [] }
  ]
}
```

### Status values

| Status | Meaning | Spec |
|--------|---------|------|
| `ok` | Target readable by the viewer (and, for guests, published) | FR-026, FR-030 |
| `no_access` | Viewer cannot read the target. No content, no title (FR-026) | US5 scenario 3 |
| `unavailable` | Target deleted, archived, or moved out of the workspace | FR-028 |
| `depth_limit` | Nested beyond three levels | FR-027 |
| `cycle` | Target already in the ancestor chain (host or an outer embed) | FR-027, Edge Cases |
| `not_published` | Guest viewing a published host, target not published | FR-030 |

### Nesting (FR-027)

- Nesting is resolved up to three levels below the host page. The host is level 0.
- A nested embed appears in `children` with its own status.
- The ancestor chain is tracked. A repeat returns `cycle`. The page still loads (FR-027).
- Deeper embeds return `depth_limit`.

### Guest rules (FR-009, FR-030, FR-046)

- A guest viewing a published host page gets `ok` only for targets that are themselves published. Otherwise `not_published`.
- Guests never get `issue` content from this endpoint; `issue` targets return `no_access` for guests.

## Live updates (FR-025)

- **Page embeds**: the client opens a read-only live connection to the target page (`live-collaboration.md`). Updates arrive through the same channel as normal editing. The connection is read-only, so it does not count toward the 25-editor limit.
- **Issue embeds**: the client re-calls this endpoint every 3 s while the host is open. This meets the 5 s bound with margin.
- If the viewer loses access to a page embed target during the session, its connection closes with 4004 and the embed re-resolves to `no_access`.

## Errors

| Status | Code | When |
|--------|------|------|
| 400 | `too_many_targets` | More than 50 targets |
| 400 | `invalid_target` | Unknown `targetType` or malformed UUID |
| 404 | `page_not_found` | Host page not readable (no content returned) |

## Tests (per AGENTS.md)

- `apps/api/plane/tests/contract/app/test_page_embeds_resolve.py`: viewer without access gets `no_access` and no content (US5 scenario 3); deleted target `unavailable`; depth 4 `depth_limit`; cycle A→B→A `cycle`; guest unpublished target `not_published` (US5 scenario 6).
- `packages/editor/src/extensions/page-embed/__tests__/`: node rendering for each status; read-only inside host (FR-029).
