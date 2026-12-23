# Shared Build Links Validation Guide

This guide describes runnable end-to-end checks for an implementation of the feature. It assumes a development Jenkins controller with a sample job/build, one controller configured as an upgraded installation, and one configured as a new installation. Use disposable test data because the scenarios create and revoke bearer links.

Refer to [the data model](data-model.md) for grant and policy state and to [the REST](contracts/shared-build-links-rest.md) and [CLI](contracts/shared-build-links-cli.md) contracts for request fields and command options.

## Prerequisites

- A Jenkins development checkout with a JDK supported by the repository Maven parent, Maven, Node 24, and Yarn available.
- A development controller or JenkinsRule fixture with one build that has a console log, test results, and at least one archived artifact.
- A non-admin user with `Run/Share` and no administrator permissions; a second user with `Job/Configure`; and an administrator.
- A signed-out browser or HTTP client for holder checks.
- Optional: configured Mailer and test webhook endpoints for delivery checks.

## 1. Build and focused feature validation

Once the feature tests have been added, run the focused Java test class set and browser tests:

```sh
mvn -pl core -am -Dtest='*SharedBuildLink*Test' -Dsurefire.failIfNoSpecifiedTests=false test
yarn vitest run src/test/js/shared-build-links.test.js
```

Expected result: Java unit/integration tests pass for policy, holder authorization, expiry/revocation, item rename/delete, download reservation/resume, rerun, delivery retry recovery, and role checks; browser tests pass for share dialog validation, disabled section explanations, copy behavior, and holder-page refresh behavior.

## 2. Create a least-privilege link and inspect it anonymously

1. Sign in as the non-admin user and open a completed build with console, tests, and artifacts.
2. Create a link with a label, `CONSOLE` and `TESTS`, and a 7-day expiry. Leave Artifacts, Related Builds, and Re-run off.
3. Copy the URL, open it in a signed-out browser, and inspect the page and `api/json` representation.

Expected result: Summary, Console, and Tests are present; Artifacts, Re-run, and general Jenkins navigation are absent. The JSON includes the same selected content. The page has no-store/no-referrer/noindex response headers. An unrelated job or normal Jenkins URL remains unavailable to the holder.

## 3. Verify resource-root URL selection

Run creation once with a configured resource root and once without it. Compare the returned URL origin with the configured resource root/controller root, respectively, and open each link from a signed-out browser.

Expected result: the selected origin serves the same holder dispatcher without granting access to other routes; removing the configured resource root returns newly created links to the controller root.

## 4. Verify artifact quota and resume behavior

1. Create an Artifacts link with a limit of one download.
2. Begin downloading a large archived artifact with a cookie jar, interrupt the transfer, then resume it with a `Range` request using the same cookie jar.
3. Confirm the resumed transfer completes, then attempt a new download session for the same or another artifact.

Example HTTP flow (replace the placeholder URL and artifact path):

```sh
curl -c cookies.txt -b cookies.txt -H 'Range: bytes=0-1048575' -o part.bin 'https://jenkins.example.org/shared-build/TOKEN/artifact/path/to/archive.zip'
curl -c cookies.txt -b cookies.txt -H 'Range: bytes=1048576-' -o resumed.bin 'https://jenkins.example.org/shared-build/TOKEN/artifact/path/to/archive.zip'
```

Expected result: both requests share one reservation and one completed allowance. A new logical download is rejected with the request-new-link message; Summary and any other included sections remain available. Original filename and byte ranges are preserved.

## 5. Verify revocation, suspension, expiry, and ownership

1. Create a link as the sharer and revoke it from the build link list.
2. Create another link, disable sharing on the job as the job owner, and open the URL; then re-enable sharing and open it again.
3. Disable sharing controller-wide as an administrator, then restore it.
4. Exercise an expired link and an unknown token.

Expected result: revoked/expired/unknown/controller-disabled/job-disabled links show the same unavailable response and no build data. Re-enabling policy restores only the unexpired, unrevoked links. Job owners can revoke links created by other users in their job; other nonowners cannot.

## 6. Verify delivery and rerun paths

- Send to an email address when Mailer is configured, then repeat with Mailer unavailable and confirm link creation/copy still works while the email destination is unavailable.
- Use a supported webhook test endpoint to verify the visible response status/body; then simulate an error and confirm the link remains valid and delivery failure is visible.
- Share a parameterized build with Re-run, change a string or choice value through the holder page, queue it, and follow the new build while running. Repeat after disabling the job to confirm no rerun is queued.
- For deferred delivery, share a running build with `sendWhenFinished`, complete and abort separate builds, and restart the controller between a failed attempt and its retry.

Expected result: reruns preserve unchanged parameters and identify the source link label/creator in their cause. Deferred sends occur on completion or abort; retries happen at 1, 5, and 15 minutes and recover from restart. Delivery failure does not invalidate the link.

## 7. Verify install defaults and management interfaces

On a fresh test home, confirm controller sharing is enabled by default. On an upgraded test home, confirm it is disabled by default. Set max lifetime to 1 day and create/extend a link to confirm validation. Use REST and CLI creation with the same user and options, then compare returned link data and permission behavior.

Expected result: the persisted install-kind marker prevents defaults from changing on restart; UI, REST, and CLI agree on section applicability, expiry, limits, delivery options, permission checks, and returned URL. Administrative listing filters and bulk revocation work across jobs.
