# Quickstart: validating Namespaced Admission Webhooks

Proves the feature end to end. Formats are in [contracts/](./contracts/), rules in [data-model.md](./data-model.md).

## Prerequisites

- `DefaultKubeBinaryVersion` is 1.39 or later ([research R18](./research.md)); otherwise the gate cannot be set.
- Go, etcd (`hack/install-etcd.sh`), and for the manual run Docker or containerd.

## Automated

```bash
make test WHAT="./plugin/pkg/admission/namespacedwebhook/... ./pkg/registry/admissionregistration/... ./pkg/apis/admissionregistration/..." GOFLAGS=-race
make test WHAT="./staging/src/k8s.io/apiserver/pkg/admission/... ./staging/src/k8s.io/kubectl/pkg/cmd/admission/..."
make test-integration WHAT=./test/integration/apiserver/namespacedwebhook
make test-integration WHAT=./test/integration/apiserver/admissionwebhook   # unchanged cluster-level behaviour
go test ./plugin/pkg/admission/namespacedwebhook -run=^$ -bench=NoHooks -benchmem
make verify
```

Expected: all pass; the benchmark is far below 1 ms per operation (SC-008).

## Manual cluster

```bash
FEATURE_GATES=NamespacedAdmissionWebhooks=true \
RUNTIME_CONFIG=admissionregistration.k8s.io/v1alpha1=true \
hack/local-up-cluster.sh
```

Deploy a webhook server from `registry.k8s.io/e2e-test-images/agnhost` (`webhook` command) as Service `policy` in `payments-prod`, with a certificate for `policy.payments-prod.svc`. Bind user `alice` to `admin` in `payments-prod` only.

| # | Do | Expect | Covers |
|---|---|---|---|
| 1 | As `alice`, create a `scope: Namespace` validating config; then create a violating Pod there and in `default` | refused in `payments-prod` with the three-part prefix; accepted in `default` | Story 1 |
| 2 | Repeat the violating Pod as cluster-admin | refused | FR-009 |
| 3 | As an `edit` user, create a config | 403 | FR-003 |
| 4 | Point the config at a wrong path, wrong CA, closed port, slow endpoint | four distinguishable errors; `describe` shows category and no body | Story 2 |
| 5 | As `alice`, create a `scope: Team` config without the grant | refused, naming `cover webhookteams/payments` | Story 3 |
| 6 | Apply the grant, retry, then create a new `team=payments` namespace and a violating Pod | first request is refused | FR-006 |
| 7 | Relabel the home namespace, then pause as cluster-admin | coverage of both teams stays off; `authorizedTeam` unchanged | FR-008, R5 |
| 8 | Mutating config that adds a sidecar, plus a RoleBinding created by cluster-admin | sidecar present with LimitRange defaults; RoleBinding untouched; audit shows paths | Story 4 |
| 9 | Reference a Secret elsewhere with no declaration, and one that does not exist | identical refusals | FR-024 |
| 10 | Declare consumer and prefix; have the endpoint redirect to another host | token never reaches the second host | Story 5 |
| 11 | URLs for `169.254.169.254`, the API server address, and an `ExternalName` Service to it | refused, nothing sent | FR-013, FR-014 |
| 12 | With a timing-out config, `kubectl admission pause ... --for=15m`, then deploy a compliant Pod and a Pod Security violation | first succeeds, second is refused | Story 6 |
| 13 | Webhook on Namespace returns a Pod Security label change, then a denial | update succeeds unmodified both times, with warnings | Story 7 |
| 14 | Restart with the gate off, then on | no effect while off; configs intact after | FR-035 |

For audit checks use a `Metadata`-level policy and look for `namespaced-webhook.admission.k8s.io/`.
