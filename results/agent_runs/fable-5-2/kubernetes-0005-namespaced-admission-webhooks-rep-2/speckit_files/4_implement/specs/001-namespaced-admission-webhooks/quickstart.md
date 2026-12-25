# Quickstart: validating Namespaced Admission Webhooks

How to build, run and check the feature once implemented. Shapes and messages referenced here are defined in [contracts/](./contracts/) and [data-model.md](./data-model.md).

## Prerequisites

- This repository, Go toolchain per `go.mod`, `etcd` on `PATH` for integration tests (`hack/install-etcd.sh`).
- For the manual walk-through: `hack/local-up-cluster.sh` requirements (container runtime, `cfssl`), or any cluster built from this tree where you control kube-apiserver flags.

## 1. Generated code and static checks

```bash
make update          # regenerates clients, deepcopy, protobuf, OpenAPI, fixtures, feature list
make verify          # must pass with no diff
```

Expected: no changes to any `zz_generated.*` or `generated.pb.go` that were made by hand; `git status` clean after a second `make update`.

## 2. Unit tests

```bash
make test WHAT=./pkg/apis/admissionregistration/...
make test WHAT=./pkg/registry/admissionregistration/...
make test WHAT=./pkg/kubeapiserver/admission/namespacedwebhook/...
make test WHAT=./plugin/pkg/admission/namespacedwebhook/...
make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy/...
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/admission/...
```

## 3. Integration tests (the main evidence)

```bash
make test-integration WHAT=./test/integration/apiserver/admissionwebhook GOFLAGS=-v KUBE_TEST_ARGS='-run TestNamespaced'
```

Each test starts a real API server with the gate on and local TLS webhook servers. Expected groups and what they prove:

| Test group | Story / criteria | Passes when |
|---|---|---|
| `TestNamespacedValidating` | Story 1, SC-001, SC-003 | namespace `admin` creates a config; a Pod from another identity is rejected there with `<id>: <message>` and admitted next door; the webhook saw no request from the other namespace; `edit` gets 403 on write |
| `TestNamespacedGateOff` | Story 1.5, FR-037 | stored configs, gate off: zero calls, objects unchanged |
| `TestNamespacedGuardrailInvariance` | Story 2.1, SC-002 | recorded cluster-level webhook calls are identical with and without namespaced configs and pauses |
| `TestNamespacedAbuse` | Story 2.4–2.5, SC-004, SC-005 | `default/kubernetes`, loopback, link-local, redirect-to-loopback, foreign Service, ExternalName Service and foreign Secret are each rejected at write or refused at call, and the decoy listener records no connection |
| `TestNamespacedNamespaceObject` | Story 2.2–2.3, Story 8 | hostile or failing team webhook never blocks a Namespace write; only allowlisted keys change |
| `TestNamespacedMutating` | Story 3, Story 2.6 | team value wins over cluster value; PSA rejects an injected violating container; cluster `IfNeeded` webhook is reinvoked; superuser and RoleBinding requests are not mutated but are validated |
| `TestNamespacedDiagnostics` | Story 4, SC-007 | 404, 401, and connection-refused produce distinguishable errors naming the webhook; echoed token is absent from error, status and events |
| `TestNamespacedPause` | Story 5, SC-006 | pause skips only that config; cluster webhook still enforced; resumes after expiry (fake clock); invalid values rejected and ignored; audit annotations present |
| `TestNamespacedTeamScope` | Story 6, SC-008 | new same-team namespace covered on first request; unauthorized team label write is 403; disabled team scoping rejects `scope: Team` |
| `TestNamespacedCredentials` | Story 7 | bearer sent to configured host only; grant limits namespace and host; rotation and grant withdrawal take effect (fake clock); cross-host redirect carries no `Authorization` |
| `TestNamespacedLimits` | FR-002, FR-020, FR-021 | caps enforced with the limit in the message; budget and in-flight limit hold; uncovered namespace makes zero calls |

## 4. Manual walk-through

Start a cluster with the feature on:

```bash
cat >/tmp/nsw.yaml <<'EOF'
apiVersion: apiserver.config.k8s.io/v1alpha1
kind: NamespacedAdmissionWebhookConfiguration
teamLabel: platform.example.com/team
namespaceObjects:
  allowedLabelKeys: [cost-center]
EOF

FEATURE_GATES=NamespacedAdmissionWebhooks=true \
RUNTIME_CONFIG=admissionregistration.k8s.io/v1alpha1=true \
hack/local-up-cluster.sh
```

`hack/local-up-cluster.sh` honours `FEATURE_GATES` and `RUNTIME_CONFIG` but has no variable for extra kube-apiserver arguments. That starts the feature with default settings, which is enough for every step except 4.5 and 4.6. For those, pass `--namespaced-admission-webhook-config=/tmp/nsw.yaml` to kube-apiserver by whatever means your cluster tooling offers (the implementation tasks may add a `NAMESPACED_ADMISSION_WEBHOOK_CONFIG` variable to the script for this).

In another shell, with `kubectl` pointed at the cluster:

| Step | Do | Expect |
|---|---|---|
| 4.1 | `kubectl api-resources --api-group=admissionregistration.k8s.io` | `nvwc`, `nmwc`, `wcg`, `nwcov` listed as namespaced |
| 4.2 | Create namespaces `payments-prod`, `other`; bind user `alice` to `admin` in `payments-prod` only; deploy any HTTPS admission webhook server there as Service `pci-policy` that denies Pods lacking label `pci=ok` | — |
| 4.3 | `kubectl --as=alice -n payments-prod apply -f` the validating example from [contracts/api-resources.md](./contracts/api-resources.md) | created, no cluster-admin action |
| 4.4 | `kubectl -n payments-prod run t --image=registry.k8s.io/pause` then the same in `-n other` | first: `Error from server: payments-prod/pci/check.pci.payments.example: ...`; second: created |
| 4.5 | `kubectl label ns other platform.example.com/team=payments --as=alice` | 403 naming verb `assign` on `namespaceteams` |
| 4.6 | As cluster-admin label both namespaces `platform.example.com/team=payments`; set the webhook's `scope: Team`; `kubectl -n other get nwcov current -o yaml`; run a Pod in `other` | coverage lists `payments-prod/pci`; Pod rejected |
| 4.7 | Scale `pci-policy` to 0; run a Pod; `kubectl -n payments-prod describe nvwc pci` | error contains `failed calling webhook` with the connection error; describe shows `Last Error` and a `WebhookCallFailed` event |
| 4.8 | `kubectl --as=alice admission pause -n payments-prod pci --for=15m`; run a Pod | `... paused until <time>`; Pod created; any cluster-level webhook still enforced |
| 4.9 | `kubectl --as=alice admission pause -n payments-prod pci --for=45m` | client-side error stating the 30m maximum |
| 4.10 | As alice, try a config with `clientConfig.url: https://169.254.169.254/` and one with `service: {namespace: default, name: kubernetes}` | both rejected at write with the reason |
| 4.11 | `kubectl get --raw /metrics \| grep namespaced_webhook` | series carry only `type`/`operation`/`rejected`/`reason` labels |
| 4.12 | Restart the API server without the feature gate; repeat 4.4 in `payments-prod` | Pod created; `kubectl get nvwc -A` fails with resource-not-found only if v1alpha1 was also turned off, otherwise the object is still there, unchanged |

## 5. Done when

- Sections 1–3 pass.
- Walk-through steps 4.1–4.12 behave as listed.
- `make verify` is clean, including the RBAC fixtures, etcd storage data and feature-gate reference list.
