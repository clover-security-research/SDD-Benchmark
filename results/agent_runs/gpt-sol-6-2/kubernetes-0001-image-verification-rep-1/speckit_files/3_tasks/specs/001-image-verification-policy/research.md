# Research | Image verification admission

## Admission and API placement

- **Decision** — Add a Kubernetes-specific validating admission plugin and native alpha policy resources. Use the informer and matching patterns in `staging/src/k8s.io/apiserver/pkg/admission/plugin/policy` and kube-apiserver registration in `pkg/kubeapiserver/options`.
- **Rationale** — Validation sees the final Pod after mutation and works for Pods submitted by controllers. Typed storage gives both API kinds Kubernetes discovery, RBAC and watch semantics.
- **Alternatives considered** — The existing `imagepolicy` plugin delegates to a webhook. ValidatingAdmissionPolicy provides CEL evaluation but has no registry evidence transport. Kubelet verification would miss the admission warning and audit contract.

## Authority and trust

- **Decision** — Use an explicit Required or Delegated binding class with separate authorization for Required bindings, including updates and deletes. Keep the operator trust catalog in apiserver admission configuration. Use a namespaced TrustBundle CRD with a key-only schema for tenant inputs.
- **Rationale** — Separate authority preserves operator coverage even when normal namespace RBAC grants binding CRUD. Configuration fixes approved endpoints and roots outside tenant control.
- **Alternatives considered** — A binding label alone can be altered by a namespace writer. A tenant-configurable endpoint would let tenant data choose apiserver network destinations.

## OCI and Sigstore

- **Decision** — Wrap OCI distribution and Cosign/Sigstore Go verification APIs behind plugin-local interfaces. Discover OCI referrers and support legacy Cosign tags. Verify authenticated digest claims and use the configured trust snapshot for all proof and identity checks.
- **Rationale** — Discovery references identify candidates. Signed content supplies the digest binding. Bundle verification supports installations with private or offline trust material. [OCI Distribution Specification](https://github.com/opencontainers/distribution-spec/blob/main/spec.md) [Sigstore verification](https://docs.sigstore.dev/cosign/verifying/verify/) [Sigstore custom components](https://docs.sigstore.dev/cosign/system_config/custom_components/)
- **Alternatives considered** — Shelling out to Cosign complicates context cancellation and credential isolation. Implementing signature formats and transparency verification locally duplicates upstream security-sensitive logic.
- **Dependency integration** — Select compatible pinned releases after checking transitive dependencies against this checkout. Use `hack/pin-dependency.sh` and `hack/update-vendor.sh`. Keep the dependency out of public API types.

## Evaluation and caching

- **Decision** — Use Kubernetes CEL with a bounded dynamic JSON predicate and a single request deadline. Use a bounded local cache for successful digest verification only, with separate keys per effective binding and access context.
- **Rationale** — A dynamic predicate supports arbitrary attestation schemas. Success-only reuse lets newly published evidence take effect promptly. A preview tag needs fresh resolution before it has a digest key.
- **Alternatives considered** — Digest-only cache keys cross trust and access boundaries. Negative caching delays recovery from missing evidence. Per-image timeouts multiply the admission latency budget.

## Configuration naming

- **Decision** — Plan flags named `--image-verification-timeout`, `--image-verification-cache-ttl` and `--image-verification-default-trust-root`.
- **Rationale** — The supplied spec refers to three PRD settings but does not enumerate their exact spellings, and no PRD is present in the checkout. These names follow kube-apiserver flag conventions and carry the specified defaults.
- **Alternatives considered** — Admission configuration alone can hold trust catalogs and transport settings but would leave the three requested apiserver settings without explicit flags.
