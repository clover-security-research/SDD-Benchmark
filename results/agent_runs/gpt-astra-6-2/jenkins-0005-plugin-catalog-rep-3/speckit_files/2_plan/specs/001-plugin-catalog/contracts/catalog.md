# Catalog UI, authorization and queue API

Paths below are relative to the controller context. Use stable IDs in links and server-side permission checks on every view, export and command. Manage Jenkins → Security exposes the enabled toggle to Overall/Administer. When disabled, hide catalog navigation and suspend catalog mutations and dispatch. Retain state for reactivation.

| Surface | Viewer or actor | Contract |
|---|---|---|
| Plugin Catalog, Sites, requests, queue and action history | Overall/Read | Browse sanitized summaries. Filing requires one plugin, a source and a nonblank justification. Return a stable request link on success. |
| Pending request | Requester | Edit the selected plugin, source, version or justification. Show each dated revision, its preview or diagnostic and which reviewers signed that revision. |
| Review | Plugins/Install or Overall/Administer | Display the source, effective version under any existing policy, required dependencies, warnings and latest edits before approval. Count each authenticated reviewer once. Require a comment for rejection. Show the entry and queue links after final approval. |
| Catalog entries | Overall/Administer for direct creation, policy changes or removal | Show policy, anchor, provenance and continuing policy after rollback. Stewards can queue catalog-bound install, upgrade and rollback. |
| Sites | Overall/Read to list, Steward or administrator for scoped operations | Follow the [source contract](sources.md). |
| Maintenance | Overall/Administer | Save an empty or valid Jenkins cron expression, show controller time zone, Apply now to process a window. A Steward may trigger Roll back now for the selected catalog target. |
| Catalog pages and approval export | Overall/SystemRead or Overall/Administer | Read all catalog views including configuration and audit evidence. Export one request as JSON with dated revisions, changed fields, reviewer IDs, decision times/comments, terminal result and linked action. SystemRead itself grants no write operations. |

Require POST and normal Jenkins CSRF protection for changes. Use current authenticated identity for ownership and approvals. Return a permission denial for unauthorized direct calls, a field error for invalid input and a conflict for stale revisions or closed requests. Make repeat delivery of a successful command return the original result where its operation key matches. Overall/Manage alone grants no Steward capabilities.

## GET /plugin-catalog/queue/api/json

Use the same read guard, record selection and redaction as the Queue page. Export an `actions` array, newest queued first with a stable ID tie-break. Each row has the following fields. Unknown scalar values are null.

| Fields | Semantics |
|---|---|
| id, kind, pluginId, entryId, requestId, requestUrl, windowId | Stable correlation. Kind is install, upgrade or rollback. Request links are optional. |
| resolvedVersion, siteId, artifactUrl, sha256 | Populate as resolution and verification proceed. URLs retain nonsecret parameters. A local backup identifies its source without disclosing a filesystem path. Digest is lowercase hexadecimal. |
| initiatedBy, executor | User ID or originating entry for automatic policy work, plus the controller executor when claimed. |
| status, phase, reason, advisoryUrl | Queued, running or terminal outcome, with the active phase where applicable. A warning yields “Skipped — security warning” and an advisory link. A failed prerequisite identifies the blocking action. |
| queuedAt, startedAt, completedAt | ISO 8601 UTC instants. Completion follows a verified terminal result. |

Use the same credential-free projection in exports and log messages. Send each artifact download's plugin ID, version and sanitized URL to the system log. Include the audit event ID in the dedicated plugin catalog logger so operators can correlate log lines with durable history.
