# Quickstart: Validate Namespaced Admission Webhooks

**Feature**: `001-namespaced-admission-webhooks` | **Audience**: anyone checking the feature end to end

This guide runs the feature's validation scenarios. The expected results come from [spec.md](./spec.md) and the contracts in [contracts/](./contracts/). It does not repeat their details.

## Prerequisites

- A checkout of this repository on the feature branch, with a Go toolchain matching `go.mod` (1.27.0).
- `etcd` available to the integration tests (the repository's `hack/` scripts install or locate it).
- Docker or another container runtime is not needed for unit or integration tests.

## 1. Verify the tree

```sh
make verify
```

Expected: all checks pass. This includes the generated-file, boilerplate, import and API rule checks listed in `AGENTS.md`.

## 2. Unit tests

```sh
make test WHAT=./staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/namespaced/... GOFLAGS=-v
make test WHAT=./staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/mutating/... GOFLAGS=-v
make test WHAT=./staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/validating/... GOFLAGS=-v
make test WHAT=./pkg/apis/admissionregistration/... GOFLAGS=-v
make test WHAT=./pkg/registry/admissionregistration/... GOFLAGS=-v
```

Expected: pass. The tests cover coverage rules (R-1, R-3), redirect policy (R-6), credential handling and redaction (R-5, FR-017), the pause bound (R-7), and validation messages ([contracts/api.md](./contracts/api.md#validation-errors)).

## 3. Integration tests

```sh
make test-integration WHAT=./test/integration/apiserver/admissionwebhook GOFLAGS=-v
```

Expected: pass. The namespaced tests exercise each user story:

| Story | Test file | Spec scenarios |
|---|---|---|
| US1 team coverage | `namespaced_coverage_test.go` | Acceptance 1 to 4; SC-001, SC-006 |
| US2 developer errors | `namespaced_failure_test.go` | Acceptance 1 to 4; SC-003 |
| US3 ordering | `namespaced_ordering_test.go` | Acceptance 1 to 2; SC-007 |
| US4 shared credential | `namespaced_credential_test.go` | Acceptance 1 to 5; SC-005 |
| US5 pause | `namespaced_pause_test.go` | Acceptance 1 to 4; SC-004 |
| US6 audit | `namespaced_audit_test.go` | Acceptance 1 to 2 |
| Gate | `namespaced_gate_test.go` | FR-040, FR-041 |

## 4. Run a local cluster with the gate on

```sh
FEATURE_GATES=NamespacedAdmissionWebhooks=true hack/local-up-cluster.sh
```

Confirm the kinds are served:

```sh
kubectl api-resources --api-group=admissionregistration.k8s.io | grep -i namespaced
```

Expected: `namespacedvalidatingwebhookconfigurations` (`nvwc`) and `namespacedmutatingwebhookconfigurations` (`nmwc`) are listed.

## 5. Scenario walk-through

Create two namespaces that share a team label and one that does not. Use a webhook endpoint you control (any HTTPS server you run) for the team webhook.

```sh
kubectl create namespace payments-prod
kubectl label namespace payments-prod team=payments
kubectl create namespace payments-staging
kubectl label namespace payments-staging team=payments
kubectl create namespace search
kubectl label namespace search team=search
```

Create a team-scoped validating configuration in `payments-prod` (fields as in [contracts/api.md](./contracts/api.md#object-shape)). Then check each claim:

| Step | Command or action | Expected |
|---|---|---|
| Coverage | Apply a pod that matches the rules in `payments-staging` | The webhook is called (US1, acceptance 1) |
| Coverage, other team | Apply the same pod in `search` | The webhook is not called (US1, acceptance 3) |
| Coverage, new namespace | Create `payments-dev` with `team=payments`, then apply a matching pod | Called with no change to the configuration (US1, acceptance 2) |
| Denial message | Webhook returns `allowed: false` with a message | Error begins `payments-prod/<configuration>/<webhook>:` followed by the message (FR-025) |
| HTTP failure | Webhook returns HTTP 401 with body `token expired` | Error contains `HTTP 401` and `token expired` (FR-026) |
| Status | `kubectl get nvwc -n payments-prod -o yaml` | `status.coveredNamespaces` counts the team's namespaces; `lastError` matches the developer error (FR-027) |
| Shared credential | Reference a Secret in `platform-shared` without the marker | Creation rejected, error names the Secret and the marker (FR-016) |
| Shared credential, marked | Annotate the Secret `admission.k8s.io/shareable: "true"`, then apply a matching pod | Endpoint receives `Authorization: Bearer <value>`. No team user can read the value (FR-015, FR-017) |
| Pause | Set `admission.k8s.io/paused-until` to 15 minutes ahead on a configuration whose webhook times out | Matching requests are admitted without calling the webhook (FR-030) |
| Pause bound | Set the same annotation to 45 minutes ahead | Rejected, error states the 30-minute maximum (FR-029) |
| Pause, platform | With a cluster-level validating webhook that denies, pause a namespaced configuration | The request is still denied (FR-031) |
| Gate off | Restart with `NamespacedAdmissionWebhooks=false` | Stored configurations remain and are not called (FR-040, FR-041) |

## 6. Confirm the guarantees that matter most

- **Team cannot read a credential value** (SC-005): as a `view` user in `payments-prod`, read the configuration, its status, events, and the coverage view for the namespace. The value must not appear in any of them.
- **Platform guardrails unchanged** (SC-007): run the same denied request with and without a namespaced configuration present. The outcome must match.
- **Namespace deletion cleans up** (R-2): delete `payments-prod`, recreate it, and confirm the configuration is not restored.

## Expected results summary

| Area | Pass condition |
|---|---|
| Build and verify | `make verify` passes |
| Unit | All listed packages pass |
| Integration | `namespaced_*` tests pass, including gate-off and ordering |
| Scenario | Every row in step 5 matches its expected result |
| Guarantees | Step 6 holds |

If a step fails, report the command and the output in full; do not rely on this summary.
