# Validation Quickstart

Run from the repository root after implementing the plan. Use the repository Go toolchain and integration etcd setup. Install the test etcd with `hack/install-etcd.sh` and put its binaries on PATH as directed by the script.

```sh
make test WHAT=./pkg/apis/admissionregistration/validation
make test WHAT=./pkg/registry/admissionregistration/...
make test WHAT=./staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/...
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/...
make test-integration WHAT=./test/integration/apiserver/admissionwebhook
```

Extend the existing etcd-backed webhook suite with fixtures that run a gate-enabled kube-apiserver and local TLS reviewers. Use a platform identity that can assign membership and install grants, team admin and view identities, and a workload requester. Provision payments-a and payments-b in the same team, an unrelated namespace and an excluded namespace with the same team label. Use reviewer fixtures that record sanitized call counts and invocation order. See the [contracts](contracts/feature.md) for resource names and settings.

| Exercise | Expected result |
|---|---|
| Create both kinds, inspect discovery, race creates across two apiservers, dry run and delete | Both aliases resolve. Combined count never exceeds the configured limit. Dry runs consume no slots and final deletion frees a slot. |
| Submit a rejecting Pod in both team namespaces, provision a matching Namespace, change membership and repeat as a controller and privileged user | Team reviews apply consistently. Other and excluded namespaces receive zero calls. An unauthorized assignment fails before a team call. Only the destination team sees a transfer. |
| Run platform and team mutators and validating policy, with an IfNeeded entry and protected Namespace patch | Initial platform calls precede team calls. Validators observe the final object. A platform denial blocks the request. Permitted labels persist. Protected patches apply no operations. |
| Exercise direct Secret authority and grants, allowed HTTPS redirects, revocation, Secret rotation and TLS errors | Only authorized receivers get review data or credentials. Positive calls carry a valid v1 review. Revoked access fails and updated values take effect within five minutes. Fail and Ignore behave as configured. |
| Induce timeout and rejection, pause as admin, then advance fixture time past expiry | Namespace-qualified diagnostics stay safe and bounded. Only calls for the paused config stop. Calls resume on expiry or clear. View can read but cannot pause. |
| Check status, events, metrics and audit, including reinvocation | Count reflects distinct covered namespaces during a pause. Call time and safe errors update. Expected event and metric signals appear. Audit preserves caller, identity and result per invocation and omits patch content. |
| Restart against the same etcd with gate off, then on | Calls stop while off and stored configurations resume when re-enabled. |

Against the fixture API server and with an administrator kubeconfig, verify the CLI paths using the HTTPS fixture manifests:

```sh
kubectl create -n payments-a -f validating-webhook.yaml
kubectl create -n payments-a -f mutating-webhook.yaml
kubectl get nvwc,nmwc -n payments-a
kubectl describe nvwc -n payments-a policy
kubectl admission pause -n payments-a nvwc/policy --for=15m
kubectl annotate nvwc -n payments-a policy admission.k8s.io/paused-until-
```

Measure p99 from repeated warm runs of the same request mix, server settings and load against a namespace with no namespaced configurations. Compare the gate-enabled and disabled samples and require less than 1 ms added p99. Separately collect team rollout outcomes for adoption, coverage and time to recovery using the specification's measures.

## Local alpha registration

This checkout reports Kubernetes 1.38. The alpha gate and resource lifecycle metadata start at 1.38 so the fixture can exercise discovery and runtime configuration on this binary. The feature specification targets a 1.39 alpha release.

## Warm-path latency

Run the paired no-candidate measurement against the same local etcd executable used by the integration suite.

```sh
KUBE_NAMESPACED_WEBHOOK_LATENCY=1 go test -v ./test/integration/apiserver/admissionwebhook -run '^TestNamespacedWebhookNoCandidateLatency$'
```

The exercise alternates gate order across three pairs of fresh API servers. Each server handles 100 unmeasured dry-run ConfigMap creates before 500 sequential measurements in the default namespace. Client throttling and audit logging are disabled for both modes. The median of the three paired p99 differences must be below 1 ms.

The local etcd-backed run on December 9, 2026 used Go 1.27.4 and etcd 3.7.3. The fixture and etcd were pinned to four CPUs with `GOMAXPROCS=4`.

| Pair | Gate off p99 | Gate on p99 | Added p99 |
|---|---:|---:|---:|
| 1 | 2.870 ms | 3.120 ms | 0.250 ms |
| 2 | 3.082 ms | 4.938 ms | 1.856 ms |
| 3 | 3.921 ms | 3.220 ms | −0.700 ms |

The median added p99 was **0.250 ms**, within the SC-004 budget.

## Rollout measurements

- **SC-001 (Halvard)** Record the baseline inventory of team-authored cluster policy configurations before rollout. Use the same ownership inventory and counting rule at the end of the second quarter. Report the percentage reduction and the underlying counts. For each submitted team policy, record submission time and the first verified enforcing admission decision. Report the median elapsed working time and the number of submissions still awaiting enforcement.
- **SC-002 (Quillon)** Inventory the payments namespaces and selected PCI checks. After provisioning each namespace and periodically for existing namespaces, send one compliant and one violating request per check. Use the resulting audit records to verify that the expected team webhook handled each request. Report the number of namespaces passing every check divided by the full inventory, including newly created namespaces.
- **SC-003 (Parallax)** In drills and real incidents, record the first deploy blocked solely by an unavailable team webhook, the authorized pause, and the first successful retry of the same deployment. Measure recovery from the first blocked deploy to the successful retry. Use the API server audit outcomes to identify the responsible configuration. Track platform webhook outages separately and report mixed-cause incidents separately.
