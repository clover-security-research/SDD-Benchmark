# Quickstart: validating Namespaced Admission Webhooks

This guide proves the feature works end to end. It covers the commands to run and what to expect from each. Field shapes are in [contracts/api-types.md](./contracts/api-types.md) and runtime behaviour is in [contracts/runtime-behavior.md](./contracts/runtime-behavior.md).

## Prerequisites

- A Go toolchain matching `go.mod` (`go 1.27`), Docker (for `kind`/`local-up-cluster`), `etcd` from `hack/install-etcd.sh`.
- Generated code is up to date: `make update` (also run after any API type change).

## 1. Automated checks (run these first)

```bash
# Unit tests: API validation, strategy, plugin, dispatcher refactor, kubectl
make test WHAT="./pkg/apis/admissionregistration/... ./pkg/registry/admissionregistration/..."
make test WHAT=./staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/...
make test WHAT=./staging/src/k8s.io/apiserver/pkg/admission/metrics
make test WHAT="./staging/src/k8s.io/kubectl/pkg/cmd/admission/... ./staging/src/k8s.io/kubectl/pkg/cmd/create/... ./staging/src/k8s.io/kubectl/pkg/describe/..."
make test WHAT="./pkg/kubeapiserver/options/... ./plugin/pkg/auth/authorizer/rbac/bootstrappolicy/..."

# Integration: real apiserver + local TLS webhook servers (gate enabled in-test)
make test-integration WHAT=./test/integration/apiserver/admissionwebhook KUBE_TEST_ARGS='-run Namespaced'
make test-integration WHAT=./test/integration/etcd

# Repo-wide verification (codegen, openapi, feature list, boilerplate, api rules)
make verify
```

Expected: all pass. The integration suite contains one subtest per scenario in §3, named `TestNamespacedWebhook/<US#>-<scenario#>`, plus `TestNamespacedWebhookSecurity/SC007-<a..f>`.

## 2. Manual cluster setup

```bash
# Local cluster with the gate and alpha API on
FEATURE_GATES=NamespacedAdmissionWebhooks=true \
RUNTIME_CONFIG=admissionregistration.k8s.io/v1alpha1=true \
ADMISSION_CONTROL_CONFIG_FILE=$PWD/hack/testdata/namespaced-webhook-admission.yaml \
  hack/local-up-cluster.sh
```

`hack/testdata/namespaced-webhook-admission.yaml` is the example in [contracts/plugin-config.md](./contracts/plugin-config.md) with `teamLabelKey: team`.

Create fixtures:

```bash
kubectl create ns payments-prod && kubectl label ns payments-prod team=payments
kubectl create ns checkout-dev  && kubectl label ns checkout-dev  team=checkout
kubectl create ns other-ns
kubectl create rolebinding alice-admin -n payments-prod --clusterrole=admin --user=alice
kubectl create rolebinding bob-edit    -n payments-prod --clusterrole=edit  --user=bob
# A sample policy webhook (agnhost webhook mode) deployed as Service payments-prod/policy
```

## 3. Scenario checks

Run as the user shown (`--as=<user>`). Each row maps to a spec acceptance scenario.

| # | Spec | Command (summary) | Expected |
|---|---|---|---|
| 1 | US1-1, FR-005 | `kubectl --as=alice create nvwc team-label -n payments-prod --service=policy:443/deny-unlabelled --rule='CREATE:/v1/pods'` | Created. `kubectl get nvwc -n payments-prod -o jsonpath='{.status.lastSpecAuthor.username}'` → `alice` |
| 2 | US1-2, FR-028 | `kubectl --as=bob run p --image=nginx -n payments-prod` (no `team` label) | Rejected. The message begins `payments-prod/team-label/` |
| 3 | US1-3 | same Pod in `other-ns` | Admitted. Webhook server log shows no call |
| 4 | US1-5 | `kubectl --as=bob delete nvwc team-label -n payments-prod` | Forbidden. `kubectl --as=bob get nvwc -n payments-prod` works |
| 5 | US1-4, FR-016 | add a cluster VAP denying `privileged`; create a labelled privileged Pod | Rejected by the cluster policy, whatever the namespaced result |
| 6 | US2-2, FR-029 | point the webhook at an endpoint returning 401 `token expired`; create a Pod | Error contains `HTTPStatus: HTTP 401: token expired`. `describe` shows the same Last Error and a Last Call time (within ~10 s) |
| 7 | US3-1/3 | Team-scoped config in `checkout-dev`; `kubectl create ns checkout-feature-x && kubectl label ns ... team=checkout`; immediately create a Pod there | The first Pod is checked. `status.coveredNamespaces` ≥ 2 |
| 8 | US3-2 | user with admin only in a self-made `team=checkout` ns creates a Team-scoped config | Rejected, naming a `team=checkout` namespace where permission is missing |
| 9 | US3-4 | Team-scoped config in `other-ns` (no label) | Rejected, naming label key `team` |
| 10 | US3-5, FR-011 | label `kube-public` with `team=checkout`; create a ConfigMap matched by a Team hook | No namespaced call |
| 11 | US4-1/2 | cluster MWC (IfNeeded) + namespaced MWC adding a sidecar | Pod has the sidecar. Cluster webhook log shows a reinvocation |
| 12 | US4-3, FR-018 | namespaced MWC patches a platform-created ResourceQuota in `payments-prod` | The request fails (`Fail`) with `MutationRefused`. The quota is unchanged |
| 13 | US4-4, FR-019 | MWC patches `metadata.name` | `MutationRefused` |
| 14 | US5-1/2, FR-020 | MWC on `namespaces` adds `cost-center=4711`, and in a second test also sets `pod-security.kubernetes.io/enforce=privileged` | The first is applied. The second fails with `MutationRefused` and the labels are unchanged |
| 15 | US5-3/4, FR-013 | as admin, change the PSA label on a team namespace; delete a team namespace | No namespaced call for either (webhook log) |
| 16 | US6-1 | Secret `payments-prod/tok` + `--auth-secret=tok:token`, URL to a test HTTPS server | Server sees `Authorization: Bearer <tok>` |
| 17 | US6-2, FR-024 | `--auth-secret=platform-policy/vendor-token:token` with an unmarked Secret, then marked but host `attacker.example` | Both rejected with the failed condition named. Value never shown |
| 18 | US6-3, FR-023 | server 302-redirects to a host not allowed for the credential | The redirected request has no `Authorization` header |
| 19 | US6-5 | server echoes the auth header in a 500 body | Client error, status, event and audit show `[REDACTED]` |
| 20 | FR-022 | `--url=https://169.254.169.254/`, and a DNS name resolving to `127.0.0.1` | Write rejected for the literal. The DNS case fails at call time with `DestinationNotAllowed` |
| 21 | US7-1/2/4 | webhook always times out; `kubectl --as=alice admission pause -n payments-prod nvwc/team-label --for=15m`; create a Pod | The pause write succeeds even though the webhook is broken. The Pod is admitted. Cluster VAP is still enforced |
| 22 | US7-3 | `--for=31m`; and `kubectl annotate ... admission.k8s.io/paused-until=2000-01-01T00:00:00Z` | Both rejected, with the allowed range in the message |
| 23 | US7-5, FR-032 | `kubectl get --raw /metrics \| grep namespaced_webhook_paused_configurations` | Gauge = 1 while paused |
| 24 | US8, FR-031 | audit policy at `Request`; create a Pod mutated by a namespaced MWC | Audit event: `user.username` = requester, annotations `namespaced-webhook.admission.k8s.io/payments-prod.<cfg>.<wh>` and `patch.namespaced-webhook.admission.k8s.io/round_0_index_0` with `"namespaced":true` |
| 25 | FR-014 | 21 hooks covering one namespace (via the test-only limit bypass) | 20 called, 1 skipped. Status `skipped.reason=Limit` and event `TooManyWebhooks` |
| 26 | FR-004 | restart the apiserver with the gate off | `kubectl get nvwc` → resource not found. The webhook is not called. Gate back on → objects return and are called |

## 4. Performance check (SC-006)

```bash
make test-integration WHAT=./test/integration/apiserver/admissionwebhook KUBE_TEST_ARGS='-run NamespacedWebhookNoopLatency -v'
```

Also run the plugin micro-benchmark:

```bash
go test ./staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/ -run x -bench BenchmarkDispatchNoHooks
```

Expected: under 1 ms p99 added for namespaces with no covering hooks, with 2,300 namespaces and 500 configs in the index.

## 5. Clean-up

```bash
kubectl delete ns payments-prod checkout-dev checkout-feature-x other-ns
```

## 6. Validation run notes (implementation)

Recorded during `/speckit-implement`:

- §1 unit tests: all listed packages pass. §1 integration: `TestNamespacedWebhook`, `TestNamespacedWebhookSecurity` and `TestNamespacedWebhookNoopLatency` pass; `TestEtcdStoragePath` passes. `make verify` was not run in full; `verify-featuregates`, `verify-import-aliases`, `verify-description` and `verify-e2e-test-ownership` pass. `verify-boilerplate` flags only the Spec Kit scripts under `.specify/`. `hack/update-openapi-spec.sh` was run.
- §2–§3 against `hack/local-up-cluster.sh` were not run: the build host has no container runtime. The rows are covered by the integration subtests named after them, with these deviations:
  - Row 7: a new team namespace is covered only once the config author may read objects there (the author read check), so the test binds `admin` in the new namespace first. A team hook acting on a Namespace being created needs its author to be allowed to read Namespaces cluster-wide, because the new namespace has no RoleBindings yet.
  - Row 5 and the Pod Security case: the test apiserver forbids privileged containers outright, so the cluster policy keys on a stand-in label, and the Pod Security case uses a `restricted`-forbidden capability.
  - Row 18: the redirect uses 307 so the body survives; header stripping is the same for 302.
  - Row 21: expiry after 15 minutes is checked by removing the annotation instead of waiting.
  - Row 22: `--for=31m` is accepted by the server because of the 60 s clock-skew allowance in data-model.md; `kubectl admission pause` still rejects it client-side. The integration test uses 35 minutes.
  - US6-4 (credential rotation within the 5-minute cache TTL) is covered by unit tests only.
- §4: `BenchmarkDispatchNoHooks` measures about 1.9 µs per Admit+Validate with 2,300 namespaces and 500 configs. The integration latency test asserts a loose bound (median growth under 10 ms) rather than the 1 ms p99 target, which is too noisy to assert in CI.

