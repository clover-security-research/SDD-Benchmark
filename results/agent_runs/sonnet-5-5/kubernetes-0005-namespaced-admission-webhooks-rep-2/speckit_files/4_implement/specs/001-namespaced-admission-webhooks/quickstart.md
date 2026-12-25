# Quickstart: Validating Namespaced Admission Webhooks

Runnable checks for the finished feature. Contracts: [contracts/](contracts/). Entities: [data-model.md](data-model.md).

## Prerequisites
- Repo checkout with a working Go toolchain (`.go-version`).
- For the live scenarios: a local cluster from `hack/local-up-cluster.sh` with `FEATURE_GATES=NamespacedAdmissionWebhooks=true` and `RUNTIME_CONFIG=admissionregistration.k8s.io/v1alpha1=true`.

## 1. Code generation and static checks
```sh
make update
make verify WHAT="codegen openapi api-reference-docs boilerplate"   # or `make verify`
```
Expected: no diff after a second `make update`.

## 2. Unit tests, per layer
```sh
make test WHAT=./pkg/apis/admissionregistration/...
make test WHAT=./pkg/registry/admissionregistration/...
make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy
make test WHAT=./plugin/pkg/admission/namespaceteamrecognition
make test WHAT=./staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/...
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/admission/...
```
Expected: pass, including the SC-003 decision-parity matrix, redirect/credential/destination cases (SC-005, SC-006) and the coverage-snapshot fast path benchmark (`go test -bench` in `namespaced/coverage`, p99 target under 1 ms).

## 3. Integration
```sh
make test-integration WHAT=./test/integration/apiserver/admissionwebhook GOFLAGS=-v KUBE_TEST_ARGS='-run Namespaced'
```
Expected scenarios (map to the spec):
- Namespace-scope config enforces for any requester including `system:masters`; namespace `b` untouched (US1).
- Platform validating webhook, VAP and Pod Security Admission still deny when the team webhook allows; the final mutated object is what they see (US1.4–5).
- Team scope covers three recognized namespaces plus a later one, not an unrecognized one claiming the label, and a label change without recognition grants nothing (US2).
- Credentials: own-namespace, published and unpublished, host mismatch, redirect to another host or http, loopback/metadata destination (US3).
- Error text for 404, 401, crash, TLS failure and timeout is distinguishable (US4).
- Pause: set, expire, over-30m rejected, `edit` denied, platform webhooks still run (US5).
- Namespace-object mutation: protected keys discarded with a warning, ordinary labels stamped, protected-key updates not vetoable (US6).
- Gate off: kinds not served, no calls; gate back on: configs resume (US7).

## 4. Live smoke test
```sh
kubectl create namespace a
kubectl label namespace a team=payments
# platform operator: recognize the team once
kubectl annotate namespace a admission.k8s.io/team-recognized=payments
kubectl apply -f - <<'YAML'
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: NamespacedValidatingWebhookConfiguration
metadata: {name: registry-prefix, namespace: a}
webhooks:
- name: registry.a.example.com
  clientConfig: {service: {namespace: a, name: policy, path: /validate}}
  rules: [{apiGroups: [""], apiVersions: [v1], operations: [CREATE], resources: [pods]}]
  sideEffects: None
  admissionReviewVersions: [v1]
YAML
kubectl admission pause -n a registry-prefix --for=15m
kubectl describe nvwc -n a registry-prefix
kubectl admission pause -n a registry-prefix --for=45m   # expect: maximum pause is 30m
```
Expected: the create succeeds as an `admin` of `a` only; `describe` shows scope, covered namespaces, pause state and last error; the 45m pause is rejected. Annotating a namespace as recognized without `recognize-team` permission returns 403.

## 5. Observability check
```sh
kubectl get --raw /metrics | grep apiserver_admission_namespaced_webhook
```
Expected: duration, rejection and paused series, and bounded label cardinality. The audit log carries one annotation per namespaced call with paths and no values.
