# Validation guide

Run from the repository root after implementation with the repository Go toolchain, make, etcd on PATH and a disposable Linux test environment. The test and benchmark names below are planned entry points. Use the integration harness to start two local API servers sharing etcd, a recording HTTPS AdmissionReview fixture, trusted test CA, regional redirect server, test identities and a controllable clock. Use synthetic Secret data only.

```sh
make test WHAT='./pkg/apis/admissionregistration/... ./pkg/registry/admissionregistration/... ./staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/... ./staging/src/k8s.io/kubectl/pkg/cmd/admission/...'
make test-integration WHAT=./test/integration/apiserver/admissionwebhook KUBE_TEST_ARGS='-run TestNamespacedAdmissionWebhooks -count=1 -v'
```

Require verbose output for each scenario below. A run matching zero tests is inconclusive.

| Scenario | Setup and expected observation |
|---|---|
| GateAndQuota | Start disabled, verify absent discovery and zero calls. Enable, race both kinds at nine existing objects across servers. Exactly one create succeeds. Disable and re-enable against the same data and verify unchanged UIDs and resumed calls. |
| Coverage | Provision 40 verified payments namespaces per [contract](contracts/interfaces.md), an unrelated namespace, a spoofed label and exclusions. Compare allowed and denied Pods and Deployments from CI, controllers and privileged users. Check local update/delete, first branch deployment, transfer and empty labels. Require 100% matching enforcement, coverage 40 and zero unrelated reviews. |
| Mutation | Record platform defaults, sorted team changes, IfNeeded round and final validator inputs. Verify permitted sidecars and Namespace labels persist. Reject protected changes and Pod Security violations without persistence. Check dry-run and full v1 review fields. |
| Recovery | Force two timeouts. Check attributed error, status and event. Pause for 15 minutes, immediately retry through the other replica and advance clock through expiry. Verify independent denials throughout, viewer write rejection, ambiguity handling, deletion and automatic resumption. |
| Hosted | Exercise local and platform-policy keys, rotation within five minutes, three redirects and rejected fourth hop. Verify no unauthorized delivery or token disclosure. Test missing keys, TLS failure, invalid UID, Ignore and explicit denial. Inspect metrics and ordered audit records for both same-name kinds. |

For a CLI smoke test use a disposable enabled cluster with the new kubectl, admin rights in an existing payments namespace and no destination grant for the example URL. Use only a test ConfigMap.

```sh
cat > /tmp/payments-entries.yaml <<'YAML'
- name: check.example.org
  clientConfig:
    url: https://policy.example.org/check
  admissionReviewVersions: ["v1"]
  sideEffects: None
  rules:
  - operations: ["CREATE"]
    apiGroups: [""]
    apiVersions: ["v1"]
    resources: ["configmaps"]
YAML
kubectl create nvwc check -n payments --webhooks-file=/tmp/payments-entries.yaml
kubectl describe nvwc check -n payments
kubectl create configmap probe -n payments --dry-run=server
kubectl admission pause -n payments check --for=15m
kubectl create configmap probe -n payments --dry-run=server
kubectl delete nvwc check -n payments
```

Wait for coverage 1 before the first probe. Expect an authorization failure naming payments/check/check.example.org without outbound traffic, then success while paused. Repeat with nmwc after cleanup.

## Latency and adoption

```sh
make test-integration WHAT=./test/integration/apiserver/admissionwebhook KUBE_TEST_ARGS='-run ^$ -bench BenchmarkNamespacedAdmissionWebhooks -benchtime=30s -count=5'
```

Report per-request p99 from the harness for disabled, enabled empty and enabled unrelated Team configurations at identical concurrency, object mix and warmed caches. Require each enabled p99 minus baseline below 1 ms. Record recovery time from first blocked deployment to successful retry in outage drills, maximum 15 minutes. Track Halvard monthly cluster policy proposals and median elapsed proposal-to-enforcement time over two quarters against 60/month baseline, target at most 18/month and under one working day. These organizational outcomes require rollout data.

## Operator rollout and rollback

Upgrade every API server with the gate disabled. Verify that both collections use the same etcd backend. Compare the team label, exclusions, combined cap and admission configuration on every replica. Before enabling, review existing stored configurations and their owners, including any retained from a previous rollout.

Grant the custom verify verb on named core namespaces only to platform provisioning identities. Confirm that every administrator of each participating home may set policy for the whole team. Provision the nonempty team label and matching admission.k8s.io/verified-team annotation together. Test an unauthorized edit and a first deployment in a newly provisioned namespace.

Before transferring a home, withdraw configuration write access, wait for in-flight writes to drain, then use a platform identity to delete both kinds and wait for finalizers. Verify both lists are empty. Revoke old destination grants, drain replicas with old configuration, change the verified pair and check coverage before restoring writes.

Record destination owner and Secret owner approval for every hop. Bind each grant to the home UID, exact URL or Service, permitted CIDRs and, for authenticated delivery, Secret namespace, name, UID and key. Approve public diagnostic literals separately. Reapprove replaced objects even when names match. Distribute identical grant files to both plugins on every replica. Drain workers and requests using the old files before treating revocation as effective.

Enable the gate consistently before routing traffic and run the scenarios above. To roll back, withdraw traffic from enabled replicas and restart with the gate disabled. Check discovery and recording endpoints for absence of team calls. Retain objects and quota data. Recheck grants and UIDs before reenabling.
