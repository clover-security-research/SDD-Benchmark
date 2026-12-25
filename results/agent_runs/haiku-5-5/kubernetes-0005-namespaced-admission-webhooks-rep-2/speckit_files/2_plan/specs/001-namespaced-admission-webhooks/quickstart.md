# Quickstart: Namespaced Admission Webhooks

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contract**: [contracts/namespaced-webhook-api.md](./contracts/namespaced-webhook-api.md)

This guide shows how to check that the feature works end to end. It assumes the implementation is merged. Each scenario maps to a user story in the spec.

## Prerequisites

- A checkout of this repository at the feature branch.
- Go and the build tools that `make` uses, as set up by the repository's own documentation.
- A local cluster started with the alpha gate on: `--feature-gates=NamespacedAdmissionWebhooks=true` on `kube-apiserver`. Confirm how the local dev cluster passes gates when you start it.
- A test endpoint that answers AdmissionReview requests. It must reject Pods with a given label and accept everything else. Run it inside the cluster behind a Service, and use a separate HTTPS endpoint for the bearer scenario.

## Scenarios

### S1: Team registers a validating webhook (US1)

1. Create two namespaces, `payments-prod` and `payments-dev`, and give a team admin `admin` in `payments-prod` only.
2. As the team admin, create a `NamespacedValidatingWebhookConfiguration` in `payments-prod` with one webhook, `scope: Namespace`, pointing at the test endpoint.
3. As a developer in `payments-prod`, create a Pod with the rejected label. Expect a refusal with text starting `payments-prod/<config>/<webhook>:` (contract, error text).
4. Create the same Pod in `payments-dev`. Expect it to be admitted, because the config does not cover that namespace.
5. As a user with only `edit` in `payments-prod`, try to create a second config. Expect a refusal from normal authorization (FR-045).

### S2: One config covers a team's namespaces (US2)

1. Label `checkout-dev` and `checkout-staging` with `team=checkout`. Label `checkout-prod` with `team=checkout` as well.
2. Create a `Team`-scoped config in `checkout-prod`.
3. Create a Pod in `checkout-dev` and in `checkout-staging`. Both should reach the webhook.
4. Create a new namespace with `team=checkout`, then a Pod in it. It should be covered with no edit to the config (SC-002).
5. Change `checkout-dev` to `team=search`. Requests there should no longer reach the checkout webhook (SC-009, within 1 minute).
6. Read the config's status. Expect `coveredNamespaces` to match the count of namespaces with `team=checkout`.

### S3: Credential reference (US3)

1. Create a Secret in `platform-policy` with a test token under a key.
2. As a team admin without read access to that Secret, create a config that references it. Expect a refusal that names the Secret and says the submitter lacks read access (FR-024).
3. Grant read to the team admin, then create the config again. Expect success.
4. Send a matching request to the HTTPS endpoint, which accepts only that token. Expect the call to succeed.
5. Change the Secret and wait 5 minutes. Expect calls with the new token to succeed and calls with the old token to fail (SC-008).
6. Read the config, its status, and events. The token value must not appear in any of them (SC-007).

### S4: Ordering and mutation (US4, US7)

1. Install a cluster-level mutating webhook that sets `resources.requests.cpu` to `100m`.
2. Create a team mutating config that sets it to `250m`. Create a Pod with no resources. Expect `250m` to be stored (FR-029).
3. Create a team mutating config that matches `namespaces`, then create or update a covered Namespace. Expect the labels returned by the webhook to be stored.
4. Run the guardrail decision set from the spec's independent test with and without team configs present. The decisions must match (SC-004).

### S5: Error text (US5)

1. Point a webhook at a path that returns 404. Expect the error to include `404` and the first 1 KiB of the body.
2. Point it at a path that returns a non-AdmissionReview body. Expect the error to say the response was malformed.
3. Point it at a host that refuses TLS. Expect the TLS error text.
4. Check that each error names the config and webhook, and that the same text appears in the status and in a `WebhookCallFailed` or `WebhookTimeout` event.

### S6: Pause during an outage (US6)

1. Create a config whose webhook times out.
2. Confirm a covered request is blocked.
3. Set `admission.k8s.io/paused-until` to now plus 15 minutes. Confirm the same request now succeeds and that `status.paused` is `true`.
4. Try to set the annotation to now plus 45 minutes. Expect a refusal that states the 30-minute maximum.
5. Wait for expiry. Confirm the webhook is called again without further action (FR-035).
6. Confirm that a cluster-level webhook that rejects the request still rejects it while the pause is in effect (FR-037).

### S7: Visibility (US8)

1. As a user with `view` in a covered namespace, list the namespaced configs there and read one. Expect the status fields.
2. As a user without `view` in the config's namespace, try to read it. Expect a refusal.

## Gate-off check

1. Restart `kube-apiserver` without the gate.
2. Confirm the kinds are not served.
3. Restart with the gate on. Confirm the stored configs are back and are called again (FR-049).

## Tests to run

Unit and integration tests run through the repository's `make` targets. Use the package paths the tasks phase names. Examples:

```
make test WHAT=./staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic GOFLAGS=-v
make test WHAT=./pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration GOFLAGS=-v
make test-integration WHAT=<integration package chosen in tasks>
make verify
```

`make update` must be run after any change to the API types, so generated files stay in step (AGENTS.md).

## Expected outcome

Every scenario above behaves as described. The gate-off, guardrail, and secret-leak checks are the ones that block launch, because the spec's launch conditions depend on them (User Story 7, SC-004, SC-007).
