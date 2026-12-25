# Contract: Editor and template schemas

Shared shapes used by `packages/editor`, `apps/live`, `apps/api`, `apps/web`, `apps/space`, and any mobile client.

## 1. Live embed node

TipTap/ProseMirror node `liveEmbed` — `group: "block"`, `atom: true`, no content, selectable, draggable.

| Attribute | Type | Required | Notes |
|-----------|------|----------|-------|
| `id` | string | yes | Unique node id (existing unique-id mechanism) |
| `entity_type` | `"page"` \| `"issue"` | yes | |
| `entity_id` | uuid | yes | |

HTML form: `<live-embed-component data-id="…" data-entity-type="page" data-entity-id="…"></live-embed-component>` — always empty.

Rules:

- The node never stores the source's title, content or metadata. Any other attribute or any child content is dropped when the document is parsed on the server.
- Rendering uses the result of the resolve endpoint ([rest-api.md](./rest-api.md) §3) keyed by the node-id path:

| `status` | Rendered as |
|----------|-------------|
| `ok` | Read-only rendering of the payload; nested `liveEmbed` nodes look up their own path |
| `no_access` | "You don't have access to this content" — no title, no link |
| `gone` | "This content is no longer available" |
| `link` | A link to the source (reason: depth, circular, or limit) |
| not yet resolved / request failed | Neutral loading or retry state; never cached content from another account |

- Resolved payloads are held in memory only, per signed-in account; they are not written to IndexedDB or to the shared document.
- With the flag below phase 4 the node is not offered for insertion; a document that already contains one renders it as a plain link placeholder.

## 2. Export template definition (`schema_version: 1`)

A closed JSON object. Unknown keys are rejected at every level. Maximum size 32 KB.

```json
{
  "page": {
    "size": "A4" | "A3" | "A2" | "LETTER" | "LEGAL" | "TABLOID",
    "orientation": "portrait" | "landscape",
    "margins": { "top": 36, "right": 36, "bottom": 36, "left": 36 }
  },
  "header": { "left": "<text>", "center": "<text>", "right": "<text>", "showOnCover": false, "divider": true },
  "footer": { "left": "<text>", "center": "<text>", "right": "<text>", "showOnCover": false, "divider": true },
  "cover": {
    "enabled": true,
    "title": "<text>",
    "subtitle": "<text>",
    "logoAssetId": "<uuid of a workspace asset>" | null,
    "align": "left" | "center"
  },
  "styles": {
    "fontFamily": "inter" | "serif" | "mono",
    "baseFontSize": 9 | 10 | 11 | 12,
    "accentColor": "#RRGGBB",
    "heading": { "numbered": false, "pageBreakBeforeH1": false, "color": "#RRGGBB" },
    "table": { "striped": false, "border": "none" | "thin" }
  }
}
```

Rules:

- Margins: numbers from 0 to 144 (points).
- `<text>`: a string of at most 200 characters. It may contain only these four tokens, written exactly:

| Token | Value |
|-------|-------|
| `{{page.title}}` | The page's title |
| `{{export.date}}` | Export date in the requester's locale |
| `{{export.author}}` | Display name of the requester; for public downloads, the workspace name |
| `{{page.number}}` | Current page number (header and footer only) |

- Any other `{{…}}` sequence, and any `{%`, `${`, `<` or `>` in a text value, causes the template to be rejected on save with the field's path.
- Token replacement is literal string substitution. There are no expressions, conditions, loops, includes, or lookups of other data.
- `logoAssetId` must be an image asset of the same workspace; URLs are not accepted anywhere in a template.
- Colours must match `^#[0-9A-Fa-f]{6}$`.
- The same validation runs when a template is saved (API) and before it is used (live server). A stored template that no longer validates is not applied and the export fails with `TEMPLATE_INVALID`.

## 3. Offline storage (browser)

| Store | Name | Content |
|-------|------|---------|
| Page document | `plane-coedit:<accountId>:<pageId>` | Yjs updates (`y-indexeddb`) |
| Index | `plane-coedit-index:<accountId>` | `{ pageId, workspaceSlug, hasPending, lastLocalChangeAt, lastSyncedAt, status }` per page |

`status`: `synced` \| `pending` \| `rejected_no_edit` \| `rejected_no_access` \| `rejected_page_unavailable`.

Rules:

- A store is opened only for the signed-in account whose id is in its name.
- Sign-out: if any record has `hasPending` or a `rejected_*` status, the user is warned and offered copy/download; then all stores for the account are deleted.
- Rejected content is kept until the user discards it and is never sent again automatically.
- The previous store name (page id only) is read once for migration into the account-scoped store, then deleted.

## 4. Sync indicator states (editor → UI)

`connecting`, `synced`, `pending` (local changes not yet acknowledged), `offline` (no connection; changes are kept on the device), `read_only` (with reason code), `rejected` (with one of the `rejected_*` statuses), `closed` (with close code).
