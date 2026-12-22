# Plugin Catalog Interfaces

All paths are relative to the Jenkins context root. Use the existing authentication and CSRF conventions. Protect both page rendering and direct handler access. Standard protected Stapler routing requires Overall/Read. Assign it alongside SystemRead for the auditor fixture.

| Interface | Access and behavior |
|---|---|
| Manage Jenkins → Security → Plugin catalog | Administrator enables/disables the feature and configures its controller-local cron. Blank cron means manual execution only. |
| `GET /plugin-catalog/` | Reader browses entries. Administrator adds, edits and removes entries and sets version policies. Steward queues eligible actions. |
| `GET /plugin-catalog/requests/` and request details | Reader files and tracks their own requests and edits them while pending. Reviewer and auditor see review evidence across requests. Approval and rejection require Plugins/Install or administration. Show selection, preview, policy conflicts, dependencies, warnings and history. |
| `GET /plugin-catalog/sites/` | Reader sees ordered site provenance. Plugins/Install holders register and test a site and manage their own sites. Administrator manages all sites and converts legacy custom sites. Saved token is write-only. Blank edit preserves it and an explicit clear removes it. |
| `GET /plugin-catalog/queue/` and `GET /plugin-catalog/queue/api/json` | Reader sees queued, running and completed actions. Administrator can Apply now. Steward can Roll back now for a selected target. |
| `GET /plugin-catalog/history/` | Reader sees action history. Reviewer and SystemRead auditor can export approval history as JSON. Protect per-request access in the export handler. |

SystemRead supplies an all-pages read-only path. Mutation authorization is checked separately for users who independently hold the relevant write permissions. Apply mutating operations through POST form submissions. Deny unauthorized access using Jenkins access denial, return validation feedback for invalid inputs, and show stale selection or policy conflicts with a reason. While disabled, retain existing records for authorized inspection and reject execution commands.

## Queue JSON

Use Jenkins `Api` and a whitelisted Stapler export model. Root field `actions` contains records with the following fields. The UI and the JSON endpoint share authorization and provenance projection.

| Field | Meaning |
|---|---|
| `id`, `pluginId`, `action` | Stable action identifier, plugin short name and `INSTALL`, `UPGRADE` or `ROLLBACK`. |
| `resolvedVersion`, `site`, `artifactUrl`, `sha256` | Version and sanitized provenance as known. Track the computed digest in hex. |
| `actor`, `requestUrl` | Initiating user ID or scheduled identity and originating request link if applicable. |
| `status`, `reason`, `advisoryUrl` | Stable status value, sanitized diagnostic and advisory link for warned candidates. |
| `queuedAt`, `startedAt`, `completedAt` | UTC ISO 8601 timestamps as known. |

Use null for unavailable fields. Use stable enum names corresponding to the [action lifecycle](../data-model.md). Approval JSON contains request ID, artifact revision, selection provenance, actor, UTC timestamp, decision and comment. Keep superseded revisions identifiable and sanitize output consistently with the history view.

## Source and release integration

Use Jenkins update-site JSON or the existing JSONP wrapper and the existing HPI/JPI manifest conventions. Bind trust evidence to the exact source and artifact. See [research.md](../research.md) for source ordering, signature rules and the vendor trust prerequisites. Provide the companion Configuration as Code plugin a reviewed configuration seam for entries, private sites and schedule with normal catalog validation and secret handling. Request, audit and queue records are operational state outside that configuration contract.
