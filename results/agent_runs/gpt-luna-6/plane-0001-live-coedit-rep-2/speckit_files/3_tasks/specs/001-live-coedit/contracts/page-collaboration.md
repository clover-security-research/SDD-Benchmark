# Page Collaboration Contracts

These contracts describe the externally observable API and WebSocket behavior. Existing route naming and response envelopes should follow the current Django REST Framework and live-service conventions. Every endpoint must authorize the requesting user independently; identifiers supplied by the client do not establish access.

## REST API

### Check live page access (existing endpoint, extended for revalidation)

`GET /api/workspaces/{workspace_slug}/pages/{page_id}/live-access/?action={view|edit}`

- Authenticated with the caller's existing session cookie.
- The live service calls this on every connection and at most 60 seconds apart for active sessions.
- `action=view` returns `{ "project_id": "<uuid>", "read_only": true|false }` only for users allowed to view the page.
- `action=edit` returns `{ "project_id": "<uuid>" }` only for users allowed to edit the page.
- Denials return 404 without confirming whether the page exists. Unknown access state, API errors, or stale credentials fail closed.
- On revalidation denial, the live service stops document delivery and update acceptance and closes the socket. A read-only result downgrades the connection before further updates are accepted.

### Catch up a page document (new)

`GET /api/workspaces/{workspace_slug}/projects/{project_id}/pages/{page_id}/changes/?state_vector={base64url}`

- Authenticated page readers only; the endpoint applies the same active project-page scoping as page reads.
- `state_vector` is the base64url-encoded Yjs state vector last persisted by the client. The endpoint validates encoded size and document identity before decoding.
- `200 OK` returns:

```json
{
  "mode": "delta",
  "update": "<base64url Yjs update>",
  "state_vector": "<base64url current Yjs state vector>"
}
```

- `mode` may be `snapshot` when the client vector is absent, invalid for incremental comparison, or cannot be served incrementally. The response then contains the full current Yjs update in `update`.
- The API never returns a binary page update before current view authorization succeeds. Errors do not erase the client's IndexedDB state. Clients apply the update idempotently, retain local pending edits, then use normal live sync if available.

### Restore a page version (new backend route for existing web client)

`POST /api/workspaces/{workspace_slug}/projects/{project_id}/pages/{page_id}/versions/{version_id}/restore/`

- Requires current edit access and a version belonging to this page/workspace and an active project-page link.
- The server loads the version, applies a restore operation against the latest live page state, persists the resulting Yjs state, and creates a new version attributed to the restoring editor.
- `200 OK` returns `{ "page_id": "<uuid>", "version_id": "<new version uuid>", "restored_from": "<version uuid>" }`.
- View-only users and missing/out-of-scope versions are denied without leaking version content. Existing history remains available.

### Resolve embeds (new)

`POST /api/workspaces/{workspace_slug}/projects/{project_id}/pages/resolve-embeds/`

Request:

```json
{
  "sources": [
    { "type": "page", "id": "<uuid>" },
    { "type": "issue", "id": "<uuid>" }
  ],
  "max_depth": 5
}
```

- Authenticated using the current reader session. Check each source independently with that reader's current access. A readable containing page does not imply access to its sources.
- Server clamps `max_depth` to five and uses a visited-source set to stop cycles.
- Return one result per requested source: `available` plus permitted display content, or `unavailable` with a generic placeholder. Never include denied source names, body text, URLs, or private profile data.
- Batch and nesting limits are validated server-side. Export uses the same resolver internally rather than trusting previously resolved client data.

### Export a page as PDF (existing endpoint, extended)

`POST /pdf-export/`

- Retain the existing authenticated request fields (`pageId`, `workspaceSlug`, `projectId`, title/author/subject, page size/orientation, file name and asset options).
- Add optional `layoutId` for an approved declarative enterprise layout. The server validates workspace ownership and schema version; clients cannot submit executable layout code.
- The export service rechecks page and each embedded source's access for the requesting identity, resolves the current content, limits media processing using existing service bounds, and returns a PDF or a structured validation/authentication/fetch/generation error.
- Missing/inaccessible media and embeds render as safe placeholders. Published downloads and archives use the same resolver and access rules.

## WebSocket Collaboration

### Connection

- Connect to the existing live service WebSocket at `/collaboration/` using the Hocuspocus/Yjs provider protocol.
- Document name is the page UUID. `documentType=project_page`, workspace slug, and authenticated user token identify the request; the server derives project scope from its successful access check.
- `action=view` authorization sets a server-enforced read-only Hocuspocus connection for viewers. Editors may submit Yjs document updates.
- A connection is not allowed to receive the document snapshot until authentication and page authorization succeed. The first loader's authorization is never reused as another participant's authorization.
- Active authorization is rechecked at least once per minute. Revocation closes or downgrades the session before further content is sent or edits are accepted. On denied reconnect, local IndexedDB changes remain device-local and show blocked/unsynced status.

### Document updates and catch-up

- Document data uses the existing Hocuspocus Yjs sync protocol and existing `Page.description_binary` persistence. No custom text-operation merge protocol is introduced.
- Offline clients persist Yjs state locally. On reconnect they first complete authorization, then exchange Yjs updates. Duplicate delivery is safe under Yjs update semantics.
- The catch-up REST route accepts the same state vector representation. If it returns a full snapshot, clients merge it with their authorized local state; if edit access has been revoked, the server must not accept the client's local updates.

### Presence

Presence uses Yjs Awareness on the existing collaboration connection. Application awareness state is limited to:

```json
{
  "display_name": "<approved display name>",
  "avatar_url": "<approved avatar URL or null>",
  "cursor": { "anchor": "<document position>", "head": "<document position>" },
  "section": "<current section identifier or null>"
}
```

Awareness expires when a peer disconnects or the lease expires. Guests may receive only the display name and avatar; no email, account token, or private profile fields are included. Presence is delivered only to participants with current page-view access.

## Compatibility and Security Requirements

- Keep existing page JSON, HTML, and Yjs binary representations compatible with current editor/API consumers.
- Validate UUIDs, base64url encoding, payload size, enum values, recursion depth, template schema and media URL policy at service boundaries.
- Do not cache resolved source content across principals unless the cache key includes all authorization scope and invalidation is tied to permission changes.
- Treat a timeout or unavailable permission service as denied for new data delivery and edits; preserve offline local data for later user recovery.
