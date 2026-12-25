# Research: Plugin Catalog & Self-Service Plugin Requests

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

No `NEEDS CLARIFICATION` items were left from the Technical Context. Each open question was resolved below by reading the existing core code, and each decision was taken without a stakeholder answer, as the spec's Assumptions section allows. Decisions that a reviewer should confirm are marked **(confirm)**.

Existing code consulted: `core/src/main/java/hudson/PluginManager.java` (permissions `UPLOAD_PLUGINS`, `CONFIGURE_UPDATECENTER`), `core/src/main/java/hudson/model/UpdateCenter.java` (`InstallationJob`, `CompleteBatchJob`, `RestartJenkinsJob`, `doSafeRestart`, sites list), `core/src/main/java/hudson/model/UpdateSite.java` (`updateData`, `verifySignatureInternal`, `Warning`), `core/src/main/java/hudson/PluginWrapper.java` (`getBackupFile()` = `plugins/<name>.bak`), `core/src/main/java/hudson/ProxyConfiguration.java`, `core/src/main/java/hudson/util/Secret.java`, `core/src/main/java/hudson/security/PermissionGroup.java`, `core/src/main/java/hudson/model/AsyncPeriodicWork.java`, `core/src/main/java/hudson/scheduler/CronTabList.java`, `core/src/main/java/jenkins/plugins/DetachedPluginsUtil.java`, and `core/src/test/java/hudson/model/UpdateCenterTest.java`.

---

## R1. Where the code goes

- **Decision**: New package `jenkins.plugins.catalog` under `core/src/main/java/`, with Jelly views under `core/src/main/resources/jenkins/plugins/catalog/`. Small, targeted edits to `hudson.model.UpdateSite`, `hudson.model.UpdateCenter`, and `hudson.PluginManager`.
- **Rationale**: The feature has its own persistence, web actions, and audit trail. Putting it under `hudson.model` would make a large file larger. `jenkins.plugins` already exists and holds plugin-management helpers.
- **Alternatives considered**: (a) Put everything into `UpdateCenter` (rejected: already about 3,000 lines); (b) build as a separate plugin (rejected: the spec needs core hooks into the Plugin Manager, the security settings page, permissions, and the restart path, and FR-037 requires the feature to sit alongside Overall/Administer capabilities).

## R2. Permission model

- **Decision**: Create a new `PermissionGroup` with id `Plugins` (owner `CatalogPermissions.class`) and a `Permission` named `Install` with `impliedBy = Jenkins.ADMINISTER`. Do **not** imply it from `Jenkins.MANAGE`.
- **Rationale**: FR-034 requires a new permission independent of Overall/Manage. Using `Jenkins.ADMINISTER` as `impliedBy` is the same pattern used by `PluginManager.UPLOAD_PLUGINS` and `CONFIGURE_UPDATECENTER`, so administrators keep all rights (FR-037).
- **Alternatives considered**: `impliedBy = Jenkins.READ` (rejected: would give every user install rights); a standalone permission not in a group (rejected: the Security matrix would not group it).
- **Mapping**: Read-only views require `Jenkins.READ` (FR-035). Read-only catalog views also accept `Jenkins.SYSTEM_READ`, and every mutation is blocked for SystemRead users because the mutations check for an action permission (FR-036).

## R3. Persistence

- **Decision**: Use `XmlFile`-based `Saveable` stores in `$JENKINS_HOME`, following `UpdateCenter.xml`: `plugin-catalog.xml` (settings and entries), `plugin-catalog-requests.xml`, `plugin-catalog-queue.xml`. Private site data is stored on the existing `UpdateSite` objects, which `UpdateCenter` already persists.
- **Rationale**: Matches how core stores plugin-management state. The queue must survive restarts and power loss (edge case), which an in-memory job list does not.
- **Alternatives considered**: Reuse `UpdateCenter`'s job list (rejected: in-memory and pruned on restart); a database (rejected: no DB dependency in core).

## R4. Maintenance window and queue execution

- **Decision**:
  - The window is an `AsyncPeriodicWork` that wakes every minute and checks the stored cron (`CronTabList` in the controller time zone). It returns without action when no schedule is set (FR-022).
  - Runs are serialised with a single lock; a window that comes due while another runs is deferred until it finishes (spec assumption, concurrent windows).
  - **Apply now** calls the same `WindowRunner` as the scheduled window (FR-027).
  - Within a window: (1) refresh metadata for every site via the existing `UpdateSite.updateDirectly`; (2) resolve each `QUEUED` action and each `LATEST_PATCH` / `LATEST` entry (FR-023); (3) skip security-warned versions (FR-025); (4) run one batch of installs through `UpdateCenter` (`InstallationJob`/`CompleteBatchJob`) so that dependencies are installed once (edge case: shared dependency); (5) update each action's status as it completes (so completed actions are never repeated after a crash); (6) perform the safe restart once, after all installs (FR-026); (7) write `window finished`.
  - Idempotence: each action records its final state before the next one starts. On startup, actions left in `RUNNING` are reset to `QUEUED` only if no install has written a completion record for them.
- **Rationale**: Reuses the existing install and restart pipeline (FR-023 requires "the same download, checksum and installation behaviour"). Serialised windows and per-action persistence satisfy the restart and concurrency edge cases.
- **Alternatives considered**: Run a separate installer thread per action (rejected: parallel installs race on `plugins/` and the `.bak` file); schedule with a plain `Timer` (rejected: `CronTabList` already handles the spec's cron syntax and the controller time zone).

## R5. Private update sites

- **Decision**: Extend `UpdateSite` with optional `signingCertificate` (PEM), `accessToken` (`hudson.util.Secret`), `tokenParameter` (default `token`), `owner` (user id), and `createdAt`. Signature checking for a site with a certificate uses that certificate; a site without one keeps today's behaviour (Jenkins project certificate). Tokens are appended to the metadata and download URLs as the query parameter named by `tokenParameter`.
- **Test connection**: Fetches the site's metadata, verifies the signature against the registered certificate, and returns the plugin count plus the result (`VALID`, `INVALID`, `NOT_CHECKED`) without echoing the token (FR-010).
- **Rationale**: FR-008 requires per-site verification. `UpdateSite` already has `verifySignatureInternal` / `getJsonSignatureValidator`, so only the certificate input changes. `Secret` gives the protected storage FR-007 asks for, and the token is never rendered back into a form.
- **Alternatives considered**: Store the certificate in a separate store keyed by site id (rejected: two sources of truth for one site); pass the token in an `Authorization` header (rejected for v1: the spec names a query parameter with a default of `token`, and some vendors need it that way; header support may be added later).
- **Ordering**: Private sites are placed before the Jenkins project site in `UpdateCenter.getSites()` order, and drag-reordering uses the existing `PersistedList` ordering (FR-009). Existing custom sites keep their position (FR-045).
- **Mirror compatibility**: The existing `DownloadService.signatureCheck` system property still applies to all sites (FR-046). Mirrors of the Jenkins project certificate keep working without a registered certificate (FR-008).

## R6. Window execution privilege and re-validation (security)

- **Decision**: A queued action records the queuer's `Authentication`, but the window does not run it with that user's rights. Before installing each action, `WindowRunner` re-checks:
  1. The plugin is still a catalog entry (else `Cancelled — removed from catalog`, spec edge case).
  2. The entry's policy still allows the action.
  3. The queuer still holds Plugins/Install or Overall/Administer at run time (else `Cancelled — permission withdrawn`; this status is an addition to the spec's listed statuses and is listed in the data model for review **(confirm)**).
  The install itself runs as the system, through an internal `UpdateCenter` entry point that is not reachable from web requests.
- **Restart**: The safe restart uses an internal entry point that performs the same wait-for-builds logic as `doSafeRestart` but does not require `Jenkins.ADMINISTER` at call time, because the window is not a user action. The web restart controls (**Restart when no jobs are running**, **Roll back now**) keep their existing permission checks.
- **Rationale**: Without re-validation, a Steward whose permission is revoked after queuing could still get an install through. Running as the system avoids a privilege that depends on who clicked **Apply now**.
- **Alternatives considered**: Run as the queuer (rejected: a window triggered by a cron has no user with the right permission at the time); skip the re-check (rejected: violates least privilege).

## R7. Source-address previews and direct-link installs (security)

- **Decision**:
  - Preview fetches are HTTP or HTTPS only. Redirects are followed up to a small fixed limit, and each hop must also be HTTP or HTTPS. Requests use `ProxyConfiguration` (FR-041), a 20 s total timeout, and a read cap of 5 MB (FR-042). Only the first 2 KB of an unrecognised response is returned to the UI (FR-015).
  - Credentials embedded in the requested URL are not stored in plain text in the request history; they are redacted in displays and logs.
  - At preview time the controller computes SHA-256 of the direct plugin file (or reads the checksum from the metadata). The request stores this hash as part of the **approved artifact**. At window time the download is re-verified against the stored hash; a mismatch yields `Failed — checksum mismatch` (spec edge case).
  - Requests for a direct link install from a synthetic source record marked as "request source", never from a site list that could override it.
- **Risk (flagged for security review)**: Any user with Overall/Read can make the controller fetch an arbitrary HTTP(S) URL. This is server-side request forgery (SSRF) surface, including reaching internal hosts. The plan does not block private address ranges, because some legitimate internal vendor hosts sit on private networks. **Confirm before release**: whether to add a deny-list for loopback and link-local addresses, or to make source-address requests an opt-in administrator setting.
- **Alternatives considered**: Allow only site-listed plugins (rejected: FR-013/US4 require source addresses); accept any scheme (rejected: no file: or other schemes).

## R8. Security warnings and advisory links

- **Decision**: Use the existing `UpdateSite.Plugin.getWarnings()` / `UpdateSite.Warning` data (the spec's "existing security warnings feed"). A version is blocked when any active `Warning` applies to that version. The queue shows `Skipped — security warning` with the advisory URL from the warning.
- **Rationale**: No new feed needed; the spec's Dependencies section names this feed.

## R9. Latest-patch line definition

- **Decision**: The "same major.minor line" is derived from the installed or entry version and compared with the version ordering that `PluginManager` already uses (`isOlderThan` / `isNewerThan` on the installed plugin version; the concrete class is confirmed during implementation, since it is not defined under `core/src/main/java/hudson/util`). For plugin versions that do not parse into a numeric major.minor (for example `760.v1` or `5.7.0-nw3` style suffixes), the line is the leading numeric components and the suffix is ignored when comparing candidates. If no numeric line can be derived, **Latest patch** is refused for that entry with a clear message, and the entry must be pinned.
- **Rationale**: Plugin versions in the update center are not all SemVer. Refusing the policy when the line cannot be derived is safer than guessing.
- **Confirm**: Whether `VersionNumber` ordering is correct for every real plugin version format; add tests with the versions named in the spec (`3.4.0`, `3.4.1`, `760.v1`, `5.7.0-nw3`, `5.7.1-nw1`).

## R10. Rollback

- **Decision**: Use the existing `.bak` file (`PluginWrapper.getBackupFile()`) as the **previous version kept by the Plugin Manager** (FR-028). When it exists, its manifest `Plugin-Version` is the rollback target. When no backup exists, the Steward must pick a version listed by the plugin's site (FR-029); the action cannot be queued without a choice.
- **Restore mechanics**: Rollback goes through the existing downgrade path (`PluginWrapper` backup restore followed by safe restart). **Roll back now** performs the restore plus the safe restart immediately (FR-030).
- **Rationale**: The spec's P3 story says the Plugin Manager's downgrade path already covers the mechanics.

## R11. Audit and logging

- **Decision**: `CatalogAudit` writes each FR-038 event as one structured line (user, timestamp, event, object id) to a dedicated `java.util.logging` logger, with a `FileHandler` writing `$JENKINS_HOME/logs/plugin-catalog-audit.log`, and also to the system log at INFO. Downloads are logged at INFO (FR-039). Export of a request's approval history (FR-040) uses the same records.
- **Rationale**: Matches the spec's two-place requirement; reuses core's `java.util.logging`.
- **Format**: Documented in `contracts/audit-log.md`.

## R12. Configuration-as-code (FR-047)

- **Decision**: Core exposes `@DataBoundConstructor` / `@DataBoundSetter` on catalog settings, entries, the maintenance window, and sites, so that a configuration-as-code (CasC) plugin can bind them. The CasC schema itself lives in the `configuration-as-code` plugin, which is **not** in this repository.
- **Risk**: FR-047 says the configuration must be available "in the same release". Delivering the CasC mapping requires a change in another repository. Flagged for the release owners.

## R13. Self-approval and approval reset

- **Decision**: As the spec's Assumptions say, the requester's own approval counts as one, and two different users are required. Approvals are keyed by user id, so a second approval by the same user is ignored (spec edge case). Approvals are cleared when plugin, version, or source address changes; justification-only edits keep them (FR-018).
- **Confirm**: The spec flags this against PRD G2 and asks product owners to confirm. This is a one-line change to FR-019 if independent reviewers are required.

## R14. Testing approach

- **Decision**: JUnit 5 unit tests for policy resolution, request rules, and parsing; integration tests with the Jenkins test harness for the window, permissions, and queue persistence; preview tests against a local HTTP server to avoid external network dependence; Jelly page tests for the permission matrix.
- **Rationale**: Matches existing core tests such as `UpdateCenterTest`.

---

## Open items carried into Phase 1

Outcomes recorded by the implementation (`/speckit-implement`, feature branch working tree). "Implemented" means the code exists and compiles; the items still marked *Open* need a decision from the named owner before release.

| Item | Owner | Status |
|---|---|---|
| SSRF posture for source-address previews (R7) | Security review | **Open.** Implemented as HTTP(S) only, every redirect hop re-checked, 20 s budget, 5 MB cap, controller proxy. No deny-list for loopback, link-local or private addresses has been added, so any Overall/Read user can make the controller fetch an HTTP(S) URL. Decide before release: deny-list or an administrator opt-in. |
| Plugins/Install for window re-validation and status `Cancelled — permission withdrawn` (R6) | Product + security | **Implemented, confirm.** The window re-checks catalog membership and the queuer's Plugins/Install or Overall/Administer at run time (`WindowRunner.mayQueue`). Actions queued by the system for Latest policies are not subject to a user check. |
| Self-approval (R13) | Product | **Implemented per spec assumption, confirm.** The requester's own approval counts as one; a second distinct user is still required. A one-line change in `RequestService.approve` (`APPROVALS_REQUIRED`) is needed if independent reviewers are required instead. |
| CasC schema in another repository (R12) | Release owners | **Open.** Core exposes `@DataBoundConstructor` on `CatalogEntry`. The schema, and the rejection of literal tokens and of `LATEST` while disabled, belong to the configuration-as-code plugin. |
| Version-line parsing for non-SemVer plugin versions (R9) | Core maintainers | **Partly confirmed.** `VersionResolverTest` covers `3.4.x`, `5.7.0-nw3` and `760.v1`. **Open limitation:** update-site metadata lists one version per plugin, so *Latest patch* can only move to the version each site currently lists, not to every older patch. Confirm whether the metadata format exposes a version list before relying on it. |
| Localized Messages class (T003) | Core maintainers | **Decided.** `Messages.java` is generated by the localizer from `Messages.properties` (as for every core package), so no hand-written `Messages.java` was added. |
