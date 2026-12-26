# Validate namespaced admission webhooks

Run from the repository root after implementing the feature. Use the checkout's Go toolchain, Kubernetes build prerequisites and etcd on PATH (hack/install-etcd.sh installs the repository version). Use a disposable API server and the kubectl built from the same checkout.

## Run the integration scenarios

The implementation should add TestNamespacedAdmissionWebhooks to the existing admissionwebhook integration package. Its fixture starts real API servers against shared etcd, loads [operator grants](contracts/platform.md), and starts recording HTTPS test endpoints. The full suite also covers existing cluster webhook behavior.

```sh
make test WHAT='./pkg/apis/admissionregistration/... ./pkg/registry/admissionregistration/... ./staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/...'
make test-integration WHAT=./test/integration/apiserver/admissionwebhook
```

Require an explicit passing test for each scenario below in the integration results. A package pass with the new fixture absent does not establish coverage.

| Scenario | Fixture action | Verify |
|---|---|---|
| Payments coverage | Assign 40 namespaces, create one Team validator for Pods and Deployments, submit denied images as CI, admin and controller, then add a member. Change the configuration once. | All members see the new decision on matching requests, including the new member's first write. Unrelated, empty-label and excluded targets receive zero calls. Transfer a member with one replica's cache stalled and verify no former-team disclosure or unchecked admission. |
| Final object | Platform mutation sets defaults, team mutation adds sidecar, platform validator rejects an invalid sidecar. Try an authorized business-label update and a security-label patch from the team endpoint on a GitOps Namespace update. | Team sees defaults, platform validator sees sidecar, permitted labels persist and protected changes fail. Check IfNeeded with a subsequent mutation. |
| Hosted service | Delegate a Secret key to exact primary and regional HTTPS destinations. Return redirects, rotate the token, then try an unapproved destination. | Regional service receives a v1 POST with the right credential, sees rotated value within five minutes, and the unapproved listener receives zero requests. Exercise fourth redirect, invalid TLS and malformed reviews under Fail and Ignore. Explicit denial rejects under both. |
| Outage | Return timeouts, inspect configuration, run pause as viewer then admin, retry while paused and at expiry using the fixture clock. | Source and cause appear in deployment failure, events, metrics and status. Viewer is forbidden. Only selected config pauses, platform denial still applies, and calls resume at expiry. Repeat after gate off/on. |
| Accounting and evidence | Race both kinds at the final available slot, induce deletion retries, then trigger reinvocation with colliding audit keys. | Exactly one create succeeds, capacity returns on final removal, every call has a distinct outcome, and no team patch, token or unsafe endpoint text appears in diagnostics. |

## Smoke-test discovery and recovery from the CLI

In a separate terminal start a disposable cluster with the new gate. The local-only empty configuration below exercises the configuration lifecycle independently of outbound policy grants.

```sh
FEATURE_GATES=NamespacedAdmissionWebhooks=true RUNTIME_CONFIG=admissionregistration.k8s.io/v1alpha1=true hack/local-up-cluster.sh
```

With the checkout-built kubectl first on PATH, run:

```sh
export KUBECONFIG=/var/run/kubernetes/admin.kubeconfig
kubectl api-resources --api-group=admissionregistration.k8s.io
kubectl create namespace webhook-smoke
kubectl create -f - <<'YAML'
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: NamespacedValidatingWebhookConfiguration
metadata:
  name: registry
  namespace: webhook-smoke
webhooks: []
YAML
kubectl admission pause -n webhook-smoke nvwc/registry --for=15m
kubectl describe -n webhook-smoke nvwc registry
kubectl get -n webhook-smoke nvwc registry -o yaml
kubectl delete -n webhook-smoke nvwc registry
kubectl delete namespace webhook-smoke
```

Discovery lists both namespaced resources and their aliases. Inspect the RFC3339 expiry and zero coverage for the empty list. An authenticated view-only identity can inspect the object but receives Forbidden on the pause command.

## Measure the unmatched path

Add BenchmarkNamespacedAdmissionWebhookNoMatch in the integration package. Run with the package's etcd test setup and the same object mix, concurrency, CPU allocation and namespace/configuration population for gate-off and gate-on subbenchmarks. Have the harness report request-latency p99 in addition to Go's mean ns/op.

```sh
go test ./test/integration/apiserver/admissionwebhook -run '^$' -bench '^BenchmarkNamespacedAdmissionWebhookNoMatch$' -count 5
```

Confirm both subbenchmarks actually ran, the recorder saw zero calls, and enabled p99 minus disabled p99 stays below 1 ms. Record both distributions and investigate revision-fence overhead if the threshold is missed.
