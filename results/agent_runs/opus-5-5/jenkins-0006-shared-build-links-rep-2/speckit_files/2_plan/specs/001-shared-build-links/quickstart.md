# Quickstart: Validating Shared Build Links

**Feature**: `001-shared-build-links` | **Plan**: [plan.md](./plan.md)

This is a validation guide. It shows how to build, run and check that the feature works end to end.
Endpoint details are in [contracts/](./contracts/), and entity rules are in
[data-model.md](./data-model.md).

## Prerequisites

- JDK and Maven as required by the repository ([CONTRIBUTING.md](../../CONTRIBUTING.md)). Node and
  Yarn are installed by the build, or are on the path.
- `curl` and a second browser profile or private window, which acts as the link holder with no
  session.

## Build and automated tests

```bash
# Build core + war quickly
mvn -am -pl war,bom -Pquick-build clean install

# Unit tests (core)
mvn -pl core test -Dtest='jenkins.share.**.*Test'

# Integration tests (JenkinsRule)
mvn -pl test test -Dtest='jenkins.share.**.*Test'

# Front-end tests and lint
yarn test -- src/main/js/pages/share
yarn lint

# Formatting / static analysis
mvn spotless:apply
mvn -pl core spotbugs:check -Pquick-build -Dspotbugs.skip=false
```

Expected: all tests pass. The integration suite contains one test class per user story
(`SharedLinkViewTest`, `SharedLinkLifecycleTest`, `SharedLinkArtifactsTest`,
`SharedLinkRelatedBuildsTest`, `SharedLinkRerunTest`, `SharedLinkDeliveryTest`,
`SharedLinkManagementTest`) plus `SharedLinkIsolationTest`, which covers SC-003.

## Run a development controller

```bash
mvn -pl war hpi:run -Djenkins.share.SharedBuildLinks.enabled=true
# open http://localhost:8080/jenkins/
```

Setup:

1. Create users `alice` (Overall/Read, Job/Read, Job/Build), `bob` (Overall/Read, Job/Read) and
   `owner` (Job/Configure). Use Matrix-based security, or a logged-in-users-can-do-anything policy
   for a quick check.
2. Create a parameterized freestyle job `fw` with a choice parameter `DEVICE` (a, b), a string
   parameter `BRANCH`, a shell step that prints text and runs `sleep 30`, "Archive the artifacts"
   for a large file (`dd if=/dev/urandom of=big.bin bs=1M count=200`), and a JUnit report (any XML
   fixture).
3. Create a job `deploy` that is triggered by `fw` ("Build after other projects are built").
4. Run `fw` once and wait until it finishes.

## Scenarios

| # | Story | Steps | Expected |
|---|---|---|---|
| 1 | US1 | As `alice`, open `fw #1` → **Share** (sidebar, or "⋯" menu). Label `vendor`, Console only, 7 days → Create. | Link `…/share/<43-char id>/` shown at once with Copy. The build page "Shared links" list shows it with an expiry 7 days out. |
| 2 | US1 | Open the link in a private window. | Summary + console. No login, sidebar, breadcrumb or search. `curl -I` shows the `Referrer-Policy`, `X-Robots-Tag` and `X-Frame-Options` headers ([holder-http.md](./contracts/holder-http.md)). |
| 3 | US1 / SC-003 | `curl` `…/tests/`, `…/artifacts/`, `…/related/`, `…/rerun`, `…/api/json`, `…/../../job/fw/`, `…/related/fw/1/`. | `404` for section paths. JSON contains only `build` and `console`. Nothing outside the link resolves. |
| 4 | US1 | Start `fw #2` (running). Share it with Console and open the link. | Console refreshes about every 5 s and stops when the build finishes. |
| 5 | US1 | `curl -u alice:<token> -X POST …/job/fw/1/share-build/create -H 'Content-Type: application/json' -d '{"label":"api","sections":["CONSOLE"],"days":7}'` and `java -jar jenkins-cli.jar … create-share-link fw 1 -label cli -section CONSOLE -days 7`. | Both return a link URL ([sharer-rest.md](./contracts/sharer-rest.md), [cli.md](./contracts/cli.md)). |
| 6 | US2 | Revoke the link from scenario 1 and reload it in the private window. | `410` "no longer available" page with no build details. |
| 7 | US2 | Request `-days 45` through the CLI (default max is 30). | Exit code `3` with "The maximum link lifetime is 30 days." No link is created. |
| 8 | US2 | As `owner`, open `fw` → **Shared links** → "Don't allow sharing". Reload any `fw` link. Turn sharing back on. | `410` while off, and works again afterwards. |
| 9 | US2 | Request `/share/AAAA…/` (random id) 25 times in a minute. | `404` each time, then `429`. |
| 10 | US3 | Share `fw #1` with Artifacts and limit 1. `curl -r 0-1048575 -o part …/artifacts/big.bin`, then `curl -C - -o part …/artifacts/big.bin`. | Both succeed (`206`). The file is complete and `downloadsUsed` = 1. |
| 11 | US3 | Download `big.bin` again after 24 h (or with the window shortened in a test), or download a different file. | `403` with "This link's downloads have been used…". Console still works. |
| 12 | US3 | Fire two parallel first downloads on a fresh limit-1 link. | Exactly one is `200`/`206`, and the other is `403`. |
| 13 | US4 | Share `fw #1` with Related + Console. Open `related/`. Run `deploy` again, then reload. | Downstream lists the `deploy` builds, including the new one. `related/deploy/<n>/` shows Summary + console only. `related/other-job/1/` → `404`. |
| 14 | US5 | As `alice`, share `fw #1` with Re-run and `BRANCH` editable. In the private window click **Run again** with `DEVICE=b`, `BRANCH=dev`. | `fw #3` is queued with these values. Its cause reads "Started through shared link 'vendor' (created by alice)". The holder page shows `#3` progress. |
| 15 | US5 | POST `rerun` with `DEVICE=zzz`, or without `shareToken`, or twice quickly. | `400`, `403` and `429` respectively. |
| 16 | US5 | As `bob` (no Job/Build) open the Share dialog. | Re-run is greyed out with an explanation. |
| 17 | US6 | Admin adds `localhost` to the webhook allowlist. In the dialog enter `https://localhost:<stub>/hook`, then **Send test**. Then try `http://localhost/…` and `https://169.254.169.254/…`. | First: the stub's status and body are shown. Others: refused before any request is made. |
| 18 | US6 | Share running `fw #4` with the webhook and **Send when finished**. Abort the build. | The stub receives the card after the abort. The link list shows "Delivered". |
| 19 | US7 | As admin, open **Manage Jenkins → Shared Build Links**, filter by sharer `alice`, select all → Revoke. Turn Re-run off controller-wide. | Every selected link returns `410`. Re-run is hidden on remaining links and in new dialogs. |
| 20 | Lifecycle | Delete `fw #1`. Rename `fw` → `fw2` and reload another `fw` link. Restart the controller. | Links of `#1` → `404`. The renamed job's links still work. Links survive the restart. |
| 21 | Resource domain | Configure a resource root URL (for example `http://127.0.0.1:8080/jenkins/`) and create a link. | The link uses the resource root. The main-domain `/share/…` redirects there, and the page renders with styles. |

## Performance check (SC-006)

Create 40 links for one finished build and poll each `…/api/json` every 30 s for 10 minutes (for
example with a small `xargs -P 40 curl` loop) while running `fw` builds. Then check
**Manage Jenkins → System Information** or a heap histogram for `jenkins.share.ShareViewCache`.
Build durations should be unchanged and the cache should be below 64 MB.
