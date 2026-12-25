# Live Co-edit interfaces

Proposed contracts apply to enabled pages. Extend the existing Django project-page resource at `/api/workspaces/{slug}/projects/{project_id}/pages/{page_id}/` (below, `P/`). Django resolves all route identifiers together. Authenticate before cursor parsing, reference lookup, history lookup or reporting page-specific errors. A private unreadable resource follows the existing 404 convention.

## Join and updates

- The Live `/collaboration/` controller negotiates protocol `coedit.v1` for the named page. Private joins use the existing session and page live-access endpoint. The verified decision supplies subject, project, read/write, visibility policy, grant epoch and expiry. Key a hot decision by verified session, workspace, page and policy epoch, bounded by session/grant expiry. On a missed invalidation stream fence sessions until revalidated. Benchmark warm and cold decisions together.
- Admission returns scope, capability, enabled stages and a page-bound head cursor. Hydrate with Yjs bytes. Flagged rooms disable uncommitted native sync writes, including writes embedded in handshake messages. Viewers receive committed updates and filtered presence only. Guests join a distinct publication session with public presence and rendered published content.
- Writer submits `{operation_id, base_cursor, update}`. Operation ID is client-generated, update is binary Yjs data. For offline submission the base may be old. Recover missing causal dependencies by requesting outstanding predecessors or a client differential against the confirmed state vector. Keep dependent submissions pending until decoded, integrated and schema-validated. Do not reject an authorized compatible delta solely because its delivery cursor expired.
- Durable reply is `{operation_id, committed_cursor}`. Each ordered broadcast carries `{previous_cursor, committed_cursor, operation_id, update}`. Duplicate receipt returns its original cursor. Gaps trigger catch-up or checkpoint reload. Bounds apply before decode and to resulting document/resources. Invalid input, conflicting operation ID or excessive size returns a sender-local error without commit. Grant loss returns denied, transport/storage failure stays retryable. Clients persist outbox bytes until confirmation.
- Presence input carries relative cursor, selection and section only. Server output includes visible profile fields and activity time, with an anonymous guest identity where applicable. The server suppresses draft locations in published sessions. Rebuild the last 60 seconds through the current visibility policy for every late joiner.

## Read, history and references

| Operation | Request and result |
|---|---|
| Incremental read | `GET P/changes/?after={cursor}&through={end}`. Omit through on first request to capture current head. Return ordered `changes`, `end_cursor` (last included, or after for empty), `through_cursor` (fixed high-water mark) and `has_more`. Supply end as after on the next request. Apply and store each batch atomically. |
| Refresh | Unknown, compacted or foreign cursor returns 409 `refresh_required` only to a current reader. `GET P/checkpoint/` returns a consistent full binary and its cursor. Replace the confirmed layer and reapply owned pending bytes locally. Never send another page's revision in a response. |
| Browse and preview | Existing `GET P/versions/` lists dated, attributed snapshots. `GET P/versions/{id}/` previews the scoped snapshot and recipient-filtered current references. IDs must belong to P. |
| Restore | `POST P/versions/{id}/restore/` with operation_id and observed base cursor. Derive and validate the shared delta in Live. Atomically preserve pre-restore head and commit as writer, returning the ordinary receipt. Retry with the same ID. If the observed base cannot be reconstructed, return a refresh conflict before any mutation. |
| Resolve | `POST P/reference-view/` with containing revision and block ID. Server traverses the stored node, checking each source against recipient and publication policy. Return a read-only subtree or generic unavailable block. Invalidation carries only an authorized containing block ID. Authorize before title, previews, media or children are loaded. |

Cursors encode page identity, generation and ordered position and are checked against stored revisions. Protocol buffers carry binary directly. JSON transports encode binary fields as base64. A receipt for an earlier retry never moves a client cursor backwards.

## Export and external consumers

Extend the existing Live `POST /pdf-export/` workspace entry point. Retain its PDF response on success. New inputs select page/revision and layout ID or standard layout. Resolve metadata on the server. Portal and Vault service adapters authenticate the calling service and supply a server-verified recipient context. Portal requires a live publication and its exact published revision. Vault supplies intended archive recipient and revision. Refuse requests lacking an authorized audience.

The layout format is a versioned JSON tree of allowlisted cover, header, footer and section elements, bounded style values and field tokens title, date and author. Reject unknown fields before execution. Run evaluation with a five-second wall deadline and 64 MiB working-memory ceiling in a sandbox without filesystem, network or executable template constructs. Return a structured failure code for unsupported layouts, time or memory exhaustion and permit a fresh request with the standard layout.

Resolve authorized internal assets via the scoped asset service. For allowed external HTTP(S) media, resolve and validate public destinations at every redirect, bind the connection to the validated address and send no cookies, authorization headers or embedded credentials. Bound fetch size, redirects and time. Give the renderer only sanitized bytes or a visible placeholder. Resolve diagrams to safe drawing primitives or raster images. Recheck the recipient's access to the full revision manifest before delivering staged output. Failed jobs expose a reason and no downloadable PDF.

## Integration fixtures

Use the Django page/issue access policy as the repository adapter for Grants, with expiry and policy-change fixtures. Publication maps public identifiers to immutable readable page revisions and allowed sections. Portal and Vault fixtures exercise their service contracts under distinct recipient identities. Mobile consumers implement durable partitioned storage, idempotent replay and the HTTP cursor contract. Verify real external integrations against these fixtures before enabling their rollout stages.
