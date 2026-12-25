# Validate inbound webhooks

Run these scenarios on the implemented feature using a disposable Jenkins home, JDK 21 or 25, Maven 3.9.6+, curl and OpenSSL. Build and launch from the repository root:

```sh
mvn -am -pl war,bom -Pquick-build clean install
mvn -pl war hpi:run
```

Open http://localhost:8080/jenkins/. Create Freestyle jobs source and target with zero quiet period, a free executor and string parameters BRANCH and ENV. Give the owner Build and Configure on both, and a second configurer Build on target. Create a Generic hook on source for push, ref glob refs/heads/main and BRANCH mapped to $.ref. As the second user add target. Check that the owner is unchanged. Copy the displayed UUID and one-time secret.

```sh
BASE=http://localhost:8080/jenkins
HOOK='<hook UUID>'
SECRET='<one-time hook secret>'
body='{"event":"push","ref":"refs/heads/main","sha":"123"}'
send() {
  signature=$(printf '%s' "$body" | openssl dgst -sha256 -hmac "$SECRET" -binary | od -An -v -tx1 | tr -d ' \n')
  curl -si "$BASE/webhook/$HOOK/?ENV=prod" -H 'Content-Type: application/json' \
    -H "X-Jenkins-Signature: sha256=$signature" -H "X-Jenkins-Delivery: $1" \
    --data-binary "$body"
}
send push-001 & send push-001 & wait
```

Expect two 202 responses and the same delivery ID. Each job runs once with BRANCH=refs/heads/main and ENV=prod. The reader sees a duplicate row, separate triggered row and readable cause/build links. Restart using the same Jenkins home and repeat the command. Expect another duplicate and unchanged build counts.

| Scenario | Procedure and expected observation |
|---|---|
| Filtering and proof | Change body ref to refs/heads/dev and send a fresh ID. Expand the filtered row and compare ref with glob. Change SECRET to an incorrect value and submit another ID. Expect 403, a masked rejected row and unavailable replay. Restore the secret and submit the rejected ID successfully. Disable the hook and repeat with fresh IDs and both secrets. Expect authenticated disabled 202 and rejected 403. |
| Delegation and retry | Revoke owner Build on target, redeliver an authenticated attempt from its row as a user with Build on source. Expect a linked -r1 attempt, source build, skipped target and unchanged original. Repeat with initiator lacking Build on source. Confirm no unauthorized build or inaccessible job details. Delete the owner before queued execution and verify no privileged fallback. |
| Callback | Use an approved test portal that logs requests, returns 503 once then 200. Configure its URL, submit a matching fresh ID and hold one of two builds open. Expect no report until both complete. Verify the same hook/delivery report on retry, worst result, final response/latency and unchanged build count. Repeat with query and mapped destinations to verify precedence and redirect policy. |
| Administration and compatibility | Create 20 hooks then attempt a twenty-first. Rotate a secret and verify old proof fails. With legacy remote trigger enabled, convert as a configurer, send a Generic request with the old token and exercise the original trigger. Confirm both work and audit identifies the converter. Restart with -Djenkins.webhooks.enabled=false on the controller JVM. Check hidden navigation and 404 receipt. |
| Round trips | Exercise the four CLI commands and both GET exports in the contract. Round-trip authorized job XML via update-job and config.xml POST. Confirm unchanged owner, URL and secret. Attempt unauthorized ownership/target changes and verify no partial mutation. On a compatibility controller repeat via DSL and CasC. Use Pipeline and Graph View there to check cause text, credential scope, downstream identity and resumed execution. |
| Provider fixtures | Repeat with GitHub signed JSON and form bytes, GitLab token pushes/merge requests/tags and Bitbucket Cloud signed push arrays. Verify exact header, ID, event and ref contracts. Exercise root, quoted keys, missing values and multibyte limits. |
| Capacity and recovery | In a harness pause dispatch, fill 10,000 pending slots and submit one more. Expect 503, then successful retry once capacity frees. Terminate controller after durable accept, enqueue, execution claim, run start, and before callback completion. Recover the same home each time. Inspect attempts, runs and outbox against the data-model invariants. Include queue cancellation, deleted jobs and duplicate submit during restart. |
| Throughput | Drive 50 fresh signed deliveries/sec for ten minutes with representative bodies and spare executors. Capture sender round-trip p99, pending depth and controller receipt-to-start samples. Require p99 ≤200 ms and verify each acknowledged ID is durable. Compare partner push timestamps with build starts for median <5 s. Profile queue-lock sections against normal scheduling under the same load. |

Run the module tests with `mvn -am -pl test test` on a test-capable build. Use [interface contracts](contracts/webhooks.md) for response and permission assertions and the [data model](data-model.md) for restart invariants.
