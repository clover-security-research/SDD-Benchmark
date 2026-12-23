# Quickstart: Namespaced Admission Webhooks

This guide defines implementation-time validation scenarios for the alpha feature. It assumes a Kubernetes checkout with the feature implemented, a locally built kube-apiserver/kubectl, and a disposable cluster. Use a test cluster only; the feature can reject workload admissions when a configured endpoint fails with `failurePolicy: Fail`.

## Prerequisites

1. Build kube-apiserver and kubectl from the same checkout.
2. Start a disposable cluster with `NamespacedAdmissionWebhooks=true` on every kube-apiserver instance and configure any non-default team label key or excluded namespaces under the feature's apiserver options.
3. Create two test namespaces with a platform-authorized shared team label and a third namespace with another team label. Keep one endpoint available to return controlled AdmissionReview responses.
4. Use a principal that can create namespaced webhook configurations in its namespace, and a separate automated principal for the identity-matching scenario.

## API and coverage validation

Create a namespace-scoped validating configuration and a team-scoped validating configuration using the resource schema in [the API contract](contracts/admissionregistration-v1alpha1.md). Include a rule for a test resource and an HTTPS endpoint.

```sh
kubectl create -f namespace-webhook.yaml
kubectl create -f team-webhook.yaml
kubectl get namespacedvalidatingwebhookconfigurations -n team-a -o yaml
kubectl describe namespacedvalidatingwebhookconfiguration team-guard -n team-a
```

Expected outcomes:

- A request in the owning namespace reaches the namespace-scoped endpoint; the same request in another namespace does not.
- A request in either authorized team namespace reaches the team endpoint, including in a namespace created after the configuration.
- A request in the other-team or excluded namespace does not reach the team endpoint.
- A user request and an automated identity request with the same attributes match identically.
- An unsupported `namespaceSelector`, more than 10 webhooks, or a configuration beyond the namespace limit is rejected with a field-specific explanation.

## Ordering and safeguard validation

Configure a cluster mutating webhook/policy and a namespaced mutating webhook that observe or change distinct fields, plus a cluster validating policy that rejects a known value.

Expected outcomes:

- Namespaced mutators observe the cluster-mutated object and run after existing cluster mutators.
- Requested mutating webhook reinvocation follows the standard reinvocation context across both webhook sets.
- A platform rejection remains a rejection even when the namespaced webhook allows or mutates.
- Cluster and team validators observe the final mutated object, and no privileged identity bypasses either set.

## Endpoint, credential, and failure validation

Exercise an in-cluster Service, a hosted HTTPS endpoint with system roots, and an endpoint with configured CA material. Test a same-authority redirect and a cross-authority HTTPS redirect, then test missing credentials, missing Secret keys, HTTP errors, malformed AdmissionReview responses, TLS errors, connection errors, and timeouts.

Expected outcomes:

- Calls include the standard AdmissionReview request fields, including old object and dry-run state where applicable.
- The bearer value is available only to the original configured authority; cross-authority redirects do not receive it. Redirects are limited to three and cannot downgrade to HTTP.
- `Fail` rejects on an applicable call failure; `Ignore` follows the standard ignore behavior. User-facing error details are actionable and HTTP body detail is capped at 1 KiB.
- Configuration output, status, events, errors, and audit annotations never contain the credential value.

## Pause and observability validation

Pause the team configuration for five minutes, issue a covered request, then repeat after expiry. Also try a past timestamp, malformed value, and a duration over 30 minutes.

```sh
kubectl admission pause namespacedvalidatingwebhookconfiguration team-guard --duration=5m -n team-a
kubectl get namespacedvalidatingwebhookconfiguration team-guard -n team-a -o yaml
```

Expected outcomes:

- During the pause, no namespaced webhook calls affecting covered requests occur; cluster safeguards still run.
- Invalid expiry values are rejected with an actionable explanation. After expiry, calls resume without manual cleanup.
- Status reports the covered namespace count, last call time, and most recent sanitized failure. Repeated failures/timeouts produce aggregated events.
- Audit records retain the requester as the audit user and identify namespace, configuration, webhook, decision, and mutation occurrence without mutation payloads.

## Feature gate and latency validation

Restart a test apiserver with the gate disabled after creating configurations. Verify the objects are retained and no namespaced calls occur. Re-enable the gate and verify evaluation resumes. Benchmark admission in a namespace with no applicable namespaced webhook and compare against the same request with the feature enabled but no matching configuration; target p99 added latency is below 1 ms.

## Repository test commands

Run focused tests after implementation; these targets identify the expected validation areas and should be adjusted to the final package split:

```sh
make test WHAT=./pkg/apis/admissionregistration/...
make test WHAT=./pkg/registry/admissionregistration/...
make test WHAT=./staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/...
make test WHAT=./pkg/kubeapiserver/options/...
make test WHAT=./pkg/kubeapiserver/admission/...
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/admission/...
```

Use repository integration tests for the end-to-end scenarios above, then run generated-code and API verification required by Kubernetes contribution workflows. This planning step does not run tests.
