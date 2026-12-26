# Validation guide

Run after implementation from the repository root with the checkout's Go toolchain, build prerequisites and a disposable etcd instance. Use [the interface contract](contracts/interfaces.md) and [data model](data-model.md) as the expected behavior.

## Automated validation

```sh
make test WHAT='./pkg/apis/admissionregistration/... ./pkg/registry/admissionregistration/... ./staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/... ./staging/src/k8s.io/kubectl/pkg/cmd/admission/...'
make test-integration WHAT=./test/integration/apiserver/admissionwebhook
```

Include the following cases in that integration package using local TLS fixtures, recorded review UIDs, an audit sink and a controllable clock.

- Submit Pods and Deployments as controller, developer, GitOps and privileged identities. Check platform defaults before injection, cross-set reinvocation, final validation, Pod Security, explicit denials under Ignore, dry-run handling and zero unrelated reviews including Secret requests. Update and delete rules and repeat.
- Provision 40 verified members and a new branch. Assert first workload coverage, proposed Namespace stamping, blocked protected changes and zero deliveries for spoofed, empty, excluded or transferred membership. Check distinct coverage after convergence.
- Exercise both credential sources, rotation within five minutes, missing keys, invalid certificates, three approved redirects and a fourth hop. Assert no unauthorized receipt or token in diagnostics. Check malformed responses, safe excerpt bounds and both failure policies.
- Race creates across two servers at nine objects. Expect only one success. Check failed-create cleanup, ten versus eleven entries, conflicting endpoints, forbidden selector, scoped view/edit/admin and status permissions.
- Force two timeouts and check Event, status, audit and metrics. Pause across multiple hooks with a continuing platform denial. Advance 15 minutes and verify automatic resumption, error clearing on healthy response, invalid timestamps and the exact 30-minute boundary.

## Manual recovery smoke test

Use a disposable cluster with both webhook plugins, the gate enabled, matching kubectl and admin access. Leave the sample destination ungranted to trigger a controlled call error. No live endpoint is needed.

```sh
kubectl api-resources --api-group=admissionregistration.k8s.io
kubectl create namespace hook-demo
kubectl create nvwc -n hook-demo -f - <<'YAML'
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: NamespacedValidatingWebhookConfiguration
metadata:
  name: registry
  namespace: hook-demo
webhooks:
- name: registry.example.org
  admissionReviewVersions: ["v1"]
  sideEffects: None
  clientConfig:
    url: https://policy.invalid/check
  rules:
  - operations: ["CREATE"]
    apiGroups: [""]
    apiVersions: ["v1"]
    resources: ["configmaps"]
YAML
kubectl describe nvwc registry -n hook-demo
kubectl create configmap probe -n hook-demo
kubectl create configmap probe -n hook-demo
kubectl describe nvwc registry -n hook-demo
kubectl admission pause -n hook-demo registry --for=15m
kubectl create configmap probe -n hook-demo
kubectl annotate nvwc registry -n hook-demo admission.k8s.io/paused-until-
kubectl create configmap retry -n hook-demo
```

Expect coverage one. Both initial creates fail with `hook-demo/registry/registry.example.org` and a safe destination error. Wait for WebhookCallFailed and lastError. The paused create succeeds and retry fails after removal. Restart all servers with the gate off against the same storage. Both aliases disappear from fresh discovery and retry succeeds. Re-enable, verify the configuration returns and a fresh create fails. Clean up with `kubectl delete namespace hook-demo`.

## Release measurements

Replay identical unrelated workload traffic with gate disabled and enabled after warmup, holding QPS, concurrency, hardware and policy population constant. Compare p99 admission latency across repeated runs and require a delta below 1 ms. Track first-deployment PCI coverage (100%), team outage recovery (≤15 minutes) and independent diagnosis without logs. Compare monthly cluster policy submissions and median enforcement delay against the pre-rollout baseline after two quarters (70% reduction and under one working day). Record platform outages separately.

## Operator rollout and rollback

Before enabling either phase, install and test a platform admission policy that reserves the team label, verification annotation and source bindings for the provisioning identity. Deny parent-map replacements that change protected keys. Verify ordinary namespace admins cannot alter routing, certificate trust or Secret ownership for approved recipients. Obtain recipient and credential owner approval for full reviews, including Secrets. Distribute identical grants to both phases on every replica.

Place this section under `namespacedWebhooks` in each webhook plugin configuration. This illustrative grant uses system trust. Replace sample UIDs with the live Namespace and Secret UIDs. For a Service, set `service: true`, specify the initial URL as `https://<name>.<namespace>.svc:<port>/path`, approve its namespace, name, port and path separately and verify who controls its endpoints.

```yaml
grants:
- sourceNamespaceUID: 46535c3e-0217-45a9-9195-09dddeb98e31
  verifiedTeam: payments
  kind: NamespacedValidatingWebhookConfiguration
  name: registry
  webhook: registry.example.org
  initial: https://review.example.org:443/check
  redirects:
  - https://secondary.example.org:443/check
  systemTrust: true
  secret:
    namespace: payments
    name: reviewer
    key: token
    uid: 1ef4fc8d-8bb4-40fa-b454-a608e994b3ae
```

For transfers, freeze writes in affected namespaces and drain outstanding reviews. Revoke old grants on every replica and remove old source configurations. Change both ownership keys through the trusted provisioner. Re-register with fresh approvals, check the first workload and confirm zero deliveries to former recipients before unfreezing.

For rollback, freeze affected writes, drain, disable the gate on every replica and remove explicit resource enablement. Confirm discovery and calls stop while platform denials still apply. Preserve storage. Before re-enabling, review grants and source UIDs again and repeat the isolation checks.

## Acceptance records

| Criterion | Owner | Baseline and window |
|---|---|---|
| SC-001 | Halvard platform lead | Compare monthly team-authored cluster policy counts and median working time from proposal to enforcement with the last full pre-rollout month for two quarters. Target 70% fewer and under one working day. |
| SC-002 | Quillon PCI lead | Inventory all payments namespaces before rollout. Reconcile daily for two quarters including each new namespace's first deployment. Require 100% enforcement. |
| SC-003 | Parallax on-call | Compare the prior quarter's blocked deployments with every outage during the next two quarters. Time first block to successful retry. Report platform outages separately and flag team outages over 15 minutes. |
| SC-004 | API performance owner | Run paired disabled and enabled trials on identical hardware and workload after warmup for ten minutes each. Compare unrelated namespace p99 with many teams. Require less than 1 ms increase. |
| SC-005 | Tenant leads and security reviewer | Record platform denials and recipient counts before each rehearsal. Each team registers, identifies a denial and diagnoses an outage without logs. Require zero unintended reviews and zero bypasses throughout each rehearsal. |

## Disposable-server trial, 2026-12-26

Run `go test ./test/integration/apiserver/admissionwebhook -run TestNamespacedWebhookRecovery -count=1 -v` with disposable etcd. The test uses a 1.39 binary and emulation version override because this checkout defaults to 1.38.

An ungranted recipient blocked a ConfigMap dry run in its source namespace. A dry run in default succeeded. The API identified the source, configuration, entry and destination authorization failure. The first successful retry after setting a 15-minute pause came 137 ms after the first blocked attempt in the initial restart run. Disabling the gate hid the configuration, and re-enabling it restored the same UID. The first dry run following pause removal failed closed. This measures the API recovery path only. The first Deployment in a newly provisioned PCI namespace and the longitudinal targets remain separate trials.

The capacity implementation counts both collection prefixes in one etcd snapshot and fences insertion with range revision comparisons. Both collections must use the same etcd backend and storage root. An unsuccessful transaction creates no persistent reservation. Removal frees capacity when the object disappears from storage.

In the expanded recovery run, two consecutive failures produced a WebhookCallFailed Event against the configuration UID. The observed status included a last-call timestamp, a sanitized error and coverage one. The retry succeeded in 667 ms including the wait for status and the Event. A separate two-server trial using shared etcd admitted exactly one of two simultaneous mixed-kind registrations at nine. Dry runs respected the cap, deletion restored a slot and the first dry-run ConfigMap in a new verified namespace was blocked on the second server. Removal of verification stopped that delivery.

For a matched-load sample, run `go test ./test/integration/apiserver/admissionwebhook -run '^$' -bench BenchmarkNamespacedUnrelatedAdmission -benchtime=1000x -count=3` against disposable storage. Report the enabled minus disabled p99 for each pair. The benchmark includes end-to-end dry-run overhead.

The first dry-run Deployment in a newly verified payments namespace was denied on a second server sharing etcd. Transferring the target, moving the source to match the new target, and returning the target alone all left the original configuration inactive. Restoring both memberships resumed enforcement. Removing target verification stopped it again. The recovery run with discovery, status authorization and metrics checks took 520 ms from initial failure to successful retry.

Two unpaced 1,000-request samples before sharing the empty snapshot between phases measured enabled/disabled p99 of 10.89/7.327 ms and 13.50/3.760 ms. Both missed SC-004. The storage microbenchmark at 200 iterations averaged 198 µs for a current namespace and 233 µs for a revision mismatch. Reproduce with `go test ./staging/src/k8s.io/apiserver/pkg/storage/etcd3 -run '^$' -bench BenchmarkNamespaceRevisionBarrier -benchtime=200x`. The end-to-end benchmark now seeds the 40 unrelated teams once and paces requests at 100 per second after 100 warmup requests.

The paced run used two 1,000-request samples per mode at 100 requests per second with one client. Enabled p99 was 13.81 and 15.71 ms. Disabled p99 was 8.189 and 6.791 ms. The increases were 5.621 and 8.919 ms. SC-004 remains unmet. A Go execution trace of the enabled run confirmed the revision barrier was used during steady-state requests. These short samples measure end-to-end dry runs and do not establish the ten-minute release criterion.

The race-enabled unit command passed 999 tests. The integration command passed 2,203 tests. Additional targeted trials verified an automated caller's identity and Pod Security rejection of a webhook-injected host network, rollback of an invalid patch under Ignore, and redaction in Metadata audit output.
