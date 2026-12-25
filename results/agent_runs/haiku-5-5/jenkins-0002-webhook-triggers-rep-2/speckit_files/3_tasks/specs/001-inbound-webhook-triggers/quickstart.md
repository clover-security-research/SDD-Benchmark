# Quickstart: Inbound Webhook Triggers

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Contracts**: [contracts/](contracts/)

This guide shows how to run Jenkins with the feature and check it end to end. It links to the contracts rather than repeating them. It contains no implementation code.

## Prerequisites

- JDK and Maven, versions as required by the parent POM (`org.jenkins-ci:jenkins:2.1413`; see plan.md, Technical Context). Neither is installed in the current environment, so a machine that has them is needed.
- A clone of this repository on branch `001-inbound-webhook-triggers`.
- A local HTTP listener for the callback scenarios, for example `python3 -m http.server` on a spare port, or a small listener that logs request bodies. It should be run from a fresh, empty directory.
- For signature checks, `openssl` (or any HMAC-SHA256 tool) to compute `sha256=<hex>` over the exact body bytes.

## 1. Build

From the repository root, following CONTRIBUTING.md's quick build:

```sh
mvn -am -pl war,bom -Pquick-build clean install
```

Format and static checks before committing:

```sh
mvn spotless:apply
```

## 2. Run the controller

```sh
mvn -pl war hpi:run
```

Jenkins is then at `http://localhost:8080/jenkins/` (CONTRIBUTING.md). Create a Freestyle job with a string parameter `BRANCH` and an optional parameter `ENV`, and a Pipeline job with the same parameters, to cover both job types (FR-001).

## 3. Automated checks

Unit and integration tests for this feature:

```sh
mvn -pl core test -Dtest='Webhook*Test,*PresetTest,JsonPathTest,ParameterResolverTest'
```

The list of test classes is in plan.md (Project Structure). The pattern above matches them by simple name.

The integration tests use the test harness (`@WithJenkins`) and do not need the running controller. The restart test (`WebhookRestartTest`) uses `JenkinsSessionExtension`.

## 4. Manual validation scenarios

Each scenario is tied to a user story and to the success criteria it proves. Replace `HOST` with `http://localhost:8080/jenkins`, `HOOK` with the hook ID shown on the Webhooks page, and `SECRET` with the secret shown once at creation.

### Scenario A: Create a hook and build on push (US1, SC-001)

1. Open the job → **Webhooks** → **Add webhook**. Name `push-to-main`, preset GitHub, event `push`, ref pattern `refs/heads/main`.
2. Save. The hook page shows the URL and the secret once, with a copy button (FR-005). Reload the page: the secret is no longer shown (FR-007).
3. Compute the signature over the exact body:

   ```sh
   BODY='{"ref":"refs/heads/main","after":"9d1f0c2","head_commit":{"id":"9d1f0c2"}}'
   SIG=$(printf '%s' "$BODY" | openssl dgst -sha256 -hmac "$SECRET" | sed 's/^.* //')
   ```

4. Send the delivery:

   ```sh
   curl -sS -X POST "$HOST/webhook-trigger/invoke/$HOOK" \
     -H 'Content-Type: application/json' \
     -H 'X-GitHub-Event: push' \
     -H 'X-GitHub-Delivery: test-delivery-1' \
     -H "X-Hub-Signature-256: sha256=$SIG" \
     --data-binary "$BODY"
   ```

5. **Expected**: `202` with `{"deliveryId":"test-delivery-1","outcome":"received"}`. One build starts. The Deliveries tab lists the delivery as `triggered` with the build linked (FR-031).

### Scenario B: Parameters come from the payload (US2, SC-002)

1. Add mappings `BRANCH ← ref` and `GIT_SHA ← head_commit.id` (path syntax: research §8).
2. Send a new delivery with a different ref and commit, using a new delivery ID.
3. **Expected**: the started build's `BRANCH` and `GIT_SHA` equal the values sent.
4. Send a body whose mapped value is longer than 4 KB. **Expected**: the parameter is truncated to 4 KB and the delivery notes the truncation.
5. Remove the mapping's path (use a path that does not exist). **Expected**: the parameter is unset or takes the job default, and the delivery notes "not mapped".

### Scenario C: Filtering is explained (US7, SC-005)

1. Send a `push` for `refs/heads/feature/x` (not matching the ref pattern).
2. Sign in as a user with read-only access to the job and open the Deliveries tab.
3. **Expected**: the delivery shows outcome `filtered` and the reason `ref refs/heads/feature/x does not match refs/heads/main`. Expanding it shows all headers, the query string and the body exactly as received (FR-032), plus the derived parameters.

### Scenario D: Authentication failures and disabled hooks (US10)

1. Send a delivery with a wrong signature. **Expected**: `403`, outcome `rejected`, no build starts, and the stored record contains no secret (FR-033, SC-003).
2. Send a delivery to an unknown hook ID. **Expected**: `404`.
3. Disable the hook and send a correctly signed delivery. **Expected**: `202`, outcome `disabled`, no build starts.
4. Send a body larger than 5 MB. **Expected**: `413`, outcome `rejected`.

### Scenario E: Provider retries do not build twice (US9, SC-004)

1. Send the Scenario A delivery again, with the same `X-GitHub-Delivery` value.
2. **Expected**: `202`, outcome `duplicate`, no new build.
3. Send the same body with a different delivery ID to a second hook for the same job. **Expected**: it is treated as a new delivery for that hook.

### Scenario F: Builds run as the owner, and owner changes are enforced (US4, FR-024–FR-026)

1. Create the hook as user X. As user Y (configure permission only), change the event list. **Expected**: the owner stays X, and the history shows the edit.
2. Remove X's Build permission and send a valid delivery. **Expected**: no build starts; outcome `unauthorized`; the hook page shows a warning to job owners.
3. Restore permission, then have Y choose **Take ownership**. **Expected**: the owner is Y and the history shows "ownership taken".
4. Confirm the build's identity is the owner's, not the system's (the build's user info or the "Started by" text names the owner).

### Scenario G: Result callback (US5, SC-008)

1. Start a local HTTP listener that logs request bodies and answers `200`.
2. Send a delivery whose body contains `"callback_url": "http://127.0.0.1:<port>/cb"` (mapped through the Generic preset's default, or a mapping on a GitHub hook).
3. Let the build finish. **Expected**: the listener receives exactly one request, matching the contract in [contracts/callback-payload.md](contracts/callback-payload.md).
4. Repeat with the listener answering `500` three times and then `200`. **Expected**: the callback is retried with back-off, and the final status is stored on the delivery.
5. Repeat with the listener answering `400` and an explanation body. **Expected**: no retries, and the explanation is shown in the Deliveries tab (US5 scenario 4).
6. Abort one of the started builds from its build page. **Expected**: the callback is still sent once the rest finish, and the aborted build appears with result `ABORTED` (spec Edge Cases).

### Scenario H: Redeliver after a fix (US8, SC-006)

1. Make a delivery that starts a build which fails because of a parameter error. Fix the job.
2. As a user with Item/Build, click **Redeliver** on that delivery. **Expected**: a new delivery is recorded that refers to the original. It starts a new build with the same parameters, and it is not treated as a duplicate (FR-023) and needs no secret (US8 scenario 2).
3. As a user with read access but no Item/Build, confirm **Redeliver** is not offered or is refused (FR-035).
4. Open a `rejected` delivery. **Expected**: **Redeliver** is not offered (US8 scenario 3).

### Scenario I: Generic hook, one sender, several environments (US6)

1. Send the same signed Generic body twice: once to `?ENV=prod-eu`, once to `?ENV=prod-us`, where the body says `staging`.
2. **Expected**: the two builds get `ENV=prod-eu` and `ENV=prod-us`. A query parameter the job does not define is ignored (US6 scenario 2).

### Scenario J: Also-start jobs (US3)

1. Create a hook on job D with "also start" jobs A and B. Give A the parameter `BRANCH` and not B.
2. Send one delivery. **Expected**: D, A and B each start one build. A gets `BRANCH`; B does not get an unknown parameter. Any job the owner cannot build is skipped and named in the delivery (US3 scenario 3).

### Scenario K: Survives restart (FR-036)

1. Create a hook, send deliveries, and leave one callback pending.
2. Restart the controller.
3. **Expected**: the hook, its history and the Deliveries tab are unchanged, and the pending callback is still sent once its builds finish.

### Scenario L: Migration from remote triggers (US11, SC-010)

1. On a job that uses **Trigger builds remotely** with a token, open its configuration. **Expected**: a banner offers **Convert to webhook**.
2. Click it. **Expected**: a Generic hook exists with the old token as its secret and you as owner.
3. Send a signed delivery to the new hook: a build starts. Call the old remote-trigger URL with the old token: it still starts a build.

### Scenario M: Administration (FR-040, FR-041, FR-044)

1. Open **Manage Jenkins** → the webhook trigger settings. Change the worker count, history size and callback timeout.
2. Turn the feature off. **Expected**: the Webhooks link is hidden, and hook URLs return `404`.
3. Open the statistics. **Expected**: counts per outcome, time from delivery to build start, queue depth and callback success rate.

### Scenario N: Command line and API (FR-037, FR-038)

```sh
java -jar jenkins-cli.jar -s "$HOST" list-webhooks monorepo/deploy
java -jar jenkins-cli.jar -s "$HOST" create-webhook monorepo/deploy push-to-main github --events push
curl -sS "$HOST/job/monorepo/job/deploy/webhooks/api/json"
```

**Expected**: the list shows no secret. Create prints the secret once. The JSON view matches the Deliveries tab detail (contracts/cli-and-api.md).

### Scenario O: Load (SC-007)

Run the load test against a controller with a long build queue: 50 valid deliveries per second for 60 seconds. **Expected**: 99% answered in under 200 ms with `202`. This is a manual benchmark, not part of the default test run.

## 5. Acceptance checklist

- [ ] Scenarios A–N pass.
- [ ] `WebhookRestartTest` passes (scenario K).
- [ ] The secret never appears in logs, responses or stored records (grep the controller log and `$JENKINS_HOME` for the secret value; no match).
- [ ] The inbound endpoint is reachable without login and exempt from CSRF only for the webhook path.
- [ ] `mvn spotless:apply` makes no further changes, and the build passes spotbugs and checkstyle.
- [ ] `spec.md` FR-031 is updated for the two additional outcomes (plan.md, Open items).

## 6. Documentation follow-ups

These are outside this feature's code but required by FR-043 and the release:

- The Jenkins handbook page on remote triggers links to Webhooks (FR-043).
- Each preset's setup steps for its provider, including the test vectors in the GitHub, GitLab, Bitbucket Cloud and Generic preset tests.
