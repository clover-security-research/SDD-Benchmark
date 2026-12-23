# Quickstart: Namespaced Admission Webhooks

This guide describes the validation run after implementation. It uses an API server built with the feature gate enabled and a policy service that allows one request shape and rejects another. See the [API contract](contracts/api.md) and [data model](data-model.md) for fields and limits.

## Prerequisites

- A test Kubernetes cluster using the candidate kube-apiserver build.
- `NamespacedAdmissionWebhook=true` and webhook admission plugin configuration with the default `team` label and default excluded namespaces.
- A reachable test admission service with a TLS certificate trusted by the API server. To validate bearer credentials, create a Secret readable by the API server's privileged resolver but not by the team test user.
- For cross-namespace credential coverage, label the Secret namespace with the same non-empty `team` value as the configuration namespace.
- A namespace administrator identity bound only to a Role/RoleBinding in the test namespace, plus a separate developer identity for admission requests.

## Validate namespace and team scope

1. Label two test namespaces `team=payments` and a third `team=other`.
2. As the namespace administrator, create one `NamespacedValidatingWebhookConfiguration` in the payments namespace using `scope: Namespace`. Make a request matching its rules in the payments namespace, then repeat in the second namespace.
3. Change the configuration to `scope: Team`. Repeat both requests and make the same request in the `team=other` namespace.
4. Create a new namespace labeled `team=payments` and make its first matching request. Also attempt a matching request in `kube-system`.

Expected results: namespace scope matches only its owner namespace; team scope matches both existing and newly labeled payments namespaces; the different team and excluded system namespace do not call the webhook. Use `kubectl get nvwc -n payments` and `kubectl get nvwc --all-namespaces` to verify discovery, status count, and short-name support.

## Validate mutation ordering and platform enforcement

Configure a platform mutating webhook to set a marker and a namespaced mutating webhook to observe that marker and add a second marker. Configure platform validation to reject an invalid final object and team validation to inspect the final object. Submit matching requests as a developer and as a service account.

Expected results: team mutation sees the platform marker and runs after platform mutation; validators see the final object; platform rejection remains effective for both identities. Repeat a mutation case that requires reinvocation and verify the mutating webhook's configured reinvocation policy is honored.

## Validate credential handling, failure behavior, and pause

1. Configure an HTTPS webhook with `credentialSecretRef`, then make a matching request.
2. Configure the test endpoint to return an admission rejection, an HTTP error with a response body larger than 1 KiB, and a TLS/connection failure in separate runs. Exercise both `Fail` and `Ignore` policies.
3. Redirect an HTTPS request through three allowed destinations, then test a cross-origin redirect while using a bearer credential.
4. Pause a configuration for 10 minutes using a future RFC 3339 timestamp, then make a matching request. Try a pause longer than 30 minutes and a timestamp in the past.

Expected results: the endpoint receives the bearer credential and standard AdmissionReview request context; the credential value is absent from API output, status, events, errors, and audit annotations. A cross-namespace Secret in the same team label is usable without granting the team user Secret read permission; a mismatched or missing team label is rejected. Up to three redirects are followed, but a bearer credential is not forwarded across an origin change. Rejection/failure errors identify the configuration and webhook, and response details are truncated to 1 KiB. `Ignore` allows while reporting the latest error. During a valid pause, calls are skipped and resume automatically on expiry; invalid pause times are rejected.

## Validate authorization, limits, status, and audit

- Verify a namespace administrator can manage configurations in their namespace and cannot manage them in another namespace. Verify a view-only user can inspect objects and status.
- Attempt an 11th webhook definition in one configuration and an 11th configuration object across both kinds in one namespace. Repeat concurrent creates through separate API-server instances.
- Cause repeated failures, inspect `status.coveredNamespaceCount`, `status.lastCallTime`, `status.latestError`, and warning Events, then recover the endpoint.
- Inspect API audit records for the request identity, each webhook outcome, and mutation outcome. Confirm audit output contains no mutation patch contents.
- Disable the feature gate, confirm stored configurations remain, and confirm they are not dispatched. Re-enable it and confirm they are active again.
- Benchmark admission latency for requests with no applicable namespaced webhook while the gate is disabled, with the gate enabled and no configurations, and with unrelated configurations present. Compare p99 added latency with the less-than-1-ms target.

Expected results: unauthorized writes are denied, reads follow RBAC, each cap is enforced including concurrent creates, status and events reflect failures and recovery, audit records preserve identity without patches, and feature disablement suppresses calls without deleting configuration. The no-match latency measurement remains below 1 ms p99.

## Repository validation commands

Run from the repository root after implementation:

```sh
make test WHAT=./pkg/apis/admissionregistration/validation
make test WHAT=./pkg/registry/admissionregistration/...
make test-integration WHAT=./test/integration/apiserver/admissionwebhook
```

Expected result: unit and integration tests pass, including new API validation, REST/RBAC/status, scope and label changes, plugin ordering, credentials, pause, audit, failure-policy, limit concurrency, and no-match latency coverage.
