# Validate namespaced admission webhooks

Run from the repository root after implementing the feature. Use the checkout's Go toolchain, Kubernetes build prerequisites and etcd on PATH (hack/install-etcd.sh installs the repository version). Use a disposable API server and the kubectl built from the same checkout.

## Run the integration scenarios

TestNamespacedAdmissionWebhooks in the admissionwebhook integration package starts real API servers against shared etcd, loads [operator grants](contracts/platform.md), and starts recording HTTPS test endpoints. The full suite also covers existing cluster webhook behavior.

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
KUBE_GIT_VERSION=v1.39.0-alpha.0 FEATURE_GATES=NamespacedAdmissionWebhooks=true RUNTIME_CONFIG=admissionregistration.k8s.io/v1alpha1=true hack/local-up-cluster.sh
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

BenchmarkNamespacedAdmissionWebhookNoMatch warms all 40 namespaces and measures dry-run Pod creation against identical stored data with each gate setting. It starts gate-disabled and gate-enabled API servers in separate processes. Each iteration sends the same dry-run request to both servers and alternates which server receives it first. Each named subbenchmark reports that server’s mean and request p99, the pooled p99, and the signed difference between the two pooled p99s. The test checks resource availability and zero outbound calls.

```sh
go test ./test/integration/apiserver/admissionwebhook -run '^$' -bench '^BenchmarkNamespacedAdmissionWebhookNoMatch$' -benchtime=1500x -count 5
```

Confirm both subbenchmarks actually ran, the recorder saw zero calls, and enabled p99 minus disabled p99 stays below 1 ms. Record both distributions and investigate revision-fence overhead if the threshold is missed.

## Release evidence

| Criterion | Evidence in this checkout | Outstanding observation |
|---|---|---|
| SC-001 | The payments fixture uses one team configuration for 40 namespaces. | Halvard must supply its pre-adoption monthly cluster-policy counts, submission and enforcement timestamps, and two quarters of comparable observations. |
| SC-002 | The payments integration scenario passed across two API servers with shared etcd. It exercises all 40 member namespaces, the first write in a new member, configuration changes and membership transfer. | Quillon must confirm rollout and coverage in its own payments namespaces. |
| SC-003 | The outage scenario passed with a one-second endpoint timeout and a team administrator's 15-minute pause. The fixture advances the clock to expiry and observes enforcement resume. | Parallax must record actual deployment block and recovery durations, separating team endpoints from platform outages. |
| SC-004 | With 15,000 matched requests per server and zero endpoint calls, pooled p99 was 10.737 ms disabled and 10.157 ms enabled. The measured difference was −0.581 ms, below the 1 ms limit. | Repeat on partner hardware and workload mixes. |
| SC-005 | The outage test identified the owner, configuration, webhook and timeout in the workload error. It verified that edit and view identities could not pause the policy and a namespace admin could restore writes. | Partner developers and responders must repeat the diagnosis and recovery exercise. |

The checkout's default local binary version is 1.38. Run the OpenAPI generator with the feature's 1.39 build version to include the alpha endpoints in the published discovery and schemas. The generated changes cover aggregated discovery, v1alpha1 discovery, Swagger v2, and v3 for admissionregistration/v1alpha1.

The full admissionwebhook regression command passed 2,211 tests. The separate checkout-built kubectl exercised discovery, typed manifest creation, pause, describe, get and delete against the disposable server. To repeat this CLI check as part of the fixture, build kubectl and set `KUBE_TEST_KUBECTL` to its absolute path. The outage test also checks timeout events, status, metrics and the original audit event. The final-object test checks cluster and team reinvocation, a validating admission policy and Pod Security.

### Unmatched-path investigation

The initial implementation read the configuration and membership collections during each admission phase. After adding watch progress and reusing unchanged collections, the block profile still attributed 1.576 seconds to synchronous dispatch waiting at the revision barrier during a 2,066-request gate-on measurement. A second profile after introducing read reservations attributed 0.007 seconds to that path in a 1,644-request measurement. The status controller accounted for the remaining barrier wait in the second profile.

A replica can reuse a selector mismatch only while it holds a configuration read reservation. Configuration writers publish intent and compare the absence of reservations in the transaction that changes the object. The fast path rules out both the old and proposed object independently of namespace membership. Possible matches, expired reservations, Namespace writes and actual deliveries still use the authoritative snapshot.

The preliminary sequential comparison missed the budget. Its first five disabled p99 values were 6.704, 13.344, 12.589, 14.785 and 9.658 ms, against enabled values of 22.052, 21.490, 18.470, 11.454 and 11.984 ms. After optimizing the selector path, a sequential run using external etcd still gave pooled values of 13.821 and 16.766 ms. Sequential measurements on this shared host were sensitive to when each group ran.

The final paired run used the same binary, shared external etcd and 40 member namespaces. The API servers and driver shared an eight-CPU affinity mask and etcd had four separate CPUs. Every batch sampled 1,500 requests at each gate setting, with one request in flight. The table gives the primary p99 from each named subbenchmark.

| Gate | Request p99 by repetition (ms) |
|---|---|
| Disabled | 8.346, 12.812, 8.624, 10.017, 13.848 |
| Enabled | 12.210, 9.683, 7.498, 6.571, 6.833 |

The pooled comparison includes the companion requests collected in every batch. The negative difference is within the run-to-run variation visible above.
