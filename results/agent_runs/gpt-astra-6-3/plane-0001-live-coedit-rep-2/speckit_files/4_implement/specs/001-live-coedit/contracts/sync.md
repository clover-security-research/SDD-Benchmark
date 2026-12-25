# Proposed v1 sync contract

## Authority

Live authenticates the existing session on every join and reconnect. Django resolves page, tenant, publication and Grants from trusted records. Return a session-bound decision with scopes, profile mask, expiry and epoch. Require page.read for content and page.write additionally for mutation. Published guests receive only the published projection and permitted presence/downloads. Never accept actor, tenant or role assertions from frames.

Before a rights, publication or session change takes effect, fence affected commits in Django, pause affected deliveries on every serving replica, discard queued restricted frames and acknowledge the barrier. Exclude unreachable replicas from service and terminate their streams before completing the change. On lost authority continuity suspend traffic until revalidated. Check local epoch and expiry before each action and send without querying Grants per keypress. Reauthorize affected connections, downgrade writers to live readers or close on read loss. Apply the same rules to indirect source subscriptions and export delivery.

## Live frames

Use a versioned ws route relative to Live at `/coedit/v1/pages/{pageId}`. JSON envelopes use base64 Yjs updates and decimal-string positions. Enforce frame and decoded size limits before expensive work.

- Client `join` supplies protocol version. Server `ready` returns capabilities, current position, authorized state and current/recent presence separately. Subscribe before reading the head and drain later positions in order. Guests receive sanitized rendered projections on join and refresh, never raw Yjs history.
- Writer `edit {id,update}` submits a local delta. Bound decode work in an isolated worker, apply to a disposable copy, reject unknown roots, invalid schema, unsafe attributes, unrelated handles and unauthorized field changes. Defer unresolved causal dependencies with `missing_dependency` and retry predecessors first. Never broadcast uncommitted state.
- Live calls service-authenticated Django append with decision binding, generation, expected head, UUID, update and derived projections. Follow [transaction rules](../data-model.md). Return `ack {id,position}` only after commit. Broadcast `change {position,update,kind}` in order including to sender. Redis hints trigger journal fetch. Poll heads to repair lost final notifications. Ignore duplicates, stop at gaps and reload if needed.
- `error {id,code,retryable}` distinguishes invalid, oversized, denied, expired and transient failures. Keep rejected work recoverable. Retry transient failures with jittered backoff and stable IDs. Display retry and author-only copy/download. On quota failure freeze additional offline changes and mark unpersisted text unsaved.
- `presence {anchor,focus,section}` is available to readers. Validate positions against visible content. Deliver filtered current updates and departure removals. Guests see anonymous labels and published positions only. Members receive permitted name/avatar and separately authorized contact fields. Apply identical filtering to recent events.

## Mobile HTTP

Under Django `/api/workspaces/{slug}/pages/{pageId}/coedit/`, GET `state/` returns confirmed binary and opaque page-bound cursor. GET `changes/?after={cursor}` returns `{changes:[{position,update}],cursor,hasMore}` in ascending order strictly after cursor, up to 100 entries. Bind cursor to page and position using Django signing without age expiry. Check workspace read permission first. Return unchanged cursor for an empty current response. Invalid, foreign, future, pruned or discontinuous range returns 409 `fresh_copy_required` without advancement. Fetch state, reapply pending locally and retry through the writer protocol. Persist each batch and cursor together. Return 401 for expired authentication and uniform 404 for invisible resources.
