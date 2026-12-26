# Quickstart: validating Shared Build Links

A run guide for proving the feature end to end. Interfaces are defined in [contracts/](./contracts/), records in [data-model.md](./data-model.md).

## Prerequisites

- JDK and Maven as required by this repository (`CONTRIBUTING.md`), Node and Yarn for the front end.
- The feature is behind a start-up switch: `-Djenkins.sharing.SharedBuildLinks.AVAILABLE=true`.

## Build and automated checks

```bash
# Front end (holder page assets, share dialog)
yarn install && yarn build && yarn lint && yarn test

# Unit tests of the feature (core module)
mvn -pl core -am test -Dtest='jenkins.sharing.**'

# Integration tests of the feature (test module)
mvn -pl test -am verify -Dtest='jenkins.sharing.**,hudson.cli.CreateShareLinkCommandTest' -DfailIfNoTests=false

# Formatting and static analysis, as CI runs them
mvn -pl core,test spotless:check spotbugs:check
```

Expected: all green. `HolderRouteConfinementTest` is the SC-003 proof; `DownloadLimitTest` and `DownloadLedgerTest` the SC-006 proof; `ChatDestinationPolicyTest` and `ChatDeliveryTest` the SC-008 proof.

## Run a controller by hand

```bash
mvn -pl war hpi:run -Djenkins.sharing.SharedBuildLinks.AVAILABLE=true
```

Set up: security on, **no anonymous access**; users `alice` (Job/Read, Job/Build), `bob` (Job/Read only), `owner` (Job/Configure), `admin`. Under **Manage Jenkins → Shared Build Links** turn the feature on. Create a parameterised job `fw` that archives an artifact, and jobs `scan` → `fw` → `deploy` chained by build triggers; run the chain once.

## Scenarios

Use a private browser window (no session) or `curl` as the link holder.

| # | Do | Expect |
|---|---|---|
| 1 | As `alice`, open `fw #1`, **Share**, label "demo", Console on, 7 days, create | Address shown once with Copy; build page lists the link without its address |
| 2 | As holder, open the address | Summary and console; no login prompt, sidebar, breadcrumb or search |
| 3 | Holder: `curl -i <link>api/json`, then `<link>artifact/…`, `<link>related/scan/1/`, `<link>../../job/fw/` | JSON has no `artifacts` key; the other three are the same 404 |
| 4 | As `bob`, open the dialog; then POST `share/create` with `sections=rerun` | Re-run greyed out with a reason; POST is 403 |
| 5 | Signed out, POST `share/create` | Refused, also with anonymous Job/Read granted |
| 6 | `alice` revokes the link; holder reloads page and `api/json` | Both 410 "This link is no longer available" at once |
| 7 | `admin` sets maximum lifetime to 30; `alice` requests 45 days via the dialog, the REST form and `create-share-link` | Refused on all three |
| 8 | Link with Artifacts, limit 1: `curl -r 0-999 …`, then `curl -C - -O …`, then download again | File completes; one download used; third request 403 with the "downloads have been used" text; Console still works |
| 9 | Limit 3 with 2 used, five parallel `curl`s | Exactly one succeeds |
| 10 | Link with Related builds | `scan #1` and `deploy #1` listed and open; `related/<unrelated job>/1/` is the same 404 as `related/nope/999/` |
| 11 | `owner` turns sharing off for `deploy` | `deploy` disappears from the list and its related page is 404; turning it off for `fw` makes the link 410; turning it back on restores it |
| 12 | Link with Re-run and one changeable choice parameter; holder: GET `rerun`, submit a listed value, submit again at once, then submit an unlisted value | GET queues nothing; first POST queues a build whose cause is "Started through shared link 'demo' (created by alice)"; second is 409; unlisted value is 400 |
| 13 | In the dialog paste `https://localhost:8080/x` and `https://10.0.0.5/x` as webhook, press **Send test** | Refused; no outbound connection (check with a listener on that port) |
| 14 | Add a test chat host under settings, **Send test** against it | Status and at most 1,000 characters of the reply, as text |
| 15 | Inspect `$JENKINS_HOME/shared-build-links/*.xml` and the controller log at INFO | No link address or id, no clear-text webhook; log lines carry the reference only |
| 16 | Delete `fw #1` | Link is 404 |
| 17 | Restart without the start-up switch | No Share button, no `Run/Share` permission, `/share/…` is 404 |

## Load check (SC-007)

Create 40 links to one finished build, poll each `api/json` every 30 seconds for 10 minutes while running a build loop on another job. Compare build start latency and signed-in build-page load time with a run without polling (target: within 5%), and confirm the feature's cache stays within its configured budget.

## Results

Recorded on 2026-12-26 at the end of implementation.

### Build and automated checks (T109)

| Check | Result |
|---|---|
| `yarn build` | Pass; emits `jsbundles/share-holder.{js,css}` and `jsbundles/pages/share/{dialog,manage}.js` |
| `yarn lint` (eslint, prettier, stylelint) | Pass |
| `yarn test` | Pass, 53 tests in 8 files (10 in `src/test/js/pages/share/holder.test.js`) |
| `core` unit tests `jenkins.sharing.**` | Pass, 58 tests in 6 classes |
| `test` module `jenkins.sharing.*Test` and `hudson.cli.CreateShareLinkCommandTest` | Pass, 90 tests in 14 classes |
| `spotless:check`, `checkstyle:check` on `core` and `test` | Pass |
| `spotbugs:check` on `core` | Pass |
| Existing tests near the changed shared files: `ResourceDomainTest`, `HelpCommandTest`, `ListJobsCommandTest`, `TransientActionFactoryTest`, `UpstreamCauseDetailTest`, `TelemetryTest`, `ExtensionListListenerTest` | Pass |
| Existing `ManagementLinkTest.links` and `RunTest.preventXssInBadgeTooltip` | **Error** on the build machine: HtmlUnit `getBoundingClientRect` fails with "Fontconfig head is null" (no fonts installed). The first fails on the script console page, before reaching the Shared Build Links page; neither page is changed by this feature. Not re-run on a machine with fonts, and not compared with a run without this feature. |

The full test suites of `core` and `test` were not run, only the classes listed above.

### Scenarios 1–17 (T110)

**No walkthrough on a hand-run controller took place.** The scenarios are covered by the automated tests below, which drive a real controller in-process over HTTP.

| Scenarios | Covered by |
|---|---|
| 1–3 | `ShareAndViewTest`, `HolderRouteConfinementTest` |
| 4, 5, 7 | `SharePermissionsTest`, `CreateShareLinkCommandTest` |
| 6, 16 | `ExpiryAndRevocationTest` |
| 8, 9 | `DownloadLimitTest`, `DownloadLedgerTest` |
| 10, 11 | `RelatedBuildsTest`, `ManageLinksTest` |
| 12 | `RerunTest` |
| 13, 14 | `ChatDeliveryTest`, `ChatDestinationPolicyTest` |
| 15 | `NoSecretLeakTest`, `SharedLinkStoreTest` |
| 17 | `HolderRouteConfinementTest` (link addresses and assets 404, no Share entry or dialog) and `CreateShareLinkCommandTest`, through the test switch `SharedBuildLinks.setAvailable(false)` rather than a restart. That the `Run/Share` permission is absent after a real restart without the switch is not covered by a test. |

Deviations from the Expect column:

- Scenario 3: the `../../job/fw/` request written with encoded dot segments is rejected by Stapler's stock error page before it reaches the link's routes, not by the common 404.
- Scenario 5: over HTTP a signed-out browser is sent to the sign-in page instead of getting the dialog; the refusal itself, also with every permission granted to anonymous, is tested at the service level (`SharePermissionsTest`).
- Scenario 17: with the feature unavailable, `<build>/share/…` is answered by core's usual redirect to the build page for unknown addresses beneath a build, not by 404.

### Load check (SC-007)

**Not carried out.** No measurement of build start latency or page load time with 40 polled links was taken, so the 5% target is unverified. What exists: the fragment cache is bounded (16 MiB by default, system property `jenkins.sharing.holder.FragmentCache.maxBytes`) and `FragmentCacheIsolationTest` checks that cached fragments are shared between links without carrying link-specific content.

