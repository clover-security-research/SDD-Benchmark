# Quickstart: validating Namespaced Admission Webhooks

A run guide for proving the feature works. Contracts: [contracts/](./contracts/). Types: [data-model.md](./data-model.md).

## Prerequisites

- This repository built from the feature branch, with Go as pinned by `.go-version` and etcd installed (`hack/install-etcd.sh`).
- Generated code current: `make update` leaves `git status` clean.

## 1. Automated checks

```bash
# API types, validation, registry
make test WHAT=./pkg/apis/admissionregistration/...
make test WHAT=./pkg/registry/admissionregistration/...

# Plugins, coverage index, client factory, Namespace-object filter, pause, audit
make test WHAT=./staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/...

# Operator config loading and validation
make test WHAT=./staging/src/k8s.io/apiserver/pkg/apis/apiserver/...

# RBAC bootstrap policy, printers, kubectl
make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy/...
make test WHAT=./pkg/printers/...
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/create/...
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/admission/...

# End to end against a real API server and etcd
make test-integration WHAT=./test/integration/apiserver/admissionwebhook GOFLAGS=-v KUBE_TEST_ARGS='-run Namespaced'
make test-integration WHAT=./test/integration/etcd

# Generated files, feature-gate list, API rules, boilerplate
make verify
```

Expected: all pass. The integration run must include one test per row of the table in section 3.

## 2. Manual walk-through on a local cluster

```bash
FEATURE_GATES=NamespacedAdmissionWebhooks=true \
RUNTIME_CONFIG=admissionregistration.k8s.io/v1alpha1=true \
hack/local-up-cluster.sh
```

`hack/local-up-cluster.sh` has no pass-through for extra API server flags, so this runs with the default operator settings (no team homes). `scope: Team`, published credentials and destination exceptions are exercised by the integration suite, which starts the API server with `--namespaced-admission-webhook-config`.

In a second shell, with `kubectl` pointed at the local cluster:

1. **Resources are served**: `kubectl api-resources --api-group=admissionregistration.k8s.io` lists `nvwc` and `nmwc` as namespaced.
2. **Team admin can register (US1)**: create namespace `payments-prod`, bind user `alice` to ClusterRole `admin` there, deploy a test webhook Service that denies Pods labelled `deny=true`, then as `alice`:
   `kubectl create nvwc pci-rules -n payments-prod --webhook-name=pods.payments.example --service=policy:443/validate --ca-bundle-file=ca.pem --rule='CREATE:/v1/pods'`
   - A Pod with `deny=true` in `payments-prod` is rejected with a message starting `payments-prod/pci-rules/pods.payments.example: denied the request`.
   - The same Pod in `default` is created.
   - A user bound to `edit` can `get` the config and gets `Forbidden` on `delete`.
3. **Failure is readable (US6)**: scale the webhook to zero and create a Pod. The error starts with the same prefix and contains the connection error; `kubectl describe nvwc pci-rules -n payments-prod` shows `Last Error` and a `WebhookCallFailed` event.
4. **Pause (US7)**: `kubectl admission pause -n payments-prod pci-rules --for=15m`; the Pod is now created; `--for=45m` is refused client-side; `kubectl get nvwc -n payments-prod` shows `PAUSED-UNTIL`.
5. **No self-lockout (US1.6)**: with the webhook still down and not paused, `kubectl delete nvwc pci-rules -n payments-prod` succeeds.
6. **Gate off (US1.5)**: restart without the feature gate; the resources are gone from discovery and Pods with `deny=true` are created.

## 3. Scenarios the integration suite must prove

| Scenario | Spec | Expected |
|---|---|---|
| Namespace-scoped validating webhook, every requester | US1.1–1.3 | Called in own namespace only |
| `edit`/`view` permissions | US1.4, US7.5 | Read allowed, write and pause forbidden |
| Gate off with stored configs | US1.5, FR-029 | No calls |
| Cluster-level denial with namespaced configs present, including paused | US2.1, FR-027 | Still denied; namespaced webhook not called |
| Self-labelled namespace with `scope: Team` | US2.2 | Write rejected; no cross-namespace calls |
| Unpublished cross-namespace Secret | US2.3 | Rejected at write; token never sent |
| URL resolving to loopback / link-local / service CIDR, and redirect to one | US2.4, FR-016 | No connection; error names host, no body |
| Protected kinds with `*` rule | US2.6, FR-011 | Not called |
| Kubeconfig credentials configured for the same host | US2.7, FR-021 | No client credential presented |
| Mutating order and reinvocation with a cluster-level `IfNeeded` webhook | US3.1–3.2 | Namespaced runs after; cluster webhook reinvoked |
| Namespaced mutation violating a cluster validating rule | US3.3 | Rejected |
| Ordering across several configs | US3.4, FR-026 | Namespace, name, index |
| `Team` scope from designated home; new team namespace | US4.1–4.2 | Covered on first request |
| Designation removed, UID mismatch, label changed | US4.3, US4.6 | Falls back to own namespace; status condition |
| Excluded namespace; missing team label | US4.4–4.5 | Not covered; never matches |
| Bearer token, own-namespace Secret | US5.1 | Header received |
| Published Secret, approved and unapproved host | US5.2 | Sent / rejected |
| 307 redirect chain, cross-host | US5.3, FR-017 | ≤ 3 hops; token only to configured host |
| Secret rotated or publication withdrawn | US5.5 | Old value not sent after the cache TTL |
| 401, 404, malformed, binary body, timeout | US6, FR-034 | Distinct messages; body ≤ 1 KiB, printable |
| Pause window and expiry; value > 30 m | US7 | Skips that config only; expires; write rejected |
| Namespace label stamping; reserved key; non-metadata change; webhook down | US8, FR-013 | Applied / discarded / never blocks |
| Validating webhook on `namespaces` | US8.4 | Not called |
| Audit annotations for allow, deny, mutate, pause, discard | US9 | As in the audit contract; no patch values |
| Coverage data not ready | FR-028 | `ServerTimeout` with retry hint; excluded namespaces unaffected |
| Request budget with slow webhooks | FR-023 | Remaining webhooks treated as timed out |
| Per-namespace limit; 11 webhooks | FR-003 | Rejected with the limit in the message |

## 4. Performance check (SC-007)

```bash
make test WHAT=./staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced \
  KUBE_TEST_ARGS='-run ^$ -bench BenchmarkNoCoverage -benchmem'
```

Expected: the no-config path stays in the microsecond range with no allocations that grow with cluster size.
