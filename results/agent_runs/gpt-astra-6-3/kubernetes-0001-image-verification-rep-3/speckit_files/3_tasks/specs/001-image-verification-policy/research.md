# Phase 0 research

## API ownership and rollout

**Decision** Use a distinct imagepolicyconfig package with explicit groupName policy.k8s.io and groupGoName ImagePolicyConfig. Require the feature gate and explicit alpha runtime configuration. Use separate optional CRDs for trust material.

**Rationale** The existing pkg/registry/policy/rest provider serves policy/v1. The imagepolicy package already describes webhook reviews. A separate generated client avoids method collisions. pkg/controlplane/instance.go lists alpha versions as disabled. The checkout is newer than the target, so apply the v1.34 Alpha gate contract using local versioned APIs.

**Alternatives considered** Extending policy/v1 changes the wire group. Making policy itself a CRD loses native strategy validation. A single bundle CRD cannot have two scopes.

## Admission and configuration

**Decision** Follow pkg/kubeapiserver/options/{plugins,admission}.go and inject per-server options alongside generic client and informer initializers. Use shared typed policy and namespace informers, live named reads for parameters and access inputs, and dynamic reads for optional bundles.

**Rationale** Live reads observe rotations without a second cache and avoid watching all Secrets. A missing CRD cannot stall unrelated informer sync. Existing pkg/credentialprovider keyrings support registry matching.

**Alternatives considered** ImagePolicyWebhook delegates the decision externally. Node-local keyrings are unavailable on the control plane, so require explicit operator provisioning of equivalent providers.

## Verification dependencies

**Decision** Use distribution/reference and go-digest for parsing, bounded net/http OCI reads and a narrow offline adapter around sigstore-go for bundle, certificate and transparency verification. Adapt legacy cosign payloads and DSSE into verified inputs with standard Go crypto or maintained format libraries. Use the existing Kubernetes CEL environment and cel.dev/cel-go.

**Rationale** go.mod already carries reference parsing and CEL. Sigstore is a new dependency. Before pinning, test candidate versions against local Go, vendoring, supported proof formats and offline fixtures. Require caller-supplied trusted roots, time, transport and cancellation for every network-capable dependency. Fetch missing proof material through the restricted client.

**Alternatives considered** Importing a signing CLI adds unrelated commands and network defaults. Handwritten transparency verification duplicates security-sensitive library work. Unrestricted CEL on raw evidence would expose unverified claims.

## Reuse and partial failure

**Decision** Cache complete evidence verdicts only. Resolve tags and load current trust and credential identities first. Apply request actions after lookup. Use one parent deadline and bounded concurrent work.

**Rationale** Two teams may share policy and digest while disagreeing about trust. An interrupted search cannot establish absence. A completed negative result for one requirement remains decisive even if another lookup fails.

**Alternatives considered** Tag caching misses moves. Caching final admission responses suppresses per-request warnings and audits. Per-image timeouts multiply latency.
