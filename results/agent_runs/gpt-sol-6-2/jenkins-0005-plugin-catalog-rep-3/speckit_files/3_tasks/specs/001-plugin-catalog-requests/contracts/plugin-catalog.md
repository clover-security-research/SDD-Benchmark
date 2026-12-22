# Plugin Catalog interfaces

## Pages and actions

Expose Plugin Catalog under `/plugin-catalog/` when enabled, with Catalog, Requests, Sites and Queue navigation and linked action history. Use existing Plugin Manager tables, forms and status conventions. Provide keyboard navigation, associated labels, accessible status updates, focus handling and status text in addition to color. All mutations use POST with Jenkins CSRF handling. Direct requests enforce the same ACL and ownership rules as the UI.

| Interface | Read access | Mutations |
|---|---|---|
| Security → Plugin catalog | Administrators and SystemRead | Administrators toggle, set schedule and configure preview destinations |
| Catalog entries | Overall/Read and SystemRead | Administrators curate entries. Plugins/Install queues supported actions and can invoke Roll back now |
| Requests | List filtered to visible records. Details for requester, reviewers and SystemRead | Overall/Read files and edits own pending requests. Plugins/Install approves or rejects. Reviewers and SystemRead can export history |
| Sites | Overall/Read and SystemRead see sanitized sites and order | Plugins/Install registers sites and tests, edits, deletes or moves their own sites. Administrators can operate on all sites and convert existing custom sites |
| Queue and action history | Overall/Read and SystemRead | Administrators invoke Apply now |

Administrators inherit Plugins/Install. Overall/Manage alone supplies no catalog writes. SystemRead supplies no writes by itself. Site token input supports keep, replace and clear with no existing value echoed. While disabled, use the Security page to resume processing. Keep authorized read access to historical records and deny feature writes other than configuration needed to re-enable.

## Queue JSON

`GET /plugin-catalog/queue/api/json` returns a Jenkins API projection with an `actions` collection. Each record includes action ID, plugin ID, operation, status, resolved version, stable source ID and site display name, redacted artifact URL, SHA-256, queue actor, originating request ID, run ID, queue/start/completion timestamps, and optional reason and advisory links. Use ISO 8601 UTC timestamps and null for unavailable values, with corresponding UI text. The UI and API share the same projection and retention boundary. Reject access without the applicable read permission before serializing. Export only projected records, including when Jenkins API filtering parameters are used.

Approval history is a downloadable UTF-8 JSON record containing request identity, revision change history and reviewer ID, revision, decision, time and comment for each decision. Apply the same sanitization as the detail view.

## Metadata and credentials

Accept existing update-center JSON and the standard Jenkins wrapper. For private version history, the proposed companion format is an optional signed metadata extension, `pluginVersions`, mapping plugin IDs to arrays with version, URL, SHA-256, required core and required/optional dependency declarations. It is covered by the same metadata signature and uses the standard plugin field conventions. Advertise supported versions explicitly. Failure to refresh required metadata yields a visible action failure. Test connection shows signature status and plugin count for readable metadata.

Authorized metadata and artifact URLs can receive the configured query token. Recheck scope on redirects. Preview requests carry no site credentials and revalidate the permitted destination on every hop. Preview diagnostics and all exported provenance redact credentials and sensitive content. Advisory links come from trusted warning records.

## Configuration and audit

Expose configuration for catalog entries, private sites and cron for coordinated Configuration as Code consumption. Use stable identifiers and existing Secret handling. Treat the external plugin schema and round-trip validation as a release integration.

Emit attributable structured event fields to JUL at `jenkins.plugincatalog.audit` and `$JENKINS_HOME/logs/plugin-catalog-audit.log`. Include event ID, UTC timestamp, actor, initiating user if applicable, related entity IDs, operation and outcome. Provide INFO download provenance to SystemRead through authorized Jenkins log views using the same redacted URL and digest as queue records.
