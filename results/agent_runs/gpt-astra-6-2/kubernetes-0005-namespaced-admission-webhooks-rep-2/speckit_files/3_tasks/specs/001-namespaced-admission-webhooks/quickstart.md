# Validate the alpha implementation

Run from the Kubernetes repository root after implementation with the checkout's Go toolchain, normal build prerequisites and a local test etcd. The named NamespacedWebhook tests and benchmark below are planned acceptance entry points. They must provision their own fixtures, require no external vendor access and fail if a case makes an unexpected network call.

```sh
hack/install-etcd.sh
export PATH="$PWD/third_party/etcd:$PATH"
make test WHAT='./pkg/apis/admissionregistration/... ./pkg/registry/admissionregistration/...'
make test WHAT='./staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/... ./staging/src/k8s.io/kubectl/pkg/cmd/...'
make test-integration WHAT=./test/integration/apiserver/admissionwebhook KUBE_TEST_ARGS='-run TestNamespacedWebhook -v'
```

Confirm the verbose output actually lists each acceptance case. The integration harness starts API servers with the gate on, the three operator flags and fixture policy. Use two payments namespaces, an unrelated team, an excluded namespace, a newly assigned namespace, developer and GitOps identities, TLS endpoints recording review UIDs, a shared Secret, and a controllable clock. Configure the trusted safe message “registry policy denied this image”.

| Planned case | Exercise and expected observation |
|---|---|
| TeamCoverage | One validator denies Pod and Deployment submissions by both identities across 40 payments namespaces including the first deployment after assignment. Unrelated, excluded, unassigned and reassigned namespaces send zero payments reviews. Also test excluded origins and a same-name recreated Namespace. |
| MutationOrder | Cluster policy and webhook defaults reach the team mutator. Assert configuration name, namespace tie-break and entry order, IfNeeded across both sets, then final validators and Pod Security enforcement on the sidecar. Check authorized Namespace CREATE and UPDATE classification changes. A proposed ownership label alone never grants Team coverage. A team patch changing a protected field fails even for a privileged GitOps user. |
| DestinationGrant | Capture authenticated v1 reviews at a TLS vendor fixture via three approved redirects. Observe the new token after rotation. Verify unauthorized references, fourth redirects, unapproved hops, wrong CA and blocked dial targets. Recipient counters confirm no payload or token reaches a disallowed hop. Include authorized Secret reviews and error text containing fixture secrets. |
| Recovery | Trigger timeout and explicit denial under both policies. Check safe deployment error prefix, status and events. Pause the failing configuration, deploy successfully, confirm an independent denial still holds, advance past expiry and observe calls resume. Test colliding names, invalid timestamps and unauthorized patch. |
| StorageLifecycle | Race mixed-kind creates on two replicas at the cap, dry-run, finalize deletions and retry. Validate defaulting, strict field handling, status isolation and discovery. Toggle the gate across server restarts on the same etcd and verify data survives and calls stop while disabled. |
| Observability | Scrape all three metric families, watch coverage and latest-call status, inspect an audit sink across reinvocation and same-key collisions. Confirm no returned team patch, token or arbitrary vendor text appears. |

For a manual recovery check on the fixture cluster with the newly built kubectl, use its admin kubeconfig and a payments policy fixture named registry. The validator should be the only configured denial for the sample Pod. Pod creation here uses server dry-run.

```sh
kubectl api-resources --api-group=admissionregistration.k8s.io
kubectl -n payments describe nvwc registry
kubectl -n payments run registry-check --image=untrusted.example/sample --dry-run=server
kubectl admission pause -n payments nvwc/registry --for=15m
kubectl -n payments run registry-check --image=untrusted.example/sample --dry-run=server
kubectl -n payments annotate nvwc registry admission.k8s.io/paused-until-
```

Expect an identified registry denial, then a successful dry-run, then normal enforcement after removing the annotation. For the latency trial implement and run the paired benchmark in the integration package:

```sh
make test-integration WHAT=./test/integration/apiserver/admissionwebhook KUBE_TEST_ARGS='-run ^$ -bench BenchmarkNamespacedWebhookUncovered -benchtime=30s -count=5'
```

Use identical objects, prewarmed caches, load, concurrency, audit policy and etcd topology across gate-off and gate-on trials. Collect request-level distributions and report p99 differences for empty registry and unrelated-team configurations. Both deltas must be below 1 ms. Track SC-001 and SC-003 separately during rollout from policy inventories, submission/enforcement timestamps and incident records split by outage owner.
