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

## Local acceptance run

The embedded-etcd integration suite exercised `TestNamespacedWebhookTeamCoverage`, `TestNamespacedWebhookMatching`, `TestNamespacedWebhookMutationOrder`, `TestNamespacedWebhookDestinationGrant`, `TestNamespacedWebhookRecovery`, `TestNamespacedWebhookStorageLifecycle`, and `TestNamespacedWebhookObservability`. The 40-namespace trial used a namespace-bound developer to install the validator and checked 80 workload submissions on a second replica. Mutation ordering included a platform reinvocation, a namespace tie-break, entry order, and Pod Security rejection of a capability added by a sidecar patch.

`TestNamespacedWebhookKubectlRecovery` ran the recovery commands with kubectl built from this tree. It checked the initial denial, successful dry-run during the pause, and renewed denial after annotation removal. Set `KUBECTL_PATH` to the binary when running that integration test.

The paired dry-run benchmark used 30-second trials, five repetitions per load and zero calls to team endpoints. Each value is the gate-on p99 minus the gate-off p99 in milliseconds. Both servers passed readiness and received warm-up requests before measurement.

| Run | Registry | Five paired p99 differences (ms) | Median difference (ms) |
|---|---|---|---:|
| During repository verification | Empty | 2.525, 3.011, 1.213, 0.3913, 0.4671 | 1.213 |
| During repository verification | Unrelated team | 1.276, 1.232, 1.247, 3.155, 1.316 | 1.276 |
| Repeat after generation and focused tests | Empty | 0.6768, 2.156, 0.8059, 1.654, 1.422 | 1.422 |
| Repeat after generation and focused tests | Unrelated team | 1.442, 0.7998, 2.497, 0.8724, 1.243 | 1.243 |

SC-004 remains open. Both loads exceeded the 1 ms budget in multiple repetitions. The runs used a shared host. Negative matches still require a storage revision read that starts after request arrival.

## Build and verification

`make update` completed, including API clients, protobuf, OpenAPI and discovery. A second generation reproduced the sampled artifacts. Focused tests passed across 79 packages, and all eight live integration scenarios passed on the final tree in 53.381 seconds. Repository type-checking passed on all configured platforms. The storage lifecycle test confirmed that gate-off restarts hide the API and preserve stored configurations for re-enablement. Focused Kubernetes lint reported zero issues.

Repository-wide `make verify` reported failures. Several checks require a clean committed worktree, and the supplied Spec Kit shell scripts fail the Kubernetes boilerplate and ShellCheck checks. The OpenAPI verifier was stopped after it repeatedly requested a commit. Post-generation reruns passed CLI conventions, feature gates, gofmt, dead-code elimination, e2e image checks and e2e test ownership. Metrics documentation, metric naming, IP parsing and non-mutating validation checks passed after corrections. Vendor verification passed after regenerating the API module manifest to record its direct strict JSON decoder dependency. The apiextensions code-generation check also passed on rerun.

## Rollout measurements

| Outcome | Measurement owner | Baseline and comparison |
|---|---|---|
| SC-001 | Halvard platform admission team | Snapshot the pre-rollout cluster policy inventory with team authorship. Join rule-submission records to the first enforced admission by policy UID. Compare counts and median elapsed time after two quarters. |
| SC-003 | Parallax incident management lead | Use deployment-blocking incidents from the pre-rollout incident register. Measure first blocked deployment through recovery. Report incidents over 15 minutes separately for team-owned endpoints and platform outages. |

These role assignments identify who should collect production measurements. Integration timings and simulated outages are reported separately.
