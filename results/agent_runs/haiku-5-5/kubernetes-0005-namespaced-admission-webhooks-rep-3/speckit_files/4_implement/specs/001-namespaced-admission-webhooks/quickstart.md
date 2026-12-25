# Quickstart: Namespaced Admission Webhooks

**Plan**: [plan.md](./plan.md) | **Contracts**: [api.md](./contracts/api.md), [runtime.md](./contracts/runtime.md)

A validation guide. Each scenario names the spec acceptance it checks. Implementation details are in `tasks.md` (created later), not here.

## Prerequisites

- A Linux checkout of this repository, with a working Go toolchain for the version in `go.mod`.
- Ability to run the integration tests (`make test-integration`), which start a local kube-apiserver.
- `kubectl` built from this tree, or the one that comes with the integration test environment.
- For manual runs: a local cluster started with the feature gate enabled on the kube-apiserver (`--feature-gates=NamespacedAdmissionWebhooks=true`).

## 1. Build and unit tests

```sh
make test WHAT=./staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/... GOFLAGS=-v
make test WHAT=./pkg/apis/admissionregistration/validation GOFLAGS=-v
make test WHAT=./pkg/registry/admissionregistration/... GOFLAGS=-v
make test WHAT=./pkg/kubeapiserver/options GOFLAGS=-v
make test WHAT=./staging/src/k8s.io/apiserver/pkg/util/webhook GOFLAGS=-v
```

Expected: all pass. The plugin-ordering test in `pkg/kubeapiserver/options` asserts the namespaced plugins sit right after their cluster-level counterparts and are off by default.

## 2. Generated code is current

```sh
make update
git status --short
```

Expected: no diff after `make update` beyond the files the change intends to touch (see plan Project Structure). If `make update` changes unrelated files, stop and investigate.

```sh
make verify
```

Expected: passes. Run this before handing off.

## 3. Feature gate off (no behaviour change, FR-032)

Start the apiserver without the gate. Expect:

- `kubectl api-resources --api-group=admissionregistration.k8s.io` does not list the namespaced kinds.
- Requests for `namespacedvalidatingwebhookconfigurations` return "not found" from the API server.

## 4. Coverage across namespaces (User Story 1, SC-001)

```sh
kubectl create namespace payments-prod
kubectl label namespace payments-prod team=payments
kubectl create namespace payments-staging
kubectl label namespace payments-staging team=payments
kubectl -n payments-prod apply -f - <<'EOF'
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: NamespacedValidatingWebhookConfiguration
metadata:
  name: payments-guardrails
webhooks:
- name: pods
  scope: Team
  clientConfig:
    service: {namespace: payments-prod, name: policy, path: /admit, port: 8443}
  rules:
  - {apiGroups: [""], apiVersions: ["v1"], operations: ["CREATE"], resources: ["pods"]}
  admissionReviewVersions: ["v1"]
  sideEffects: None
EOF
```

Then create a new namespace with `team=payments` and a non-compliant Pod in it. Expect: the Pod is rejected with the prefix `payments-prod/payments-guardrails/pods`, with no edit to the configuration.

Negative check (User Story 1 scenario 3): with `scope: Namespace`, a Pod in `payments-staging` is not sent to the webhook. Confirm with the webhook's request log (the integration test asserts zero requests).

## 5. Developer-facing errors (User Story 2, SC-004)

Point the webhook at three endpoints in turn, and apply a matching Pod each time:

| Endpoint behaviour | Expected error contains |
|---|---|
| Returns `allowed: false` with message `image must come from registry.payments.example` | `payments-prod/payments-guardrails/pods: image must come from registry.payments.example` |
| Returns HTTP 401 with body `token expired` | `HTTP 401` and `token expired` |
| Unreachable port | `dial` and the connection error |

Then read the configuration status:

```sh
kubectl -n payments-prod get nvwc payments-guardrails -o jsonpath='{.status}'
```

Expected: `lastCallTime` set, `lastError` equal to the most recent error text, `coveredNamespaces` equal to the number of namespaces labelled `team=payments`.

## 6. Platform guardrails unaffected (User Story 3, SC-002, SC-010)

1. Add a cluster-level `ValidatingWebhookConfiguration` that rejects Pods without a `cost-center` label.
2. Add a namespaced webhook that allows everything, with scope `Team`.
3. Apply a Pod without `cost-center` in a team namespace.

Expected: still rejected, by the cluster-level webhook. Repeat with Pod Security `restricted` on the namespace and a team mutating webhook that adds a privileged setting: Pod Security still rejects.

Regression: run the admission suite with the gate on and no namespaced configurations, then compare decisions to a run with the gate off. Expect no differences.

```sh
make test-integration WHAT=./test/integration/apiserver/admissionwebhook GOFLAGS=-v
```

## 7. Mutation order and reinvocation (User Story 4, FR-018, FR-019)

Platform mutating policy sets `cost-center=platform`; team mutating webhook (scope `Team`, `reinvocationPolicy: IfNeeded`) sets `cost-center=payments`. Create a Pod in a team namespace.

Expected: stored Pod has `cost-center=payments`. Then a later platform mutation changes the Pod; expect the team webhook to be called again.

## 8. Credential (User Story 5, SC-008)

```sh
kubectl -n platform-policy create secret generic vendor-token --from-literal=token=s3cr3t
kubectl -n platform-policy annotate secret vendor-token admissionregistration.k8s.io/shared-with-namespaces=payments-prod,payments-staging
```

Create a team webhook (in `payments-prod`) with `url: https://policy.vendor.example/v1/admit` and `credentialRef: {namespace: platform-policy, name: vendor-token, key: token}`. Expect:

- The configuration writes successfully.
- The webhook receives `Authorization: Bearer s3cr3t`.
- `s3cr3t` appears in no object readable by the team admin: the configuration, its status, events, errors and audit records. Check with `kubectl get ... -o yaml`, `kubectl describe`, and `kubectl get events`.

Negative checks:

- A reference to a Secret in `platform-policy` that is not shared with `payments-prod` is rejected with the generic message (`missing, or not shared`).
- A reference to a Secret that does not exist gets the same generic message, so the two cannot be told apart.
- A reference to a key that is absent from an accessible Secret names the key, not the value.

## 9. Redirects (User Story 5 scenario 3, FR-016)

Run a test HTTPS endpoint that redirects:

- Once to another path on the same host: expect success.
- Four times in a chain: expect `redirect limit of 3 exceeded`.
- To a different host, with a credential attached: expect the message telling the team to configure the regional endpoint directly.
- To an `http://` URL: expect failure.

These are covered by unit tests in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/`, and the integration test checks the same cases end to end.

## 10. Pause (User Story 6, FR-021 to FR-023, SC-005)

```sh
kubectl -n payments-prod annotate nvwc payments-guardrails \
  admissionregistration.k8s.io/paused-until="$(date -u -d '+15 minutes' +%Y-%m-%dT%H:%M:%SZ)"
```

With the webhook timing out, expect the matching Pod to be admitted while the pause is active, with cluster-level webhooks still running.

Then check:

- A pause 31 minutes ahead is rejected with the maximum allowed time.
- A pause in the past is rejected.
- A value that is not RFC 3339 is rejected with the parse error.
- `kubectl annotate ... admissionregistration.k8s.io/paused-until-` clears the pause and calls resume immediately.
- The `apiserver_admission_namespaced_webhook_paused` gauge is 1 during the pause and 0 after.

## 11. Audit (User Story 7, FR-037)

With audit logging enabled at the request level, create and change a configuration, then make a few calls. Expect:

- The configuration write is recorded with the team admin as the requester.
- Each call that reaches a webhook has one annotation `namespacedwebhook.admission.k8s.io/payments-prod.payments-guardrails.pods` with `allowed=` and `mutated=` set.
- No annotation contains patch content or the credential value.

## 12. Latency (SC-003)

Measure admission latency for requests in a namespace with no covering configuration, with the gate on, compared with the gate off. Expect p99 difference under 1 ms. Also check the series count of `apiserver_admission_namespaced_webhook_*` after covering 40 namespaces (SC-001).

## 13. Limits and validation (FR-003, FR-004)

| Attempt | Expected rejection |
|---|---|
| Eleventh configuration in one namespace | Limit of 10, current count 10 |
| Eleventh webhook in one configuration | Limit of 10 webhooks |
| `timeoutSeconds: 0` or `31` | Must be between 1 and 30 |
| `scope: Cluster` | Unsupported scope, must be Namespace or Team |
| Both `url` and `service` | Exactly one of url or service is required |
| `namespaceSelector` field | Unknown field |

## Cleanup

```sh
kubectl delete nvwc --all -A
kubectl delete nmwc --all -A
kubectl delete secret -n platform-policy vendor-token
```
