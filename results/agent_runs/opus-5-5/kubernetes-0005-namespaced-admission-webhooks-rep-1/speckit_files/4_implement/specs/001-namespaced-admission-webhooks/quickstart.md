# Quickstart: validating Namespaced Admission Webhooks

How to prove the feature works. Field shapes: [contracts/api-types.md](./contracts/api-types.md);
messages/annotations/metrics: [contracts/runtime-observables.md](./contracts/runtime-observables.md);
CLI: [contracts/kubectl.md](./contracts/kubectl.md).

## Prerequisites

- Go toolchain from `.go-version`, etcd via `hack/install-etcd.sh` (integration tests).
- Generated code current: `make update` (after API type changes), `make verify` clean for touched
  verifiers (`hack/verify-codegen.sh`, `hack/verify-openapi-spec.sh`, `hack/verify-api-groups.sh`,
  `hack/verify-featuregates.sh`, `hack/verify-golangci-lint.sh`).

## 1. Unit tests

```bash
make test WHAT="./staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/... \
  ./staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/errors \
  ./staging/src/k8s.io/apiserver/pkg/util/webhook \
  ./pkg/apis/admissionregistration/... \
  ./pkg/registry/admissionregistration/namespacedvalidatingwebhookconfiguration/... \
  ./pkg/registry/admissionregistration/namespacedmutatingwebhookconfiguration/... \
  ./plugin/pkg/auth/authorizer/rbac/bootstrappolicy \
  ./staging/src/k8s.io/kubectl/pkg/cmd/admission/... \
  ./staging/src/k8s.io/kubectl/pkg/cmd/create"
```

Expected: pass. Key cases: coverage index (namespace/team/old∪new labels/excluded/demotion), cap
ordering and skip, pause parsing window, error formatting and 1 KiB truncation, redirect and
destination guard, Namespace patch guard, strategy authz (team grant, Secret `get`, same-team
Service), `recordedTeam` immutability via status, bootstrap-policy fixtures
(`plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/*.yaml` regenerated with `UPDATE_BOOTSTRAP_POLICY_FIXTURE_DATA=true`).

## 2. Integration tests

```bash
make test-integration WHAT=./test/integration/apiserver/admissionwebhook/namespaced \
  KUBE_TEST_ARGS="-run ."
make test-integration WHAT=./test/integration/etcd KUBE_TEST_ARGS="-run TestEtcdStoragePath"
```

Scenario → expected outcome (each is one test case using the in-process API server with
`NamespacedAdmissionWebhooks=true`, `--runtime-config=admissionregistration.k8s.io/v1alpha1=true`,
and the `webhook/testing` HTTPS server):

| # | Scenario (spec ref) | Expected |
|---|---|---|
| 1 | `admin`-only user creates nvwc in `payments-prod`; webhook rejects label `bad=true` (US1) | create OK; Pod with label in `payments-prod` → 400 with message prefix `payments-prod/<config>/<webhook>:`; same Pod in `identity-prod` admitted and test server records 0 requests for it |
| 2 | `system:masters` client creates matching Pod (US1-4) | webhook called |
| 3 | Cluster VWC rejects, namespaced allows (US1-5) | rejected |
| 4 | Team-scope config without grant (US2-3) | 403 naming `webhookteams` and team |
| 5 | Grant `register webhookteams/checkout`; create team config; create ns `team=checkout` then Pod (US2, SC-005) | first request in new namespace hits webhook (loop 20×, 100% hit) |
| 6 | Relabel ns `checkout`→`billing` (US2-4, FR-011) | the relabel UPDATE is sent to both teams' webhooks; afterwards only `billing` webhooks |
| 7 | Webhook endpoint hangs; `kubectl admission pause --for=15m` (US3, SC-004) | apply fails after timeout; after pause, apply succeeds ≤10 s; cluster VWC still rejects its case; pause of 31m rejected; past time rejected; after expiry (use 2 s fake-clock injection in test) calls resume |
| 8 | Failures: reject msg / 401 `token expired` / closed port / untrusted cert / 302 (US4, FR-017) | messages per runtime contract; status `lastError` has class + status, no body; events after 3 failures |
| 9 | Cluster MWC adds `a=platform`, namespaced MWC adds container, cluster VWC inspects (US5) | stored Pod has both; cluster VWC saw the container; `IfNeeded` cluster MWC reinvoked once |
| 10 | Namespace MWC patches `cost-center`, `pod-security.kubernetes.io/enforce`, `team` (US6) | only `cost-center` allowed; others → `PatchForbidden` under failurePolicy |
| 11 | `authSecretRef` own ns / granted other ns / ungranted `kube-system` (US7) | header present; write OK; 403 naming Secret; token value absent from status, events, error text, `/metrics`, audit log (grep test) |
| 12 | 3 configs × 10 webhooks match one request (FR-033) | third config skipped, warning header present, status condition `SkippedByRequestLimit` |
| 13 | Writes to nvwc/nmwc/VWC/MWC with a namespaced webhook matching `*` (Edge) | webhook not called |
| 14 | Namespace DELETE with matching Team webhook `Fail` + dead endpoint | delete proceeds |
| 15 | Gate off after configs stored (FR-031) | configs readable/editable; no calls |
| 16 | `url: https://127.0.0.1/…`, hostname resolving to 169.254.169.254 (FR-005) | write rejected; call-time `DestinationDenied` |

## 3. Latency check (SC-007)

```bash
go test ./staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/... \
  -run '^$' -bench 'BenchmarkNoConfigs' -benchmem
```
Expected: per-request overhead in the no-config path in the low microseconds, 0 allocations.

## 4. Manual end-to-end (kind / local-up)

```bash
FEATURE_GATES=NamespacedAdmissionWebhooks=true \
RUNTIME_CONFIG=admissionregistration.k8s.io/v1alpha1=true hack/local-up-cluster.sh
kubectl create ns payments-prod
kubectl create nvwc deny-bad -n payments-prod --webhook-name=deny.payments.example.com \
  --service=payments-prod/policy:443/validate --rule=CREATE,UPDATE:pods,deployments.apps
kubectl get nvwc -n payments-prod
kubectl admission pause -n payments-prod deny-bad --for=15m
kubectl describe nvwc -n payments-prod deny-bad      # shows paused-until, coverage, last error
```

## 5. e2e (alpha, serial-safe)

```bash
make WHAT=test/e2e/e2e.test
_output/bin/e2e.test --ginkgo.focus='\[Feature:NamespacedAdmissionWebhooks\]'
```
Covers scenarios 1, 5, 7 and 11 against a real cluster with the gate enabled.

## Results and deviations recorded during implementation (2026-12-13)

- §1 Unit tests: all listed packages pass (plus `pkg/printers/internalversion`, `pkg/kubeapiserver/...`,
  `pkg/api/testing`, `staging/src/k8s.io/kubectl/pkg/describe`). `golangci-lint` via
  `hack/verify-golangci-lint.sh <packages>` reports 0 issues on the new and changed packages.
- §2 Integration tests: `test/integration/apiserver/admissionwebhook/namespaced` passes all ten tests,
  covering scenarios 1–16. Deviations:
  - Scenario 7: pause expiry is not tested in the integration test, because an in-process API server
    has no injectable clock. The index unit tests (`TestResolvePaused`) cover it with a fake clock.
  - Scenario 15: the `FeatureDisabled` condition is written once at API server start, for the
    configurations that exist at that point. The integration test checks only "readable/writable,
    never called".
  - Scenario 16: only the write-time rejection is integration-tested. The call-time case (hostname
    resolving to 169.254.169.254) needs control of DNS. `TestRestrictedTransport` in
    `k8s.io/apiserver/pkg/util/webhook` covers it with a fake resolver.
  - The webhook test server listens on loopback, and the destination policy always denies loopback.
    The tests therefore set the test-only `config.AllowedDestinationsForTesting` (127.0.0.0/8). This is
    not reachable from any flag.
  - No kube-controller-manager runs, so RBAC aggregation into `admin` does not happen. The harness
    binds the `system:aggregate-to-{admin,edit,view}` roles directly.
  - `TestEtcdStoragePath` originally failed its goroutine-leak check: the per-plugin event
    broadcasters were never shut down. Fixed in `status.NewEventRecorder`.
- §3 Latency: `BenchmarkNoConfigs` measures about 93 ns/op with 0 B/op and 0 allocs/op, and asserts 0
  allocations with `testing.AllocsPerRun`.
- §4 Manual end-to-end and §5 e2e: not run. This environment has no cluster, kind or container
  runtime. The e2e suite (`test/e2e/apimachinery/namespaced_webhook.go`) compiles and passes `go vet`.
- Tooling: integration tests need etcd from `hack/install-etcd.sh`. In this environment
  `hack/update-openapi-spec.sh` also needed `ss`/`netstat` and `openssl`; with those unavailable, a
  pre-generated `SERVICE_ACCOUNT_KEY` and an `ss` shim were used.
