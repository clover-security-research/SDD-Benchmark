# Validation after implementation

Run from the repository root with the checkout's Go toolchain, make and etcd on PATH. Use hack/install-etcd.sh if needed and follow its PATH output. These are planned test targets. No live registry, signing account or production cluster is required.

```sh
make test WHAT="./pkg/apis/imagepolicyconfig/... ./pkg/registry/imagepolicyconfig/... ./pkg/kubeapiserver/options ./pkg/controlplane ./plugin/pkg/admission/imageverification/..."
go test -race ./plugin/pkg/admission/imageverification/...
make test-integration WHAT=./test/integration/apiserver/imageverification
```

The integration package should start an isolated server and etcd storage, capture audit events and client warnings, install both bundle CRDs, and serve pre-signed fixtures from allowlisted local TLS endpoints with counters. Use a test CA, fake clock and separate team identities. Enable the gate and runtime version per the [contract](contracts/interfaces.md). Wait for observed policy updates before assertions. Repeat the disabled case on a fresh server.

| Scenario | Expected assertions |
|---|---|
| Disabled, unbound kube-system, unmatched references and explicit skip | Disabled behavior unchanged. Enabled bypasses make zero remote calls and distinguish no-match from exemption. Remove skip and observe enforcement. |
| Apply the example policy and bindings in two namespaces. Submit controller Pods and update ephemeralcontainers | Trusted builds pass with identical image fields. Unsigned regular or init images, wrong builders and wrong statement digests deny with policy and image. Mixed bindings retain every denial. |
| Cycle Audit, Warn and Enforce with repeated unsigned references | Audit captures all seeded failures. Only Warn produces one warning per distinct violation per request. Only Enforce denies. Compare audit, headers and metric deltas. |
| Alternate 100 pinned submissions across different team keys, reversing starting order. Rotate a local ConfigMap as its owner | All results follow current trust, including the first observed rotation within TTL. Cross-namespace references and cluster writes fail. Test missing parameter Allow and Deny. |
| Send 20 identical pinned requests within 5m to one server | One cold evidence fetch sequence and 19 hits. Repeat for negative results. Advance clock past TTL or change credentials and observe a miss. Move a tag and observe fresh resolution. Explicit digest wins. |
| Stall multiple cold lookups, then restore service | Shared 10s maximum wait. Fail denies, Ignore audits fail-open and increments counter. Known violations persist. Recovery immediately retries. |
| Exercise public and private root fixtures, OCI and legacy evidence, Pod authentication refusal then ServiceAccount success | Valid proofs and paired identities pass. Invalid proofs, split identities and untrusted chains deny under Enforce even with Ignore. Block disallowed redirects. Check captured output and destination requests for credential leakage. |

Use the [decision lifecycle](data-model.md) to distinguish cache misses from tag resolution. Tear down test servers and temporary stores after each run.
