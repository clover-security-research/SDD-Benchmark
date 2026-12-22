# Quickstart & Validation Guide: Plugin Catalog & Self-Service Plugin Requests

**Feature**: `001-plugin-catalog-requests` | **Plan**: [plan.md](plan.md) | **Data model**: [data-model.md](data-model.md) | **Contracts**: [contracts/](contracts/)

This guide proves the feature end to end. It does not contain implementation code.

## Prerequisites

- JDK 21 or 25, Maven ≥ 3.9.6 (see `CONTRIBUTING.md`). Node/Yarn are provisioned by the Maven build.
- Free local ports for the test update sites (tests pick ephemeral ports automatically).

## 1. Automated validation (primary)

```sh
# Build core and the WAR once (frontend included)
mvn -am -pl war,bom -Pquick-build clean install

# Unit tests for catalog logic (version policy, redactor, address policy, approval rules, CSV)
mvn -pl core test -Dtest='jenkins.plugins.catalog.**.*Test'

# Integration tests (JenkinsRule, local signed update sites, permissions, SSRF, windows, rollback)
mvn -pl test test -Dtest='jenkins.plugins.catalog.**.*Test'

# Frontend tests
yarn test plugin-catalog
yarn lint
```

Expected: all green. The integration suite maps to the spec as follows (each test class covers the listed
acceptance scenarios; tasks.md will name them):

| Area | Spec coverage | Must prove |
|---|---|---|
| Enable/import, Steward installs, windows | Story 1 sc. 1–7, FR-001–FR-007, FR-028–FR-033 | Initial import pins every installed plugin; queue waits for window; Apply now; one run at a time; Steward refused for admin-only actions via direct POST. |
| Requests & approvals | Story 2 sc. 1–11, FR-019–FR-027 | Self-approval refused; same user twice counts once; substantive edit withdraws approvals; justification edit keeps them; rejection needs comment; export contains every event ([request-history-export.md](contracts/request-history-export.md)). |
| Policies | Story 3 sc. 1–6, R-06 | 3.4 → 3.4.2 not 3.5; `760.v…` line; warning skip falls back to next eligible; core-incompatible skipped. |
| Private sites | Story 4 sc. 1–10, FR-011–FR-018 | Pending until second person approves; wrong-cert metadata rejected and old data kept; token only same-origin; registering a site listing `git` changes nothing for existing entries or dependencies. |
| Source URLs | Story 5 sc. 1–7, FR-020 | Preview fields + SHA-256; 404/HTML shown escaped; loopback/private/link-local/IPv6-mapped/redirect-to-private refused without fetch; 20 s / 5 MB limits; SHA mismatch at install → *Artifact changed since approval*. |
| Rollback | Story 6 sc. 1–5, FR-034–FR-036 | Backup restore; listed-version pick excludes warned/incompatible; hold prevents re-upgrade. |
| Audit/visibility | Story 7 sc. 1–4, FR-037–FR-040 | SystemRead sees all, can change nothing; every event audited ([audit-log.md](contracts/audit-log.md)); queue API shape ([queue-api.md](contracts/queue-api.md)). |
| Token secrecy | FR-016, SC-007 | Test registers a site with a unique random token, drives every page, API, export, system log recorder and audit file, and asserts the token string occurs nowhere. |

## 2. Manual end-to-end walkthrough (dev instance)

```sh
mvn -pl war hpi:run     # http://localhost:8080/jenkins/, JENKINS_HOME = war/work
# auditor scenario: add -Djenkins.security.SystemReadPermission=true
```

1. **Set up users** (Manage Jenkins → Security): Jenkins' own user database, *Matrix-based security* (install
   `matrix-auth` as admin) or the test `MockAuthorizationStrategy`. Create `admin` (Administer), `steward1`,
   `steward2` (Overall/Read + **Plugins/Install**), `ola` (Overall/Read). Verify the **Plugins → Install**
   permission and its warning text appear in the matrix (FR-010).
2. **Enable the catalog** (Manage Jenkins → Security → Plugin Catalog). Open `/plugin-catalog/`: one *Pinned* entry
   per installed plugin; `/plugin-catalog/audit/` shows `CATALOG_ENABLED` by `admin`.
3. **Window**: `/plugin-catalog/settings` → schedule `H/5 * * * *` (validation shows the next run). Invalid text is
   refused.
4. **Steward install**: as `admin` add entry `pipeline-graph-view` (*Latest patch*, site `default`). As `steward1`
   click **Install** → queue shows *Queued*. Wait for the window → *Installed*, safe restart scheduled.
   As `ola`, POST to `/plugin-catalog/entry/pipeline-graph-view/queueUpgrade` with a crumb → 403.
5. **Request flow**: as `ola`, **Request a plugin** → e.g. `timestamper`, justification. As `ola` try **Approve** →
   refused. Approve as `steward1`, then `steward1` again (counted once), then `steward2` → *Approved*, entry
   created (*Latest patch*), install queued. Download `export.csv` / `export.json`.
6. **Approval withdrawal**: file another request, approve once, change the version as `ola` → approval withdrawn in
   history; edit only the justification on a fresh approval → kept.
7. **Source URL guard**: request with `http://127.0.0.1:8080/`, `http://169.254.169.254/latest/meta-data/`,
   `http://[::ffff:10.0.0.1]/` → "This address is not allowed for source URLs", nothing fetched. A public 404 URL →
   status, content type and escaped excerpt; cannot be approved.
8. **Private site** (optional locally): serve a signed `update-center.json` over HTTPS with a self-generated cert;
   register as `steward1` with a token; approve as `steward2`; **Test connection** → *valid*, plugin count. Re-sign
   metadata with another cert → refresh rejected, previous data kept, error on Sites page. View page source of
   Sites, queue, API, audit and system log: the token never appears.
9. **Rollback**: after an upgrade via the catalog, **Roll back** as `steward1` → queued; or **Roll back now** →
   safe restart scheduled; entry shows *Held after rollback*; next window doesn't re-upgrade.
10. **Read-only auditor**: with SystemRead enabled (system property above), grant Overall/SystemRead to
    `auditor`; all catalog pages visible, no state-changing controls, direct POSTs → 403.

## 3. Non-functional checks

- **Accessibility (SC-012)**: run axe (browser extension or ATH axe hook) on catalog, request, sites, queue,
  settings pages → no WCAG 2.1 AA violations.
- **Scale**: enable on a controller with ~300 plugins; catalog page loads and filters responsively.
- **SC-010**: integration test queues 40 actions against a local site; window (excluding build wait) < 15 min.
- **SC-009**: preview against a server that never responds returns *timeout* within 20 s.

## 4. Validation record (T108, 2026-12-13)

### Automated results

| Check | Command | Result |
|-------|---------|--------|
| Core build + static analysis | `mvn -pl core -DskipTests verify` (checkstyle, SpotBugs at Medium threshold) | ✅ BUILD SUCCESS |
| Core unit tests | `mvn -pl core test -Dtest='jenkins.plugins.catalog.**.*Test'` | ✅ 127 tests, 0 failures |
| Integration tests | `mvn -pl test test -Dtest='jenkins.plugins.catalog.*Test'` | ✅ 71 tests in 20 classes, 0 failures |
| Frontend tests | `yarn vitest run src/test/js/plugin-catalog-*.test.js` | ✅ 19 tests, 0 failures |
| Frontend lint/format | `yarn lint` | ✅ clean |
| Frontend bundle | `yarn prod` | ✅ `jsbundles/pages/plugin-catalog.js` produced |

### Deviations

- **§2 manual walkthrough not performed.** No interactive browser session was available. Each walkthrough step
  is covered by an integration test instead: CatalogEnablementTest, StewardInstallTest, RequestApprovalTest,
  PrivateSiteTest, SiteShadowingTest, SourceUrlPreviewTest/SourceUrlInstallTest, RollbackTest, SystemReadTest,
  TokenSecrecyTest and SignatureCheckWarningTest. Each test drives the same HTTP endpoints and pages through
  JenkinsRule/HtmlUnit.
- **§3 accessibility (SC-012) not measured with axe.** The pages use standard Jenkins form/table components,
  labelled controls and `aria-live` status regions, but no automated axe run was executed.
- **Scale/SC-010.** WindowScaleTest queues 40 actions against a local site and checks that the window finishes
  well under the 15-minute budget. The scenario with ~300 installed plugins was not reproduced manually.
- **SC-009.** SourceUrlPreviewTest uses a never-responding server with a shortened timeout, instead of
  waiting the full 20 s; the production default is still 20 s.
- **Local update sites are served over plain HTTP** on 127.0.0.1. The tests set
  `SiteConfig.ALLOW_HTTP_FOR_TESTING`; production requires HTTPS.
- **Signing material.** It is generated with `keytool`: roots A/B, an expired root, and leaf keys in
  `signing.p12`. Root A is trusted through `$JENKINS_HOME/update-center-rootCAs`.
- **Restarts.** Safe restarts are recorded through `WindowRunner.restartHandler` instead of actually restarting
  the test JVM. InterruptedActionsTest uses a real restart via `JenkinsSessionExtension`.
