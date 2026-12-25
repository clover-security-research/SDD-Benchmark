# Quickstart: Shared Build Links

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [holder-routes](./contracts/holder-routes.md), [management-api](./contracts/management-api.md), [delivery-payloads](./contracts/delivery-payloads.md)

This guide runs the feature end to end and checks the outcomes the spec requires. It does not repeat the design. Implementation details belong in `tasks.md`.

## Prerequisites

- JDK 21 or 25 (`CONTRIBUTING.md`).
- Maven and Yarn (the repo uses Yarn Berry; `.yarnrc.yml`).
- A local controller built from this checkout.
- Two browsers or one browser with a private window: one logged in as a sharer, one with no session (the holder).
- Optional: a Mailer plugin configured for the email scenario; a Slack, Teams, Mattermost or Google Chat test webhook for the chat scenarios.

## Setup

```bash
# from the repository root
yarn install
mvn -pl core -am -DskipTests install
mvn -pl war -am -DskipTests package
java -jar war/target/jenkins.war --httpPort=8080
```

Create a Freestyle job with one string parameter, one choice parameter, an archived artifact, a test report, and a downstream job. Run it twice so that there is a finished build with results.

Commands in this guide use `mvn` and `yarn` as the repository does; **verify during implementation** the exact module flags.

## Scenario 1: Share with an outsider (US1, FR-001 to FR-006)

1. As a sharer with Job/Read on the job, open a finished build and confirm a **Share** action in the sidebar and the overflow menu.
2. Open the Share dialog. Enter a label, enable only **Console**, choose **7 days**, confirm.
3. Expected: the URL appears immediately with **Copy**, starting with the root URL (or the resource root URL when set), followed by `/share/` and a 43-character id. The link appears in the build's live-links list.
4. In a private window with no session, open the URL.
5. Expected: Summary and console are shown. No sidebar, no job breadcrumb, no login prompt, no Tests, Artifacts, Related or Run again. Other controller URLs (for example `/manage/`, `/job/<name>/`) return the link's refusal response and reveal nothing (FR-012, SC-005).

## Scenario 2: Expiry and revocation (US2, FR-045 to FR-046)

1. Create a 1-day link, then revoke it as its sharer.
2. In the private window, reload the link. Expected: the "no longer available" page, no build content (410).
3. Open `/share/AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA/` (unknown id). Expected: "not found" (404), identical to any other unknown id.
4. Disable sharing on the job (job owner, Shared links tab) and open a live link: "no longer available" until sharing is turned back on.

## Scenario 3: Artifacts, resume and the download cap (US3, FR-022 to FR-025)

1. Create a link with **Artifacts** and a download cap of **3**.
2. Download a large archived artifact; interrupt it at about 60% and resume with a `Range` request (for example, `curl -C - -o out.bin <url>` against the artifact URL).
3. Expected: the resumed transfer completes; the link shows **1** download used. Download a second file completely: **2** used.
4. Download a third file completely: **3** used. A fourth attempt shows "This link's downloads have been used. Ask the sender for a new link." (403). Console and Summary still load.
5. Start a download and disconnect it early: the count does not change (FR-023).

## Scenario 4: Related builds (US4, FR-018 to FR-021)

1. Trigger build A, which triggers build B (downstream), then trigger a deploy build C from B.
2. Create a link to A with **Related builds** on.
3. Expected after C completes: the link's Related page lists B and C with job name, number and result, without recreating the link.
4. Open B's related page: `/share/<id>/related/<jobFullName>/<number>/`. Expected: Summary, Console and Tests only; no Artifacts, download counter or Run again.

## Scenario 5: Re-run with changed parameters (US5, FR-026 to FR-030)

1. Share a parameterized failed build with **Re-run** on.
2. As the holder, change the choice parameter and press **Run again**.
3. Expected: a new build is queued with the changed value and other parameters unchanged. On the normal build page, its cause reads `Started through shared link '<label>' (created by <sharer>)`. The holder's page shows the new build's number and progress.
4. Disable the job and open the link: **Run again** is no longer offered.
5. POST to `/share/<id>/rerun` without the form token: refused (FR-048).

## Scenario 6: Email and chat delivery (US6, FR-031 to FR-037)

1. In the Share dialog, enter an invalid Teams webhook URL and press **Send test**. Expected: the dialog shows the service's status and body exactly as returned (FR-033).
2. Correct the URL, press **Send test** again, then send the real link. Expected: the channel receives a card with label, build, result and link.
3. Use a webhook URL that redirects: expected delivery succeeds after the redirect (US6 scenario 4).
4. Make the webhook fail (for example, stop the test endpoint). Expected: failure visible on the build's link list; retries at 1, 5 and 15 minutes after the first attempt; the list clears after a successful retry.
5. Choose **Send when finished** on a running build, then abort it. Expected: exactly one delivery with the final result (FR-036).
6. Open the delivery step again: your five most recent webhook URLs are offered, and no other user sees them (FR-035).

## Scenario 7: Management (US7, FR-038 to FR-041)

1. As an administrator, open **Shared Build Links** in the administration area. Filter by sharer, revoke three links in bulk, and confirm holders of those links get the "no longer available" page.
2. As a job owner, open the job's **Shared links** tab, revoke one link, and confirm it is removed from the live list.
3. As a user who is neither sharer nor job owner, attempt a revoke through the REST endpoint: expected 403.

## Scenario 8: REST and CLI (US8, FR-009)

```bash
# CLI: prints the URL on stdout
java -jar jenkins-cli.jar -s http://localhost:8080/ share-build my-job 12 \
  --label "Release 1.4 for vendor" --sections console,artifacts --days 7
```

Expected: the URL on stdout, exit code 0. Repeat without `--label`: exit code 1 with a message naming the missing label.

## Scenario 9: Kept builds (US9, FR-050 to FR-051)

1. Mark build 12 to be kept forever. Create a link to it. Expected: the link shows no expiry date.
2. Unmark the build. Expected: the link now expires at the maximum lifetime counted from the unmark day.
3. Delete the build. Expected: the link stops working and disappears from the lists (FR-052).

## Scenario 10: Load and isolation (SC-002, SC-008)

1. Open a finished build with a console of about 10 MB through a link. Expected: the page reaches the first screen within 5 seconds.
2. Run a script that polls `/share/<id>/json` every 30 seconds from 40 clients. Expected: builds on the same controller still start and finish without measurable delay.

## Automated checks

```bash
# Java unit and integration tests for the feature
mvn -pl core test -Dtest='jenkins.sharedlink.*Test' -Dsurefire.failIfNoSpecifiedTests=false
mvn -pl test -Dtest='jenkins.sharedlink.*Test' -Dsurefire.failIfNoSpecifiedTests=false test

# Front-end tests and lint for the Share dialog and console refresh
yarn test
yarn lint:js

# Static checks configured in pom.xml
mvn -pl core spotless:check spotbugs:check
```

Expected: all tests pass; the holder-isolation, expiry, revocation, download-cap and resume tests (SC-004, SC-005, SC-006, SC-007) pass at 100%.

## Done when

- Scenarios 1–9 produce the expected results.
- Scenario 10 meets the timings in SC-002 and SC-008.
- The automated checks above pass.
- Holder-facing strings are in `Messages.properties` (FR-047).

## Results

Recorded during `/speckit-implement`. Nothing was walked through in a running browser; the scenarios were checked by the automated tests listed here instead.

| Scenario | Automated coverage | Result |
|---|---|---|
| 1. Share a finished build (REST create; dialog logic in Vitest) | `SharedLinkIntegrationTest`, `SharedLinkSharerTest`, `SharedLinkServiceTest`, `share-dialog.test.js` | Passed |
| 2. Open the link anonymously (summary, console) | `SharedLinkIntegrationTest`, `SharedLinkHolderTest` | Passed |
| 3. Artifact download with a cap, resume and Range | `SharedLinkDownloadsTest` | Passed |
| 4. Related builds | `SharedLinkRelatedTest` | Passed |
| 5. Run again from the holder page | `SharedLinkIntegrationTest`, `SharedLinkRerunTest` | Passed |
| 6. Send to a chat webhook (test send and payload) | `SharedLinkWebhookTest`, `SharedLinkWebhookChannelTest` | Passed |
| 7. Revoke, expiry and kept builds | `SharedLinkHolderTest`, `SharedLinkServiceRulesTest` | Passed |
| 8. Command-line share | `ShareBuildCommandTest` | Passed |
| 9. Usage statistics | Hook added in `UsageStatistics`; no separate test | Not verified |
| 10. Email delivery | Not available in core (no Mailer) | Not run |

Not run: a manual walkthrough in a browser, the full SC-008 load (40 clients every 30 seconds; `SharedLinkJsonLoadTest` runs a scaled-down version), and translations.
