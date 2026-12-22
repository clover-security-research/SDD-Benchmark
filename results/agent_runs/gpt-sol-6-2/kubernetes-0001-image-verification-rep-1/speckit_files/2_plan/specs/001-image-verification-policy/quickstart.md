# Quickstart | Validate the implementation

Run from the Kubernetes repository root after implementation. Use the checkout's Go toolchain and the standard integration-test etcd setup. Have the suite start a kube-apiserver with audit capture, a local TLS registry serving fixture evidence, and local trust endpoints with request counters and configurable stalls. Use fixture keys, certificates and proofs so the suite runs without public infrastructure.

```sh
make test WHAT=./plugin/pkg/admission/imageverification GOFLAGS=-v
make test-integration WHAT=./test/integration/imageverification
```

The integration suite should exercise the following cases through the API server. Use the [contract](contracts/api.md) for server configuration and expected responses.

| Exercise | Expected result |
|---|---|
| Start with default settings, then enable the feature and alpha API. Submit a Pod without a matching binding. | Discovery exposes the resources only when enabled and the unmatched Pod produces zero verification calls. |
| Activate Enforce and submit digest-pinned Pods with valid signatures and required provenance via direct API calls and a workload controller. Submit invalid evidence in each container class, including through the ephemeral containers subresource. | Valid images pass with references preserved. Missing or untrusted evidence denies admission and identifies the binding and image. A matching mutable tag is denied before registry contact. |
| Switch the same policy through Warn, Audit and Enforce against an unsigned image. Move a preview tag between digests and submit again. | Warn permits with a client warning, Audit permits with an audit entry, and Enforce denies. Preview records each observed digest. |
| Stall verification across several matching images and bindings. Repeat after restoring dependencies. | Fail denies and Ignore records fail-open within the shared ten-second default verification budget, allowing fixture scheduling tolerance. The next request retries. |
| Repeat a pinned successful request and advance the fixture clock past five minutes. Rotate one team's parameter and reuse the digest across two namespaces or credential contexts. | Eligible reuse adds zero dependency calls. Expiry and changes in trust, namespace or access context miss the cache. Retired keys cannot authorize under the new revision. |
| Attempt tenant changes to Required bindings and exemption labels, then apply an operator exemption. | Tenant changes fail. Operator-required checks remain effective independently of delegated bindings. The authorized exemption appears in audit. |
| Use private registries and trust roots. Try wrong issuer, wrong SAN, invalid proof and a private endpoint redirect outside the approved destination. | Trusted evidence passes. Invalid evidence fails and forbidden network destinations receive no requests or credentials. Verify OCI referrers and legacy Cosign tag fixtures independently. |
| Inspect audit events, warnings and metrics for overlapping bindings, parameter Allow and Deny, and exemptions. | Decisions remain individually visible with expected attribution and dispositions. Counters and duration metrics observe the same requests. |
