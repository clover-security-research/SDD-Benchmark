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
