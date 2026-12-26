# Co-edit interfaces

Proposed extensions apply only when enabled. Use UUIDs, UTC timestamps, decimal revision strings and base64 Yjs updates in JSON. Derive identity from the authenticated session. Enforce CSRF on browser mutations and validate socket origins. Never accept client assertions of roles, recipients or rendered source content.

## Live

Negotiate coedit-v1 on the existing collaboration socket. Before loading any state, call the workspace page live-access endpoint with verified session context. Grants resolves canonical scope and page.write or page.read. Write implies read. Bind decision to connection and page until disconnect. Unknown rights fail closed. Published sessions require current publication and receive sanitized published projections and filtered presence only.

- Server sends joined with role, capabilities, page cursor, initial state, active roster and recent activity. Subscribe before reading head and reconcile intervening revisions. Disable implicit client sync writes and unfiltered awareness forwarding.
- Writer sends change with operationId, pageId, update and base cursor. Replay in local order, one outstanding per queue. Reject wrong scope, reader writes, malformed frames and configured size excess before shared mutation. Decode on an isolated copy at head, require complete dependencies, allowed roots, valid editor schema, reference shape and bounded resulting size. Request missing predecessors or resync on gaps. Never discard work for an old base.
- Live calls a service-authenticated internal Django append endpoint with bound connection decision, expected head, operation, bytes and derived projections. Under row lock verify scope and generation, check duplicate first, then compare head. Matching duplicates return original receipt, changed payload under same key returns conflict. On stale head reload and revalidate. Commit journal and projections together before ack(operationId, revision). A transport sync event is insufficient.
- Notify Redis with page and revision after commit. Each instance fetches missing records in order and sends committed(revision, operationId, update). Ignore duplicates, poll head for missed notifications and recover gaps before advancing. Return rejected(operationId, code, retryable) only to sender. Rebuild rejected optimistic state separately from retained unsent work.
- Clients send presence(anchor, head, section). Server validates positions, supplies identity, filters display name, avatar and email by profile visibility and emits roster deltas. Map positions to permitted published sections or omit. Guests get anonymous labels. Heartbeat every 15 seconds with 45-second leases.

## HTTP

Relative to `/api/workspaces/{slug}/projects/{projectId}/pages/{pageId}/`. Verify active scope and current rights on every call. Return 401 for missing authentication, 403 for insufficient action rights on visible pages, 404 for hidden or absent resources, 413 for size and 422 for invalid content. No private responses in shared caches.

| Method and path | Request and successful response |
|---|---|
| GET coedit/state/ | Reader receives full current binary and opaque page-bound cursor. |
| GET coedit/changes/?after={cursor} | Reader gets changes strictly after cursor through captured latest inclusive, ordered by revision, plus latest cursor. Stream one consistent range. Current returns an empty list. |
| GET versions/ and GET versions/{id}/ | Writer gets dated actor and provenance summaries or selected content with current audience-resolved references. Compare two details in the UI. |
| POST versions/{id}/restore/ | Writer supplies operationId and observed cursor. Return new revision and version ID using [restore semantics](../data-model.md). Deduplicate retries by request identity. |
| GET coedit/references/{key}/ | Return read-only projection for a reachable reference or neutral unavailable node. |
| POST coedit/exports/ | Authorized reader supplies optional layout ID. Return 202 with job ID. GET coedit/exports/{id}/ returns status and authorized PDF when ready. |

Unknown, future, malformed or foreign cursors return 409 with code reload_required after access checks. Reload a fresh confirmed base separately, then overlay the original account's pending changes. Apply a complete contiguous response to staging and atomically persist confirmed state and latest cursor only on success.

## Projection and PDF boundaries

Use the same resolver for live, history, published, mobile display and PDF. Check each source under the receiving audience. Track the current recursion path and stop at repetition, missing access, deletion or hop six. Return the same unlabeled placeholder without source metadata and continue siblings. Scope any memoization to one request and audience. Resolve issue changes from authoritative issue data.

Portal submits verified published scope only when downloads are enabled. Vault supplies a trusted archive audience through a service adapter. Deny unknown audience rules. Pin root and each resolved source once per job. Fetch public media through restricted egress with destination and redirect checks, byte and time limits. Fetch authorized Plane objects by scoped asset ID. Decode supported formats with size limits, preserve proportions and mark omissions inline. Render diagrams without external loading and paginate tables with repeated headings.

Require enterprise entitlement for custom layouts. Validate a closed schema of cover, header, footer, section styles and title/date/author substitutions. Pass only permitted values to a memory-limited interpreter process without filesystem or network access. Terminate after two seconds excluding media and rendering. Return invalid_layout or layout_timeout with a safe explanation and default-layout retry option.
