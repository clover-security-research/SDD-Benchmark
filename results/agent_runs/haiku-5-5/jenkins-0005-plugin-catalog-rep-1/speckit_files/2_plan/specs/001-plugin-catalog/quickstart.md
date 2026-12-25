# Quickstart: Validate the Plugin Catalog

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/)

This guide shows how to run the feature end-to-end on a local controller and what each step should prove. It links to the contracts instead of repeating them. It does not include implementation code.

## Prerequisites

- JDK and Maven as required by the repository's `pom.xml` and parent POM (`org.jenkins-ci:jenkins:2.1413.v65a_1fb_5a_dd02`). Use the JDK version the parent POM declares.
- Node/Yarn only if you rebuild front-end assets (`package.json`, `yarn.lock`). Jelly-only changes need no front-end build.
- A test HTTP server that can serve:
  - an update-site metadata file (signed by a test certificate),
  - a direct plugin file link,
  - a sign-in page and a 404 path (for the broken-link preview).
  Use a local server; do not depend on external hosts.
- Three test users: `ola` (Overall/Read only), `priya` and `tomasz` (Plugins/Install), `admin` (Overall/Administer), and `auditor` (Overall/SystemRead).

## 1. Build and run the controller

```bash
# From the repository root: compile core without running tests
mvn -pl core -am -DskipTests compile
```

Start the controller from the built core using the run goal your checkout provides (the Jenkins parent POM's `jetty:run` / `hpi:run` goals are the usual route; confirm which one this checkout uses). Expected: build succeeds; the controller starts with the catalog **off**.

## 2. Turn on the catalog (admin)

1. Sign in as `admin`. Open **Manage Jenkins → Security**.
2. Enable **Plugin catalog**. Save.

Expected:
- Every installed plugin appears in `/plugin-catalog/` as a *Pinned* entry at its installed version (FR-002, US1 scenario 1).
- `plugin-catalog-audit.log` contains `catalog.enabled` with actor `admin` (FR-038).

## 3. Steward installs a catalog plugin at a window (US1)

1. As `admin`, add a catalog entry for a plugin that is not installed (or use one already in the test site list).
2. As `priya` (Plugins/Install, not Administer), open `/plugin-catalog/`, and click **Install**.
3. Confirm the queue shows **Queued** and nothing is installed yet (US1 scenario 2).
4. As `admin`, click **Apply now** on `/plugin-catalog/settings` or `/plugin-catalog/queue`.

Expected:
- The plugin and its missing dependencies are installed; SHA-256 is verified (FR-023).
- A safe restart happens after installs (FR-026); running builds are not stopped.
- The queue entry reads **Installed** with the resolved version, site, download URL, and SHA-256 (FR-031).
- `window.started`, `action.install.result`, and `window.finished` appear in the audit log (FR-038).

Negative checks:
- Ask `priya` to queue an install for a plugin **not** in the catalog. Expected: refused, and `catalog.access_denied` is recorded (US1 scenario 5).
- Make the download return a wrong checksum. Expected: the entry is **Failed — checksum mismatch**, other queued actions still run, and no partial plugin stays active (US1 scenario 6).

## 4. Developer requests a plugin; two reviewers approve (US2)

1. As `ola` (Overall/Read only), open `/plugin-catalog/newRequest`, choose a plugin from a registered site, and submit with a justification. Expected: status **PENDING** (US2 scenario 1).
2. As `priya`, approve. Expected: still **PENDING** with one approval.
3. As `tomasz`, approve. Expected: **APPROVED**; a catalog entry is created (policy *Latest patch*); an install is queued linked to the request (US2 scenario 2).
4. As `ola`, try to approve. Expected: refused (US2 scenario 6).
5. Repeat with a rejection by `priya` with a comment. Expected: **REJECTED**, no entry created (US2 scenario 3).

## 5. Vendor URL preview (US4)

Enter these in the request form and confirm each result:

| Link | Expected |
|---|---|
| Direct plugin file | Preview shows id, version, core requirement, dependencies, size within 20 s (FR-014) |
| Update-site metadata (plain and script-wrapped) | Lists plugins; requester picks one (US4 scenario 2) |
| Redirecting link | Redirects followed; final content previewed (US4 scenario 3) |
| Sign-in page or 404 | Shows HTTP status, content type, first 2 KB; request cannot be submitted (FR-015, US4 scenario 4) |
| Slow server (>20 s) or >5 MB body | Timeout or size-limit message; no more than 5 MB read (FR-042, US4 scenario 5) |

## 6. Private site (US3)

1. As `priya`, register `northwind-plugins` with a metadata address, a signing certificate (PEM), and a token. Save.
2. Click **Test connection**. Expected: plugin count and signature result shown; the token is not shown (FR-010, US3 scenario 2).
3. Serve metadata signed by a different certificate. Expected: its plugins are not used; the failure appears on the Sites page and in the audit log (US3 scenario 3).
4. Put the private site above the Jenkins project site and resolve a catalog entry for a plugin both sites list. Expected: the private site's version and download source are used (US3 scenario 4).

## 7. Latest patch and security warnings (US5)

1. Hold a catalog entry on *Latest patch* at `3.4.0`. Publish `3.4.1` on a test site and run the window. Expected: `3.4.1` is installed without a request (US5 scenario 1).
2. Publish a newer same-line version with an active security warning. Run the window. Expected: **Skipped — security warning** with the advisory link; previous version stays (US5 scenario 2).

## 8. Rollback (US6)

1. Install version B over A for a catalog plugin, so the `.bak` backup holds A.
2. As `priya`, click **Roll back**. Run the window. Expected: A is restored at the window (US6 scenario 1).
3. Repeat with **Roll back now**. Expected: A restored with a safe restart (US6 scenario 2).
4. Delete the `.bak` file and roll back again. Expected: the Steward must pick a version the site lists; the action cannot proceed without one (US6 scenario 3).

## 9. Permissions and visibility (US7)

| User | Expected |
|---|---|
| `auditor` (SystemRead) | Can open every catalog page; sees no change controls (FR-036) |
| `ola` (Read) | Can view queue and history and the JSON queue endpoint (FR-032); cannot approve or change anything |
| `priya` (Plugins/Install) | Can queue actions and approve requests; cannot change entries, policy, window, or catalog on/off (US1 scenario 4) |
| `admin` (Administer) | All of the above plus entries, window, catalog on/off, **Apply now**; Plugin Manager unchanged (FR-037) |

Check the JSON queue as `ola`:

```bash
curl -s -u ola:<api-token> "http://localhost:8080/plugin-catalog/queue/api/json?limit=10"
```

Expected: the same actions the Queue page shows, with no token in any `downloadUrl` (FR-007, FR-032).

## 10. Audit and export (US7, SC-006)

- Open `$JENKINS_HOME/logs/plugin-catalog-audit.log`. Expected: one line per event listed in [contracts/audit-log.md](./contracts/audit-log.md), each with actor and timestamp.
- Export a request's approval history via `/plugin-catalog/request/{id}/export?format=json`. Expected: each approval's user and time, each edit, and the final decision (FR-040, SC-008).

## 11. Restart behaviour (edge cases)

- Stop the controller while a window is installing. Start it again. Expected: completed actions are not repeated; unfinished actions remain **Queued** (spec edge case).
- Queue two actions that share a dependency. Expected: the dependency is installed once.

## Automated checks

```bash
# Unit and integration tests for the new package and the modified core classes
mvn -pl core test -Dtest='jenkins.plugins.catalog.*Test,hudson.model.UpdateSiteSigningTest,hudson.model.UpdateCenterTest,hudson.PluginManagerTest'
```

Expected: all pass. Tests listed in [plan.md](./plan.md) cover each requirement group above.

## Done when

- Sections 2–10 match their expected results on a local controller.
- Automated checks pass.
- Security review has signed off the open items in [research.md](./research.md) (source-address SSRF posture and the added `Cancelled — permission withdrawn` status).
