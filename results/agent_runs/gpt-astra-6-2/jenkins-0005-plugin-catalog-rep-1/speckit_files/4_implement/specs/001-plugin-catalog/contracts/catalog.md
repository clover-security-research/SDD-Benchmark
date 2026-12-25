# Controller catalog interface contract

Paths are relative to the controller context. The root is `/plugin-catalog/`. A Security-category link in Manage Jenkins opens Plugin catalog settings. Use localized Jelly forms and Jenkins crumbs. GET is side-effect free. All mutations require POST and enforce permissions and object ownership on the server. Reject unauthorized operations with 403 and stale or closed-object mutations with a visible conflict. A repeated approval by the same account is idempotent.

| Surface | Users and operations | Observable result |
| --- | --- | --- |
| Settings and entries | Administrator enables/disables, sets local cron, adds/edits/removes ID, policy, anchor and notes | First enable seeds installed versions as Pinned. Removing an entry cancels its queued work. Disabling suspends execution. |
| Sites | Steward creates, tests and maintains own registration, including position. Administrator manages the full order and can adopt legacy sites. | Display owner, priority, name, safe URL, certificate identity, signature result and plugin count or diagnostic. On edit distinguish keep, replace and clear token. No secret appears in form data returned by the server. |
| Requests | Overall/Read files and edits own pending request. Steward or administrator reviews and approves/rejects. | Present preview, source, candidate, core/dependency constraints, active advisories, justification, revisions and sign-offs. Invalid preview remains editable. Require a single selection for metadata with multiple IDs. Show decision reason, linked entry and queue action. |
| Queue | Steward or administrator queues installs, upgrades and scheduled/immediate rollback for an entry. Only administrator invokes general Apply now. | Show queued, running and terminal rows. Immediate rollback targets its own action. A scheduled rollback supersedes automatic upgrade for this run. Display “Skipped — security warning” with the applicable advisory link. |
| History and export | Overall/Read and Overall/SystemRead can inspect every catalog page, queue data and request history. Read-only access supplies no privileged control. | Download request history as UTF-8 JSON with request ID, dated revisions, reviewer IDs and revisions seen, rejection comment, source, resulting artifact digest/version and timestamps through installation. History survives queue expiry. |

## Queue API

`GET /plugin-catalog/queue/api/json` returns the same authorized rows as the queue page. Use a Stapler Api backed by an explicitly exported read-only projection. Return an `actions` array ordered by enqueue time and ID. Each row includes `id`, `kind`, `pluginId`, `requestedVersion`, `resolvedVersion`, `sourceSite`, `artifactUrl`, `sha256`, `initiatingUser`, `requestId`, `status`, `reason`, `advisoryUrl`, `queuedAt`, `startedAt` and `completedAt`. Times use ISO 8601 UTC. Use null for unknown/inapplicable fields. Preserve the repository and artifact path while omitting credential values. A direct source has a null site ID. Completed here includes skipped and failed outcomes for retention purposes.

## Repository metadata and audit

Accept ordinary wrapped or unwrapped Jenkins update-site metadata. A site may publish additional releases in the optional signed `catalogVersions` member described in [research](../research.md). The certificate and token scope belong to that repository. Regular releases and additional versions share the same identity, compatibility and checksum rules.

Emit committed events to JUL logger `jenkins.plugincatalog.audit` and `JENKINS_HOME/logs/plugin-catalog-audit.log`. Include event ID, actor, UTC time, operation, affected IDs and outcome. Mark scheduled work SYSTEM, retaining the originating user. Emit plugin ID, exact version and sanitized URL at INFO for each download. Apply the same redaction to redirects, errors, preview excerpts, legacy update-job status and exports. Treat all diagnostics as text.

Provide labeled controls, visible keyboard focus, keyboard-accessible site ordering and text status with announced validation errors. Link delegation help, Steward quick-start and separate Artifactory/Nexus examples from the relevant forms.
