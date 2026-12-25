# Plugin Catalog interface contract

Paths are relative to the controller context. Expose a Plugin Catalog link and direct /pluginCatalog/ route. All changes require authenticated crumb-protected POST under normal Jenkins CSRF rules and server-side authorization. Use stable IDs from server state for actor, ownership and target lookup. Administrators inherit all Steward operations. Overall/Manage alone adds none.

| Surface | Access and behavior |
|---|---|
| Manage Jenkins → Security → Plugin catalog | Overall/Administer toggles and saves cron. Blank clears schedule. Invalid input preserves previous value. Disabled mode shows retained history and suspends changes except administrator configuration. |
| GET /pluginCatalog/ and sites, queue, history subpages | Overall/Read browses sanitized entries, ordered sites, actions and history. SystemRead can inspect all pages read-only. Grants are additive. |
| POST entries/save, entries/remove, applyNow | Administer only. Show removal impact and confirm controller-wide actions. |
| POST requests/preview, requests/file, requests/edit | Overall/Read for filing, requester only for pending edits. Accept registered site or web URL, plugin, optional version, pin and justification. Require selection for multiple results. Show newest compatible default, source, version, size, core, dependencies, warnings and conflicts. Preserve correctable errors with HTTP status, content type and at most 2 KB escaped, redacted text. |
| GET requests/{id} and requests/{id}/history.json | Requester, Plugins/Install or SystemRead. Show progress through restart, revision differences since each vote and chronological JSON export. |
| POST requests/approve, requests/reject | Plugins/Install. Supply request ID, observed revision and policy generation, plus mandatory rejection comment when rejecting. Self-approval counts once. |
| POST sites/test, sites/add, sites/edit, sites/delete, sites/move | Plugins/Install. Existing private site operations using saved credentials require owner or administrator. Test returns plugin count and signature status or sanitized failure. Never return stored token. Drag and keyboard controls submit the same move. Delete preserves installed files. |
| POST sites/convert | Administer only via Manage as private site. Preserve ID and order subject to displayed precedence constraints. |
| POST queue/install, queue/upgrade, queue/rollback, queue/rollbackNow | Plugins/Install and live entry required. Offer previous backup first, otherwise a currently listed version. Ordinary actions wait for a window. Roll back now starts only recovery and required dependencies. |

POST routes above are relative to /pluginCatalog/. Return a redirect to the affected page on successful form submission, inline validation with 400 for invalid input, 403 for denied permission, 404 for missing records and 409 for stale, closed, disabled or busy operations. Duplicate votes cannot increment the count. Use localized Plugin Manager tables, labeled forms, visible focus, keyboard navigation, announced status and text alternatives to color.

## Queue and evidence

GET /pluginCatalog/queue/api/json returns application/json with an actions array using the same ordered projection as Queue. Example pending record:

```json
{"actions":[{"id":42,"plugin":"pipeline-graph-view","kind":"install","version":"3.4","site":"default","url":null,"sha256":null,"initiator":"ola","automatic":false,"requestId":7,"windowId":null,"status":"queued","reason":null,"advisory":null,"queuedAt":"2026-12-24T10:00:00Z","startedAt":null,"completedAt":null}]}
```

Use lowercase queued, running, installed, skipped and failed. Render null as unavailable. Show “Skipped — security warning” with advisory link for warned targets and affected roots. History JSON includes request ID, requester, ordered revision and vote events with timestamps, actors, comments, reviewed fields and revision references, decision and linked action results including actual version and masked source.

Emit settings, entry, request, vote, site and order changes, queue submissions, window boundaries and every result to the controller logger and plugin-catalog/audit.log under JENKINS_HOME. Log downloads at INFO with ID, version and sanitized URL. Mask credential values including custom token parameters in every sink, redirect, diagnostic and export. Preserve other URL details. Never expose raw credential objects.
