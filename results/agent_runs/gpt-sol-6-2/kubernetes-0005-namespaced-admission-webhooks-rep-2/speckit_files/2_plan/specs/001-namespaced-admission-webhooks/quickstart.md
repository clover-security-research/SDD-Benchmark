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
