# Phase 0 research — Plugin Catalog

## 1. Permission and presentation boundaries

**Decision.** Add a core Plugins permission group with Install implied by Overall/Administer. Apply owner, pending-state and feature-enabled checks in the mutation service as well as Stapler POST handlers. Use Jenkins' CSRF crumb handling. Use Jelly, localized messages, keyboard-operable site moves and the same sanitized queue projection for the page and Stapler API. Register the administrator toggle through the global security configuration category.

**Rationale.** The permission model lives in `core/src/main/java/hudson/security/`. The guard in `hudson.model.UpdateSite.Plugin.deploy` protects administrator installation. The SystemRead and Manage permissions in `jenkins.model.Jenkins` are independent. Catalog delegation can use these existing boundaries without changing the general Plugin Manager.

**Alternatives considered.** Granting Manage or relaxing the existing deploy guard would authorize operations outside the catalog. Hiding form controls alone leaves direct HTTP calls unchecked.

## 2. Durable decisions and evidence

**Decision.** Use a controller-local, schema-versioned state snapshot written with `hudson.XmlFile`. Serialize mutations under one writer, validate the observed revision inside the lock and publish the new in-memory state after successful atomic replacement. Commit second approval, resulting catalog change, queued intent and correlated audit event together. Keep reviewed snapshots immutable. Record durable, ordered audit events and deliver them to the dedicated log by event ID with a replay cursor. Rotate or segment historical data independently, using a durable archive-before-prune procedure. Keep retained request evidence when completed queue details expire.

**Rationale.** `core/src/main/java/hudson/XmlFile.java` uses AtomicFileWriter. One commit boundary keeps concurrent sign-offs, first-enable seeding and restart recovery consistent. Long-running network operations can work from revisions outside this lock, then revalidate before commit.

**Alternatives considered.** Independent configuration saves could expose an approved request without its action. Update Center job objects and Java log files alone cannot establish request revision history across restarts.

## 3. Ordered sites, authentication and previews

**Decision.** Preserve Update Center identities and order, carrying private-site ownership, scoped PEM trust and encrypted `hudson.util.Secret` alongside the catalog configuration. Validate private metadata with Jenkins' signature machinery using the registered site's trust configuration and existing global signature-check behavior. Use a common controller-proxy transport with explicit redirect handling, destination authorization and request-wide time and byte budgets. Attach the repository credential only to a permitted request in its own scope. Keep public URLs and raw transport URLs separate before formatting any log or diagnostic. See [source contract](contracts/sources.md).

**Rationale.** `hudson.model.UpdateSite.verifySignatureInternal` delegates to its signature validator and may include the site URL in an error. `hudson.ProxyConfiguration.newHttpClient()` follows redirects automatically, while `newHttpClientBuilder()` permits per-hop checks. Use existing validators and wrapped JSON/manifest parsing conventions.

**Alternatives considered.** Global trust additions would apply a private site's certificate to unrelated sites. Persisting tokenized URLs would expose credentials through existing diagnostics.

## 4. Version inventory and warnings

**Decision.** Resolve an immutable set of candidates per refreshed source. Use explicit version records returned by the source, accepting a singleton from ordinary update-center metadata. Never synthesize an old download URL. Stop at the first site listing the ID even if its versions fail policy. Use Jenkins VersionNumber for ordering and numeric major/minor components for patch-line membership, including suffix releases such as 5.7.1-nw1. Reject ambiguous patch anchors and require a pin. At preview and again immediately before artifact application, match active feed advisories by exact plugin ID and target version, including backup candidates and dependency nodes.

**Rationale.** `UpdateSite.Data.plugins` maps IDs to plugin records, so ordinary metadata cannot establish that historical versions remain available. `UpdateSite.Warning.isPluginWarning` and `isRelevantToVersion` evaluate prospective versions. UI warning suppression is a display preference and must not exempt an actively warned version from the execution gate.

**Alternatives considered.** Selecting the global newest version breaks site precedence. Using the currently installed version to query warnings would miss a blocked upgrade.

## 5. Dependency planning and artifact application

**Decision.** At window start refresh sites, freeze resolution inputs and plan required dependencies in dependency-first order. Merge shared prerequisites and check all minimum versions, core constraints, existing entry restrictions, warnings and source precedence. Block dependent parents on unsatisfied constraints, cycles or failed prerequisites. Record parent and prerequisite action IDs. Provide an internal catalog adapter for a single prevalidated artifact using existing installation, checksum, backup and staged-replacement logic with dynamic loading disabled. For URL requests compare the inspected artifact identity and digest to the reviewed artifact where available. Recheck enablement, entry generation, effective source and warnings before applying each action.

**Rationale.** `UpdateSite.Plugin.deploy` recursively resolves dependencies and requires Administer. Calling it directly in a privileged worker could schedule dependencies outside the approved graph. `hudson.model.UpdateCenter.InstallationJob` already applies Jenkins checksum selection and creates the plugin backup during replacement.

**Alternatives considered.** A second installer would have to duplicate Jenkins filesystem and checksum semantics. A public privileged endpoint would expand the delegated interface.

## 6. Maintenance clock, restart and recovery

**Decision.** Drive cron from Jenkins periodic work and `hudson.scheduler.CronTabList` with a controller-zone minute and durable last-fired minute. A single-flight coordinator handles cron, Apply now and immediate rollback. The latter claims only the selected recovery action and its required prerequisites. Persist a target digest and intent before any artifact replacement, then record the observed on-disk result. Gate restart on successful staging and call Jenkins safeRestart once per changed window. On startup reconcile each intent against disk and the loaded, active PluginWrapper. Mark success only for the expected active version and bytes. A known untouched action may resume, while ambiguous or mismatched state gets an attributable failure. Record unsupported or failed restart visibly. Re-evaluate the ordinary entry policy in the next window after rollback.

**Rationale.** `UpdateCenter.PluginDowngradeJob` uses the local .bak archive. Inspect its manifest and bytes before authorizing the exact restore. Without a backup, use the selected site's explicitly listed eligible release. `UpdateCenter.RestartJenkinsJob` delegates to `Jenkins.safeRestart()`, which provides the build-drain boundary. Measuring completion across startup includes both drain and restart.

**Alternatives considered.** A wall-clock timer per entry makes overlap difficult to control. Treating download completion as installation success hides plugin-load failures.

## 7. Outcome measurement

**Decision.** Compute monthly volumes by submission, approval duration by second sign-off, installed duration by post-restart confirmation and rollback rate as completed rollback actions divided by completed plugin changes. Publish the denominator and controller time zone. For partner acceptance record local business calendars, build-drain duration, controller availability and before/after counts of effective administrators supplied by each partner.

**Rationale.** Request and action timestamps support elapsed durations without external telemetry. Security realms and group authorization strategies can make administrator headcount unavailable from Jenkins' local user database.

**Alternatives considered.** Counting only Jenkins-local users would undercount external groups. Measuring restart request time would understate the window duration.
