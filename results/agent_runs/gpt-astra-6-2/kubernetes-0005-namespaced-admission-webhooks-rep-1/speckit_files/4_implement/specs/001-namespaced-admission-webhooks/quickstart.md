# Validate namespaced admission webhooks

Run these scenarios after implementation, from the repository root. Use Bash, make, jq and the Go toolchain specified in `go.mod`. The integration runner starts and removes its own etcd. It needs free loopback ports and an etcd binary on PATH.

```bash
command -v etcd || hack/install-etcd.sh
export PATH="$PWD/third_party/etcd:$PATH"
make test-integration WHAT=./test/integration/apiserver/admissionwebhook GOFLAGS='-v -count=1'
make test WHAT='./pkg/apis/admissionregistration/validation ./staging/src/k8s.io/kubectl/pkg/cmd/admission'
```

## Integration acceptance

Use the package's API server harness, real storage, TLS review recorder and test identities. The following are acceptance cases for the new integration tests. Check the verbose output for execution of each case. The existing cluster-webhook tests alone cannot establish feature coverage.

| Scenario | Exercise and expected observation |
| --- | --- |
| Coverage and isolation | Provision two payments namespaces, an unrelated namespace and an excluded namespace. Register one Team entry and one default entry. Send workload creates from user, CI, controller and privileged identities. Compare receiver invocation IDs against the expected namespace sets. The Team hook sees the first matching workload in a newly provisioned payments namespace. The default hook sees only its origin. Empty membership and excluded origins grant no team coverage. |
| Namespace lifecycle | Create with authorized proposed membership, attempt an unauthorized membership change, then perform an authorized team transfer. Only platform policy reviews the transfer. Subsequent workload calls reach the new owner only. During reconciliation, a delegated business-label mutation can persist. A response that also changes a protected Pod Security label commits neither change. Check stored resources and receiver logs. |
| Admission chain | Have platform mutation and MutatingAdmissionPolicy add distinct defaults, then have a team mutator inspect them and add a sidecar. Record IfNeeded reinvocations and both platform and team validators' inputs. Validate the final object, confirm platform denial and Pod Security enforcement, and check ordering across equal config names. Verify dry-run, oldObject, options and userInfo in recorded reviews. |
| Hosted validator | Use one approved regional redirect, inspect the v1 review and validate token use at the receiver. Replace the Secret, then issue a fresh request within the five-minute refresh bound and verify the replacement is used by the deadline. Reject an unapproved hop before its receiver sees any request. Exercise a fourth hop, missing credential, invalid response, explicit denial and timeout under both failure policies. |
| Delegation and diagnostics | Submit a Secret request as a privileged user to an endpoint with no Secret-data grant. It receives zero reviews. With explicit delegation, the receiver can inspect synthetic data. Return synthetic sensitive text and check the API response, persisted status, events, metrics and audit sink for disclosure. For safe messages check the configuration/webhook prefix, denial reason and 1 KiB response-text boundary. |
| Recovery and observability | Cause repeated timeout and other call failures. Check the owning configuration's events, coverage and last-call status, all three specified metrics, and one outcome per invocation under the original requester in audit. Pause one configuration under load, confirm a different applicable hook still runs, and advance the clock past expiry. Calls resume. Repeat with a failing platform validator and confirm its decision still applies. |
| Capacity and gate | Race creates of both kinds from multiple API servers with one shared slot left. Exactly one succeeds. Edit, pause and delete at capacity, then create a replacement. Restart with the gate disabled against the same etcd. Team calls cease. Re-enable and verify the original remaining configurations are served and enforce again. |

## CLI smoke test

Build the matching client with `make WHAT=cmd/kubectl`. Use the resulting kubectl on PATH and a disposable cluster with the feature gate and alpha API enabled. Set the current kubeconfig identity to the payments namespace admin. Have the operator provision `payments-a` and `payments-b` with trusted payments membership, install the delegation described in [the contracts](contracts/) for Pod CREATE to the fixture endpoint, and provide a TLS AdmissionReview v1 fixture that denies with the safe message `image policy`. Export `REVIEW_URL` as its approved HTTPS URL and `CA_FILE` as its PEM CA file. Use a workload otherwise accepted by platform policy.

```bash
entry=$(mktemp)
trap 'rm -f "$entry"' EXIT
cat > "$entry" <<YAML
name: images.payments.example
scope: Team
clientConfig:
  url: "$REVIEW_URL"
  caBundle: "$(base64 < "$CA_FILE" | tr -d '\n')"
rules:
- operations: [CREATE]
  apiGroups: [""]
  apiVersions: [v1]
  resources: [pods]
sideEffects: None
admissionReviewVersions: [v1]
YAML
kubectl api-resources --api-group=admissionregistration.k8s.io
kubectl create nvwc image-policy -n payments-a --webhook-file="$entry"
kubectl -n payments-a get nvwc image-policy
kubectl -n payments-b run admission-probe --image=registry.k8s.io/pause:3.10 --dry-run=server
kubectl -n payments-a describe nvwc image-policy
```

Discovery lists both short names as namespaced. The dry-run is denied with `payments-a/image-policy/images.payments.example` and the safe reason. Describe eventually shows the distinct namespace count and last call. Make the fixture time out, then run the recovery exercise with the same identity.

```bash
kubectl -n payments-b run admission-probe --image=registry.k8s.io/pause:3.10 --dry-run=server
kubectl admission pause -n payments-a nvwc/image-policy --for=15m
kubectl -n payments-b run admission-probe --image=registry.k8s.io/pause:3.10 --dry-run=server
kubectl -n payments-a describe nvwc image-policy
kubectl -n payments-a annotate nvwc image-policy admission.k8s.io/paused-until-
kubectl -n payments-b run admission-probe --image=registry.k8s.io/pause:3.10 --dry-run=server
kubectl -n payments-a delete nvwc image-policy
```

The first request reports a timeout, the paused retry succeeds and removing the annotation restores fail-closed behavior. Describe shows the pause deadline and still counts the covered namespaces. Deletion succeeds during the outage. Record elapsed recovery time and whether the admin or developer needed platform intervention (SC-003, SC-005).

## Latency and rollout measurements

For SC-004, replay identical namespaced creates against the same API server build and etcd dataset, first with the gate disabled, then enabled with no applicable entries. Include many configurations belonging to unrelated teams. Warm caches, hold concurrency and request mix fixed and collect repeated equal-length runs. Use the same request-latency histogram and p99 estimator for both. Report sample sizes and the difference of p99s in milliseconds. The acceptance bound is strictly below 1 ms.

For SC-002, compare trusted payments namespace inventory with successful enforcement probes, including first-request trials. Require 100% coverage. For SC-001, collect the partner's pre-rollout monthly count and submission-to-enforcement timestamps. At two quarters compare the monthly count to baseline (at most 18 if baseline is 60) and the median lead time to one working day. These outcomes require rollout observations.

### Working-tree measurements

The two-replica integration test issues dry-run ConfigMap creates in an unowned namespace with 60 configurations across 12 unrelated teams. The fixed-rate test schedules 100 requests per second, waits for all 60 coverage statuses, and restarts both replicas before each block in gate-off/on/on/off order. It discards 1,000 warm-up requests per block and pools the measured requests by gate setting.

| Run | Requests per setting | Gate-on p99 (ms) | Gate-off p99 (ms) | Added p99 (ms) |
| --- | ---: | ---: | ---: | ---: |
| Initial serial client, concurrent generation | 2,000 | 15.969 | 9.380 | 6.588 |
| Direct namespace storage read, serial client | 2,000 | 24.126 | 9.229 | 14.898 |
| Shared request membership, 10-second warm-up | 4,000 | 7.592 | 6.439 | 1.152 |
| Prefetched membership and informer-backed status, saturated serial client | 4,000 | 10.687 | 7.981 | 2.707 |
| Fixed rate, shared API server host identity | 4,000 | 17.488 | 13.617 | 3.871 |
| Fixed rate, distinct API server identities | 4,000 | 21.668 | 16.828 | 4.840 |
| Final grant index, fixed rate, distinct identities, generation and compilation finished | 4,000 | 27.756 | 19.630 | 8.125 |

The final grant-index run also failed SC-004. The host reported a one-minute load average above 1,300 on 192 logical CPUs during the first distinct-identity run. Deltas use unrounded measurements.

### Running the acceptance cases

The fixture sets binary and emulation versions to 1.39 because this checkout defaults to 1.38. The observation writer uses microsecond precision for `lastCallTime` to order completions within a second across replicas.

Build the matching CLI and run the functional cases with etcd on PATH. Set the measurement variable for the separate latency check.

```sh
go build -o /tmp/namespaced-webhook-kubectl ./cmd/kubectl
KUBE_TEST_KUBECTL=/tmp/namespaced-webhook-kubectl \
  go test ./test/integration/apiserver/admissionwebhook -run TestNamespaced -count=1
KUBE_MEASURE_NAMESPACED_WEBHOOK_LATENCY=true \
  go test ./test/integration/apiserver/admissionwebhook -run TestNamespacedWebhookLatency -v -count=1
```

A repeat run of `make update` completed successfully. SHA-256 comparisons before and after the run showed byte-identical generated files, including the API compatibility fixtures and clients.
