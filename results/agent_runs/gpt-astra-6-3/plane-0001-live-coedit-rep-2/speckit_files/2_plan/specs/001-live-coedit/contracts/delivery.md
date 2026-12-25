# Proposed rendering and delivery contracts

Use the Django page prefix and denial semantics in [sync](sync.md). Recheck access at request and delivery. Require normal session and CSRF protections for mutations.

## References

POST `mirrors/` with target type (page or issue) and ID returns an opaque handle to an authorized writer. Insert a noneditable Tiptap atom. GET `mirrors/{handle}/` returns a sanitized subtree or identical generic unavailable node without title, URL, target identifier or reason. Verify containing document and handle binding. For published views resolve server-side under publication policy.

For each edge check current recipient rights before fetching content. Start at depth zero, stop beyond hop five or on a repeated typed ID in the current ancestry. Pop on return so siblings remain independent. Missing and denied targets use the same placeholder. Subscribe to page and issue commit and policy events for every dependency. Re-resolve affected branches on invalidation and reconnect, repairing missed events by revision checks. Keep rendered trees outside shared state. Use this resolver on fresh visits, history, restore, Portal, Vault and PDF.

## History

Workspace readers GET `versions/?before={cursor}` for newest-first IDs, times and positions ordered by time and ID. GET `versions/{id}/` returns a permitted preview. Compare two previews side by side. Reject cross-page IDs. POST `versions/{id}/restore/` requires write and accepts request UUID and observed base position. Retain the observed base while preparing restore or return 409 for refreshed comparison.

Compute a schema-aware diff on a clone of that base using stable block IDs and relative text ranges, preserving reference atoms. Encode one Yjs transaction targeting only observed items. Merge this same delta onto the latest head on contention so independent inserts survive. Reconcile concurrent additions inside removed containers into surviving blocks before validation. Save pre-state and commit per [data model](../data-model.md). Return new position and send a restore change to all readers.

## PDF

POST `exports/` with optional layout revision returns 202 and job ID. Derive member audience from session. Portal passes verified publication and download entitlement, Vault passes authenticated archive audience through a service-only adapter. Reject unknown audiences. Pin root and resolved source revisions in a private manifest, retry capture if dependencies change during collection. GET `exports/{id}/` returns status. GET `exports/{id}/file/` streams ready PDF after rechecking requester, audience, publication and all dependencies. Invalidate and regenerate on narrowed visibility. No public artifact URLs.

Render selectable text, proportional images and diagrams with pagination. Resolve permitted attachment IDs through scoped storage. For approved HTTPS origins validate scheme, host, port and resolved public addresses at each redirect, pin the validated destination, isolate egress and forward no credentials. Deny local paths, private networks and unapproved types. Cap each retrieval across redirects at five seconds and 10 MiB streamed, bound decoded pixels and disable external diagram resources. Substitute a labeled omission on media failure.

Enterprise layouts allow only typed cover, header, footer and section styles plus title, export date and page author substitutions. Reject unknown directives, code and URLs. Evaluate without network or filesystem access under one second computation and 32 MiB working memory. Return 422 with offending field or budget reason and standard-layout retry action for invalid input, equivalent failed job status for runtime limits. Retry without layout only on request.
