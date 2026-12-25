# Validation after implementation

Use a disposable checkout build with Go 1.27, repository build prerequisites, etcd and test certificates. Run from the repository root. The named integration cases and benchmark are planned fixtures.

```sh
make test WHAT='./pkg/apis/admissionregistration/... ./pkg/registry/admissionregistration/... ./staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/... ./staging/src/k8s.io/kubectl/pkg/cmd/...'
make test-integration WHAT=./test/integration/apiserver/admissionwebhook KUBE_TEST_ARGS='-run TestNamespacedAdmissionWebhooks -v'
```

Require verbose output for each case below. An empty test selection is a failure. Have the fixture start two API servers against shared etcd, provision platform-policy grants per [contract](contracts/interfaces.md), trusted provisioning and tenant identities, recording TLS endpoints, audit and metrics capture and a controllable clock.

1. **Lifecycle.** Check absent discovery and zero calls when off. Enable both servers, verify aliases, create and describe both kinds, exercise view/edit/admin permissions and invalid fields. Race mixed creates at the tenth slot. Lower the limit and verify existing edits. Restart off then on and compare UIDs and enforcement.
2. **Coverage.** Provision two payments namespaces then 38 more. Submit disallowed Pods and Deployments immediately as developers, controllers, CI, GitOps and system:masters. Expect one Team configuration to cover all 40. Check zero unrelated deliveries for excluded, unverified, transferred and recreated targets. Replace all flag defaults and repeat. Verify local update/delete, mixed scopes, name ties, selectors and CEL.
3. **Mutation.** Record platform defaults before sidecar injection, resource defaults and IfNeeded rounds. Assert final validation and Pod Security denials. Verify business labels on Namespace create/update and reject ownership or security changes. Check other cluster operations produce zero calls.
4. **Delivery.** Exercise Service and external TLS, approved regional redirects, local and shared tokens and rotation within five minutes. Verify review fields and dry runs. Check unauthorized recipients receive zero bytes. Test fourth hop, missing key, TLS, timeout, malformed response, Secret permissions and explicit denial under both failure policies. Search captured diagnostics and audit for fixture token and patch markers, expecting none.
5. **Recovery.** Trigger two timeouts on one entry and inspect event, status, metrics and distinct audit outcomes. Verify safe denial, 404, expired credential and timeout diagnostics. Run the following against the fixture cluster with admin kubeconfig and an unambiguous failing configuration.

```sh
kubectl describe nvwc registry -n payments
kubectl admission pause -n payments registry --for=15m
kubectl get nvwc registry -n payments -o yaml
kubectl get events -n payments
```

Retry through the other server immediately. Independent denials persist. Advance the fixture clock 15 minutes and verify resumed calls and error clearing on success. Repeat with removal, ambiguous names and unauthorized or excessive pauses.

## Performance and field acceptance

Run the planned paired benchmark with test etcd running and identical traffic and namespace populations.

```sh
go test ./test/integration/apiserver/admissionwebhook -run '^$' -bench BenchmarkNamespacedAdmissionWebhooksUnmatched -benchtime=30s -count=5
```

Require reported enabled minus disabled p99 below 1 ms. Record first-request coverage and zero isolation violations. In trials measure diagnosis without logs and recovery without tickets within 15 minutes, separating platform incidents. Compare team cluster-policy submissions across two quarters before and after rollout for at least 70% reduction and median enforcement under one working day.

### Field measurement procedure

Freeze the rollout date, participating teams, working calendar and incident classification before collecting results. Compare the two full quarters immediately before rollout with the first two full quarters after rollout. Deduplicate policy requests by change ID, including retries and resubmissions. Count team-authored cluster policy submissions in each window and report 100 × (before − after) / before, reporting an undefined reduction for a zero baseline. For all team policy changes, pair first submission with the first observed enforcement probe by change ID. Report median working hours, the length of a working day and the count still pending. SC-001 requires at least 70% fewer submissions and a median below one working day.

For SC-003, link each affected deployment to its first failed admission and first successful retry. Include open blocks through the measurement cutoff. Report maximum elapsed minutes and every block exceeding 15 minutes, with separate counts for team outages and platform incidents requiring intervention. Record whether diagnosis required logs or recovery required a ticket. Retain timestamps and identifiers without admission payloads or credentials.

Both longitudinal results are pending observation.
