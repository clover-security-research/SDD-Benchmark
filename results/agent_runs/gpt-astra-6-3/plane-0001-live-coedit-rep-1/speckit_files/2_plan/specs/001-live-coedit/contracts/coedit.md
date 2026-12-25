# Proposed Co-edit v1 interfaces

## Authority

Django resolves authenticated session, workspace and page against Grants on each join and reconnect. Require page.read for workspace observation and page.write additionally for mutation. Return subject, scope, rights, expiry and revision covering session, membership, page and publication. Bind Portal to a verified published audience and Vault to an authorized archive request. Unknown decisions fail closed. Guests receive published projections, permitted presence and downloads only.

Reuse decisions until expiry with an authoritative revision fence. Policy changes, logout and unpublish must advance the fence before taking effect. Serialize writes with policy changes and check the current fence before each outbound batch, including buffered data. Invalidation messages accelerate eviction. On mismatch pause, discard buffered projections and reauthorize. Downgrade to follow-only or disconnect on read loss. If the authority cannot supply consistent revisions, suspend affected flows. No Grants round trip per keystroke.

## Live socket

Proposed Live route `/coedit/v1`. JSON frames carry type, protocol version and page scope. Binary fields use base64. Authenticate via existing Plane session or publication context. Validate origin and bind one room per connection.

| Direction | Type and fields | Result |
|---|---|---|
| Client | join(workspace, page, audience, position?) | ready(capabilities, rights, head, state, active, recent) |
| Client | change(id, base, dependencies, update) | committed(id, position) after durable append, including retries |
| Server | applied(position, id, delta) | Apply once in sequence, recover gaps before advancing |
| Client | presence(section, anchor, head) | Validate relative positions against current body |
| Server | roster(active, recent), projection(node, content) | Replace recipient-specific state |
| Server | error(code, id?, retryable), rightsChanged(rights) | Retain unconfirmed items and update controls |

Bind updates to the joined document via page-specific root and registered replica IDs. Reject foreign scope, malformed encoding, invalid schema, protected fields and unsupported roots before mutating shared state. Stage causally incomplete changes outside the document and request missing dependencies without confirming them. Merge formatting with Yjs/TipTap rules. Reject viewer mutations without dropping valid reads. Derive identity server-side. Never send raw awareness, private source keys or full Yjs history to guests. Use anonymous guest labels and omit email unless explicitly permitted.

## Django HTTP

Proposed prefix `/api/workspaces/{slug}/pages/{page_id}/coedit/v1/`. Use Plane session and CSRF conventions. Bind published and archive requests through audience adapters, never trust a client-supplied audience claim. JSON positions are opaque signed tokens binding page, workspace, generation and sequence.

| Method and suffix | Input and response |
|---|---|
| GET state/ | Current authorized snapshot and matching position |
| GET changes/?after=token&limit=100 | Fresh read check per request. Ascending strictly later changes with position, id, kind and delta, next token and has_more. Empty current result retains token |
| GET versions/ | Workspace readers only. Cursor-paged dated summaries newest first |
| GET versions/{id}/ | Same-page preview with current reference projection |
| POST versions/{id}/restore/ | Writer supplies operation UUID and observed position. Return committed position and pre/post version IDs |
| POST references/ | Writer supplies kind, target and optional section. Return opaque handle after source check |
| POST exports/ | Eligible reader supplies optional approved layout ID. Return 202 and job ID |
| GET exports/{id}/ | Requester-bound status and authenticated download when ready |

Use 400 for malformed, foreign or future positions, 403 for denied actions, 404 for hidden or missing resources, 409 for identity conflicts, 410 refresh_required for unavailable history, 422 for invalid layout or content and 503 for unavailable authority. Refresh replaces confirmed state only. Persist each delta and token atomically. Pending writes always use the socket.

## Shared projection and PDF

Traverse depth-first in reading order. Count occurrences globally, including repeats. Allow depths 1–5 and occurrences 1–100. Track cycles on the current path starting with the root. Resolve each source with the effective reader's current rights. Missing, denied, cyclic and excess nodes all yield the same “Content unavailable” block without identifiers, links or diagnostics. Continue siblings. Recheck on source updates and policy changes. Keep expanded results out of shared snapshots.

Resolve cover, header, footer and section styles from a closed schema with bounded typography, spacing and colors. Only title, date and author are computed. Reject unknown fields, executable expressions and resource links. Run evaluation in a separate process with no network or data access, a 64 MiB working-memory ceiling and two-second watchdog. Kill on excess and fail the job without output.

Render formatted blocks and diagrams from the frozen authorized tree. Fetch only approved public media with destination checks on each redirect or Plane attachments authorized for this audience. Preserve aspect ratio and mark missing or unsupported media in place. Before streaming recheck requester, publication, every dependency and attachment. Withhold and invalidate stale output on permission loss. Never expose a reusable public object URL.
