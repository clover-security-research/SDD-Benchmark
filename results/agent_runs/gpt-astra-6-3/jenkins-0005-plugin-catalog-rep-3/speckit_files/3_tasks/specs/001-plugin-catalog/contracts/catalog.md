# Plugin Catalog web contract

All paths below are relative to `/plugin-catalog/` except the Security setting. Use Stapler GET for views and exports, crumb-protected @RequirePOST for commands. Check permissions on the server and omit unavailable controls. Plugins/Install is controller-scoped, implied by Administer and independent of Manage. Permissions combine additively.

| Surface | Visibility and commands |
|---|---|
| Manage Jenkins → Security | Administer toggles enabled. SystemRead sees read-only state. Disabled catalog shows suspended status and prevents commands except enablement. |
| Catalog and Queue | Overall/Read sees entries, source order, queue and change history. Install or Administer queues Install, Upgrade and Rollback. Administer alone adds, edits, removes, sets policy or local cron and invokes Apply now. |
| Sites | Read sees sanitized list. Install registers, tests, edits, deletes or moves own private sites. Administer handles any site and converts custom sites. Move one owned ID to a position, preserving relative order of others. Saved token field stays empty with explicit retain, replace and clear choices. Test reports signature status and readable plugin count or sanitized failure. |
| Requests | Read searches and files, sees own requests and edits own pending details. Install and Administer see all and decide. SystemRead sees every page and request read-only unless separately granted writes. History visibility does not expose other users’ restricted request details. |
| History | Chronological JSON export scoped like the corresponding view, including revisions, reviewers, revision reviewed, comments, source, events and linked outcomes. |

Use stable IDs and expected revision or generation on writes. Return 403 for denied commands, 400 for invalid fields and 409 for stale or closed state. Redirect successful forms to the resulting detail. Never bind actor, approval count, owner or verified status from submitted data.

## Review and recovery

Show ID, requested and resolved versions, core, dependencies, size, source, justification, pin choice and active advisory links. Require exactly one selection from multi-plugin metadata. Share 5,000,000 bytes and 20 seconds across redirects, reads and parsing, cancelling outstanding I/O on deadline. Escape the first 2,048 bytes or shorter body as text with HTTP status and content type for unknown responses. Redact credentials before rendering or saving diagnostics. Never render vendor markup. Provide keyboard ordering alongside drag, labelled controls, focus restoration, announced results and text status independent of color.

Offer previous backup first, otherwise versions currently listed by the selected site. Offer next window or Roll back now. Show no-schedule waiting state and pending restart separately. Security skips display “Skipped — security warning” with advisory link.

## GET /plugin-catalog/queue/api/json

Use a permission-checked Stapler JSON response with the same rows as Queue, newest queued first with ID tie-break. Example pending row follows.

```json
{"actions":[{"id":"42","plugin":"pipeline-graph-view","operation":"install","requestedVersion":"3.4","resolvedVersion":"3.4","site":"default","downloadUrl":null,"sha256":null,"initiator":"reviewer2","requestId":17,"windowId":null,"status":"pending","reason":null,"advisory":null,"queuedAt":"2026-12-25T10:00:00Z","startedAt":null,"finishedAt":null}]}
```

Use explicit null for unavailable values and “Unavailable” in the UI. Local backup source is local with null download URL. Otherwise retain exact address except secret values. SHA-256 is computed hex. Status values are pending, running, awaitingRestart, installed, skipped and failed. Use UTC ISO 8601 times. Expose only allowlisted fields.

## Audit and reporting

Record enable, disable, entry and site mutations including order, submissions, revisions, decisions, enqueue, window start and finish and each result in both sinks. INFO download events identify plugin, version and sanitized source. Export monthly submissions by submission time, approval and verified installation durations from submission, and completed rollbacks per completed upgrade by finish month (undefined with zero denominator). Join controller ID and dated partner administrator counts before and after delegation. Apply partner business calendars to elapsed business time.
