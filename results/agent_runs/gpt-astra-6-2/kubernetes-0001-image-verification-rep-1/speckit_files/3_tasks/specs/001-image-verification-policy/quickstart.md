# Validate image verification

Run from the checkout root after implementation. Use the Go toolchain declared in go.mod, the standard Kubernetes build prerequisites and an available loopback port range. Install the repository's integration-test etcd if needed.

```sh
hack/install-etcd.sh
export PATH="$PWD/third_party/etcd:$PATH"
make test WHAT='./plugin/pkg/admission/imageverification/... ./pkg/apis/verificationpolicy/... ./pkg/registry/verificationpolicy/...'
make test-integration WHAT=./test/integration/apiserver/imageverification GOFLAGS=-v
```

The proposed integration package owns setup and teardown. It starts a single test apiserver with the feature gate and policy.k8s.io/v1alpha1 runtime config enabled, creates two namespaces and scoped users, installs the bundle CRDs and starts loopback TLS registry and trust services. Use generated test-only keys and local signed fixtures for OCI referrers and legacy cosign evidence. Provide registry request counters, controllable delays, a capturing audit backend, client warning handler and a metrics reader. No public Sigstore account or registry credentials are required.

| Exercise in the integration run | Expected observation |
|---|---|
| Start gate-off and gate-on servers, inspect discovery, then create unbound Pods in default and kube-system. | Only the enabled API is discoverable. All unbound requests pass with zero registry reads. Gate-on audit records say no match. |
| Bind production policy, submit mixed-image Pods directly and via a Deployment with the controller running. Update a regular image, then add an unsigned ephemeral image through the subresource. | Passing pinned references remain byte-for-byte identical. Direct and controller-created Pod requests deny a failing selected image, including init/ephemeral cases. The Deployment object itself is admitted. |
| Submit unsigned and wrong-builder fixtures in Audit, Warn and Enforce. Move a tag between two submissions and submit tag-plus-digest. | Verify annotation, deduplicated warning and denial respectively. Tag lookups track the move even on warm cache, Enforce requests digest pinning, tag-plus-digest uses the submitted digest. |
| Bind different local keys in A and B. Warm both caches, rotate only A, replace a Secret, then expire the cache clock. | B stays independent. A observes its new key within the old TTL. Warm equivalent pinned requests add zero evidence reads. Secret revision changes and expiry cause fresh retrieval. |
| Select private keyless trust and submit approved, mixed issuer/SAN, untrusted-chain and invalid-log-proof cases. Include missing, malformed and wrong-digest predicates. | Only qualifying evidence satisfies each rule. Check registry and private service counters and assert no public egress. |
| Delay multiple registry operations beyond the shared deadline. Repeat with Ignore, Fail and an independently denying binding. Restore the registry. | Elapsed verification respects one 10s budget within harness scheduling tolerance. Audit and fail-open counter expose Ignore. Fail and independent denials win. Recovery triggers a fresh lookup. |
| As tenant, attempt cross-namespace parameters, mandatory binding removal and namespace exemption. As operator grant exemption. Remove a referenced parameter under both missing actions. | Unauthorized changes fail. Authorized exemption and missing-Allow skips are audited. Missing-Deny rejects. |
| Require registry authentication and exercise Pod, ServiceAccount and scoped instance credentials, including an unauthorized destination redirect. | First authenticating credential in the correct scope wins. Unauthorized destinations receive no credentials. Responses, annotations and metrics contain no secrets. |

Use the [admission contract](contracts/admission.md) for metric names and precise response semantics and the [data model](data-model.md) for resource scopes and rotation identities. These commands target the planned implementation package.
