# Plugin catalog interface contract

Mount the catalog at `/plugin-catalog/` below the Jenkins context path. Render localized Jelly pages using Plugin Manager tables, forms and breadcrumbs. GET and API reads do not trigger fetches, tests or mutations. Use crumb-protected Stapler POST handlers for browser commands. Recheck permissions and current record state on every command, including a direct POST. Map denial to HTTP 403, invalid input to a field error, and stale revisions or closed records to a visible conflict. Successful form submissions redirect to the affected record.

| Surface | Reader and operations |
| --- | --- |
| Manage Jenkins → Security → Plugin catalog | Overall/Administer enables/disables, configures permitted preview destinations and sets cron with controller zone. Empty cron means manual windows only. |
| Catalog entries | Overall/Read browses. Administer adds, edits and removes, including Latest policy. Plugins/Install queues Install or Upgrade, selects next-window rollback or Roll back now. Only Administer can Apply now for the whole queue. Immediate rollback processes only its authorized recovery work. |
| Requests | Overall/Read files one plugin with a nonblank justification, optional version and a registered site or permitted URL. Requesters see their own requests and edit only pending ones. Plugins/Install reviews all requests and decides. Overall/SystemRead inspects all requests and their chronological decision exports. Administer inherits all operations. |
| Preview and review | Show the selected release, core, dependency versions, size or unknown, source and active advisories. Offer a plugin choice for multi-plugin metadata. Unrecognized responses display status, type and at most 2 KB of sanitized inert text. Bind preview, approval and confirmation to a stored revision. Show each edit, its author and time, and the differences from the reviewed selection. |
| Sites | Overall/Read lists sites in resolution order. Plugins/Install registers and tests its own private sites, edits or deletes them, and moves its own site subject to preserving relative order of others. Administer manages and reorders any site, including adoption of legacy custom sites. Display verification outcome and plugin count or reason unavailable. Secret fields are write-only. |
| Queue and history | Overall/Read lists active and completed actions. Show a reason for failures and an advisory link for “Skipped — security warning”. Link authorized viewers to related requests. A disabled catalog remains inspectable and suspends execution. |

## Queue JSON

GET `/plugin-catalog/queue/api/json` returns a Jenkins Api projection with an `actions` array, using the same permissions and projection as the HTML table. Each object has stable `id`, `kind`, `plugin`, `resolvedVersion`, `sourceSite`, `downloadUrl`, `sha256`, `actor`, `requestId`, `status`, `queuedAt`, `startedAt`, `completedAt`, `reason` and `advisoryUrl`. Times are UTC ISO-8601, unknown fields are null, and SHA-256 is hexadecimal. For direct vendor archives the URL identifies the source and sourceSite is null. Redact credential values before storing or exporting URLs. Return rows newest submission first with ID as tie-breaker.

## Decisions, audit and accessibility

Expose a per-request chronological JSON export from its review page to authorized viewers. Include request ID, event ID, actor ID, UTC timestamp, decision or edit, comment, revision and reviewed change details. Include historical decisions whose sign-offs no longer count. A read-only auditor can follow the request through the queue to the installed release.

Publish events through `jenkins.plugincatalog.audit` and `$JENKINS_HOME/logs/plugin-catalog-audit.log`. Include actor, event ID and timestamp on enable/disable, admission and changes, filings, edits, decisions, site registration/changes/deletion/reorder, queue submissions, window boundaries and per-artifact results. At INFO log plugin ID, version and sanitized source URL on download. Emit SYSTEM for scheduled work while retaining the original actor on queued actions.

Provide keyboard-operable move up/down controls alongside drag ordering, associated labels, descriptive errors, visible focus, sufficient contrast and text status independent of color. Announce preview and queue changes accessibly. Server-side authorization applies even when an action control is hidden.
