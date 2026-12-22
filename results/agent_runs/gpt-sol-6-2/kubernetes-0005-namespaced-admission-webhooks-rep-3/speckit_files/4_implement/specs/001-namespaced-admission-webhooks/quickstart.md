# Validation guide

Run after implementation from the Kubernetes checkout. Use the repository Go toolchain and integration etcd setup. The integration package should own its TLS fixtures, egress and grant configuration, two-apiserver etcd test cases, and test clock. Use synthetic requests and test credentials.

```sh
make test WHAT=./pkg/apis/admissionregistration/validation
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/admission
make test-integration WHAT=./test/integration/apiserver/admissionwebhook
```

| Scenario | Expected outcome |
|---|---|
| Enable gate and alpha group-version, register namespaced mutating and validating configurations, create an eligible and an unrelated Namespace, and send matching requests. | Matching same-team workloads and authorized Namespace CREATE invoke team callbacks. Unrelated, excluded and ownership-changing requests produce zero team calls. |
| Run platform and team mutation and validation together, including an IfNeeded round. | Platform mutation precedes team mutation, ties follow configuration name and namespace then entry index, and validators see the final object. Pod Security can deny. An approved Namespace label persists and a patch changing protected fields is rejected. |
| Exercise a TLS fixture with an authorized Secret binding, redirects, revocation and two apiservers. | Only approved destinations receive a review or bearer token. Same-origin redirect limit is enforced. After effective revocation or ownership transition neither replica sends using previous authority. |
| Submit parallel creates across both types, dry-run creates, and delete/recreate cases. | Combined persisted count never exceeds quota and dry-run leaves usage unchanged. Namespaced admin and view have the documented permissions. |
| Fail, deny and time out callbacks, then pause with kubectl and advance the clock by 15 minutes. | Safe identifiers/categories appear, Ignore applies only to call failures, status and events update, platform policy still applies, and the paused configuration resumes at expiry. Audit retains the originating user and contains no team patch body or credential. |
| Restart with gate off and again with gate on against the same etcd. | Team admission stops while disabled and original configurations resume once re-enabled. |

For a manual smoke test on a disposable cluster, start kube-apiserver with `--feature-gates=NamespacedAdmissionWebhooks=true --runtime-config=admissionregistration.k8s.io/v1alpha1=true`, configure grants for a trusted test HTTPS receiver, and submit configurations using the [API contract](contracts/admission.md). Repeat with the gate disabled. Check callback counts at the receiver alongside kubectl output, status, events and configured audit output.

Run matched benchmark trials with an identical workload and request mix, including an enabled cluster with no registrations and enabled traffic outside the configured teams. Record p99 on the same hardware and confirm less than 1 ms additional admission latency against the gate-off baseline. Record callback counts independently for the team isolation acceptance criterion. The organization-wide adoption and incident targets require post-rollout observations. Use a timed recovery drill to validate the 15-minute recovery target before rollout.

## Implementation notes

The disposable integration servers use a v1.39 binary version and emulation setting. They exercise the enabled, disabled, and re-enabled gate against the same storage.

Grant writes use the control-plane `GrantStore` so that they participate in the same etcd transaction protocol as ownership and credential changes. Namespace UID grants authorize sends for the home Namespace. Cross-namespace sends require a team grant. Service grants bind the Service UID and approved EndpointSlice peers, including the destination port.

With RBAC, the platform can delegate assignment management through the `assign` verb on core `namespaces`. The feature requires Namespaces, Secrets, Services, EndpointSlices, and both webhook configuration kinds to share their etcd backend. Apply the same namespaced webhook settings on each participating apiserver.

## Validation results

The workspace ran 732 package tests with the race detector and passed the admission-webhook integration suite. It exercised the alpha resources on disposable v1.39 apiservers backed by shared etcd. The smoke tests covered discovery, create, status, describe, and pause. They also exercised cross-replica quota and revocation, Namespace patch restrictions, and gate restart.

The matched latency trial interleaved five batches of 128 dry-run ConfigMap creates per scenario and timed the server admission phases. Median p99 was 173 µs with the gate disabled, 163 µs with the gate enabled and no registrations, and 232 µs with an unrelated registration. The largest added p99 was 59 µs, and the unrelated receiver recorded zero callbacks.

The outage drill restored the blocked request about 1.82 seconds after detection by applying a 15-minute pause through kubectl. It advanced the test clock to verify expiry and resumption. SC-001 needs baseline and quarterly counts of team-authored cluster policies and the median time from rule submission to enforcement. SC-003 needs detection and first successful retry timestamps from eligible incidents after rollout.
