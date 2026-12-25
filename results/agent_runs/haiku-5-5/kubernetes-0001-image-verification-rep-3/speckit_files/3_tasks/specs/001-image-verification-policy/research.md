# Research: Image Signature & Attestation Verification Policy

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

Each decision below was made without a human to answer questions, as the spec's Assumptions section permits. Each is listed in plan.md under "Spec changes this plan requires" where it changes the spec. Findings come from reading this checkout: `pkg/kubeapiserver/options/plugins.go`, `staging/src/k8s.io/apiserver/pkg/admission/plugin/policy/{validating,matching}`, `plugin/pkg/admission/imagepolicy`, `pkg/credentialprovider/secrets`, `pkg/features/kube_features.go`, `go.mod`, and `vendor/`.

## D1. FR-019: how operator enforcement survives namespace bindings

- **Decision**: Add `spec.activation` to `ImageVerificationPolicy` with two values. `Cluster` applies the policy to every namespace that is not exempt (FR-026, FR-027), and bindings cannot narrow, disable, or re-scope it. `Namespaced` applies the policy only where an active binding selects the namespace. Namespace owners can create bindings only in their own namespaces (FR-023), so a `Namespaced` policy is opt-in for tenants. A tenant cannot make `Cluster` enforcement stop applying by deleting or editing a binding, because bindings have no scope effect on those policies.
- **Rationale**: FR-019 requires that deleting or altering a binding cannot allow a Pod that cluster-level enforcement would deny. Making bindings irrelevant to scope for `Cluster` policies meets this without relying on RBAC protection of binding objects, which a tenant with namespace write access could otherwise undermine by changing RBAC or labels. The mechanism needs no change to RBAC of bindings themselves.
- **Alternatives considered**:
  - *Operator-owned bindings protected by RBAC only*: rejected. The tenant owns the namespace and can usually edit RBAC there, so protection is fragile.
  - *Binding label or finalizer that the plugin checks*: rejected. A tenant can remove it; the control is cosmetic.
  - *Cluster-level bindings (a cluster object that selects namespaces)*: this is what `Cluster` activation already is, but a separate kind adds API surface without benefit.
- **Consequence**: Edge case "namespace owner narrows scope" applies to `Namespaced` policies only. Spec change 2 in plan.md.

## D2. Where the API lives

- **Decision**: Add the four new kinds to the existing `admissionregistration.k8s.io/v1alpha1` group: `ImageVerificationPolicy` (cluster), `ImageVerificationPolicyBinding` (namespaced), `ImageTrustBundle` (namespaced), `ClusterImageTrustBundle` (cluster). Types go in `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go`.
- **Rationale**: ValidatingAdmissionPolicy and its binding already live in this group, use the same parameter-reference model, and have REST storage, RBAC rules, discovery and client-go plumbing. The new kinds reuse all of it. The group's v1alpha1 version is already served only when enabled through `--runtime-config`, so the Alpha gate and the API-version switch are both needed.
- **Alternatives considered**:
  - *New group `imageverification.k8s.io`*: clean naming, but needs a new group registration, RBAC wiring, discovery, and an API review for a new group. More reviewable as a separate proposal, not as an Alpha inside this change.
  - *CRDs out of tree*: rejected. The spec requires kube-apiserver behavior in the admission path and the repo's Alpha workflow is in-tree.
- **Consequence**: The REST storage for each new kind is installed only when `ImageVerificationPolicy` and `admissionregistration.k8s.io/v1alpha1` are both enabled.

## D3. Where enforcement runs and how it is ordered

- **Decision**: One in-tree admission plugin, `plugin/pkg/admission/imageverification`, that implements both the mutating and validating admission interfaces. It is registered in `pkg/kubeapiserver/options/plugins.go` and placed after `MutatingAdmissionWebhook` (and after `ImagePolicyWebhook`) in the ordered list, and before `ValidatingAdmissionPolicy`. Its feature-gate check follows the existing pattern used by `ValidatingAdmissionPolicy` in that file (registered always, active only when the gate is on).
- **Rationale**: The mutating phase runs after all other mutation, so the image references that are verified are the ones the Pod will be created with. The validating phase enforces what the mutating phase decided. Sharing the decision in the admission attributes avoids verifying twice.
- **Alternatives considered**:
  - *Verify only in the validating phase*: rejected because the decision annotation (D4) cannot be written during validation.
  - *Separate plugin for annotation and for enforcement*: rejected as two places holding one decision. One plugin is easier to keep consistent.
  - *Validating webhook*: rejected. It is out-of-process and cannot be the core admission feature shipped by the apiserver.
- **Consequence**: Verification runs during the mutating phase, and the plugin may also be reached for `dryRun` requests. Dry-run requests perform verification but record no annotation, which matches how apiserver treats dry-run writes.

## D4. Writing the decision annotation vs FR-009

- **Decision**: The mutating phase of D3 writes exactly one field, `metadata.annotations["image-verification.k8s.io/decision"]`, containing the JSON decision record (contracts/decision-annotation-and-audit.md). No other field is changed. This is a deliberate reading of FR-009 that must be confirmed in clarification (plan.md, spec change 1).
- **Rationale**: FR-030 and SC-009 require the decision on the Pod. Admission cannot annotate a Pod in the validating phase, so the only way to satisfy both FR-030 and FR-009's purpose (spec fields untouched) is a metadata-only mutation. The purpose of FR-009 is "image references, commands, and all other fields are left as submitted", and the annotation does not change any of those.
- **Alternatives considered**:
  - *Audit record only, no annotation*: rejected. FR-030 and SC-009 require the annotation.
  - *Annotation written by an external controller after admission*: rejected. It is not part of the admission decision and leaves a window where a Pod has no decision.
- **Consequence**: Ephemeral-container updates arrive on the `ephemeralcontainers` subresource, where metadata changes are discarded. For those requests the decision is recorded in the audit log and the warning only, not on the Pod. This is a documented limit, listed under spec change 1.

## D5. Signature and attestation libraries

- **Decision**: Use `github.com/sigstore/sigstore-go` for bundle parsing, Fulcio certificate chain verification, Rekor inclusion verification, and attestation (in-toto/DSSE) parsing. Pin it with `hack/pin-dependency.sh` and vendor it with `hack/update-vendor.sh`. Requires dependency approval.
- **Rationale**: Keyless verification requires Fulcio chain and Rekor proof handling that is large and security-sensitive. `sigstore-go` is the library maintained by the Sigstore project for this purpose, is Apache-2.0, and is what the spec's trust-root requirement (FR-012, custom TUF or endpoint roots) is designed around.
- **Alternatives considered**:
  - *Shell out to `cosign`*: rejected. It is an external binary in the control plane.
  - *Reimplement the verification with stdlib*: rejected for keyless and attestation paths. Possible for key-based signatures only (fallback below).
  - *Use `cosign` as a Go module*: rejected. It pulls in a large dependency tree compared with `sigstore-go`.
- **Fallback**: If dependency approval is refused, Alpha ships key-based signature verification with stdlib `crypto` only, and keyless and attestation requirements (FR-010 keyless part, FR-011, FR-014) move to a follow-up. This changes scope and needs a spec change.

## D6. Registry access and credential order

- **Decision**: Use `github.com/google/go-containerregistry` for manifests, blobs, the OCI referrers API, and the `sha256-<digest>.sig`/`.att` tag fallback used by older signing tools. Pull credentials are tried in the FR-015 order: the Pod's `imagePullSecrets` from the Pod's namespace, then the service account's `imagePullSecrets`, then cluster-wide credentials from a Docker config file named in plugin configuration (D10). Keyrings are built with `pkg/credentialprovider/secrets.MakeDockerKeyring`. The first credential that authenticates is used.
- **Rationale**: go-containerregistry is what the Sigstore tooling uses for the same protocol, so referrer and tag-fallback behavior matches. `MakeDockerKeyring` is the existing in-tree implementation for pull secret handling and already matches the "pod secrets, then defaults" order.
- **Alternatives considered**:
  - *Hand-written OCI client over `net/http`*: fewer dependencies, but it must reimplement auth challenges and the referrers API. Kept as a fallback if D5's dependency is refused.
  - *Kubelet credential provider plugins on the apiserver*: rejected. These are node-side plugins and would not be available on the control plane.
- **FR-016 handling**: Errors returned to the requester contain only the decision and the resolved digest for the requester's own reference. Registry auth failures are reported as "could not verify" without echoing registry paths or contents.

## D7. Tags and the cache

- **Decision**: Tag references always call the registry to resolve the tag (FR-008). Only digest-to-result decisions are cached (D8). A cache hit for a digest reference never calls the registry or a trust endpoint (FR-022). A tag reference that resolves to a cached digest still contacts the registry for the resolution.
- **Rationale**: A moving tag cannot be decided without asking the registry what it points to. Caching tag-to-digest mappings would be stale for moving tags, which FR-008 prohibits in effect.
- **Consequence**: SC-005 and US6 scenario 3 apply to digest references. This is spec change 3.
- **Alternatives considered**: *Cache tag-to-digest with a short TTL*: rejected. It violates FR-008 for the TTL window and is not required by the spec.

## D8. Cache key

- **Decision**: The cache key is a SHA-256 over: image digest; policy name and `metadata.resourceVersion`; binding name and resource version (or the empty value when none applies); the resource version of each trust-bundle or parameter object used; the effective timeout and trust root; and the namespace, when namespace-supplied trust is used (FR-025). The entry stores only `allow` or `deny`, never an error (FR-020). The entry expires after the TTL (FR-021).
- **Rationale**: FR-013 lists the inputs. Including the namespace prevents an allow decided with one namespace's keys from being reused in another (PRD problem the spec calls out in Assumptions).
- **Alternatives considered**: *Digest plus policy resource version only (PRD key)*: rejected. The spec's Assumptions already record this as a deviation.

## D9. Trust material objects

- **Decision**: Two kinds, `ClusterImageTrustBundle` (cluster-scoped) and `ImageTrustBundle` (namespaced). Each carries PEM public keys and an optional trust root (transparency-log, certificate-authority, optional mirror endpoints and roots). A policy references a cluster bundle by name. A binding references a namespaced `ImageTrustBundle` in its own namespace as its parameter (FR-002, FR-025).
- **Rationale**: FR-023 requires that namespace owners can supply keys without cluster-scoped permission, which needs a namespaced kind. A single kind cannot be both scopes. These two kinds mirror the Kubernetes pattern of separate cluster and namespaced objects.
- **Alternatives considered**: *ConfigMap or Secret as parameters, through the ValidatingAdmissionPolicy `paramKind` machinery*: rejected. It works for keys, but the trust root fields in FR-012 would be stringly typed inside a generic object, and validation at write time (FR-033) would be lost.
- **Consequence**: `ClusterImageTrustBundle` writes need cluster-scoped RBAC; `ImageTrustBundle` writes need namespace RBAC. SC-007 covers this.

## D10. Apiserver configuration and defaults

- **Decision**: Plugin configuration comes through the existing `--admission-control-config-file` (`AdmissionConfiguration`), under the plugin name `ImageVerificationPolicy`. It sets the default timeout (10 s), default cache TTL (5 min), default trust root (public Sigstore, used when the policy has none), and the cluster-wide Docker config file for registry credentials (D6). Fields follow the shape of `plugin/pkg/admission/imagepolicy/config.go`.
- **Rationale**: FR-035 requires apiserver-level defaults. Using the existing admission configuration file avoids new command-line flags for each setting.
- **Alternatives considered**: *Dedicated command-line flags*: rejected. There are several related settings, and the config file is the existing mechanism for plugin settings.

## D11. Release gate version

- **Decision**: Declare `ImageVerificationPolicy` with `Version: version.MustParse("1.39")`, Alpha, default `false`. The repository's newest feature gate versions are `1.38` and its newest changelog is `CHANGELOG-1.38.md`, so the in-development release is taken to be 1.39. The value must be confirmed against release tooling before merge.
- **Rationale**: The spec's Assumptions cite v1.34 from the PRD. That version is already released in this repository's history and is not the target. Setting an Alpha gate for a released version would be wrong.
- **Alternatives considered**: *Keep v1.34 as the PRD says*: rejected; the repository is past that release.

## D12. Predicate expressions and exemptions

- **Decision**: Predicate expressions are CEL, compiled with the environment that ValidatingAdmissionPolicy uses (`k8s.io/apiserver/pkg/cel`). The parsed attestation predicate is exposed as a map variable (`predicate`) with its `predicateType`, and the image's signature identity as `identity`. Expressions are type-checked when the policy is written (validation in `pkg/apis/admissionregistration/validation`), so an invalid expression is rejected by the API, not at admission time.
- **Exemptions**: The skip annotation `image-verification.k8s.io/skip: "true"` is read from the Namespace object only (FR-026, FR-028). Control-plane namespaces, including `kube-system`, have no verification policy unless opted in explicitly by a `Cluster` policy or a binding (FR-027).
- **Rationale**: Reusing the CEL environment keeps expression semantics consistent with the rest of admission. Type-checking at write time gives the actionable error the spec requires (FR-033 and AGENTS.md error-message rule).
- **Alternatives considered**: *A custom expression language*: rejected. It duplicates CEL.
