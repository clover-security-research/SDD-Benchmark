# Quickstart: Validating the Plugin Catalog

**Feature**: `001-plugin-catalog` | **Plan**: [plan.md](./plan.md)

A run-and-check guide for proving the feature end to end. Details of data and endpoints are in [data-model.md](./data-model.md) and [contracts/](./contracts/); they are not repeated here.

## Prerequisites

- JDK 21 or 25, Maven, Node 24 / Yarn (see `CONTRIBUTING.md`).
- Outbound access to the Jenkins project's update site for the manual scenarios (the automated tests need none).

## Build and automated checks

```bash
# Build core and the war once
mvn -am -pl war,bom -Pquick-build clean install

# Unit tests of the feature (pure logic)
mvn -pl core test -Dtest='jenkins.plugins.catalog.*Test'

# Integration tests of the feature (JenkinsRule)
mvn -pl test test -Dtest='jenkins.plugins.catalog.*Test'

# Formatting and static checks used by the repository
mvn spotless:apply
yarn lint
```

Expected: all tests pass; no Spotless, Checkstyle, SpotBugs or ESLint findings in the new code.

Test classes and what they prove:

| Test class (under `test/src/test/java/jenkins/plugins/catalog/`) | Proves |
|---|---|
| `CatalogEnableTest` | US1-1, FR-001/002: off by default, first-enable import, no re-import |
| `CatalogPermissionTest` | FR-006/008, US1-5/6, US7-4: every endpoint in [http-endpoints.md](./contracts/http-endpoints.md) against Read-only, Steward, SystemRead, Admin and anonymous; Steward has no access to `pluginManager/` |
| `RequestApprovalTest` | US2 scenarios 1–11, including simultaneous approvals and stale revisions |
| `VersionPolicyWindowTest` | US3 scenarios 1–8, pin conflicts |
| `RollbackTest` | US4 scenarios 1–6 |
| `PrivateSiteTest` | US5 scenarios 1–9: per-site certificate, expired certificate, no takeover of `git`, change confirmation, deletion |
| `TokenSecrecyTest` | SC-007: token absent from pages, API, export, logs, audit files; token not sent to other hosts or after redirects |
| `SourceLinkPreviewTest` | US6 scenarios 1–9: preview, diagnostics as text, timeout, refused destinations and redirects, rate limit, changed file refused |
| `QueueApiTest` | [queue-api.md](./contracts/queue-api.md): shape, redaction, 400-day pruning |
| `AuditTrailTest` | FR-055: one record per action in [audit-log.md](./contracts/audit-log.md) |
| `WindowRestartTest` | FR-034, D13: restart requested only when something changed; state after restart |

## Manual walk-through

```bash
mvn -pl war hpi:run      # Jenkins at http://localhost:8080/jenkins/
yarn start               # optional: rebuild front-end assets on change
```

Set up security with three extra users: `steward1` and `steward2` (Overall/Read + Plugins/Install) and `dev` (Overall/Read only). The built-in matrix does not exist in core, so use the script console to install a test authorization strategy, or install `matrix-auth` as administrator first.

### 1. Catalog and Steward (US1)

1. As administrator: Manage Jenkins → Security → **Plugin catalog** → turn on. Leave the maintenance window empty.
2. Open `/plugin-catalog/`. **Expect**: one *Pinned* entry per installed plugin, attributed to you.
3. Add an entry for a plugin that is not installed (source "Update center", policy *Latest patch*).
4. As `steward1`: click **Install** on that entry. **Expect**: a *Queued* entry on the Queue page; nothing installed.
5. As `steward1`: open `/manage/pluginManager/`. **Expect**: access denied.
6. As `dev`: open `/plugin-catalog/`. **Expect**: entries visible, no action buttons.
7. As administrator: Queue → **Apply now**. **Expect**: *Running* → *Awaiting restart*, a safe restart, then *Installed*.

### 2. Request with two approvals (US2)

1. As `dev`: Plugin Catalog → **Request a plugin**, choose a plugin and version, write a justification.
2. As `steward1`, then `steward2`: open the request, **Approve**.
3. **Expect**: request *Approved*; a *Latest patch* entry; a queue entry referencing the request.
4. Approve twice as the same Steward on a second request. **Expect**: still one approval.
5. Download **Export** on the approved request and compare with [request-export.md](./contracts/request-export.md).

### 3. Private site (US5)

1. Serve a small update site (`update-center.json`, optionally `plugin-versions.json`) signed with a test certificate from an HTTPS host that requires `?token=…`.
2. As `steward1`: Plugin Catalog → Sites → register it; **Test connection**. **Expect**: plugin count and "signature valid" only.
3. Request and approve one of its plugins; **Apply now**. **Expect**: installed from that site; the Queue page and `/plugin-catalog/queue/api/json` show the download address without the token.
4. Search `$JENKINS_HOME` logs and `plugin-catalog/audit/` for the token value. **Expect**: no match.
5. List `git` on the private site without any request for it and run a window. **Expect**: `git` unchanged.

### 4. Source link (US6)

File requests with: a direct plugin-file link; a link to an HTML page; `http://localhost:8080/jenkins/`; `http://169.254.169.254/`.
**Expect** respectively: preview with id, version, dependencies and fingerprint; status, content type and a plain-text excerpt; "destination not permitted" twice with nothing fetched.

### 5. Maintenance window (US3)

Set the window to a schedule a few minutes ahead (for example `TZ=Etc/UTC` on the first line and a cron line below). **Expect**: the run starts at that minute; a window with nothing to do does not restart Jenkins. Enter an invalid schedule. **Expect**: the form refuses to save.

## Done when

- All listed test classes pass.
- The manual walk-through behaves as described.
- `TokenSecrecyTest` and the refused-destination cases in `SourceLinkPreviewTest` pass without exceptions or skips.
