# Live Co-edit Interfaces

This contract describes the existing collaboration and PDF interfaces plus the planned additions. All routes use the application's existing authentication cookie unless explicitly marked as an internal service call. Authorization failures must not reveal whether an inaccessible page or embed source exists.

## Hocuspocus Page Session

**Transport**: WebSocket at the configured live-service collaboration base path (`/collaboration/`).

**Provider document name**: Page UUID.

**Query parameters**:

| Name | Required | Meaning |
|---|---:|---|
| `documentType` | yes | `project_page` for page documents. |
| `workspaceSlug` | yes | Workspace scope used for Django access checks. |

**Authentication token**: Existing Hocuspocus user token containing the authenticated user ID and session cookie, or the same cookie on the request. The server must verify that the cookie resolves to the claimed user. Client-supplied project IDs or permission flags are not trusted.

**Join behavior**:

- The server asks Django `GET /api/workspaces/{slug}/pages/{page_id}/live-access/?action=view` for current access. Denial closes authentication without disclosing page metadata.
- A successful response supplies the resolved project and `read_only` status. Every socket is checked independently, including when the shared Hocuspocus document is already loaded.
- Edit permission allows Yjs updates. Read permission allows sync and awareness only; server rejects client document updates.
- Active sessions are rechecked within 30 seconds. Read revocation closes the socket and removes its awareness. Edit-only revocation changes the socket to read-only.

**Awareness payload** (illustrative JSON; transported through Yjs awareness protocol):

```json
{
  "user": { "id": "<uuid>", "name": "<display name>", "avatar": "<optional URL>" },
  "section": "<optional section identifier>",
  "cursor": { "anchor": "<editor position>", "head": "<editor position>" }
}
```

The server validates payload size and shape. It removes private fields such as email and authentication data. Guest sessions receive only published-page-appropriate display data. Recent activity is available for at most five minutes and expires from Redis by TTL.

## Mobile Catch-up

**Endpoint**: `POST {LIVE_BASE_PATH}/catch-up/`

**Request**:

```json
{
  "pageId": "<uuid>",
  "workspaceSlug": "<slug>",
  "projectId": "<uuid>",
  "stateVector": "<base64 Yjs state vector>"
}
```

`projectId` is a routing hint only; the server resolves the authoritative project through Django. The request cookie identifies the caller.

**Success response**:

```json
{
  "fullRefreshRequired": false,
  "update": "<base64 Yjs update relative to stateVector>",
  "stateVector": "<base64 current Yjs state vector>",
  "version": "<opaque current head identifier or timestamp>"
}
```

An unchanged document returns an empty `update` with the current state vector. If the input vector is invalid or cannot be used for a safe delta, return `200` with `fullRefreshRequired: true` and omit `update`; the client then fetches the current authorized page document.

**Errors**: `400` malformed request/vector; `401` missing or invalid session; `404` page not visible to caller; `5xx` transient API/live failure. Do not return page content in errors. The operation requires read access; a caller with edit access may apply the result and continue editing.

## Page Version Restore

**Endpoint**: `POST {LIVE_BASE_PATH}/pages/{page_id}/restore/`

**Request**:

```json
{
  "workspaceSlug": "<slug>",
  "projectId": "<uuid>",
  "versionId": "<uuid>",
  "expectedStateVector": "<base64 current Yjs state vector>"
}
```

The request is authenticated as the acting user. The live service requires current edit access from Django, checks the selected version belongs to this page and active project, and serializes the restore against the current live document. It saves the displaced current head as a version before applying the selected snapshot to the shared document. Connected users receive the resulting document update.

**Success response** (`200`):

```json
{
  "restoredVersionId": "<uuid>",
  "stateVector": "<base64 new current Yjs state vector>",
  "version": "<opaque new head identifier or timestamp>"
}
```

**Conflict response** (`409`):

```json
{
  "code": "PAGE_HEAD_CHANGED",
  "currentStateVector": "<base64 current Yjs state vector>",
  "currentVersion": "<opaque current head identifier or timestamp>"
}
```

The client reloads the current head and asks the editor to review/retry; it must not silently replay the restore against a newer head. Return `403` for a known read-only user, `404` for inaccessible page/version scope, and `401` for an invalid session.

## Page and Issue Embeds

**Stored document node**:

```json
{
  "type": "pageEmbed",
  "attrs": {
    "sourceType": "page",
    "sourceId": "<uuid>",
    "workspaceId": "<uuid>",
    "projectId": "<optional uuid>",
    "displayMode": "card"
  }
}
```

`sourceType` is `page` or `issue`. References contain identifiers and display options, never copied source content. Resolver requests use the current viewer's session. Resolution enforces source read access, tracks the current recursion path, and stops after five nested levels. Cyclic, inaccessible, removed, over-depth and unavailable sources render a generic safe placeholder. Exports use the same resolved view data and may not emit protected source text or metadata.

## PDF Export and Downloads

**Endpoint**: Existing `POST {LIVE_BASE_PATH}/pdf-export/`.

**Request**: Existing `pageId`, `workspaceSlug`, optional `projectId`, document metadata, page size/orientation, filename and asset options; add optional `templateId`. The cookie identifies the caller and is used for page, embed, and asset authorization.

**Success**: `200 application/pdf` with attachment disposition. Response content contains only the page and nested sources readable by the requester. Failed media/embeds are represented by a safe placeholder while surrounding content remains rendered.

**Errors**: `400` invalid schema or unsupported template; `401` invalid session; `404` inaccessible page; `502` required page content unavailable; `504` render timeout. Do not return resolved source content in error details.

The web export modal, published-page download and archive/download callers must use this server path so each request receives the same permission checks. Template fields are schema-validated data: cover, header, footer, supported section styles, and allowlisted metadata (`pageTitle`, `exportDate`, `author`). Arbitrary code, HTML, CSS and unrecognized keys are rejected.

## Export Template Administration

**Collection**: `GET|POST /api/workspaces/{slug}/page-export-templates/`

**Item**: `GET|PATCH|DELETE /api/workspaces/{slug}/page-export-templates/{template_id}/`

Only an authorized enterprise administrator may create or edit templates. Collection/item reads for export execution are scoped to the caller's workspace and are resolved by the server. `POST`/`PATCH` accept a declarative schema and return `400` for unsupported keys or values. Other roles receive `403`; workspace/template scope failures return `404`.

## Existing Page Version Read Interface

Preserve the current list and detail endpoints:

- `GET /api/workspaces/{slug}/projects/{project_id}/pages/{page_id}/versions/`
- `GET /api/workspaces/{slug}/projects/{project_id}/pages/{page_id}/versions/{version_id}/`

They remain protected by page read permission and active project scope. Restore is a separate live-document operation so loaded collaborators observe one canonical result.
