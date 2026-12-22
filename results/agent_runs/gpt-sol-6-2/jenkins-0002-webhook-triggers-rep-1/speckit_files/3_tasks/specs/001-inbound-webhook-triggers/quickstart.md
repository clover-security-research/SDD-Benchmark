# Validation Quickstart

Run these scenarios after implementing the design. Use an isolated Jenkins home, Maven 3.9.6+ and JDK 21 or 25. Use OpenSSL and curl for the manual Generic smoke test. Install Pipeline and the configuration tooling only in the relevant compatibility test controller.

## Build and launch

From the repository root:

```sh
mvn -am -pl war,bom -Pquick-build clean install
JENKINS_HOME="$(mktemp -d)" java -jar war/target/jenkins.war --httpPort=8080
```

Complete local setup. Create a Freestyle job and a Generic hook accepting `trigger`. Record the displayed hook ID and generated test secret. Submit the request below with a unique ID for each new smoke run.

```sh
read -r hook_id
read -rs hook_secret
body='{"event":"trigger","ref":"refs/heads/main"}'
signature="$(printf '%s' "$body" | openssl dgst -sha256 -hmac "$hook_secret" -hex | awk '{print $NF}')"
curl -i -X POST "http://localhost:8080/webhook/$hook_id/" \
  -H 'Content-Type: application/json' \
  -H 'X-Jenkins-Delivery: smoke-1' \
  -H "X-Jenkins-Signature: sha256=$signature" \
  --data-binary "$body"
unset hook_secret
```

Expect 202 with `smoke-1`, then a single build and the matching history row. Before unsetting the secret, repeat the request with the same ID to verify duplicate disposition and no additional build. Use the [HTTP contract](contracts/ingress-and-callback.md) to construct authenticated fixtures for the other providers and for signed overrides.

## Controller integration suite

Target the implementation's webhook integration tests in the Jenkins reactor using the planned test naming convention:

```sh
mvn -pl test -am -Dtest='*Webhook*Test' -Dsurefire.failIfNoSpecifiedTests=false test
```

| Scenario | Expected evidence |
| --- | --- |
| Provider and admission fixtures | Exercise all four presets, GitHub form transport, missing IDs, event and ref mismatch, disabled auth precedence, invalid signatures, malformed inputs, body boundary and pending cap. Tampering with query, ID or body causes rejection. |
| Dispatch and identity | Use Freestyle, Pipeline and a non-buildable job. Check query precedence, defaults, unsupported values, duplicate targets, grant and revoke owner access, and verify actual queue execution identity and cause. |
| Persistence | Submit concurrent identical IDs and restart before dispatch, after intent, after queue admission and after queue-to-run handoff. Reconcile pending work with bounded history and show at-most-once per target. Exercise cancelled queue items and callback recovery. |
| Callback transport | Use an approved TLS fixture through the configured test proxy. Complete targets separately, cancel one before it starts, inject a 5xx then 2xx, and verify stable delivery ID and retry state. Verify blocked destinations and redirect targets receive no request. |
| Management | Exercise UI, CLI and JSON with admin, configurer, reader and restricted-target accounts. Verify one-time secrets, sensitive-field redaction, retained history after restart, actor authorization for redelivery, XML and tooling round trips, the 20-hook cap, migration and the global flag. |
| Capacity | Send 50 valid deliveries/s with workers active and capacity available. Measure acceptance p99 and pending depth. Expect p99 ≤200 ms and verify outcome rates and callback statistics against fixture counts. |

For rollout validation, measure push-to-build-start and filtered-event diagnosis with design partners. Record the monthly support-ticket baseline and legacy job count before release for subsequent SC-005 comparison.
