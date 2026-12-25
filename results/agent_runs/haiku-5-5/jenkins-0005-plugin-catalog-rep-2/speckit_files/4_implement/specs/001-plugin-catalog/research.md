# Phase 0 Research: Plugin Catalog & Self-Service Plugin Requests

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

Each item uses the Spec Kit format: Decision, Rationale, Alternatives considered. Code references are to the repository at the commit this plan was written against (`013d202165`).

## R-01: Private site signature verification (FR-007, FR-013)

**Decision**: Add a pinned-certificate mode to `jenkins.util.JSONSignatureValidator`. A site with a registered PEM certificate verifies its metadata signature against that certificate. Sites without one keep the current behaviour, which trusts chains that verify against the Jenkins update-center root CAs.

**Rationale**: `JSONSignatureValidator.verifySignature` loads the certificates embedded in the metadata's `signature` block and validates them against the trusted roots. A private site signed by its own internal CA, or a self-signed certificate, would fail that check. FR-007 requires verification against the site's own registered certificate. The default site and its mirrors (FR-013) continue to use the existing path unchanged.

**Alternatives considered**:
- Add the private certificate to the trusted roots: this would let a private certificate vouch for the default site's data, which crosses trust domains.
- Skip signature checks for private sites: violates FR-007 and SC-008's integrity intent.

## R-02: Storing private site tokens (FR-011, SC-008)

**Decision**: Store the token as `hudson.util.Secret` on `UpdateSite`, alongside an optional token parameter name (default `token`). Never expose it through Jelly, `@Exported`, logs, audit records or queue output. Forms show a placeholder ("token saved") and accept a new value only; an empty submission keeps the stored token.

**Rationale**: `Secret` is Jenkins' existing encrypted-at-rest mechanism, and it is already used for credentials and proxy passwords. Keeping the token off `@Exported` properties and out of form defaults satisfies "not displayed after saved".

**Alternatives considered**:
- Store in the token-bearing URL: the token would be written into `UpdateCenter.xml` in plain text and would leak through URL output.
- A credentials-plugin reference: adds a dependency on a plugin that may not be installed, and core cannot depend on it.

## R-03: Installing catalog actions (FR-023, FR-025, FR-026, FR-028)

**Decision**: The maintenance window builds `UpdateCenter.InstallationJob` instances for installs and upgrades, runs them through `UpdateCenter.addJob`, and tracks completion with `UpdateCenter.CompleteBatchJob`. Each action's result is recorded on its `QueueEntry`. Checksums use the existing `DownloadJob` verification of `Entry` SHA-1/256/512 values. Failures are per job, so one failure does not stop others (FR-028).

**Rationale**: `DownloadJob` already verifies checksums and writes plugins through the Plugin Manager's install path. `CompleteBatchJob` already lets the caller wait for a batch. Reusing these keeps one install engine, with its known edge-case handling (dependency closure, `SuccessButRequiresRestart`).

**Alternatives considered**:
- A separate downloader: duplicates checksum, dependency and restart logic that is subtle and already tested.

## R-04: Rollback and safe restart (FR-029, FR-031, FR-032)

**Decision**: Rollback uses the existing `UpdateCenter.PluginDowngradeJob`, which restores the backup kept by `PluginWrapper.getBackupFile()`. When no backup exists, the Steward chooses any version that the plugin's site still lists, and the downgrade job fetches it. Safe restart uses the existing `RestartJenkinsJob` path, which is what `doSafeRestart` queues ("Restart when no jobs are running"). "Roll back now" and "Apply now" run the same window logic immediately.

**Rationale**: The backup, downgrade and restart mechanics are already in place and used by the Plugin Manager's "Downgrade" action. `PluginWrapper.hasBackup` / `getBackupVersion` report what can be restored.

**Alternatives considered**:
- Restarting per action: violates FR-029's single safe restart at the end of the window.

## R-05: Source-address fetch and SSRF guard (FR-015, FR-016, NFR-005)

**Decision**: `SourcePreviewFetcher` fetches with `ProxyConfiguration.open(URL)` (NFR-003), follows redirects manually up to 10 hops, re-validating every hop, uses 20 s connect and read timeouts, and reads at most 5 MB. `SourceAddressGuard` resolves the host once, rejects the request when any resolved address is loopback, site-local, link-local, multicast, unspecified or in the RFC 1918/unique-local ranges (unless the administrator allowance in `CatalogConfiguration` is on), and then connects only to a validated address. Hostnames are kept for TLS SNI and the Host header.

**Rationale**: Checking the hostname and letting the HTTP client resolve it again leaves a DNS-rebinding window. Validating the resolved address and connecting to it closes that window. Redirects are the other bypass route, so each hop is checked too.

**Open implementation risk**: `HttpURLConnection` does not expose the connected address for a pinned-IP connection. The implementation task must either supply a `SocketFactory` that connects only to validated addresses, or verify the peer address after connect. This is recorded as a task-level risk, not a design change. Covered by tests with a loopback fixture (must be refused) and a stub resolver that returns a public address first and a loopback address second.

**Alternatives considered**:
- Hostname blocklist only: easy to bypass with DNS names that resolve to private addresses.
- Allow private addresses by default: NFR-005 requires default blocking, since any Overall/Read user can file a request.

## R-06: Source-address requests and artifact binding (FR-022, Assumptions "Artifact binding")

**Decision**: A source-address request is materialised, on approval, as a synthetic `UpdateSite` with a single `UpdateSite.Plugin` built from the preview metadata. Each approval records the SHA-256 of the fetched artifact. At install time, the download is recomputed against the approved SHA-256; a mismatch skips the action with *Skipped — artifact changed* and returns the request to Pending.

**Rationale**: `InstallationJob` only accepts `UpdateSite.Plugin`, so a synthetic site lets source-address installs reuse R-03. SHA-256 binding is the integrity control for unsigned sources (spec Assumptions).

**Alternatives considered**:
- Add a new `DownloadJob` subclass for raw URLs: viable, but it duplicates dependency handling. Chosen against because the synthetic-site approach keeps one path.

## R-07: Maintenance window schedule (FR-024, Key Entities "Maintenance Window")

**Decision**: Use `hudson.scheduler.CronTabList` for the cron-style schedule, evaluated in the controller's time zone. A `PeriodicWork` checks once a minute on `jenkins.util.Timer`, and runs the window once per matching minute, recording last and next run times in `window.xml`. No schedule means no automatic runs; "Apply now" still works.

**Rationale**: `CronTabList` is what Jenkins' build triggers already use, so the syntax and time zone behaviour match what administrators know. A minute-resolution `PeriodicWork` avoids a second scheduler.

**Alternatives considered**:
- `java.util.concurrent` scheduled executor with its own cron parser: duplicates `CronTabList`.

## R-08: Permissions (FR-040, FR-041, FR-042)

**Decision**: Define `PluginCatalog.PERMISSIONS = new PermissionGroup(PluginCatalog.class, Messages._PluginCatalog_Permissions_Title())` and `PluginCatalog.INSTALL = new Permission(PERMISSIONS, "Install", ..., Jenkins.ADMINISTER, PermissionScope.JENKINS)`. Implied by `Overall/Administer`. Other permissions use existing `Jenkins.READ`, `Jenkins.SYSTEM_READ` and `Jenkins.ADMINISTER`. Permission checks are done explicitly in every handler and in every model method that mutates state.

**Rationale**: `PermissionGroup` registration is static and rejects duplicate groups, so the group must be defined once in the catalog class. Declaring `Install` as implied by `ADMINISTER` means admins get it automatically, which fits "independent of Overall/Manage" (FR-040) because it is a new permission, not an alias of `MANAGE`.

**Alternatives considered**:
- Reuse `PluginManager.UPLOAD_PLUGINS` or `CONFIGURE_UPDATECENTER`: those are `Overall/Administer`-implied and carry different meanings; reusing them would violate FR-041.
- Overall/Manage for Steward actions: would grant the whole Manage Jenkins page.

## R-09: Audit and history retention (FR-035, FR-036, FR-037, FR-039, US8)

**Decision**: Audit records are appended to `audit.jsonl` (one JSON object per line: type, actor, time, object id, detail with redacted URLs). Completed queue entries and audit records older than 400 days are pruned when the store loads or writes. The approval export at `/plugin-catalog/requests/{id}/approvals.json` serialises the request history.

**Rationale**: JSON Lines is append-safe, easy for administrators to retrieve and export, and can be parsed without the Jenkins object model. Pruning at load keeps the file bounded.

**Alternatives considered**:
- Use `XmlFile` for audit: rewriting the whole file on each append is slower and harder to recover after a crash.
- Use the system log for audit: FR-037 requires a log that administrators retrieve and that Overall/SystemRead can view, and system logs rotate unpredictably.

## R-10: Status vocabulary mapping (FR-033, edge cases)

**Decision**: The spec's queue statuses map onto the implementation as: Queued, Running, Installed, Rolled back, Failed, Skipped, Cancelled. *Skipped* carries a reason: `Security warning` (link to advisory), `Artifact changed`, `No change needed`, `Superseded` for requests overridden by a later approval (superseded entries use Cancelled with reason "Superseded"; see data-model.md). A Steward's removed-catalog-entry case uses Cancelled with reason "Entry removed".

**Rationale**: The spec's statuses are the user-facing contract. Reasons carry the detail without multiplying statuses.

**Alternatives considered**:
- Add a Superseded status: the spec's list does not include it; extra statuses would need UI and API changes for one edge case.

## R-11: Existing custom update sites and position (FR-008, FR-012)

**Decision**: Private sites are inserted before the default site on registration. Existing custom sites are not touched on enable. The ordering uses `UpdateCenter.getSites()` (a `PersistedList`) and the first-match lookup in `UpdateCenter.getPlugin(artifactId)`. Administrators may convert an existing custom site to private by adding the certificate and optional token, which leaves its position unchanged.

**Rationale**: The existing lookup already returns the first site that lists a plugin, which is the rule FR-008 needs. No change to lookup order is required.

**Alternatives considered**:
- A separate private-site list checked first: two sources of truth for order and more code in lookup paths.

## R-12: Localization and API annotations

**Decision**: New strings go in `jenkins/plugins/catalog/Messages.properties` (English only in this feature). Public classes and methods carry `@since TODO`. Machine-readable output uses `@Exported` with `api/json` and `api/xml`, following `_api.jelly` conventions.

**Rationale**: Matches the localizer and `update-since-todo.py` workflow in the repository. Translations are a separate step.

**Alternatives considered**: None material.

## Summary of NEEDS CLARIFICATION

None remain. The spec's own Assumptions resolve the product questions (requester's own approval counts toward two approvals; approvals clear on edits to plugin, version or source; private network blocked by default). Those are carried into the design as spec-level decisions and are not re-opened here.
