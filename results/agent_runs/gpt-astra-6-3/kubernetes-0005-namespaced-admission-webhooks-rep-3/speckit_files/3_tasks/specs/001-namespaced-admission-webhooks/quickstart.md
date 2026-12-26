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
