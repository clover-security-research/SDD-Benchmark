# Quickstart: validating Namespaced Admission Webhooks

How to prove the feature works once implemented. Contracts: [api-types](./contracts/api-types.md), [operator-config](./contracts/operator-config.md), [secret-publication](./contracts/secret-publication.md), [observability](./contracts/observability.md), [kubectl](./contracts/kubectl.md). Model: [data-model.md](./data-model.md).

## Prerequisites

- A working Kubernetes build environment for this repository (Go toolchain per `go.mod`, etcd via `hack/install-etcd.sh`).
- After any API type change: `make update`, then `make verify` for the affected checks. Generated files are never edited by hand.

## 1. Automated checks

Run from the repository root.

| What | Command | Proves |
|---|---|---|
| API validation and defaults | `make test WHAT=./pkg/apis/admissionregistration/...` | FR-002–FR-005, FR-035 field rules |
| Registry strategies and write-time checks | `make test WHAT=./pkg/registry/admissionregistration/...` | FR-005–FR-008, FR-011, FR-012, FR-021, FR-027, FR-028 |
| Plugins: coverage, matching, client, credentials, Namespace guard, sanitizing | `make test WHAT=./plugin/pkg/admission/namespacedwebhook/...` | FR-009–FR-042 unit level |
| Operator config loading | `make test WHAT=./pkg/kubeapiserver/...` | FR-045 |
| Default roles | `make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy` | FR-007 (fixture matches) |
| kubectl | `make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/create` and `.../pkg/cmd/admission`, `.../pkg/describe` | FR-043 |
| End-to-end in a real API server | `make test-integration WHAT=./test/integration/apiserver/admissionwebhook KUBE_TEST_ARGS="-run TestNamespaced"` | All user stories |
| Storage and discovery fixtures | `make test-integration WHAT=./test/integration/etcd` and `make test WHAT=./pkg/controlplane/...` | New kinds stored and served correctly |
| Gate and API bookkeeping | `hack/verify-featuregates.sh`, `hack/verify-openapi-spec.sh`, `hack/verify-codegen.sh`, `hack/verify-prerelease-lifecycle-tags.sh` | FR-001, FR-044 |

Expected: all pass. Existing `./test/integration/apiserver/admissionwebhook` tests pass unchanged, which is the regression evidence for FR-034.

### Integration scenarios that must exist

Each maps to an acceptance scenario and is a separate test function named `TestNamespaced…`.

| Scenario | Story |
|---|---|
| Namespace admin creates a config; a denied Pod is rejected with the prefixed message; another namespace is not called; `edit`/`view` are forbidden to write and able to read | 1 |
| Gate off with stored configs: no calls | 1 |
| Cluster-level validating webhook, a validating admission policy and a restricted Pod Security level all still decide the final object with team webhooks present, failing and paused | 2 |
| Unpublished cross-namespace Secret rejected at write; nothing sent | 2, 5 |
| Service in a namespace the writer does not administer rejected | 2 |
| URL and redirect resolving to loopback / link-local / denied CIDR: no connection, call failed | 2 |
| Webhook pointed at `kubernetes.default.svc`: request arrives with no credential | 2 |
| Rules `*/*` do not intercept writes to webhook configuration kinds, cluster-scoped resources, or SubjectAccessReviews | 2 |
| Excluded namespace: no calls whatever is stored | 2 |
| Cluster-level and team mutating webhooks both applied, in that order; cluster-level `IfNeeded` webhook reinvoked after a team mutation; team mutation violating a cluster rule is rejected by that rule | 3 |
| Team scope: three labelled namespaces covered, a fourth covered from its first request, differently labelled and unlabelled namespaces not; partial admin rejected with the missing permission; rejected when not enabled | 4 |
| Bearer token delivered from an in-namespace Secret and from a published one; wrong host and `service` rejected; redirect rules (3 hops, same host/subdomain, https, 307/308); token rotation and unpublication take effect within the cache lifetime | 5 |
| Denial, non-2xx, malformed response and connection failure each produce the documented message; echoed token redacted; status shows last call and last error | 6 |
| Pause skips only that config; cluster-level hooks still called; over-30-minute and malformed values rejected; calls resume on expiry; audit annotation present | 7 |
| Namespace object: permitted labels applied; protected label change drops the whole response and the update succeeds; unreachable or denying webhook does not block; validating webhook not called | 8 |

## 2. Manual walk-through on a local cluster

Start a cluster with the feature on:

```bash
FEATURE_GATES=NamespacedAdmissionWebhooks=true \
RUNTIME_CONFIG=admissionregistration.k8s.io/v1alpha1=true \
hack/local-up-cluster.sh
```

In another shell (`export KUBECONFIG=/var/run/kubernetes/admin.kubeconfig`):

1. **Kinds are served**: `kubectl api-resources --api-group=admissionregistration.k8s.io | grep -i namespaced` lists both kinds with short names `nvwc` and `nmwc`.
2. **Team admin, no cluster rights**:
   ```bash
   kubectl create namespace payments-prod
   kubectl create rolebinding pay-admin -n payments-prod --clusterrole=admin --user=alice
   kubectl auth can-i create nvwc -n payments-prod --as=alice    # yes
   kubectl auth can-i create nvwc -n default --as=alice          # no
   ```
3. **Register a webhook** against any in-cluster webhook server in `payments-prod` (the `agnhost webhook` image used by e2e tests is enough):
   ```bash
   kubectl --as=alice -n payments-prod create nvwc team-rules \
     --webhook-name=rules.payments.example.com \
     --service=policy:443 --service-path=/always-deny \
     --ca-bundle-file=ca.crt --rule='CREATE:/v1:configmaps'
   ```
4. **Enforced for everyone**: `kubectl -n payments-prod create configmap x` fails with a message starting `payments-prod/team-rules/rules.payments.example.com:`. The same command in `default` succeeds.
5. **Status**: `kubectl -n payments-prod describe nvwc team-rules` shows `Covered Namespaces: 1` and a recent `Last Call`.
6. **Pause**: `kubectl admission pause -n payments-prod team-rules --for=15m`; the ConfigMap create now succeeds; `--for=45m` is rejected.
7. **Bounds**:
   ```bash
   kubectl --as=alice -n payments-prod create nvwc bad \
     --webhook-name=x.example.com --url=https://example.com/ \
     --auth-secret=kube-system/some-secret:token --rule='CREATE:/v1:pods'   # rejected
   ```
8. **Gate off**: restart with the gate off; step 4's create succeeds and the config is still listed.

Expected outcomes are those in the contracts; any other message or behaviour is a defect.

## 3. Performance spot check (SC-008)

Run the plugin benchmark for the no-hook path:

```bash
make test WHAT=./plugin/pkg/admission/namespacedwebhook/... KUBE_TEST_ARGS="-run XXX -bench BenchmarkDispatchNoHooks -benchmem"
```

Expected: well under a microsecond per request and no allocations for a namespace with no covering hooks.
