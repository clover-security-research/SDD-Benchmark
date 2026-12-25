# Quickstart: validating Namespaced Admission Webhooks

Contracts: `contracts/api-v1alpha1.md`, `contracts/runtime-behavior.md`. Entities: `data-model.md`.

## Prerequisites

- Built tree: `make WHAT="cmd/kube-apiserver cmd/kubectl"`.
- Local cluster: `FEATURE_GATES=NamespacedAdmissionWebhooks=true RUNTIME_CONFIG=admissionregistration.k8s.io/v1alpha1=true hack/local-up-cluster.sh`.
- A test webhook server (the integration harness has one in `staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/testing`). For manual runs, any HTTPS service that answers `AdmissionReview` v1.

## Automated checks

```bash
make test WHAT=./staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/... GOFLAGS=-v
make test WHAT=./pkg/apis/admissionregistration/... 
make test WHAT=./pkg/registry/admissionregistration/...
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/admission/...
make test-integration WHAT=./test/integration/apiserver/admissionwebhook GOFLAGS="-run Namespaced -v"
make verify   # codegen, boilerplate, API docs, vendor, feature gate list
```

## Manual scenarios

| # | Steps | Expected (spec ref) |
|---|---|---|
| 1 | As a user bound to `admin` in `payments` only: `kubectl create nvwc reg -n payments --url=https://… --rule=/v1/pods:CREATE`. Create a violating Pod as user, as a ServiceAccount and via a controller. | All rejected, message prefixed `payments/reg/<webhook>`. Same Pod in an uncovered namespace is admitted (US1) |
| 2 | Create a `scope: Team` config in `nordvik` (namespace labelled `team=nordvik`). Create namespace `nordvik-new` with `team=nordvik`, then immediately a matching Pod. | Webhook called on the first request. Relabel the namespace away and it is no longer covered (US2, SC-002) |
| 3 | Team config with namespace not labelled `team=<own name>`. | Covers nothing (FR-008). Status condition `TeamClaimEstablished=False` |
| 4 | Cluster-level and namespaced mutating webhooks set the same field. | Team value wins. `IfNeeded` re-invocation fires after a later mutation (US3) |
| 5 | `bearerTokenSecretRef` to a Secret in `platform` without the share annotation. | Create refused naming who grants it. Add the annotation with matching namespace and destination, retry: succeeds, webhook receives `Authorization: Bearer …`. `kubectl get -o yaml` shows no value (US4) |
| 6 | Webhook responds 302 to another host, and to `http://`. | Not followed. Receiver never sees the bearer token (US4.4) |
| 7 | Webhook returns 404, 401, malformed body, and the service is down. | Each message distinguishable. `kubectl get nvwc -o yaml` status shows `lastError`, with no token (US5) |
| 8 | Make the webhook time out, then `kubectl admission pause -n payments reg --for=30m`. Try `--for=31m`. | Deploys pass at once. 31m is refused. Cluster webhooks, VAP and PSA still enforce (US6, SC-004) |
| 9 | Team mutating webhook patches `pod-security.kubernetes.io/enforce` on a Namespace. | Rejected naming the label and webhook (US7) |
| 10 | Disable the gate and restart. | No calls. `etcd` objects remain. Re-enable restores (Edge Cases) |

## Performance check (SC-008)

`go test -bench NamespacedDispatchNoConfigs ./staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/generic/` — added overhead with an empty index must be far below 1 ms (target: one atomic load).
