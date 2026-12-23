# Research: Plugin Catalog and Self-Service Requests

This research resolves design choices from the feature spec against the checked-out Jenkins core. The repository's constitution file is still the stock placeholder, so no constitution-defined gates constrain these decisions.

## Project integration

**Decision**: Implement this as an opt-in Jenkins core feature in `core`, with its server-side code in a focused `jenkins.plugincatalog` package and its UI in Jenkins core's existing Jelly and frontend resource layout.

**Rationale**: The behavior needs controller-global authorization, installed plugin state, Update Center jobs, restart coordination, and `$JENKINS_HOME`; those facilities already reside in core. The root Maven project is multi-module, with core tests under `core/src/test/java`. A separate plugin or service would create a second trust and lifecycle boundary without matching the requested controller-wide behavior.

**Alternatives considered**: A standalone Jenkins plugin or external catalog service. Both add deployment and availability dependencies, and neither is needed for the controller-local scope in the spec.

## Configuration, persistence, and retention

**Decision**: Use a Jenkins `GlobalConfiguration` for the feature flag, schedule, and operator settings. Keep mutable catalog records (entries, requests, approval/edit history, queue actions, and audit events) in a dedicated Jenkins-home XML store with atomic saves, serialized updates, and explicit schema/version migration. Encrypt saved access tokens with `hudson.util.Secret`. Prune completed actions and their detailed audit records only after the 400-day retention interval; do not prune pending requests or active actions.

**Rationale**: Jenkins global configuration is the established controller-level configuration pattern (`jenkins.model.GlobalConfiguration`). Jenkins persists runtime state under its home directory, and `XmlFile` is already used throughout core. Keeping the workflow store separate from settings avoids mixing an unbounded event stream with small administrator configuration. All state is local to one controller, as required.

**Alternatives considered**: A database or new external dependency (unnecessary for one-controller data), the Update Center's in-memory job list (not durable and unsuitable for long-term history), or one configuration file for every record (unnecessarily couples configuration saves to the audit log).

## Update sites and trust

**Decision**: Model catalog-private sites separately from pre-existing Update Center site configuration, while presenting them in one ordered resolver. Adapt each private site to Jenkins `UpdateSite` behavior for metadata parsing and installation. Pin verification to that site's registered X.509 certificate using a site-specific `JSONSignatureValidator` subclass; do not add the certificate to the controller-wide Update Center root trust store. Keep existing public-site verification unchanged. Store credentials with `Secret` and inject them only when making that site's requests; redact token parameter values from errors, logs, UI, and serialized audit source URLs.

**Rationale**: `UpdateSite` exposes an overridable signature-validator factory, and `JSONSignatureValidator.loadTrustAnchors` is protected. `UpdateCenter` resolves plugins by site order and its installation jobs use `UpdateSite.Plugin` metadata. These are good integration points, but a private site's certificate must not become a global trust anchor. Separate private-site configuration also respects the spec's promise not to rewrite existing custom update-site settings implicitly.

**Alternatives considered**: Add private certificates to `$JENKINS_HOME/update-center-rootCAs` (would grant trust beyond that site), or replace/repurpose all existing Update Center site configuration (risks changing existing behavior and signatures).

## Request source preview and downloads

**Decision**: Implement preview as a bounded asynchronous server operation: accept HTTP(S), follow redirects subject to the same 20-second and 5-MB limits, parse recognized Update Center metadata or plugin archives, and return only status, content type, and the first 2 KB for an unrecognized response. Revalidate the final resolved source at approval and execution time. Reject unsafe schemes and apply Jenkins outbound proxy settings and safe redirect/target checks to avoid using a catalog preview as an unrestricted controller-side fetch facility. Do not categorically block private-network destinations because registered private sites may be internal; distinguish explicitly configured site destinations from arbitrary user-supplied URL targets. Store a normalized URL and credential-free source identity, not response bodies or token-bearing URLs.

For metadata-backed site candidates, resolve compatible versions and recursively resolve dependencies in configured site order, reject active-warning versions, and submit installation through Update Center's installation-job path. `UpdateSite.Plugin.getNeededDependencies()` uses the controller-wide Update Center view, so the catalog resolver must explicitly resolve dependency candidates rather than rely on that default for private-site ordering. For direct archive requests, preview only within the 5-MB read cap; at apply time, stage using bounded-memory streaming and validate the manifest, plugin identity/version, required Jenkins version, dependencies, and checksum before passing it to a dedicated validated core plugin deployment path. Neither the current normal site install resolver nor administrator-only upload directly implements this delegated flow. Do not treat an arbitrary preview response as installable content.

**Rationale**: `UpdateSite` and `UpdateCenter` already parse plugin metadata and manage installation. The spec additionally allows direct archives and arbitrary source preview, which need a clear adapter boundary and strict limits. Revalidation prevents a candidate from changing between request, approval, and installation.

**Alternatives considered**: Fetch arbitrary URLs without a bounded preview (unbounded controller resource and network exposure), trust preview output as the install artifact (time-of-check/time-of-use risk), or bypass core plugin deployment for normal site plugins (duplicates existing signature, checksum, dependency, and installation behavior).

## Permissions and workflow

**Decision**: Add a distinct Jenkins-scoped `Plugins/Install` permission with `Overall/Administer` as its implied parent. It does not imply or grant `Overall/Manage`. Gate read actions on `Overall/Read`, auditor inspection on `Overall/SystemRead`, and catalog management operations on the dedicated permission or administrator as specified. Require POST for every state-changing Stapler endpoint and record the authenticated Jenkins principal and timestamp on each transition. Count each eligible approver once per request. Preserve approvals after edits in line with the explicit spec assumption, while recording an immutable before/after edit event and showing reviewers the current request content.

**Rationale**: `Jenkins.PERMISSIONS` already hosts Jenkins-scoped permissions, and Jenkins' permission hierarchy allows dedicated permissions to be assigned without granting administrator capabilities. The spec explicitly requires separation from `Overall/Manage`, distinct approvers, and approval retention across edits.

**Alternatives considered**: Reuse `Overall/Administer` (defeats delegation), reuse `Overall/Manage` (grants broader authority), or add `Plugins/Install` as an implied child of `Overall/Read` (would authorize every reader to operate plugins).

**Trade-off recorded**: Preserving approvals after edits can leave approval attached to changed plugin/version details. The spec explicitly requires existing approvals to remain attached, so the implementation must make edits prominent in the reviewer history and preserve the approval's timestamp and reviewer identity. Changing approval invalidation semantics would require a spec change.

**Post-approval edit rule**: Interpret the explicit post-approval edit edge case to allow requester edits while the originating action is still `QUEUED`; once resolution/deployment starts, lock operative fields. Commit such edits atomically with reconciliation of the request-created catalog entry and queued action under FR-005's existing-entry policy rule. Keep all prior approvals, and show the changed candidate next to the approval history. This is the narrowest way to honor the stated edit behavior without changing an action already in progress.

## Queue, maintenance schedule, and restart

**Decision**: Persist queue actions with stable IDs and explicit state transitions. Use an `AsyncPeriodicWork` scheduler that checks the configured cron via Jenkins' `CronTabList`; serialize the maintenance runner per controller, refresh site metadata once at the start of each run, resolve all queued and automatic-update work against current ordered metadata, then install dependencies before dependents. Validate cron syntax with Jenkins' existing scheduler parser and evaluate it in the controller's configured timezone. With no schedule, leave work waiting except for an explicit administrator apply-now operation. While the catalog is disabled, suspend automatic catalog processing and delegated mutations; preserve queued records for later re-enable or administrator review. Recheck that each action's catalog entry is still active before execution. After successful changes, use Jenkins safe-restart behavior so running jobs finish before restart.

**Rationale**: Jenkins provides cron scheduling (`CronTabList`), `AsyncPeriodicWork` avoids overlapping periodic executions, `UpdateCenter` provides plugin installation jobs, and `Jenkins.safeRestart()` provides the established quiet-down/restart path. Persisting action states makes restart/crash recovery and the 400-day audit requirement possible.

**Alternatives considered**: Run a separate timer per queued action (risks overlapping mutation), use a system cron daemon (not portable with Jenkins), or call an immediate process restart after install (would interrupt running jobs).

## UI and interface style

**Decision**: Add a dedicated catalog page and admin configuration alongside, rather than inside, legacy Plugin Manager workflows. Use Stapler page-bound methods and Jelly views for core interactions, following existing Jenkins frontend conventions for progressive enhancement, forms, localization, and accessibility. Define the new endpoint contract as internal Jenkins Stapler actions with POST/permission requirements; no new public REST version is introduced in v1.

**Rationale**: The spec requires coexistence with the existing Plugin Manager. Jenkins core currently exposes management UI through Stapler-bound objects and Jelly templates, while shared JS and SCSS live in the root `src/main` directories.

**Alternatives considered**: A new standalone frontend framework or public API. Neither matches existing core UI structure or is required by the spec.
