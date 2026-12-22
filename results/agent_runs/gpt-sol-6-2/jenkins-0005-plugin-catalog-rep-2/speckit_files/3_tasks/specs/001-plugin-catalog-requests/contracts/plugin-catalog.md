# Plugin Catalog Interfaces

Routes are relative to the Jenkins context path. Catalog routes use protected Stapler dispatch. Apply a narrow catalog-specific dispatch gate for Overall/SystemRead principals who lack Overall/Read, with explicit ACL checks on every child and export. Keep configuration mutations on the existing administrator-only Security form. Use POST and standard Jenkins crumb handling for catalog mutations. Resolve identity from the authenticated Jenkins principal.

| Surface | Read access | Mutations |
| --- | --- | --- |
| Manage Jenkins → Security → Plugin catalog | Administrator or SystemRead | Administrator enables or disables, maintains entries, sets schedule and destination rules, and applies now. |
| `/plugin-catalog/` | Overall/Read or SystemRead | Steward or administrator queues install, upgrade or rollback and can select Roll back now. |
| `/plugin-catalog/sites/` | Overall/Read or SystemRead | Steward or administrator registers and tests a site. Editing/deleting requires administrator or Steward ownership. An owner can move their own site. Administrator can reorder, manage any site, or convert a legacy custom site. |
| `/plugin-catalog/requests/` | Signed-in Overall/Read sees own requests. Steward, administrator and SystemRead see all. | Overall/Read creates and edits own pending requests. Steward can file for a team. Steward or administrator approves the current candidate or rejects with a comment. |
| `/plugin-catalog/requests/{id}/approvals.csv` | Steward, administrator or SystemRead | Read-only CSV with one row per decision, including historical revisions. |
| `/plugin-catalog/queue/`, `/plugin-catalog/queue/api/json`, `/plugin-catalog/history/` | Overall/Read or SystemRead | Read-only action, run and catalog audit projections. Request details linked from records retain their own ACL. |

A Steward holds Plugins/Install. Overall/SystemRead grants no catalog mutation on its own. Queue and history remain readable while disabled. Catalog work stays suspended until re-enabled.

## Queue JSON

Return an object containing `actions`. Each row has `id`, `type` (install, upgrade or rollback), `pluginId`, `resolvedVersion`, `site`, `artifactUrl`, `sha256`, `actor`, `requestId`, `status`, `queuedAt`, `startedAt`, `finishedAt`, `reason` and `advisoryUrl`. Include null for fields that are not yet known or do not apply. Use ISO 8601 timestamps and stable machine status names. Render the warning outcome as **Skipped — security warning**, with its advisory link. Feed URLs contain credential-free provenance, with secret-bearing path or query components suppressed. Export only explicitly projected fields across API formats.

## Forms, preview and exports

- Site forms accept label, metadata URL, certificate and optional token and parameter name. Editing supports keep, replace and clear for the write-only token. Test connection shows signature status and plugin count when readable, with a sanitized reason on failure.
- Request forms accept a registered plugin and optional version, or one permitted URL and selected candidate from the returned inventory, plus justification and optional pin. Preview shows ID, version, required core, dependencies and size when available. An unrecognized response shows status, content type and up to 2 KB of safely escaped, redacted text. Denied, oversized and timed-out responses identify the correction the user can make.
- Review and edit submissions carry the candidate revision and reject stale candidate changes with a reload message. Identical approval retries remain idempotent. Unauthorized access is denied server-side and disallowed controls are hidden.
- CSV rows include request ID, revision, plugin, version, sanitized source, reviewer, decision, timestamp and comment. Quote fields and neutralize spreadsheet formulas in user-provided cells. Restrict response caching for request pages and exports.
- JCasC companion contract covers enabled state, entries, cron and ordered site definitions. Use protected secret binding and confirm exported configuration omits credential values. Requests, approvals, runs and audit records are operational state.

## Signed site version inventory

Ordinary update-center metadata supplies one candidate per plugin. For sites offering historical versions, define an optional signed top-level `catalogVersions` object keyed by plugin ID. Each value is a list of standard plugin metadata records with a version, artifact URL, digest, required core and dependencies. Verify the signed document before using any supplemental records. Reject conflicting records for the same plugin and version and validate every selected artifact using the catalog destination and integrity checks. Existing clients continue to consume the standard `plugins` mapping.
