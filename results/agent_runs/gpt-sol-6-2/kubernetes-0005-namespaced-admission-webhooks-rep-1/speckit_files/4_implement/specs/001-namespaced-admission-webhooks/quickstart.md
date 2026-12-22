# Validation Quickstart

Use the repository Go toolchain, a local etcd binary from `hack/install-etcd.sh`, and the existing API server integration TLS fixtures. Run from the repository root after implementing the plan.

```sh
hack/install-etcd.sh
export PATH="$PWD/third_party/etcd:$PATH"
make test WHAT=./pkg/apis/admissionregistration/... GOFLAGS=-v
make test WHAT=./staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook/... GOFLAGS=-v
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/... GOFLAGS=-v
make test-integration WHAT=./test/integration/apiserver/admissionwebhook
```

Use a disposable test API server with local TLS endpoints. For enabled cases set `--feature-gates=NamespacedAdmissionWebhooks=true` and `--runtime-config=admissionregistration.k8s.io/v1alpha1=true`. Load the operator policy through `--admission-control-config-file`. Give the test admin, editor and viewer their default namespace roles, use an authorized provisioner for membership writes, and track each endpoint's received reviews. Use the [interface contract](contracts/interfaces.md) for configuration and CLI inputs.

| Scenario | Fixture and action | Expected outcome |
|---|---|---|
| Local enforcement and object order | Register a validator and mutator. Create matching workloads as a developer and as a controller. Add platform mutation and final validation. Repeat outside coverage and with dry-run. | Team mutator sees platform changes. Final validators see the team result. Rejected images yield a safe identified denial. Outside coverage produces zero team calls. Dry-run follows side-effect settings. |
| Team membership and protection | Label 40 namespaces through the provisioner, add a new Namespace with the same team, and immediately create its first workload. Attempt unauthorized reassignment, then authorized reassignment. Attempt allowed and protected team mutations. | Team matches authorized CREATE and immediate workload. Unauthorized reassignment never dispatches on proposed membership. Authorized UPDATE uses old membership, and later workload requests use committed membership. Protected patches cannot change platform fields. Excluded namespaces receive no calls. |
| Destination and grant enforcement | Send a review to a delegated HTTPS fixture. Exercise allowed redirects and unapproved destinations, revocation, Secret rotation, malformed reviews and invalid TLS. | Approved recipients receive a v1 review and delegated credential. Unapproved hops receive neither. Revocation applies even with a cached credential. Rotation is visible within five minutes. Failures are categorized safely and respect failure policy. |
| Recovery and access | Time out a fail-closed configuration. Describe it, pause it as admin, and retry while a platform deny rule is active. Test expiry with a controlled clock, kind collisions and edit-only credentials. | Failure identifies the webhook. Pause affects only that configuration, expires automatically and requires configuration write access. Platform denial remains active. |
| API limits and rollout | Concurrently create both kinds near the shared quota across two servers. Verify limits, status isolation, audit for repeated invocations, and disable then re-enable against the same storage. | Combined successful creates stay within quota, paused configs retain coverage counts, status stays safe, invocations have distinct audit entries, and re-enablement restores stored configurations. |
| Latency | Run equivalent enabled and disabled representative loads against uncovered namespaces and report the difference in p99 admission latency after warmup. | Added p99 latency is below 1 ms. |

A policy can be embedded in the admission configuration or provided by the plugin entry's `path`. For example:

```yaml
apiVersion: apiserver.config.k8s.io/v1
kind: AdmissionConfiguration
plugins:
- name: NamespacedAdmissionWebhooks
  configuration:
    apiVersion: admissionregistration.k8s.io/v1alpha1
    kind: NamespacedAdmissionWebhooksConfiguration
    membershipWriters: [system:serviceaccount:platform:namespace-provisioner]
    namespaceLabels: [cost-center, classification]
    destinations:
    - subject: {team: payments}
      destination:
        service: {namespace: platform, name: policy, port: 443, path: /review}
    credentialGrants:
    - subject: {team: payments}
      destination:
        service: {namespace: platform, name: policy, port: 443, path: /review}
      secret: {namespace: platform, name: policy-credential, key: token}
```

Use a Service with a cluster IP or an explicitly approved HTTPS URL. Use an HTTPS URL rule for destinations represented by ExternalName Services. Policy reloads retain the last valid snapshot when a replacement file is invalid.

The uncovered-path fixture warms up 50 requests and measures the combined mutating and validating admission time for 300 dry-run requests per mode. In the local etcd run, admission p99 was 253.749 µs with the feature disabled and 278.643 µs with it enabled. The measured delta was 24.894 µs against the 1 ms target.
