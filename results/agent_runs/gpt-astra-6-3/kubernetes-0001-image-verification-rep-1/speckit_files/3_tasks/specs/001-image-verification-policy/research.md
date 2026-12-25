# Phase 0 research

## API identity and activation

**Decision** Use verificationpolicy with groupName policy.k8s.io and groupGoName VerificationPolicy. Enable its Alpha resources by default only when gated on, respecting explicit resource disablement. Register a default-on validating plugin with an inert disabled path.

**Rationale** pkg/apis/policy/register.go owns the distinct group policy. Separate Go names preserve generated clients. pkg/controlplane/instance.go and pkg/kubeapiserver/options/plugins.go provide independent registration points.

**Alternatives considered** Extending policy/v1 changes the requested wire identity. ImagePolicyWebhook requires a remote decision service. Follow checkout APIs even where the PRD release label differs.

## Evidence acquisition

**Decision** Reuse distribution/reference, go-digest and image-spec. Evaluate and pin go-containerregistry for OCI transport and sigstore-go for bundle verification with its supported TUF client. Require compatibility tests for legacy cosign payloads and DSSE before accepting versions. Adapt legacy envelopes through supported verifier APIs. Use separate restricted HTTP clients for registry and trust.

**Rationale** vendor/modules.txt lacks these high-level clients. Library verification keeps chain, signature, signed log checkpoint and inclusion validation together. Bootstrap public metadata from pinned trusted material and private metadata exclusively from configured anchors.

**Alternatives considered** Shelling out to cosign introduces process and credential handling outside the admission context. Handwritten proof verification adds unnecessary risk.

## Selection and freshness

**Decision** Index bindings by namespace with client-go informers, wait for initial sync and use current API reads for referenced trust, credentials and namespace exemptions. Recheck binding and policy versions on selection. Use Kubernetes CEL environments with bounded cost and cache compiled programs by source and environment version.

**Rationale** Resource versions make rotation visible independently of result TTL. Policy selection follows informer observation. Dynamic JSON predicates support multiple schemas.

**Alternatives considered** Digest-only caching leaks trust across teams. Tag caching misses retargeting. Evaluating unsigned JSON or accepting arbitrary parameter GVRs expands tenant authority.
