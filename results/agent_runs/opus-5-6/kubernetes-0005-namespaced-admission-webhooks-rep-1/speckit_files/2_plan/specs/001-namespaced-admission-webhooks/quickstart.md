# Quickstart: validating namespaced admission webhooks

Scenarios that show the feature works end to end. Formats are in [contracts/](contracts/).

## Prerequisites

- `DefaultKubeBinaryVersion` is `1.39` or later ([research.md R17](research.md#r17-version-and-dependencies)). Otherwise the gate cannot be turned on.
- etcd on the path: `hack/install-etcd.sh`, then `export PATH="$PWD/third_party/etcd:$PATH"`.

## Automated checks

```bash
make test WHAT=./plugin/pkg/admission/namespacedwebhook/...
make test WHAT="./pkg/registry/admissionregistration/... ./pkg/apis/admissionregistration/..."
make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy
make test WHAT="./staging/src/k8s.io/apiserver/pkg/admission/... ./staging/src/k8s.io/kubectl/pkg/..."
make test-integration WHAT=./test/integration/apiserver/namespacedwebhook
make test-integration WHAT=./test/integration/apiserver/admissionwebhook   # cluster-level behaviour unchanged
make test-integration WHAT=./test/integration/etcd
make verify
```

Expected: all pass.

## Manual cluster

```bash
cat > /tmp/nwc.yaml <<'CONF'
apiVersion: apiserver.config.k8s.io/v1alpha1
kind: NamespacedAdmissionWebhookConfiguration
approvedNamespaceLabelKeys: [cost-center]
CONF
FEATURE_GATES=NamespacedAdmissionWebhooks=true \
RUNTIME_CONFIG=admissionregistration.k8s.io/v1alpha1=true \
  hack/local-up-cluster.sh
```

The script has no variable for extra API server flags. For scenario 15, add `--namespaced-admission-webhook-config=/tmp/nwc.yaml` to its `run kube-apiserver` command locally and do not commit that; the other scenarios use the defaults.

Run a test webhook such as `agnhost webhook` behind a Service with a serving certificate for `<service>.<namespace>.svc`. It must run on the Pod network, not `hostNetwork`.

## Scenarios

| # | Steps | Expected | Covers |
|---|---|---|---|
| 1 | As `admin` in `payments-prod`, create an `nvwc` that denies `:latest` images. Create a violating Pod there and in another namespace | First rejected with `payments-prod/<config>/<webhook>: …`; second created, webhook not called | US1 |
| 2 | As `edit`, create a config | 403 | US1 |
| 3 | As a user without `get` on Secrets, create a config matching Secrets | 403 naming `get secrets` | US1 |
| 4 | Self-label a namespace `team=payments` and create a `scope: Team` config without the grant | 403 naming `cover webhookteams "payments"`; no calls from other `payments` namespaces | US2, SC-004 |
| 5 | Repeat with the ClusterRoleBinding, then create a new `payments` namespace and a violating Pod in it at once | First Pod is rejected | US2, SC-003 |
| 6 | Relabel the config's namespace to `identity` | `identity` namespaces are not covered | US2 |
| 7 | With a cluster-level `IfNeeded` mutating webhook and a team webhook that changes the Pod | Cluster webhook is called twice, team webhook sees its output | US3 |
| 8 | Team webhook makes a Pod privileged in a `restricted` namespace | Rejected by Pod Security | US3, SC-005 |
| 9 | Reference a shared Secret, pointing at your own server | Not sent; error says the destination is not approved | US4, SC-004 |
| 10 | Reference a missing Secret and an unshared one in another namespace | Identical error wording | US4 |
| 11 | Point a `url`, a redirect and an ExternalName Service at `169.254.169.254` and the API server | Refused, no connection made | US4 |
| 12 | Point a selectorless Service's EndpointSlice at the API server's address | Refused | US4 |
| 13 | Scale the fail-closed backend to 0, then `kubectl admission pause … --for=15m` | Pods blocked, then admitted within 5 seconds; audit shows the skip; cluster webhooks still called | US5 |
| 14 | Return 404, 401, malformed JSON, and a body echoing the token | Four distinct errors, token redacted | US6, SC-007 |
| 15 | Update a covered Namespace while the webhook sets `cost-center`, then while it also sets a `pod-security.kubernetes.io/` label | First: label stored. Second: nothing from the webhook applied, update succeeds with a warning | US7 |
| 16 | Restart with the gate off, then on | Configs inactive, then active again without changes | FR-057 |
| 17 | Gate on, API version not enabled | API server starts and serves writes; log has a warning | R10 |

## Non-functional checks

- **SC-009**: benchmark dispatch with 1,000 configs in other namespaces. The added cost with no candidates is below 1 ms at the 99th percentile.
- **SC-010**: one team's webhook always times out while its namespaces receive steady load. Compare other teams' error rate and API Priority and Fairness queueing with a baseline. If they differ, lower the default for `maxConcurrentCallsPerTeam`.
