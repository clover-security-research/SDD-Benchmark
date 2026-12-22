# Quickstart: validating the Plugin Catalog

**Feature**: `001-plugin-catalog-requests` | **Plan**: [plan.md](./plan.md)

This guide proves the feature works end to end. Field definitions are in [data-model.md](./data-model.md), URLs and permissions in [contracts/http-endpoints.md](./contracts/http-endpoints.md), and the API and export shapes in [contracts/remote-api.md](./contracts/remote-api.md).

## Prerequisites

- JDK 21 or 25 and Maven 3.9.6+ (see `CONTRIBUTING.md`).
- Run from the repository root.

## 1. Build

```sh
mvn -am -pl war,bom -Pquick-build clean install          # fast WAR build (no tests)
mvn -pl core -am install -DskipTests                      # core jar for the test module
```

## 2. Automated validation (primary)

Unit tests (core):

```sh
mvn -pl core test -Dtest='jenkins.plugins.catalog.**.*Test'
```

These are expected to cover version-policy resolution, SSRF destination classification, `.hpi` manifest parsing, URL redaction, approval counting and revisions, and audit-line rendering.

Integration tests (test module), one class or more per user story:

```sh
mvn -pl test test -Dtest='jenkins.plugins.catalog.**.*Test' -Dsurefire.failIfNoSpecifiedTests=false
```

| Test class (`test/src/test/java/jenkins/plugins/catalog/`) | Proves |
|---|---|
| `CatalogEnablementTest` | US3: seeding N *Pinned* entries, re-enable without duplicates, admin-only mutations, audit lines |
| `PluginRequestFlowTest` | US1: Read user files a request; self-approval refused; 2 approvals → entry + queued action; reject needs comment; Apply now |
| `MaintenanceWindowTest` | US1-AS4/AS6, US2: `TZ=UTC` cron; *Latest patch* picks 3.4.1 not 3.5.0; *Latest*; hidden *Latest*; warning skip and fallback; dependency blocked; single window at a time; safe restart scheduled |
| `PrivateUpdateSiteTest` | US4: pinned-cert signature valid/invalid/untrusted; Test connection; binding never changes on register/reorder; rebind through 2 approvals; owner vs. admin edits; delete leaves plugins installed |
| `TokenLeakTest` | SC-007 / US4-AS5/AS6: canary token absent from every catalog page, `/updateCenter/api`, queue API, export, audit log and captured system log; no token sent to a cross-host download redirect |
| `SourceUrlRequestTest` | US5: `.hpi` preview with SHA-256; HTML 200 login page preview; 404; loopback/link-local/private refused (including via redirect); allow-list; 20 s timeout; 5 MB cap; checksum mismatch at install |
| `RequestEditAndExportTest` | US6: justification edit keeps approvals; material edit clears them; stale-revision approval refused; edits on closed requests refused; JSON + printable export |
| `RollbackTest` | US7: Roll back (queued) and Roll back now; entry pinned afterwards; restore policy; site-listed versions when no backup; warned versions not selectable |
| `CatalogQueueApiTest` / `CatalogPermissionsTest` | US8: UI fields == API fields; SystemRead read-only everywhere; Plugin Manager unchanged for Plugins/Install holders; 400-day purge |
| `CatalogPersistenceTest` | Settings, entries, requests, queue and private sites survive restart (`JenkinsSessionExtension`); token stored encrypted |

Frontend and static checks:

```sh
yarn test            # Vitest, includes src/main/js/pages/plugin-catalog
yarn lint
mvn -pl core verify -DskipTests   # Spotless, SpotBugs, access-modifier checker
```

**Expected outcome**: all of the above pass with no new SpotBugs findings.

## 3. Manual end-to-end scenario (development instance)

```sh
mvn -pl war hpi:run          # http://localhost:8080/jenkins/, JENKINS_HOME=war/work
```

1. **Users.** Use "Jenkins' own user database" with users `admin`, `alice` (Overall/Read), `bob` and `carol` (Overall/Read + Plugins/Install), and `audit` (Overall/SystemRead with `-Djenkins.security.SystemReadPermission=true`), configured through Matrix-based security or `MockAuthorizationStrategy` in tests. Check that **Plugins/Install** appears in its own **Plugins** group with the warning description (FR-033/FR-035).
2. **Enable.** As `admin`, go to Manage Jenkins → Security → **Plugin catalog**: enable it and set the maintenance window to `TZ=UTC` + `0 5 * * 2,4`. → `/pluginCatalog/entries/` lists every installed plugin as *Pinned*, and `logs/plugin-catalog/audit.0.log` has a `CATALOG_ENABLED` line.
3. **Request.** As `alice`, go to `/pluginCatalog/requests/new`, search `pipeline-graph-view`, and file a request with a justification. → The request page shows version, dependencies, warnings and site.
4. **Two-person approval.** As `alice`, the Approve button is absent, and a direct POST is refused. As `bob`, approve: the status is still *Pending* (1/2). As `carol`, approve: the status is *Approved*, the entry is *Latest patch*, and the queue shows *Queued*.
5. **Window.** As `admin`, go to `/pluginCatalog/queue/` → **Apply now**. → The action goes *Running* → *Installed*, a safe restart is scheduled, and after the restart the plugin is active.
6. **API parity.** Compare `/pluginCatalog/queue/api/json` with the queue page. They show the same fields, and `downloadLocation` contains no credentials.
7. **Private site (optional).** Serve a signed `update-center.json` as in [contracts/private-site-metadata.md](./contracts/private-site-metadata.md). Register it as `bob` with a token, and run **Test connection** (it reports the plugin count and `VALID`). Reopen the form: the token field is empty. Grep `war/work` logs and the audit log for the token: no matches. The token remains only in encrypted form in `hudson.model.UpdateCenter.xml`.
8. **Source URL SSRF check.** As `alice`, file a URL request for `http://127.0.0.1:8080/jenkins/` → it is refused with a message and no content is shown.
9. **Rollback.** As `bob`, choose **Roll back now** on the upgraded entry → the previous version is active after the safe restart, and the entry is *Pinned*.
10. **Auditor.** As `audit`, every catalog page is readable and no mutating control is shown. The history export (`/pluginCatalog/requests/1/history.json`) downloads.

## 4. Cleanup

```sh
rm -rf war/work/plugin-catalog war/work/logs/plugin-catalog
```
