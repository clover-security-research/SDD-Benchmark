# Quickstart & Validation Guide: Shared Build Links

**Feature**: `001-shared-build-links` | **Plan**: [plan.md](./plan.md)

This guide proves the feature works end to end. Endpoint shapes are in
[contracts/holder-http.md](./contracts/holder-http.md), [contracts/management-rest.md](./contracts/management-rest.md)
and [contracts/cli.md](./contracts/cli.md). Entities and states are in [data-model.md](./data-model.md).

## Prerequisites

- JDK and Maven as required by the root `pom.xml` (same as any core build). Node/Yarn are fetched by the
  frontend plugin during the `war` build.
- Optional for US7: a local HTTPS webhook receiver reachable through an allow-listed host (or a public
  request bin), and an SMTP test server with the Mailer plugin.

## 1. Automated validation

```bash
# Fast compile of core + war (skips tests/static analysis)
mvn -am -pl war,bom -Pquick-build clean install

# Unit tests for pure logic (id generation, destination validator, download ledger, guard ordering)
mvn -pl core test -Dtest='jenkins.share.*Test'

# Functional tests (JenkinsRule / @WithJenkins) for all user stories
mvn -pl test test -Dtest='jenkins.share.*Test'

# Front-end lint/tests for the share dialog and holder scripts
yarn lint && yarn test
```

Expected: all pass. Test classes map to stories as follows:

| Test class (test/src/test/java/jenkins/share/) | Covers |
|---|---|
| `ShareLinkCreateTest` | US1-1/2/6, US8-1/3/4, FR-003, FR-005 |
| `ShareLinkHolderViewTest` | US1-3/4/5/7/8, FR-010–FR-016, FR-020 headers |
| `ShareLinkLifecycleTest` | US2-1…9, FR-017/018/021/022/053 |
| `ShareLinkCacheIsolationTest` | FR-018/019, SC-003 (two links, different sections, same build) |
| `ShareLinkManagementTest` | US3-1…5, FR-048–FR-052 |
| `ShareLinkDownloadLimitTest` | US4-1…5, FR-029–FR-033, SC-006 (parallel + range) |
| `RelatedBuildsTest` | US5-1…6, FR-023–FR-028 (incl. hand-edited paths, `..`, encoded segments) |
| `ShareLinkRerunTest` | US6-1…7, FR-034–FR-041 (incl. cross-origin POST refusal) |
| `ShareLinkDeliveryTest` | US7-1…6, FR-042–FR-047 (stub receiver, retries with injected clock) |
| `CreateShareLinkCommandTest` | US8-2/3 (exit codes per contracts/cli.md) |
| `ShareLinksResourceDomainTest` | FR-004/FR-020 with a resource root URL configured |
| `ShareLinkAuditTest` | FR-058/059: listener events and log output contain no id or webhook URL |
| `core/src/test/.../WebhookDestinationValidatorTest` | FR-044, SC-008 (loopback, RFC1918, link-local, IPv6 ULA, mapped IPv4, redirect hops) |

## 2. Manual end-to-end run

```bash
mvn -pl war hpi:run
# Jenkins at http://localhost:8080/jenkins/ (JENKINS_HOME = war/work)
```

0. **Enable**: A fresh `war/work` counts as a new install, so the feature is on by default. On a reused
   `JENKINS_HOME`, tick **Enable Shared Build Links** in `Manage Jenkins → Shared Build Links`.
1. **Setup**: Create a freestyle job `demo` with a shell step `echo hello; mkdir -p out; head -c 50M /dev/urandom > out/fw.bin`,
   an "Archive the artifacts" step for `out/**`, and a string parameter `BRANCH` and choice parameter `DEVICE`.
   Build it once.
2. **Create (US1)**: Open build #1 and click **Share**. Enter the label "Demo", turn on Console, Artifacts (limit 3) and Re-run,
   choose 7 days, then confirm. *Expected*: the URL `http://localhost:8080/jenkins/share/<43-char id>/` and a Copy button
   are shown. Tests is greyed out with a reason.
3. **View anonymously**: Open the URL in a private window. *Expected*: Summary, console and the artifact list are shown.
   There is no sidebar, breadcrumbs, search or login link. No `JSESSIONID` cookie is set. `…/api/json` matches
   the schema in the holder contract. `…/tests/` returns 404.
4. **Download limit (US4)**: Run
   `curl -s -o /dev/null -w '%{http_code}\n' -r 0-1000 <url>artifact/out/fw.bin` and then
   `curl -C - -o fw.bin <url>artifact/out/fw.bin`. *Expected*: 206 then 206/200, and downloads used = 1 on the
   build's **Share** page. Start 5 parallel `curl` requests for a second link with limit 1 for two different files.
   *Expected*: one 200 and the rest 403 with the "downloads have been used" text.
5. **Run again (US6)**: On the holder page, choose **Run again** with `DEVICE` set to a valid choice. *Expected*: build #2
   is queued and its causes read "Started through shared link 'Demo' (created by admin)". The page then shows #2's
   progress. Repeat immediately. *Expected*: refused while #2 runs. `curl -X POST -H 'Origin: https://evil.example' <url>rerun`
   → 403.
6. **Revoke/expire (US2)**: Revoke the link from the build's Share page and reload the holder URL. *Expected*: 410 with
   "This link has expired or been revoked". Create another link, then tick **Don't allow sharing builds of this job** in the
   job config. *Expected*: 410. Untick it. *Expected*: the link works again.
7. **Management (US3)**: Open `Manage Jenkins → Shared Build Links`, filter by job `demo`, select all and revoke. Lower
   the maximum lifetime to 3 days. *Expected*: any remaining link with a later expiry now shows an expiry ≤ 3 days from today.
8. **Related (US5)**: Create job `down` with an upstream trigger from `demo`. Share `demo` #N with Related on. *Expected*:
   `down` is listed and opens under `related/down/<n>/`. `related/other-job/1/` and `related/..%2Fdemo/1/` → 404.
9. **CLI (US8)**: Run
   `java -jar jenkins-cli.jar -s http://localhost:8080/jenkins/ -auth admin:<token> create-share-link demo 1 --label CLI --sections console --days 1`.
   *Expected*: only the URL is printed, exit code 0. Adding `--days 999` gives exit code 3 with a message naming the lifetime.
10. **Webhook (US7)**: In the dialog, paste `https://127.0.0.1/hook` and click **Send test**. *Expected*: "destination not
    allowed" and nothing is sent. Use an allow-listed HTTPS receiver. *Expected*: the status and a plain-text body
    (≤ 2 KB) are shown.
11. **Resource root URL (FR-004)**: Set a resource root URL (e.g. `http://127.0.0.1:8080/jenkins/` while browsing via
    `localhost`) and create a link. *Expected*: the link uses the resource root host and works there. Non-`/share/` paths on
    that host are still refused.
12. **Feature off**: Untick **Enable Shared Build Links** (or run a controller started with
    `-Djenkins.share.ShareLinks.enabled=false`). *Expected*: no Share action anywhere, and every `/share/<id>/` returns 410.

## 3. Load sanity (SC-007)

Use a finished build, create 40 links with the same sections, and poll each `api/json` every 30 s for 10 minutes
(e.g. a small `xargs -P 40 curl` loop). *Expected*: p99 response < 1 s, and the `SharePageCache` weight reported on
`Manage Jenkins → Shared Build Links` (or by the FINE logger `jenkins.share.SharePageCache`) stays < 64 MB.
