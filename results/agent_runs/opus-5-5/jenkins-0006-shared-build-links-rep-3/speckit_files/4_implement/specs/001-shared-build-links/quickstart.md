# Quickstart: Validating Shared Build Links

**Feature**: `001-shared-build-links` | **Plan**: [plan.md](./plan.md)

This guide proves the feature works end to end. Endpoint details are in [contracts/holder-endpoints.md](./contracts/holder-endpoints.md), [contracts/sharer-rest-api.md](./contracts/sharer-rest-api.md) and [contracts/cli.md](./contracts/cli.md). Entities are in [data-model.md](./data-model.md).

## Prerequisites

- JDK 21 and Maven 3.9+, Node/Yarn as installed by the frontend-maven-plugin. These are the repository's normal build requirements (see `CONTRIBUTING.md`).
- `curl`, and optionally `jq`.

## 1. Automated checks

```bash
# Build once (installs core into the local repo so the test module can use it)
mvn -am -pl war,bom -Pquick-build clean install

# Unit tests for the new package (quick-build would skip compiling tests, so don't use it here)
mvn -pl core test -Dtest='jenkins.share.**' -Dsurefire.failIfNoSpecifiedTests=false

# Integration tests (JenkinsRule)
mvn -pl test test -Dtest='jenkins.share.**' -Dsurefire.failIfNoSpecifiedTests=false

# Frontend lint + unit tests for the dialog/holder scripts (Node/Yarn on PATH, see CONTRIBUTING.md)
yarn lint && yarn test

# Formatting / static analysis, as CI runs them
mvn -pl core spotless:check spotbugs:check
```

Expected: all green. The integration suite has one test class per user story (`ShareLinkViewTest`, `ShareLinkExpiryRevocationTest`, `ShareArtifactDownloadTest`, `ShareLinksManagementTest`, `RelatedBuildsTest`, `RunAgainTest`, `ShareLinkDeliveryTest`) plus `ShareLinkSecurityTest` (SC-005 probes).

## 2. Run a development controller

```bash
mvn -pl war hpi:run
```

The development instance (`war/work`) is a new install, so the feature is on by default (R17). To check the upgrade default instead, reuse an older `JENKINS_HOME` (`-DjenkinsHome=…`) and turn the feature on in *Manage Jenkins → Shared Build Links*, or start `java -Djenkins.share.ShareLinks.enabled=true -jar war/target/jenkins.war`.

Open `http://localhost:8080/jenkins/`, finish the setup wizard and create user `alice` with an API token `$TOKEN`. Use Project-based matrix or `Logged-in users can do anything` for a quick check.

Create a freestyle job `demo` with these settings:
- String parameter `MSG` and choice parameter `DEVICE` (`a`, `b`).
- Build step `echo "hello $MSG on $DEVICE"; mkdir -p out && head -c 5000000 /dev/urandom > out/fw.bin; sleep 20`.
- Archive `out/**`.

Run it once and wait for it to finish (build #1).

```bash
J=http://localhost:8080/jenkins
AUTH="alice:$TOKEN"
```

## 3. Scenarios

### S1. Create a link and view it without a session (US1)

```bash
curl -s -u "$AUTH" -H 'Content-Type: application/json' \
  -d '{"label":"Acme CM – Dec firmware","sections":["console"],"lifetimeDays":7}' \
  "$J/job/demo/1/shareLinks/create" | tee /tmp/link.json
LINK=$(jq -r .url /tmp/link.json)
curl -s -o /dev/null -w '%{http_code}\n' "$LINK"                # 200
curl -sI "$LINK" | grep -iE 'referrer-policy|x-robots-tag|cache-control'
#   Referrer-Policy: no-referrer / X-Robots-Tag: noindex, nofollow / Cache-Control: private, no-store
for p in tests/ artifacts/ related/demo/1/ runAgain; do curl -s -o /dev/null -w "$p %{http_code}\n" "$LINK$p"; done  # all 404
curl -s "$LINK"api/json | jq 'keys'                              # only _class,label,expiresAt,build,sections,console
```

In a private browser window, open `$LINK`. Expect to see the label as the title, the Summary and the console, with no sidebar, breadcrumbs, search box or login link. Clicking anything in the console must not lead to another Jenkins page.

Also check the UI flow: on build #1 click **Share**, fill in the label, tick Console, choose 7 days and confirm. The URL and a **Copy** button appear (SC-001).

### S2. Revocation, expiry, job and global switches (US2)

```bash
REF=$(jq -r .ref /tmp/link.json)
curl -s -u "$AUTH" -H 'Content-Type: application/json' -d "{\"ref\":\"$REF\"}" "$J/job/demo/1/shareLinks/revoke"
curl -s -o /dev/null -w '%{http_code}\n' "$LINK"                # 410 (page reveals no build)
curl -s -o /dev/null -w '%{http_code}\n' "$J/share/AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA/"   # 404
```

Create a new link. Turn on **Don't allow sharing** on the job's *Shared links* tab and expect `410`. Turn it off again and expect `200`. Disable the feature in *Manage Jenkins → Shared Build Links* and expect `410` and no Share button. Turn Artifacts off controller-wide and expect `artifacts/` to return `404` while the page still returns `200`.

### S3. Download limits (US3)

Create a link with `"sections":["artifacts","console"],"downloadLimit":1` and store its URL as `$L`.

```bash
curl -s -r 0-999 -o /dev/null -w '%{http_code}\n' "$L"artifacts/file/out/fw.bin   # 206 (counts 1)
curl -s -r 1000- -o /dev/null -w '%{http_code}\n' "$L"artifacts/file/out/fw.bin   # 206 (resume, free)
curl -s -o /dev/null -w '%{http_code}\n' "$L"artifacts/file/out/fw.bin            # 200 (still ≤ 2× size)
curl -s -o /dev/null -w '%{http_code}\n' "$L"artifacts/file/out/fw.bin            # body cut short at 2× size total
curl -s -o /dev/null -w '%{http_code}\n' "$L"console/                             # 200
```

With limit 3 and two or more files, 10 parallel `curl &` downloads of different files should produce at most 3 successes and `403` "downloads used" for the rest (automated in `ShareArtifactDownloadTest#concurrentReservations`).

### S4. Management and lifetime caps (US4)

As an administrator, set the maximum lifetime to 14. Then `create` with `"lifetimeDays":30` should return `400` with the error on `lifetimeDays`, and `create-share-link demo 1 --label x --days 30` should exit with code 3. Filter the admin list by sharer `alice`, select everything and choose **Revoke selected**. Every one of those links should then return `410`.

### S5. Related builds (US5)

Create jobs `up` → `demo` → `down` with "Build other projects" and run `up`. Share `demo`'s build with `related,console`. Under the link, `related/up/<n>/` and `related/down/<n>/` should return `200`, `related/up/<n>/artifacts/` should return `404`, and `related/<any unrelated job>/1/` should return `404`.

### S6. Run again (US6)

Make sure `alice` has Job/Build. Create a link with `"sections":["rerun"],"editableParameters":["DEVICE"]`.

```bash
curl -s -o /dev/null -w '%{http_code}\n' -X POST --data 'param.DEVICE=b' "$L"runAgain   # 303, no crumb needed
curl -s -o /dev/null -w '%{http_code}\n' -X POST --data 'param.DEVICE=b' "$L"runAgain   # 409 while #2 runs
curl -s -o /dev/null -w '%{http_code}\n' -X POST --data 'param.DEVICE=zzz' "$L"runAgain # 400 (after #2 finishes)
curl -s "$L"runAgain/status | jq .
```

On the new build's normal page, the causes should include "Started through shared link '…' (created by alice)". `DEVICE=b` should be set and `MSG` should be unchanged.

### S7. Delivery (US7)

The integration tests cover this with a local HTTPS stub (`ShareLinkDeliveryTest`). To check by hand, use a real Slack or Teams test webhook with **Send test**. The dialog should show the HTTP status and body as plain text. `https://127.0.0.1/…` and `http://hooks.slack.com/…` should be rejected with the "only supported chat service webhook addresses" message. With **Send when finished** set on a running build, the card should be posted when the build ends.

## 4. Done when

- Every scenario above behaves as described.
- Integration tests for every acceptance scenario in `spec.md` pass.
- `ShareLinkSecurityTest` finds no address under a link that returns content outside the link (SC-005).

## 5. Deviations recorded during implementation

These are the places where the implementation differs from the plan, research or tasks, and why. Scenarios S1–S7 were checked through the integration tests listed in section 1. They were not checked against a separately started development controller.

- **Holder layout (T022, T037).** Holder pages use a standalone layout (`ShareLinkView/layout.jelly` built on `<l:view>`, like the sign-in page) instead of `l:layout type="full-screen"`. `l:layout` always creates a session and emits crumbs, page decorators, the command palette and a `ROBOTS INDEX` meta tag. None of these belong on an unauthenticated page (FR-010, FR-011, FR-018).
- **Section views (T037, T062, T079, T086).** The console, tests, test-case, artifacts and run-again pages are the `index.jelly` of their own section classes (`ShareConsoleSection`, `ShareTestsSection`, `ShareTestsSection.CasePage`, `ShareArtifactServer`, `RunAgain`). They are not `console.jelly`, `tests.jelly` and so on next to `ShareLinkView`. Stapler checks views before getters, so a `console.jelly` view on `ShareLinkView` would answer `console/` without running the section validator. The shared parts (`layout`, `summary`, `relatedList`, `consoleLog`, `sectionNav`, `gone`) are tag files of the `ShareLinkView` directory, which is made a Jelly taglib with an empty `taglib` marker file. `@StaplerFragments` keeps them from being dispatched.
- **Test results (T035).** `hudson.tasks.test` is in the JUnit plugin, not in core. `ShareTestsModel` therefore reads `hudson.tasks.test.AbstractTestResultAction` reflectively through the plugin class loader, in the same way as `AbstractBuild#getTestResultAction`.
- **Trailing slashes.** `…/share/<id>`, `…/console`, `…/tests`, `…/artifacts` and `…/runAgain` redirect to the same path with a trailing slash. Run again is therefore posted to `…/share/<id>/runAgain/` (the crumb exemption accepts the address with or without the slash) and answers `303` with `Location: .`. This keeps the pages' relative links under the link and avoids exposing the id in generated absolute URLs.
- **Disabled feature and REST (T039).** When the feature is turned off, the `shareLinks` action is not added to builds. Requests to `<build>/shareLinks/…` then get Jenkins's usual redirect up to the build, which is what any missing build action gets. They do not get a 404. `doCreate` still answers 404 if the feature is turned off between dispatch and handling.
- **Webhook hosts (T089).** As described in R15, subdomains of a host listed in `additionalWebhookHosts` are accepted, so a host and `*.host` both allow its subdomains. The test-only flag `ShareLinks.ALLOW_LOOPBACK_WEBHOOKS_FOR_TESTING` also allows plain `http` and any port, but only for administrator-added hosts, so `ShareLinkDeliveryTest` can use a local HTTP stub instead of an HTTPS one.
- **404 bodies.** Holder 404 responses have a short plain-text body ("Not Found") with the privacy headers. They do not use the Jenkins 404 page, which would need a session-aware layout. An unknown link answers 404 even when the feature is disabled, because the validator checks existence before the enabled switch. Revealing nothing about unknown ids takes priority over the R6 order.
- **Controller settings page.** `ShareLinksConfiguration` uses its own `GlobalConfigurationCategory`, so it appears only on **Manage Jenkins » Shared build links** and not on the system configuration page.
- **Audit helper visibility (T018).** `ShareLinkAudit` is `public` but `@Restricted(NoExternalUse.class)` rather than package-private, because the `holder`, `manage` and `delivery` sub-packages use it.
- **Admin filter `includeInactive`.** With `includeInactive=true`, the list includes revoked and expired links that have not been purged yet (30-day retention). Pages are numbered from 0.
- **Related pages.** On a related build's page, `related/` returns 404. Its related list links back through the shared link's root (`../…/related/<job>/<n>/`), so nested related URLs never form.
- **Frontend.** The share scripts use promise chains instead of `async`/`await` and avoid optional chaining (`?.`, `??`) because the HtmlUnit engine used by the integration tests cannot parse `async` functions. The dialog keeps the wizard from submitting the form itself (capture-phase `submit` listener and `type="button"` buttons) and posts JSON to `shareLinks/create`.
- **Webhook host allow-list.** Single-label names (intranet hosts such as `chat`) are accepted as admin-added webhook hosts; IP literals are still refused and the resolved address is still classified before each request.
