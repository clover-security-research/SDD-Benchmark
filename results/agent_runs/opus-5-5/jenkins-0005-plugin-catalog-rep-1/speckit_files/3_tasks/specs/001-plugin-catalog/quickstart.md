# Quickstart: validating the Plugin Catalog

**Feature**: `001-plugin-catalog` | **Spec**: [spec.md](./spec.md) | **Contracts**: [contracts/](./contracts/) | **Data model**: [data-model.md](./data-model.md)

This guide shows how to prove the feature works end to end, automatically and by hand. It is a run/validation
guide only; implementation details belong in `tasks.md`.

## Prerequisites

- JDK 21 or 25, Maven 3.9+, Node/Yarn as pinned in `package.json` (see `CONTRIBUTING.md`).
- Network access is **not** required: tests serve update sites from the test harness's Jetty.

## 1. Build

```bash
mvn -am -pl war,bom -Pquick-build clean install        # fast build of jenkins.war
mvn spotless:apply                                      # formatting
```

## 2. Automated validation

```bash
# Unit tests (policy resolution, destination policy, redaction, request state machine)
mvn -pl core test -Dtest='jenkins.plugins.catalog.**'

# Functional tests (JenkinsRule)
mvn -pl test test -Dtest='jenkins.plugins.catalog.**'

# Regression: existing Plugin Manager / update center behaviour unchanged (FR-005)
mvn -pl test test -Dtest='UpdateCenterTest,UpdateSiteTest,UpdateCenterPluginInstallTest,PluginManagerTest'

# Front-end
yarn lint && yarn test
```

Expected: all green. The functional suite must include the scenarios in section 4 (one test class per user story
is the suggested layout: `RequestFlowTest`, `TwoApprovalTest`, `PrivateSiteTest`, `SourceUrlPreviewTest`,
`PatchPolicyTest`, `RollbackTest`, `CatalogAdminTest`, plus `TokenLeakTest`, `CsrfAndPermissionsTest`).

## 3. Manual run

```bash
mvn -pl war hpi:run          # or: java -jar war/target/jenkins.war --httpPort=8080
```

1. Create users `admin` (Overall/Administer), `steward1`, `steward2` (Overall/Read + Plugins/Install), `ola`
   (Overall/Read), `auditor` (Overall/SystemRead + Read). Install the `matrix-auth` plugin to grant these
   (Overall/SystemRead also needs the `jenkins.security.SystemReadPermission` system property set to `true`).
2. As `admin`: **Manage Jenkins → Security → Plugin catalog** → enable. Check **Plugin Catalog** tab: one
   *Pinned* entry per installed plugin (FR-006); `logs/plugin-catalog/audit.log` has `CATALOG_ENABLED` and
   `CATALOG_SEEDED`.

## 4. Validation scenarios

| # | Story | Steps | Expected outcome |
|---|---|---|---|
| V1 | US1 | As `ola`, **Request a plugin**, search `pipeline-graph-view`, pick a version, justify, submit. As `steward1` and `steward2` approve. As `admin` click **Apply now**. | Request *Pending* → 1 approval → *Approved*; entry *Latest patch* created; queue action *Queued* → *Awaiting restart* → *Installed* after restart, with version, site, redacted download location, SHA-256 (US1-1..6). |
| V2 | US1-7 | As `ola` open `/plugin-catalog/queue/` and `GET /plugin-catalog/queue/api/json`. | All actions visible; response validates against [queue-api.schema.json](./contracts/queue-api.schema.json); no token string anywhere. |
| V3 | US2 | As `steward1` file a request, then approve it as `steward1`. Approve as `steward2` twice. Edit justification; then change version. | Self-approval refused; duplicate approval not counted; justification edit keeps approval; version edit clears approvals and logs `APPROVALS_RESET`. |
| V4 | US2-6 | Export `/plugin-catalog/requests/1/history/export?format=json` and open `/history/print`. | JSON validates against [request-history-export.schema.json](./contracts/request-history-export.schema.json); every event has user and time. |
| V5 | Edge: race | Functional test: two threads approve a request with one approval simultaneously. | Exactly one *Approved* transition, one entry, one queue action. |
| V6 | Edge: stale approval | Load the request page as `steward2`, edit the version as requester, then submit approve with the old `revision`. | Refused: "changed since you loaded it". |
| V7 | US3 | As `steward1` register a private site served by the test (signed with a test certificate, token required). **Test connection**. Bind entry `git` to it via approved request; Apply now. | Plugin count + "signature valid"; private build installed; token absent from HTML, `api/json`, audit log, `Downloading …` log line (redacted). |
| V8 | US3-2/3 | Serve metadata signed by a different certificate; use site A's certificate to validate site B. | Signature failure reported; nothing resolvable; certificate not trusted cross-site; `update-center-rootCAs` untouched. |
| V9 | US3-6 | Private metadata points the artifact URL at another host. | Token not sent to the other host (test server asserts no token parameter received). |
| V10 | US3-7/8 | Register a second private site listing `git`, move it to the top; `steward2` tries to edit/move `steward1`'s site; owner changes site URL. | No entry changes source; non-owner refused; URL change clears token. |
| V11 | US4 | Preview: valid `.hpi`; metadata (JSON and JSONP); HTML login page; 404; `http://127.0.0.1/`, `http://169.254.169.254/`, `http://[::1]/`, redirect from public to `10.0.0.1`; `file:///etc/passwd`; a response > 5 MB; a slow response > 20 s; 11 previews in a row. | Details + SHA-256; plugin picker; status/content type/2 KB escaped text; blocked before connecting (audited `PREVIEW_BLOCKED`); scheme refused; size/time messages; rate-limit message. |
| V12 | US4-6 | Approve a source-URL request, then change the served bytes; Apply now. | *Failed — artifact changed since approval*; nothing installed. |
| V13 | US5 | Entry *Latest patch* at 3.4; site lists 3.4.1 and 3.5.0; window. Then 3.4.2 with an active warning; window. Then a version requiring a newer core. Then a dependency with a warning. | 3.4.1 installed; then *Skipped — security warning* with advisory link; *incompatible core* fallback/skip; dependent blocked naming the dependency. |
| V14 | US6 | After an upgrade, **Roll back** (queued) and **Roll back now**; entry without `.bak`; removed entry. | Previous version active after window/restart; entry on hold; version picker excludes warned versions; removed entry refused. |
| V15 | US7 | Catalog off: POST any catalog mutator. Steward tries add/edit/remove entry, set schedule, Apply now, toggle. Admin sets invalid cron, then `H 2 * * 6` with `TZ=Europe/Berlin`. `auditor` opens all pages. | 403 "disabled"; Steward refused; invalid cron error, valid shows next run; auditor sees everything read-only and no token. |
| V16 | FR-004 | POST any mutator without a crumb. | 403. |
| V17 | FR-036 | Functional test with a clock override: completed action 401 days old; request 500 days old; run retention. | Action purged; request kept. |

## 5. Done criteria

- All of section 2 green, V1–V17 demonstrated by automated tests (manual run optional).
- `grep -r "<test token value>" $JENKINS_HOME/logs $JENKINS_HOME/plugin-catalog` returns nothing except the
  encrypted `sites.xml` value (which is `Secret`-encrypted, so the plaintext must not match either).
- Plugin Manager tabs behave exactly as before for administrators (regression suite).
