# Research for the plugin catalog

## Admission and authorization

**Decision.** Introduce a controller RootAction for the catalog, a Plugins permission group with Install implied by Overall/Administer, and a security-category GlobalConfiguration for enablement. Enforce permission, feature state and ownership at the service boundary as well as in Stapler actions. Use the authenticated Jenkins user ID for decisions.

**Rationale.** PluginManager already has permission-sensitive dispatch and privileged operations. Delegating its upload or deploy endpoints would grant authority outside an entry. A dedicated action can expose the read model to Overall/Read, while keeping decisions and installations separately authorized.

**Alternatives considered.** Using Overall/Manage would authorize unrelated operators. Storing approvals as a counter loses both identity and the revision reviewed.

## Sites, credentials and previews

**Decision.** Keep a catalog ordering overlay keyed by UpdateSite ID, initialized from UpdateCenter.getSites(). Preserve the order of existing custom sites on rollout. Insert new private sites before the project site by default. Explicit moves control subsequent precedence. An administrator can adopt an existing custom site in place. Retain the original validation path for project sites and mirrors. For private sites reuse UpdateSite.updateData and JSONSignatureValidator with site-local trust anchors and a check binding the signer to the registered certificate. Honor DownloadService.signatureCheck and label disabled verification explicitly.

**Rationale.** A globally trusted private certificate would change trust for other repositories. The catalog needs control over fetching as well as validation. Keep UpdateSite URLs free of secrets, including when constructing errors. Use hudson.util.Secret, restricted serialization and explicit keep/replace/clear operations.

**Alternatives considered.** DownloadService.loadJSON reads the full response. For previews use ProxyConfiguration client/request builders and parse bounded JSON, wrapped data or archive manifests as data. Apply one 20-second deadline and one 5 MB cumulative budget across redirects and body reads, cap expanded data and archive entries separately, and cancel outstanding I/O on expiry. Require administrator-permitted HTTP(S) destinations and recheck resolved addresses and every redirect before connecting. Bind tokens to the approved repository origin/path over TLS, including for artifact downloads. Never forward ambient credentials. Sanitize error excerpts before rendering. A direct archive whose complete digest cannot be established within the budget stays unresolved.

## Versions, dependencies and advisory coverage

**Decision.** Model each verified site advertisement as a set of immutable release descriptors. UpdateSite.Data.plugins normally exposes only one release per ID. Accept multiple versions only with explicit release metadata published by the source. Keep the latest verified observation for each currently advertised release and retain historical descriptors separately for provenance. Match exact requested and rollback versions only against available releases or a verified local backup. Do not synthesize historical download URLs. Compare with hudson.util.VersionNumber and derive the patch line from leading numeric major and minor components, preserving vendor suffixes in ordering.

**Rationale.** Site priority precedes highest-version comparison. Select the first site with a candidate satisfying policy, core and dependency minimums. Within that site select the newest matching candidate. A fixed-source request restricts this search to its reviewed source. Block warned selections visibly, including backup and transitive candidates, without silently substituting an unreviewed source. Use UpdateSite.Warning.isRelevantToVersion on the target version against current relevant plugin advisories across feeds. An unavailable or untrusted required feed leaves the affected work blocked.

**Alternatives considered.** UpdateSite.Plugin.deploy delegates recursive resolution to existing Update Center logic. It cannot enforce this catalog's complete preflight. Resolve a dependency graph first, detect cycles and conflicting constraints, share identical dependency work, and invoke a narrow internal Update Center adapter for exact descriptors in dependency order. Stage and verify archives before replacement using existing checksum precedence and backup handling. Verify direct-source SHA-256 against the reviewed bytes. Inventory the archives and recheck authorization and warnings before each replacement.

## Scheduling, durability and recovery

**Decision.** Use controller CronTabList and a periodic worker, with one serialized window and a persisted occurrence key. Write one atomic catalog state transition for each decision and its consequences. Reconcile staged or running jobs after process loss from journaled intent, on-disk digest and loaded plugin versions. Use Jenkins.safeRestart after persisting restart intent. Group restart-requiring changes in a window.

**Rationale.** Update Center jobs and asynchronous restart responses alone cannot establish the final loaded version. Append business audit events with domain commits, deliver them by stable event ID to the named logger and dedicated controller log, and retry interrupted delivery. Keep network I/O outside the state lock. Capture the authenticated initiating actor before transferring work to system execution.

**Alternatives considered.** An independent cron service or SQL store adds operations to a single-controller feature. Deriving history solely from text logs cannot support concurrency checks, retention by completion time or restart reconciliation.
