# Live Co-edit interfaces

These proposed additions are negotiated as protocol version 1. Existing unflagged clients keep their existing routes. HTTP examples below use the Django page resource `/api/workspaces/{slug}/projects/{project}/pages/{page}/` as their base unless indicated otherwise.

## Session and change transport

- Use Live's existing `{LIVE_BASE_PATH}/collaboration/` connection. Bind authenticated session, canonical workspace/page/lineage, negotiated capabilities and decision expiry on join. Load bootstrap (title and body, lineage, committed sequence) and subsequent committed updates through one consistent head. An unreadable page has the same response as a missing page. Decision-service failure refuses the join.
- A flagged writer sends `change {page, lineage, id, dependencies, update}`. The ID remains stable through reconnect. Encode Yjs binary directly on the socket, base64 on JSON interfaces. Require agreement with the bound room, permitted roots and editor schema. Limit encoded/decoded size and validation work. Validate on an isolated candidate before persistence. Return a retryable missing-dependency result for out-of-order dependent changes. A read-only socket can send scoped awareness only. Reject all other document mutation paths including ordinary provider sync upload and legacy HTTP PATCH for active co-edit pages.
- The internal authenticated Live→Django append carries the expected head, principal and decision generation. Compare under the page lock, retry candidate validation on head conflict, and atomically check revocation and expiry. Return `ack {id, sequence}` only after commit. Publish committed updates in order and replay journal gaps. Malformed, oversized, stale-lineage or mismatched messages have no side effects. Generation loss or policy feed failure suspends delivery until the decision is re-established.
- Awareness input contains only relative location, selection and viewed section. Server supplies identity and timestamp. Emit current set and permitted events since now minus five minutes, then joins/updates/leaves. Workspace viewers get display name, avatar and directory-visible email. Published viewers get public name or guest alias, public avatar and positions only in published content. Deliver a filtered read-only representation to public clients. Raw Yjs history, deleted items, legacy source labels and workspace awareness must stay behind the audience boundary.

## Short reads and versions

| Operation | Success | Exceptional result |
| --- | --- | --- |
| GET `coedit/bootstrap/` | Authorized current page snapshot and opaque cursor for exactly that sequence and lineage. | Unreadable or absent → 404. Decision unavailable → 503. |
| GET `coedit/changes/?after={cursor}&limit={n}` | Check current page.read first. Return ordered contiguous `changes[{sequence,update}]`, `next` and `hasMore` relative to the captured head. Bound count and bytes while allowing at least one accepted change. Empty current result echoes the cursor. | Authenticate cursor integrity and page/lineage scope. Expired, malformed, future or foreign position → 409 `refresh_required` with only the requested page's bootstrap route. |
| GET `versions/` or `versions/{id}/` | Dates and page-scoped version identifiers, or a preview with current authorized reference projections. Readers can compare two previews. | Out-of-scope version → 404. |
| POST `versions/{id}/restore/` | Writer submits stable request ID and observed base cursor. Return committed sequence and broadcast the resulting ordinary change. | Access denied or inaccessible version → scoped denial. Unavailable base → refresh before starting a new restore. |

Persist a received batch and its cursor in one local transaction. On refresh replace the acknowledged replica and replay original queued updates of the same lineage. Journal retention never sets an age limit on those updates.

## Reference resolution, publication and export

For live views, previews and downloads, provide a batch resolver keyed by parent and opaque source references. Verify the parent and each source with the actual viewer, and derive workspace/project relationships server-side. Return an ordered tree of permitted nodes or a neutral unavailable node with no source metadata. Coalesce lookups per audience and request. Invalidate open projections on edits, deletion, unpublication and permission changes. Subscribe only to references visible to that audience. Published reads require an active page-specific publication and an explicitly read-only bootstrap.

Extend `POST {LIVE_BASE_PATH}/pdf-export/` in flagged mode with an optional entitled template ID. Workspace identity comes from the session, guest scope from the verified publication, and Vault scope from a verified service request binding archive job, intended audience and page. Reject unverified archive claims. Derive title, date and author on the server. Return 202 with scoped job/status and download locations. Status exposes pending, complete or a typed failure such as `template_timeout`; failed results offer a default-layout retry. Downloads require a fresh audience decision and unchanged source/media access generations.

Run only validated layout operations on cover, header, footer and section style with title/date/author fields in a separate memory-bounded worker with no network or filesystem. Terminate template evaluation after five seconds independently of content and media rendering. Resolve media IDs under the audience, fetch only approved locations, validate redirects and retain aspect ratio. Render diagrams and nested nodes in order; inaccessible or missing media has a local placeholder. Publish the artifact atomically after complete rendering.
