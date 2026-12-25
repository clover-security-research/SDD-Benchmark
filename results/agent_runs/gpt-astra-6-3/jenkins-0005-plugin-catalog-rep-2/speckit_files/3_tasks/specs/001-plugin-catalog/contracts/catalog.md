# Plugin Catalog interface contract

All paths are controller-relative. Require authenticated permission checks on each route and object lookup, including nested Stapler objects. Use POST with standard Jenkins crumb protection for changes and connection tests. Reject unauthorized actions with 403, wrong methods with 405, invalid input with 400 and stale state with 409. Never apply partial changes. Disabled mode hides navigation and blocks catalog mutations except administrator enablement.

| Surface under /plugin-catalog/ | Access and behavior |
| --- | --- |
| index, sites/, queue/, history/ | Overall/Read sees policies, effective sources, sanitized sites and operational history. Keep other users’ request details private. |
| requests/, requests/{id}/ | Read files and follows own requests and edits own pending revisions only. SystemRead inspects all pages and requests. Plugins/Install and administrators review all. |
| requests/submit, requests/{id}/edit | Require reason, one site plugin with optional version or vendor URL, selection for multi-plugin sources, optional pin. Return revision and preview or correctable diagnostic. |
| requests/{id}/approve, requests/{id}/reject | Install with revision seen, comment mandatory for rejection. Show effective ID, version, source, size, core, dependencies, warnings and revision history. Invalid or incomplete preview blocks approval. Duplicate approval returns unchanged state. |
| sites/add, sites/test, sites/{id}/edit, move or delete beneath site ID | Install creates or tests. Stored credential use and mutations require owner with Install or admin. Report count and signature result or sanitized retrieval error. Blank token preserves saved value, separate clear control. Never return token. Move only authorized row using drag or keyboard up/down, preserve other relative order. |
| entries/{id}/install, upgrade, rollback, rollbackNow | Install for listed IDs only. Show saved version first, otherwise older current listings. Return action link. |
| entries/add, entries/{id}/edit or remove, sites/{id}/convert, schedule, applyNow | Admin only. Conversion labeled Manage as private site. Empty cron leaves ordinary work waiting. Security toggle lives under Manage Jenkins → Security. |
| requests/{id}/export | GET for authorized request viewers. JSON includes request, all numbered revisions and redacted previews, dated decisions with revision, identities and comments, linked action IDs and outcomes. |

SystemRead alone grants no writes. Manage alone adds no delegated rights. Never expose uninstall, upload or unrelated configuration through delegation. Use localized Plugin Manager tables, labeled forms, visible focus, non-color statuses, announced preview results and accessible reorder controls.

## GET /plugin-catalog/queue/api/json

Return HTTP 200 application/json with an actions array from the same snapshot and order as Queue, newest queued first with ID tie-break. Each item includes:

- String id, plugin, operation (install, upgrade, rollback), version, source, downloadUrl, sha256 (hex), initiator and status. Use pending for unresolved values and local for saved-copy source and URL. Preserve nonsecret URL components while masking credentials everywhere.
- Nullable requestId, runId, detail and advisoryUrl, plus queuedAt, startedAt and completedAt in UTC ISO 8601, null until reached. Status values are queued, running, installed, failed, skipped and cancelled. A warning renders “Skipped — security warning” with advisory link and affected dependency in detail where applicable.

## Repository input

Accept Jenkins update-center.json plugin maps, plain or wrapped, and direct HPI/JPI manifests. For repositories offering history, support an optional versions array on a plugin inside verified metadata, each item a full same-ID Jenkins plugin descriptor with distinct version and artifact URL. Standard single-release feeds remain valid. Never infer unlisted rollback URLs. Bind vendor selection to the reviewed artifact and published digest or compute a digest during bounded preview.
