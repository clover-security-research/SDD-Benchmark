# Collaboration and Page Interface Contracts

This document records the interfaces to preserve or extend for Live Co-edit. Existing interfaces are marked **Existing**; additions required by the feature are marked **Extension**. Request and response payloads are JSON unless noted.

## Collaboration WebSocket

**Existing transport**: Hocuspocus v3/Yjs WebSocket served by `apps/live` at `${LIVE_BASE_PATH}/collaboration/`.

| Property | Contract |
|---|---|
| Document name | Page UUID, one Y.Doc per page. |
| Connection parameters | Existing provider identity plus `documentType=project_page` and `workspaceSlug`; credentials are the Plane session cookie/token. |
| Authorization | `apps/live` calls Django live-access for every connection, including connections to an already-loaded document. Denial closes the handshake without returning document or awareness state. |
| Capability | Server sets read-only for viewers/guests; only an authorized editor can submit document updates. Never accept a client-declared role. |
| Synchronization | Yjs state-vector/update exchange on connect and reconnect. The client can request catch-up by explicitly reconnecting; successful sync acknowledges local pending changes. |
| Content encoding | Yjs binary update protocol managed by Hocuspocus; persisted page projections remain Plane's existing editor binary/HTML/JSON formats. |

**Extension — awareness**: Publish current participant identity, display name, allowed avatar, current section, and cursor/selection using Yjs awareness. Server-derived identity and capabilities override client values. Do not include email in guest-visible awareness. Recent join/leave/section activity is transient and expires within 60 seconds.

## Page Live Access

**Existing endpoint**: `GET /api/workspaces/{slug}/pages/{page_id}/live-access/?action=view|edit`

`action=view` returns `200 {"project_id":"<uuid>","read_only":true|false}` only when the requester may view the page. `action=edit` returns `200 {"project_id":"<uuid>"}` only when the requester may edit. Invalid actions return `400`; inaccessible/deleted pages return a non-disclosing `404`. Authorization reads the primary database to avoid granting from stale replica data.

**Extension**: Enforce `FEATURE_COEDIT` on server-side session opening and update submission. Re-run authorization before replaying locally queued edits and before a restore. If edit access has been revoked, reject the update and retain local state for recovery.

## Page Version History

**Existing read endpoints**:

- `GET /api/workspaces/{slug}/projects/{project_id}/pages/{page_id}/versions/` — version summaries for a readable page.
- `GET /api/workspaces/{slug}/projects/{project_id}/pages/{page_id}/versions/{version_id}/` — version content for preview.

**Extension — restore**: Add `POST /api/workspaces/{slug}/projects/{project_id}/pages/{page_id}/versions/{version_id}/restore/`. Require current edit access. Apply the selected snapshot through the live document lifecycle, preserve concurrent updates or expose them for recovery, and record the result as a new version. Return `200 {"version_id":"<new-version-uuid>","restored_from":"<version-uuid>"}`. Return `403`/non-disclosing `404` on failed authorization without changing the page.

Version snapshots use the existing `PageVersion` fields and default to 90-day retention. History preview/list is read-only and follows normal page read permissions.

## Live Embed Resolution

**Extension**: Embed nodes store a typed reference (`source_type`, `source_id`, optional display mode/label), not source content. The renderer resolves page and issue content using the viewer's ordinary authenticated read APIs. It applies the same permission rules to page view, exports, and nested embeds.

| Resolution result | Renderer behavior |
|---|---|
| Readable page/issue | Render current source content. |
| Forbidden, deleted, or missing source | Render the same unavailable placeholder without distinguishing the cause. |
| Revisited source in traversal stack | Render an unavailable cycle placeholder. |
| Nesting deeper than five levels | Render an unavailable depth placeholder; continue rendering siblings and remaining page content. |

The resolver never uses broader service credentials to return content the requester cannot read. Export and normal page rendering share these rules.

## PDF Export

**Existing endpoint**: `POST ${LIVE_BASE_PATH}/pdf-export/`, authenticated by the requester's session cookie. The request includes `pageId`, `workspaceSlug`, optional `projectId`, title/author/subject, page size/orientation, filename, and asset options. Success returns `application/pdf`; validation/auth/content/render failures use the existing JSON error envelope.

**Extension**: Add optional `layoutId` to the request. The layout must belong to the requester's workspace and be usable by that principal. If absent, unavailable, or invalid, render with the built-in default. The document includes readable embeds and permitted media only; unavailable content is represented with a non-disclosing placeholder. Page/issue/media access is evaluated as the requester, including permitted authenticated project guests.

## Organization Export Layout Configuration

**Extension — API resource**: Workspace-scoped layout management endpoints use existing Django workspace authorization conventions. The model payload is:

```json
{
  "id": "<uuid>",
  "name": "Operations report",
  "is_default": false,
  "definition": {
    "cover": {"enabled": true},
    "header": {"show_title": true},
    "footer": {"show_page_number": true},
    "sections": {"heading_level": 1, "accent": "supported-token"},
    "fields": ["title", "date", "author"]
  }
}
```

The exact allowlist is shared by API validation and the live renderer. Unknown fields, executable markup, arbitrary URLs, and unsupported styles are rejected. Layout writes require workspace administration permission; export requests require read access to the selected layout and page.

## Feature Gate

`FEATURE_COEDIT` is checked server-side before exposing new collaboration behavior; the UI mirrors the authoritative server setting. A disabled gate must not bypass existing page access rules or expose document/presence data. Rollout order follows the feature spec: live editing/awareness, offline sync, embeds, history, export, then mobile catch-up.
