# Phase 0 Research: Image Signature & Attestation Verification Policy

Decisions behind [plan.md](./plan.md). Paths are relative to the repository root. Nobody was available for clarification, so items marked **Review** are judgment calls the owners should confirm.

## R1. API group and Go package placement

- **Decision**: New group `policy.k8s.io/v1alpha1`. Go packages are named `imageverification`: `staging/src/k8s.io/api/imageverification/v1alpha1`, `pkg/apis/imageverification`, `pkg/registry/imageverification`. The API package carries `+groupName=policy.k8s.io` and `+groupGoName=ImageVerification`.
- **Rationale**: The spec keeps the PRD's group name. The existing group `policy` already owns the `policy` Go packages, and `client-gen` derives the Go name from the first group segment, so both would become `Policy` without `+groupGoName`. `kube::util::group-version-to-pkg-path` (`hack/lib/util.sh`) would resolve the new group to `api/policy/v1alpha1`; it needs a special case like the one for `internal.apiserver.k8s.io`.
- **Alternatives**: `policy/v1alpha1` (different group from the approved one); `admissionregistration.k8s.io` (the more conventional home, contradicts the PRD). **Review**: API reviewers may still prefer it; renaming is cheap before the first release.

## R2. Built-in types, not CRDs

- **Decision**: Five built-in types: `ImageVerificationPolicy`, `ImageVerificationPolicyBinding`, `ClusterImageVerificationPolicyBinding`, `ImageTrustBundle`, `ClusterImageTrustBundle`.
- **Rationale**: The plugin needs typed informers at start-up, and field validation (PEM, patterns, CEL compilation, subject rules) and warnings go beyond CRD validation. A CRD also could be deleted, silently removing enforcement. `ClusterImageTrustBundle` avoids a clash with `ClusterTrustBundle`.
- **Alternatives**: CRDs for trust bundles only: two lifecycles for one feature.

## R3. A dedicated admission plugin, not the generic policy framework

- **Decision**: New validating plugin `ImageVerificationPolicy` in `plugin/pkg/admission/imageverification`, engine in `pkg/imageverification`. Use the client-go informers, `admission.Handler` readiness and the CEL environment directly; do not embed `generic.Plugin`.
- **Rationale**: `generic.policyDispatcher` sends all configuration errors through one failure policy and `CollectParams` honors `paramRef.namespace`. FR-026 and FR-033 forbid both. The framework also has no notion of an external call, an outage or a namespaced binding.
- **Ordering**: Listed after `podresize`, above the "webhook, resourcequota" marker in `AllOrderedPlugins`. It implements only `ValidationInterface`, so it sees the Pod after all mutation (FR-010) and runs before quota is charged. On by default, inert while the gate is off.
- **Alternatives**: Extend ValidatingAdmissionPolicy with CEL image functions: puts blocking network calls into CEL evaluation and exposes them to every policy. Extend `ImagePolicyWebhook`: a different contract, and still a webhook.

## R4. No new dependencies; narrow in-tree verifier

- **Decision**: Implement verification with the Go standard library and already vendored modules (`distribution/reference`, `cel-go`). Vendor nothing new.
- **Rationale**: `sigstore-go` v1.4.2 imports `sigstore/rekor` and `go-openapi/runtime` and `strfmt` from non-test code, and its module graph contains `go-openapi/{analysis,spec,strfmt,validate}`, `asaskevich/govalidator` and `pkg/errors`. All of these are in `hack/unwanted-dependencies.json`. `sigstore/sigstore` and `go-containerregistry` also bring large graphs into kube-apiserver. The accepted formats (R5) need ECDSA/RSA/Ed25519, X.509, SHA-2 and JSON, all in the standard library.
- **Cost, accepted knowingly**: This is security-critical code we own. Mitigations: small format list, fail closed on anything unknown, fuzz targets for every parser, interoperability fixtures produced by real cosign releases, and SIG Auth review. Listed under Complexity Tracking.
- **Alternatives**: `oras-go` is light (`go-digest`, `image-spec`, `x/sync`), but only four kinds of GET are needed, and the redirect, credential and error-classification rules (R7, R8) are the hard part and would be ours anyway. Upstream slimming of `sigstore-go` is the preferred Beta path. **Review**: SIG Auth and dependency approvers.

## R5. Accepted evidence formats

- **Decision**:

| Found through | Signature | Attestation |
|---|---|---|
| OCI referrers API, or its `sha256-<hex>` fallback tag | Sigstore bundle v0.3 holding a DSSE in-toto statement with predicate `https://sigstore.dev/cosign/sign/v1` | Sigstore bundle v0.3, DSSE, any other predicate type |
| `sha256-<hex>.sig` / `.att` tags | cosign simple-signing payload + annotations | DSSE envelope layer |

  Bundle "message-signature" content is not accepted. Only `sha256` image digests are supported. All others fail with a specific reason.
- **Rationale**: Bundles over referrers are cosign 3's default; the tag convention is cosign 1/2's. Both are required by FR-014. An attestation never counts as the signature FR-016 requires.
- **Note**: The cosign signature specification uses two annotation prefixes inconsistently. Fixtures from real releases decide; expected keys are `dev.cosignproject.cosign/signature` and `dev.sigstore.cosign/{certificate,chain,bundle}`.

## R6. Keyless: Rekor v1 evidence, verified offline

- **Decision**: Accept a Fulcio-style certificate only with a Rekor v1 signed entry timestamp (SET) embedded in the evidence. Verify the SET with a log key from the named trust bundle, check that the entry body refers to this exact signature, certificate and payload, then build the certificate chain **at the SET's integrated time**. Contact no Sigstore service during admission. Supported entry kinds: `hashedrekord` 0.0.1, `dsse` 0.0.1, `intoto` 0.0.1/0.0.2.
- **Rationale**: Embedded evidence satisfies FR-022, works air-gapped, and removes Rekor and Fulcio as admission-path dependencies. The Sigstore project announced on 2026-06-28 that the public instance keeps Rekor v1 as the default log "for the foreseeable future", so this covers the default signing flow.
- **Not in Alpha**: Rekor v2 entries and RFC 3161 timestamps (needs a CMS parser), and evidence without an embedded log entry. Each is denied with its own reason. Rekor v2 is a Beta criterion.
- **SCTs** are not checked: the accepted Rekor entry already contains the certificate, so a mis-issued certificate that is used here is publicly logged. **Review**.
- **Consequence for FR-033(b)**: with no trust-service calls, an outage can only come from a registry. The service URLs in cluster bundles (FR-024) identify the deployment in messages and audit; they are validated but not contacted.
- **Trust root distribution**: `sigstore-public` is an ordinary `ClusterImageTrustBundle` the operator installs from a documented manifest derived from Sigstore's TUF-distributed `trusted_root.json`. Compiling roots into the binary would tie root rotation to Kubernetes patch releases. Until it exists, keyless policies relying on it deny (FR-023).

## R7. Outbound network control

- **Decision**: One dedicated `http.Transport` with `Proxy: nil`, TLS 1.2+, and `net.Dialer.ControlContext` checking the resolved address on every connection.
  - Always blocked: loopback, link-local, multicast, unspecified, and known metadata addresses outside those ranges (`fd00:ec2::254`, `168.63.129.16`, `100.100.100.200`).
  - Blocked unless the host is literal in the matching pattern or a cluster trust bundle: RFC 1918, `100.64.0.0/10`, `fc00::/7`, `198.18.0.0/15`.
  - IPv4-mapped, NAT64 (`64:ff9b::/96`) and 6to4 addresses are unwrapped before checking.
  - The literal-host set travels in the request context and connections are never pooled between different permissions: the pool is keyed by building one transport per permission class (literal / non-literal).
  - Redirects are followed manually, at most 5, `https` only, `Authorization` dropped unless scheme, host and port are unchanged.
- **Rationale**: Checking the connected address defeats DNS rebinding. A proxy would hide the real destination, so proxy variables are ignored. Konnectivity egress has the same problem and is not used in Alpha. Both are documented limits.
- **Private token service or blob host** on a different name from the registry must itself be literal in the pattern list (e.g. add `gitlab.internal/**`).
- **Private CAs**: `--image-verification-registry-ca-file` adds roots to the system pool. The spec requires authenticated TLS, and its main persona uses `registry.helios.internal`, so some way to trust a private CA is needed.

## R8. Outage versus failure

- **Decision**: The engine returns `Pass`, `Fail(reason)` or `Outage`. Only `Outage` consults `failurePolicy`.

| Event on a host written literally in the matching pattern | Result |
|---|---|
| Connection refused/reset, dial timeout, temporary DNS failure or DNS timeout | Outage |
| No response headers within a **full** per-call budget | Outage |
| HTTP 5xx | Outage |
| 401, 403, 429, other 4xx; NXDOMAIN; TLS verification error; blocked address | Fail |
| Response started but body incomplete, malformed or too large | Fail |
| Overall deadline reached before the call got its full budget | Fail (`BudgetExceeded`) |
| Anything on a host that is not literal (including token and redirect hosts) | Fail |

  Per-call budget is `min(3s, timeout/3)`. If evidence already fetched satisfies the policy, an outage on another evidence source is irrelevant; otherwise it is an `Outage`, never "unsigned".
- **Rationale**: FR-033 requires tenant-inducible conditions to deny. 429 is inducible by a tenant, and so is a deadline eaten by a Pod with many images. A mixed Pod is denied if any image has `Fail`, whatever else is in outage.
- **Residual risk**: A tenant able to make a trusted registry return 5xx can trigger `Ignore`. Documented; `failurePolicy: Fail` closes it.

## R9. Image reference normalization

- **Decision**: Parse with `distribution/reference` (same parser as the kubelet via `pkg/util/parsers`), then lower-case the host and drop an explicit `:443`. Patterns get the same treatment and must begin with a host segment. An unparseable image in a Pod covered by any active binding is denied.
- **Rationale**: The library accepts `Registry.Helios.Internal/app` and `registry.helios.internal:443/app`; both reach the same registry and would otherwise dodge the pattern. Aliases (a second DNS name or IP for the same registry) cannot be detected; documentation recommends a catch-all `**` policy where that matters.

## R10. What changed on update

- **Decision**: Compare per slot: (container kind, container name) or volume name → image string. New slots and slots whose string changed are verified. Applies to `pods` and every Pod subresource, no subresource allow-list. Mirror Pods get no exemption.
- **Rationale**: A set comparison of image strings would let an ephemeral container reuse a never-verified image already present in the Pod. A mirror-Pod exemption would be an annotation any user can set.

## R11. Parameters and keys

- **Decision**:
  - A policy's keys are exactly one of: inline PEM, a `ClusterImageTrustBundle` name, or `delegation: Namespace`. Exclusive, so there is no question whether delegated keys add to or replace the policy's.
  - `paramRef` names a `ConfigMap` or `ImageTrustBundle`. ConfigMap keys come from the data key `keys.pem`; other entries are visible to expressions only.
  - `paramRef.namespace` exists only so that a foreign value can be rejected: unknown fields are normally dropped with a warning, which would silently turn a cross-namespace reference into a local one. For the same reason `ImageTrustBundle` has a `trustRoot` field that validation always rejects.
  - Creating a binding with `paramRef` requires `get` on that object, as ValidatingAdmissionPolicyBinding does (`pkg/registry/admissionregistration/validatingadmissionpolicybinding/authz.go`). Neither check looks at whether the object exists.
  - ConfigMaps and pull Secrets are read live through the loopback client; the five own types and Namespaces, ServiceAccounts come from informers.
- **Rationale**: Live reads avoid holding every ConfigMap and Secret in apiserver memory, and make key rotation immediate.
- **FR-019 reading**: "from a referenced ConfigMap" is met through delegation. A cluster-scoped policy pointing into a namespace's ConfigMap would hand cluster trust to whoever can edit it. **Review**.

## R12. Selectors that tenants cannot use to escape

- **Decision**: Policies and cluster bindings select by namespace only. Only the namespaced binding has a `podSelector`. A cluster binding has exactly one of `namespaces` (names) or `namespaceSelector` (`{}` means all).
- **Rationale**: Pod labels are tenant-controlled, so a Pod selector at cluster level would break FR-004. The two-form split also defines "names explicitly" for FR-012: only `namespaces` can cover `kube-system`, `kube-public` and `kube-node-lease`. Namespaced bindings in those three are inert and return a warning.

## R13. CEL

- **Decision**: A purpose-built environment: `environment.MustBaseEnvSet` extended with `predicate` and `params` (both dynamic). Nothing else from the request. Compile at write time (`NewExpressions`, or `StoredExpressions` for unchanged ones) and once per policy UID and generation at run time. `PerCallLimit` per expression, `RuntimeCELCostBudget` per image and policy.
- **Rationale**: The admission compiler always declares `object`, `request` and `namespaceObject`. Exposing them would force them all into the cache key (FR-017).

## R14. Verdict cache

- **Decision**: Two `LRUExpireCache` instances from `k8s.io/apimachinery/pkg/util/cache`: passing (8192 entries) and failing (2048). Key fields are in [data-model.md](./data-model.md#verdict). Failing keys add the namespace; lifetime is `min(30s, ttl)`. `Outage`, `BudgetExceeded`, credential, overload and loopback API errors are never stored. No single-flight.
- **Rationale**: Identity plus version in the key means a change misses immediately, with no invalidation protocol. Objects are identified by UID, so delete-and-recreate also misses. Single-flight would share one tenant's credential outcome with another; controllers' slow-start already creates one Pod first.
- **Accepted**: A shared pass can tell a tenant that a digest they already know is signed. The kubelet still needs their credentials to pull it.

## R15. Concurrency

- **Decision**: One slot per request needing external work: 32 overall, 4 per namespace. Wait at most 1 s (within the deadline), then return 429 `TooManyRequests` with a retry hint under `Enforce`. Up to 4 images in parallel within a request. Cache hits and out-of-scope Pods never take a slot.
- **Rationale**: Bounds sockets and memory (32 × 16 MiB evidence). Controllers retry 429.

## R16. Registry credentials

- **Decision**: Reuse `pkg/credentialprovider` and `secrets.MakeDockerKeyring`. Build separate keyrings for the Pod, ServiceAccount and API server so the order is explicit and the last can be withheld unless the host is literal. API-server credentials come only from `--image-verification-registry-config`; the default keyring's search of the working and home directories is not used. Try the next credential on 401/403 only; anonymous access is tried only if no credential matches.
- **Rationale**: Same matching rules as the kubelet, no accidental use of files in the apiserver container.

## R17. Guarding the skip annotation

- **Decision**: The plugin checks every create and update of `namespaces`, including `/status` and `/finalize`, whose strategies in `pkg/registry/core/namespace/strategy.go` do not reset annotations. If the annotation differs from the old object, require verb `manage` on `imageverificationexemptions.policy.k8s.io`, name = namespace, as a **cluster-scoped** authorization check.
- **Rationale**: Follows the synthetic-resource precedent of `ctbattest`. The empty namespace in the check means no RoleBinding can grant it, even one with wildcards. An exemption found in the informer is confirmed with a live read, so a stale cache cannot extend it.

## R18. Flags

- **Decision**: The three flags of FR-047 plus `--image-verification-registry-config` and `--image-verification-registry-ca-file`, in a new `ImageVerificationOptions` in `cmd/kube-apiserver/app/options` (Pods exist only there, not in the generic control plane). Handed to the plugin by an `admission.PluginInitializer` appended to `kubeInitializers` in `cmd/kube-apiserver/app/server.go`.
- **Rationale**: `pkg/kubeapiserver/options/plugins.go` says new plugins should not use flags, but the spec names them as user interface. Going through server options keeps them out of the plugin's package globals and gives start-up validation.
- **Gate on, API not served**: Alpha APIs also need `--runtime-config=policy.k8s.io/v1alpha1=true`. If the gate is on and any of the five resources is disabled, start-up fails with an error naming the flag. Otherwise informers never sync and every Pod is refused, or enforcement disappears silently. Consequence: `AllAlpha=true` without the runtime config must add `ImageVerificationPolicy=false`; test configurations need a sweep. **Review**.

## R19. Test registries

- **Decision**: `pkg/imageverification/testing` holds an in-process TLS registry, a private CA/log signer and evidence builders. Unit tests inject the address check. Integration tests bind the registry to the host's non-loopback address, named literally in the pattern, with the CA passed by flag; no production bypass exists.

## Sources

- [Sigstore: Rekor evolution (2026-06-28)](https://blog.sigstore.dev/rekor-evolution/), [Rekor v2 GA](https://blog.sigstore.dev/rekor-v2-ga/)
- [cosign bundle specification](https://raw.githubusercontent.com/sigstore/cosign/main/specs/BUNDLE_SPEC.md), [cosign signature specification](https://raw.githubusercontent.com/sigstore/cosign/main/specs/SIGNATURE_SPEC.md)
- [Tekton Chains OCI encoding](https://tekton.dev/docs/chains/oci-encoding-format/) (sole source for the cosign sign predicate type; confirm with fixtures)
- Module metadata and source of `sigstore-go` v1.4.2, `sigstore`, `go-containerregistry`, `oras-go` from `proxy.golang.org`
