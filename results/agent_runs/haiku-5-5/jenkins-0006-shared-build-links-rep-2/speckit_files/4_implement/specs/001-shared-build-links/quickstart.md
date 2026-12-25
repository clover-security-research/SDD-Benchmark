# Quickstart: Validate Shared Build Links

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/)

This guide runs the feature end to end on a local controller and shows the expected result of each step. It does not repeat the design; see the contracts for the exact routes and fields.

## Prerequisites

- JDK 21 (or 25), Maven, and a clone of this repository on the `001-shared-build-links` work tree.
- A local controller built from this tree (see the build step below).
- A test job with a parameterised pipeline (one string and one choice parameter), and a build that has test results and archives one artifact.
- A second, unauthenticated browser window (private mode) for the holder.
- Optional for delivery: a local HTTP server to receive chat posts, and a test SMTP server configured through the Mailer plugin.

## 1. Build and run the controller

```bash
# From the repository root
mvn -pl core -am -DskipTests install
# Run the controller from the built war (see CONTRIBUTING.md for the local run command)
```

Expected: the build succeeds. The controller starts at `http://localhost:8080/`.

For a fresh install, Shared Build Links is on by default (FR-048). To check the upgrade default, start a controller whose `$JENKINS_HOME` already exists from an earlier version. It should show the feature as off.

## 2. Turn the feature on and set limits (administrator)

1. Open **Manage Jenkins → Shared Build Links**, or the global configuration section.
2. Confirm **Enabled** is on. Set **Maximum lifetime** to 14 days. Save.
3. Leave all five sections on.

Expected: the share dialog's lifetime choices stop at 14 days (US4 scenario 1).

## 3. Share a build (sharer)

1. Sign in as a user with Run/Share on the test job. Open a finished build.
2. Choose **Share** from the sidebar. Enter the label `Vendor drop`, tick **Console** and **Artifacts**, set a 7-day lifetime and a download limit of 3. Press **Create**.
3. Copy the link shown.

Expected: the link is shown at once with a Copy control, in the form `<root URL>/share/<id>/` (FR-003). The link appears in the build's list of live links (US1 scenario 1).

Negative check: as a user without Run/Share, the Share action is not offered and a direct POST to `.../share-links/create` is refused (US1 scenario 3).

Negative check: for a build with no test results, the Tests section is greyed out with its explanation (US1 scenario 4, FR-004).

## 4. Open the link as a holder (no account)

In the private window, open the copied link.

Expected:
- The Summary is shown with no login prompt, sidebar, breadcrumb or search box (FR-009, US1 scenario 2).
- Console is shown and has a plain-text download (FR-012).
- Artifacts are listed. Tests, Related builds and Re-run are not shown, because they were not selected (SC-003).

Check the JSON:

```bash
curl -s "<root URL>/share/<id>/api/json"
```

Expected: JSON with only the Summary, console and artifacts sections (FR-011, contracts/holder-http.md). No `tests`, `relatedBuilds` or `rerun` keys.

Check that unselected content is refused:

```bash
curl -s -o /dev/null -w "%{http_code}\n" "<root URL>/share/<id>/tests/"
curl -s -o /dev/null -w "%{http_code}\n" "<root URL>/share/<id>/related/"
```

Expected: `404` for both (SC-003).

Check the unknown link:

```bash
curl -s -o /dev/null -w "%{http_code}\n" "<root URL>/share/not-a-real-id/"
```

Expected: `404` (FR-041).

## 5. Download with resume and the limit (holder)

1. Open the Artifacts section and start downloading an artifact.
2. Interrupt the download after part of the file is received.
3. Resume it with a range request:

   ```bash
   curl -C - -o artifact.bin "<root URL>/share/<id>/artifacts/<path>"
   ```

   or a range header directly:

   ```bash
   curl -H "Range: bytes=<N>-" -o artifact-part2.bin "<root URL>/share/<id>/artifacts/<path>"
   ```

4. Confirm the file name is the original one (FR-019).

Expected:
- The resumed download completes with the original file name, and it counts as one use (FR-021, US9 scenario 2).
- After three completed downloads, a fourth attempt returns 403 with "This link's downloads have been used. Ask the sender for a new link." (FR-022, US9 scenario 1).
- Console and Summary still work after the limit is reached (US9 scenario 4).
- An abandoned download does not increase the count (US9 scenario 3). Check on the build's link list.

## 6. Re-run with edited parameters (holder)

1. Share a parameterised build with **Re-run** ticked.
2. As the holder, change the choice parameter and press **Run again**.

Expected:
- A new build of the same job is queued with the changed choice. String parameters can be changed too. Other parameter types keep the shared build's values (FR-024).
- On the normal build page, the new build's causes show: `Started through shared link 'Vendor drop' (created by <sharer>)` (FR-025).
- The holder's page shows the new build's number and result as it progresses (FR-026).

Negative check: a POST to the Run again path without a crumb succeeds for a valid link with Re-run on. The same POST to a link without Re-run is refused (FR-027, FR-044).

## 7. Revocation, expiry and switches

1. Revoke the link from the build's link list. Reload the holder page.

   Expected: "This link is no longer available." with status 410 on the next request (US3 scenario 1, SC-004).

2. Create a new link with a 1-day lifetime. Set its expiry to the past in the test store (or wait for expiry in a long test). Open it.

   Expected: 410 (US3 scenario 2).

3. Create a link for the job. As a job owner, turn sharing off in the job configuration. Open the link.

   Expected: 410. Turn sharing back on: the link works again if it is still valid (US3 scenario 3). Links are not deleted.

4. Turn Shared Build Links off in global configuration. Open any link.

   Expected: 410 until the feature is turned back on (US3 scenario 4).

## 8. Related builds (P2)

1. Create a release build that triggers a compliance build, and a later deploy build.
2. Share the release build with **Related builds** ticked.
3. Open the link, then the **Related builds** section.

Expected:
- The upstream chain and downstream builds are listed, each with job name, number and result (FR-014).
- Opening a related build shows its own URL `/share/<id>/related/<job full name>/<number>/` with the Summary and the Console and Tests sections the link includes. It shows no Artifacts or Run again (FR-016).
- Each related build has its own related list (FR-017).

## 9. Delivery (P2)

1. In the share dialog, enter a chat webhook URL (for example a local test server) and press **Send test**.

   Expected: the dialog shows the service's response status and body exactly as returned (FR-030, SC-008).

2. Send the link to the test channel.

   Expected: the card shows the label, build, result and link (FR-029).

3. Create a link for a running build with **Send when finished** ticked. Let the build finish.

   Expected: the message is posted once after the build completes or is aborted (FR-032, US7 scenario 4).

4. Make the webhook fail. Expected: the retries happen at 1, 5 and 15 minutes after the first failure, and the final failure is shown on the build's link list (FR-033). The link keeps working (spec edge case).

5. Email: with the Mailer plugin unconfigured, sending by email must say so in the dialog and must not report success (FR-028).

## 10. Administration and job tab

1. As a non-administrator, open `/manage/share-links/`. Expected: access refused (US4 scenario 4).
2. As an administrator, open `/manage/share-links/`, filter by job, select several links, and revoke them in bulk. Expected: only the selected links are revoked, and they stop working on the next request (US4 scenario 3).
3. As a job owner, open the job's **Shared links** tab. Expected: live links with label, sharer, sections, expiry and downloads used, and a Revoke action on each (FR-036, US8 scenario 4).

## 11. Restart and persistence

1. Create a link, then restart the controller.

   Expected: the link still works and shows the same label and expiry (FR-053).

## 12. Performance check (SC-007)

Run a load of 40 holders polling the JSON for a release build every 30 seconds, while a parameterised build runs on the controller. Compare build time and the build page response time with and without the load.

Expected: no more than a 5% slowdown (FR-059, SC-007). The finished-build JSON is served from cache for 10 minutes (FR-058). Running builds are not cached.

## 13. Automated checks

```bash
# Unit tests for the feature (core)
mvn -pl core test -Dtest='jenkins.share.**.*Test'

# Integration tests for the feature (test module)
mvn -pl test verify -Dit.test='jenkins.share.*IT'
```

Expected: all tests pass. The integration tests include the anonymous-access and section-whitelist checks (SC-002, SC-003), the revocation and switch checks (SC-004), the download concurrency and resume checks (SC-005, FR-021), the chat response checks (SC-008), and the Run again crumb scope (FR-044).

## Pass criteria

The feature is validated when every step above gives the expected result, the automated checks pass, and the success criteria in spec.md (SC-001 to SC-010) have evidence:

- SC-001: create takes two actions from the build page (step 3).
- SC-002 and SC-003: step 4 and the integration tests.
- SC-004: step 7.
- SC-005: step 5 and the download tests.
- SC-006: measured on a design partner's build, outside this guide.
- SC-007: step 12.
- SC-008: step 9.1 and the chat tests.
- SC-009 and SC-010: outcome measures, after release; outside this guide.
