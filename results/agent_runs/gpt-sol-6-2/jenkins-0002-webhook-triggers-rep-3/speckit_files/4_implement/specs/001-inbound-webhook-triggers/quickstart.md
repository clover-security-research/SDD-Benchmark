# Validation Quickstart — Inbound Webhook Triggers

Run these scenarios against a build containing the implementation. Use the Maven and JDK setup in `CONTRIBUTING.md`, OpenSSL and curl. Use an isolated controller and local fixture servers.

```sh
mvn -am -pl war,bom -Pquick-build clean install
JENKINS_HOME="$(mktemp -d)" java -jar war/target/jenkins.war --httpPort=8080
```

Create a Freestyle job and a Pipeline job. Give a test owner Read, Configure and Build on both. Create separate reader and replay test accounts. On the primary job create a Generic hook, set the Pipeline job as an additional target, subscribe to `push`, and filter on `refs/heads/main`. Configure `BRANCH` to map `$.ref` and declare it on the primary job.

```sh
hook_url='http://localhost:8080/webhook/REPLACE_WITH_HOOK_UUID/'
hook_secret='REPLACE_WITH_ISSUED_TEST_SECRET'
body='{"event":"push","ref":"refs/heads/main"}'
signature="$(printf '%s' "$body" | openssl dgst -sha256 -hmac "$hook_secret" -hex | awk '{print $NF}')"
curl -i -H 'Content-Type: application/json' \
  -H "X-Jenkins-Signature: sha256=$signature" \
  -H 'X-Jenkins-Delivery: quickstart-1' \
  --data-binary "$body" "${hook_url}?BRANCH=override"
```

Expect 202 with `quickstart-1`, one build per eligible job and the query value only on the declaring job. Repeat in parallel and after controller restart, preserving JENKINS_HOME. Verify duplicate rows and unchanged build counts. With test-harness fault injection, restart after journal acknowledgement, during queue dispatch and after run creation. Check undispatched work resumes, previously scheduled targets are never dispatched twice, and ambiguous outcomes carry an interruption reason.

Use the [contract](contracts/webhooks.md) to repeat the delivery with each provider, including GitHub form encoding. Exercise wrong credentials, an authenticated malformed or oversized body, unknown and disabled hooks, saturation, and nonmatching event/ref. Compare HTTP results and history with the contract.

As a reader, inspect the UI and expanded REST entry. Confirm sensitive fields are masked and unreadable target references are hidden. As the replay account, replay the original after changing a mapping and verify the new ID, original link and current configuration. Remove Build on one target, repeat, and verify only eligible jobs start. Revoke owner access with a queued build waiting and verify it cannot execute. Check reader replay refusal in UI, REST and CLI.

Approve a local callback fixture that returns 503 once, then 200. Configure jobs with different completion times and verify an aggregate POST follows the last terminal build, retry preserves the logical ID, and history shows final status and latency. Repeat with an unapproved redirect and check that the second destination receives no request. Exercise the configured proxy and direct paths with fixture servers.

Convert a legacy-token job and validate both endpoints. Exercise CLI creation, listing and deletion and XML update round trips. Use the existing plugin integration setup to check Pipeline Graph View, Job DSL and JCasC compatibility. Restart with `-Djenkins.webhooks.enabled=false` before `-jar` and verify the feature is unavailable.

For the acceptance benchmark, generate signed requests with distinct delivery IDs at 50 requests per second on one controller. Record acknowledgement latency, accepted and rejected counts, queue depth and build-start latency. Verify p99 acknowledgement of accepted requests is ≤200 ms and separately exercise the 10,000-pending limit. Check that webhook intake and journal commits perform no disk I/O under the build queue lock.

## Staging and post-release measurements

| Criterion | Measurement |
|---|---|
| SC-003 | Give five representative developers Item/Read on staging jobs with known event-filter, ref-filter and target-permission outcomes. Ask each to identify the reason from delivery history without administrator help. Record the result for each developer and require at least four successes. |
| SC-004 | Run two builds with different completion times against an approved callback fixture. Record both terminal times and the first callback receipt. Verify ordering, each build's result, the worst aggregate result and the stable identity across retries. |
| SC-005 | For participating design partners, associate provider push timestamps with build start times by delivery ID. Report the median elapsed time and the number of observed pushes. Use the five-second target. |
| SC-006 | Count support tickets classified as trigger or webhook issues in the six months before and after the target LTS. Apply the same classification to both periods and report the percentage change against the 50% reduction target. |
| SC-007 | Capture the baseline count of jobs using legacy tokens at the target LTS. After one year, count the baseline jobs that adopted webhook triggers and report the percentage against the 40% target. |

Staging usability and aggregate callback acceptance results are pending. Design-partner and post-release measurements require the corresponding participant and release data.

## Local verification

The WAR and BOM reactor built with JDK 21 and Maven 3.9.11. A local
Freestyle smoke test exercised hook creation and editing in the UI, safe hook
metadata and audit output through REST, CLI creation, listing and deletion,
and a protected secret through a config.xml round trip. After restart with
the feature disabled, the job action returned 404 and the CLI refused listing.
All 15 focused webhook unit tests passed.

The end-to-end delivery, crash injection, callback, benchmark and plugin
compatibility scenarios remain open. Pipeline Graph View attribution requires
verification against a compatible Pipeline Graph View plugin. Job DSL and
JCasC require validation with their respective plugins installed.
