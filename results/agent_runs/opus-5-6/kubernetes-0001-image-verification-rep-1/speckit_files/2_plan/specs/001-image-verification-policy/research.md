# Research: Image Signature & Attestation Verification Policy

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

Each entry records what was chosen, why, and what was rejected. "Checked" means verified in this checkout or against the published module, not recalled.

## R1. API group, package and kind names

**Decision**: Serve a new API group `policy.k8s.io/v1alpha1`. Its Go package is `imageverification`: `staging/src/k8s.io/api/imageverification/v1alpha1` with `+groupName=policy.k8s.io` and `+groupGoName=ImageVerification`; internal types in `pkg/apis/imageverification`.

| Kind | Scope | Resource |
|---|---|---|
| `ImageVerificationPolicy` | Cluster | `imageverificationpolicies` |
| `ClusterImageVerificationPolicyBinding` | Cluster | `clusterimageverificationpolicybindings` |
| `ImageVerificationPolicyBinding` | Namespaced | `imageverificationpolicybindings` |
| `TrustBundle` | Namespaced | `trustbundles` |
| `ClusterImageTrustBundle` | Cluster | `clusterimagetrustbundles` |

**Rationale**: The spec fixes the group and three of the kinds. Checked: the existing `PodDisruptionBudget` group is `policy`, not `policy.k8s.io`, so these are two different groups that would share the Go path `api/policy` and the clientset name `PolicyV1alpha1`. `hack/lib/util.sh:group-version-to-pkg-path` strips `.k8s.io`, so it needs a special case like the one for `internal.apiserver.k8s.io`.

**Alternatives considered**: Adding `v1alpha1` to the `policy` group (wrong group name). `ClusterTrustBundle` (exists in `certificates.k8s.io`). `admissionregistration.k8s.io` (contradicts the spec).

## R2. Where the plugin lives and when it runs

**Decision**: A validating-only admission plugin, `ImageVerificationPolicy`, in `plugin/pkg/admission/imageverification`. In `AllOrderedPlugins` it goes after `AuthorizationConditionsEnforcer` and before `ValidatingAdmissionWebhook`. It is on by default but inert unless the feature gate is on.

**Rationale**: Validation runs after all mutation, so the final image references are checked (FR-010). Running after the conditions enforcer means a request that is not fully authorized never triggers outbound traffic. It departs from the "insert above here" comment, which concerns ordinary local checks; the position needs a short comment explaining why.

**Alternatives considered**: `staging/src/k8s.io/apiserver` (needs Pod types, credential code and new dependencies that generic API servers should not inherit). Before `ValidatingAdmissionPolicy` (pays for network calls on requests that a local policy would reject).

## R3. Reuse of the admission policy machinery

**Decision**: Reuse `generic.Plugin`, `generic.NewPolicySource`, `generic.CollectParams` and `matching.Matcher`. Write our own `generic.Dispatcher`.

- Run two policy sources, one per binding kind, merged by a small union `Source`. Each compiles policies independently, which is acceptable for Alpha.
- Do **not** use `generic.NewPolicyDispatcher`. Checked: it drops every configuration and parameter error when the failure policy is `Ignore`. That would turn a missing parameter, an invalid policy or an unsynced informer into an admit, violating FR-023 and FR-032.
- Treat every error from `CollectParams`, matching, `ConfigurationError` and compilation as a verification failure.
- Prefilter to Pods before calling `Plugin.Dispatch`. Otherwise an unsynced policy cache would block every resource in the cluster.
- `PodSpec`-less Pod subresources such as `pods/binding` are ignored by checking the object type.

**Rationale**: Same watch, compile, parameter and namespace-lookup behaviour as `ValidatingAdmissionPolicy` (G3), with failure semantics that match this spec.

**Dangling bindings**: A binding whose policy does not exist imposes nothing, as with `ValidatingAdmissionPolicy`. The policy holds the patterns and actions, so failing closed would have to block every Pod. Only cluster-level writers can delete a policy. Creating a binding to a missing policy returns a warning, and documentation says to update policies in place, not delete and recreate them. Before the first sync, Pods are rejected as "not yet ready".

## R4. Match constraints and changed-image detection

**Decision**: Policies and bindings expose only `namespaceSelector` and `objectSelector`. There are no resource rules, operations or CEL match conditions. The plugin handles Pod `CREATE` and `UPDATE` on every subresource and compares images by slot: `(container type, container name)` or `(volume, volume name)`. A slot that is new, or whose reference changed, is verified.

**Rationale**: FR-007 requires all operations and subresources, and configurable resource rules would let an author omit `pods/ephemeralcontainers` by accident. A slot comparison re-verifies an existing image when it is added as a new container, and leaves label, finalizer and status updates alone. `matching.Matcher` matches everything when `ResourceRules` is empty (checked).

**Mirror Pods** are not special-cased. Any user can set the mirror annotation, so skipping on it would be a bypass. Rejecting a mirror Pod does not stop the static Pod.

**OCI seccomp profiles** (`SecurityProfileOCI`, Alpha) are not covered. They are fetched from a registry but are neither run nor mounted, and FR-007 lists the covered fields. Flagged in plan.md for owner review.

## R5. Reference normalization and pattern matching

**Decision**: Parse with `github.com/distribution/reference` (already a direct dependency), after lowercasing the host. Drop a port equal to 443, comparing numerically, so `:443` and `:0443` cannot evade a pattern. Apply the same normalization to patterns. Images that do not parse count as in scope for every applicable policy and fail verification.

Wildcards: a final `*` or `**` matches one or more remaining characters, including `/`. A `*` elsewhere matches within one `/`-delimited segment. `**` elsewhere is invalid.

**Rationale**: The kubelet uses the same parser (`pkg/util/parsers`), so an unparseable reference cannot run, and failing closed loses nothing.

## R6. Sigstore verification library

**Decision**: Carry a trimmed fork of `sigstore-go` v1.4.2 in `third_party/forked/sigstore-go`, limited to `pkg/{bundle,root,tlog,verify}`, together with the few files it needs from `rekor`, `rekor-tiles` and `timestamp-authority`. Replace the generated Rekor v1 models with plain JSON structs. Fetch trust roots with `go-tuf/v2` directly.

**Rationale**: Checked by resolving the modules and against `hack/unwanted-dependencies.json`:

- `sigstore-go` v1.4.2 links `go-openapi/{analysis,spec,strfmt,validate}` and `asaskevich/govalidator`, all listed as unwanted.
- It requires `grpc-gateway/v2` v2.34.0. This repository pins v2.29.0 specifically to keep go-openapi out, and the dependency verifier reports a changed pin as a violation.
- All go-openapi use comes from Rekor v1's generated models, which are needed only to parse three log-entry types.
- The remaining building blocks do not link those modules or need a newer `grpc-gateway`: `go-tuf/v2`, `transparency-dev/merkle`, `sigstore/protobuf-specs`, `sigstore/sigstore/pkg/signature`, `digitorus/timestamp`.

A fork keeps reviewed verification logic and its upstream tests. `third_party/forked` has precedent here. A `README.md` in the fork records the upstream commit and every local change.

**Exit**: Delete the fork and depend on upstream when it no longer needs go-openapi.

**Alternatives considered**: Direct dependency (fails repository dependency policy; reconsider if SIG Architecture grants an exception). Writing verification from scratch (highest risk of a subtle bypass). A sidecar or webhook (violates SC-007). Key-only Alpha (drops User Story 4).

**Risk**: This is the largest cost in the plan. The project takes on tracking upstream security fixes. See Complexity Tracking.

## R7. Registry client

**Decision**: `oras.land/oras-go/v2` v2.7.1, with our own `http.Client` and credential function.

**Rationale**: It covers manifests, blobs, the referrers API and its fallback tag, with `MaxMetadataBytes` and `ReferrerListMaxPages` limits. Its needs, `go-digest`, `image-spec` and `x/sync`, are already vendored (checked). `go-tuf/v2` brings in part of `go-containerregistry` transitively; we do not use it as a client.

Its built-in realm check is not sufficient alone: it documents that it does not stop DNS rebinding, allows private addresses, and skips the check when the realm host equals the registry host (checked). R9 enforces the rule at dial time.

**Alternatives considered**: `go-containerregistry` as the client (more transitive dependencies, less control of the transport). A hand-written client (re-implements token authentication).

## R8. Signature and attestation formats

**Decision**: Accept both formats, from both discovery mechanisms:

| Format | Discovery | Binding to the image digest |
|---|---|---|
| Sigstore bundle v0.3 (DSSE in-toto) | Referrers API or fallback tag | A statement subject digest equals the image digest |
| cosign simple signing | `sha256-<hex>.sig` tag | `critical.image.docker-manifest-digest` equals the image digest |
| cosign DSSE attestation | `sha256-<hex>.att` tag | A statement subject digest equals the image digest |

cosign annotations are converted to a Sigstore bundle, so there is one verification path. A bundle counts as a **signature** only when its predicate type is `https://sigstore.dev/cosign/sign/v1`; any other predicate type is an attestation and never satisfies FR-011. The signature requirement and every attestation requirement are checked separately.

Verification options:

- **Keys**: `WithKey` and `WithNoObserverTimestamps`. ECDSA P-256/384/521, Ed25519, and RSA of 2048 to 8192 bits.
- **Keyless**: `WithTransparencyLog(1)` and `WithObserverTimestamps(1)`, plus `WithSignedCertificateTimestamps(1)` when the trust root has CT logs. Observer timestamps cover both Rekor v1 integrated time and Rekor v2 with a timestamp authority. Entries without embedded log proof fail; we never query Rekor.

**Identity matching** is our own code, because FR-014 is stricter than the library's matchers. The verifier runs with `WithoutIdentitiesUnsafe` and must be followed by our matcher in the same function, so no caller can obtain a verified result without it. The leaf certificate must have exactly one SAN, of type email or URI. The type is read from the certificate, never guessed from the string.

## R9. Outbound network safety

**Decision**: All outbound traffic (registry, token service, TUF) uses one guarded transport:

- HTTPS only, system roots plus an optional operator CA file, no environment proxy, no transparent decompression.
- `net.Dialer.ControlContext` checks the resolved address immediately before connecting, which defeats DNS rebinding.
- Always refused: loopback, link-local, multicast, unspecified, broadcast, and known metadata addresses outside link-local (`fd00:ec2::254`, `fd00:ec2::23`, `fd20:ce::254`, `100.100.100.200`, `168.63.129.16`). IPv4-mapped, NAT64 and 6to4 addresses are unwrapped first.
- Private (RFC 1918, ULA, `100.64.0.0/10`): refused unless the hostname appears literally in a loaded policy's image pattern or a `ClusterImageTrustBundle`.
- The allowed-host check also runs per request, not just per dial, so a pooled connection cannot bypass it. When a host leaves the set, idle connections are closed.
- Redirects: at most 5, HTTPS only, and `Authorization` removed whenever the host changes. Go's default keeps the header for subdomains, so this is explicit.

A refused address or a TLS verification error is a verification failure, not unavailability. Otherwise a tenant could trigger `Ignore` by pointing an image at a blocked address.

**Proxies and egress selectors**: Not supported in Alpha, because a proxy resolves the name itself and the address check could not be enforced. API servers that can only reach registries through a proxy cannot use the feature yet; documented as a limitation.

## R10. Registry credentials

**Decision**: Reuse `pkg/credentialprovider` for parsing and scope matching. Build one keyring per tier and try them in order: Pod pull secrets, ServiceAccount pull secrets, instance credentials (a Docker config file named in the plugin configuration), then anonymous. On 401, 403, 404 or 429, continue with the next credential. Try at most 8 credentials per image.

- Secrets are read live by name from the Pod's namespace with the loopback client. The API server does not cache cluster secrets for this.
- Separate keyrings are needed because `TrackedAuthConfig.Source` is populated only when `KubeletEnsureSecretPulledImages` is enabled (checked), so it cannot be used to tell tiers apart.
- Continuing after 429 stops a tenant's own throttled account from triggering fail-open. The result is "unavailable" only if a non-tenant credential or anonymous access is also unavailable.
- Unlike the kubelet, a malformed pull secret is skipped and not fatal; the remaining credentials are still tried.

Exec credential provider plugins are out of scope for Alpha. Documentation says instance credentials should be no broader than node credentials, because denials reveal resolved digests.

## R11. Caching

**Decision**: `k8s.io/apimachinery/pkg/util/cache.LRUExpireCache`, 10,000 entries, holding only final per-policy results. The key is a SHA-256 over length-prefixed fields:

- repository and digest
- policy UID and generation
- parameter GVK, UID and resourceVersion, or "none"
- trust-root content hash, or "none"
- credential scope: `shared`, or the namespace name if a tenant credential was used

Lookup tries the `shared` key and then the namespace key. Passing results live for the configured TTL (default 5m). Failures live for the shorter of the TTL and 30s, which limits the "signed just after being denied" delay.

Never cached: unavailability, concurrency rejections, refused credentials, missing images, and tag-to-digest resolutions.

**Rationale**: UID as well as generation means delete-and-recreate cannot revive a result. Refused credentials and missing images depend on inputs outside the key. Expressions see `image.reference` as `repository@digest` with any tag removed, so they cannot depend on something the key omits.

## R12. Timeouts, budgets and concurrency

**Decision**:

- **Image timer**: starts when an image begins executing, not while queued, and covers all policies for that image. Default 10s. Expiry means *unavailable*.
- **Request budget**: the smaller of 30s and the request deadline less 3s. Create requests are capped at 34s (checked), so this leaves room to respond. Expiry means *verification failure*. The two are distinguished with `context.WithTimeoutCause`; if both have expired, the budget wins.
- **Per request**: 4 images in parallel.
- **Per instance**: 32 verifications, 8 per namespace. Waiting requests: 128, 32 per namespace. Exceeding a limit is a 429 under `Enforce`.
- **Memory**: a 256 MiB weighted semaphore over descriptor sizes, acquired before download.
- **De-duplication**: concurrent identical work is shared with `singleflight`, on a context detached from the first caller. The key includes the namespace and the exact credential set, so tenants never share in-flight work.

**Rationale**: One timer per image across policies is what makes SC-005 (11s) achievable when several policies match. Limits on waiting requests bound how many priority-and-fairness seats an outage can hold, which protects unrelated traffic. No circuit breaker in Alpha: it would be a cached unavailability outcome in all but name (FR-031).

**Content limits** (exceeding any is a verification failure): manifest or index 4 MiB; blob 8 MiB; 16 MiB per image in total; 32 signature and 32 attestation candidates; 4 referrer pages; JSON depth 64; CEL `PerCallLimit` per evaluation and `RuntimeCELCostBudget` per image and policy. Counts and declared sizes are checked before blobs are downloaded, so hostile content is rejected as such and not as a timeout.

## R13. Trust roots

**Decision**: `trustRoot` on a keyless policy names a `ClusterImageTrustBundle`; otherwise the operator default applies; otherwise public Sigstore. A root is either an inline Sigstore `trusted_root.json`, or a TUF mirror URL plus its initial `root.json`.

TUF roots are fetched on first need by a policy, then refreshed every 24h in the background with in-memory storage. The last good root is kept if a refresh fails, until its TUF metadata expires. No usable root because of a fetch failure means *unavailable*; a missing or malformed trust object means *verification failure*. The public client is created only if some loaded policy resolves to it, so private-root clusters never contact public Sigstore.

**Rationale**: `trusted_root.json` is the ecosystem's standard form and covers Fulcio, Rekor, CT log and TSA material in one document. No Rekor or Fulcio endpoint is needed because all proof comes from the bundle.

## R14. Operator configuration

**Decision**: An `ImageVerificationConfiguration` object (`imageverification.admission.k8s.io/v1alpha1`) loaded through `--admission-control-config-file`. No new flags. Contract: [contracts/configuration.md](./contracts/configuration.md).

**Rationale**: `pkg/kubeapiserver/options/plugins.go` says "No new plugins should use CLI flags to configure themselves". `EventRateLimit` is the pattern to follow.

## R15. Feature gate and API enablement

**Decision**: `ImageVerificationPolicy` in `pkg/features`, Alpha, off by default, version 1.38. The API group version is also disabled by default, so operators additionally set `--runtime-config=policy.k8s.io/v1alpha1=true`. If the gate is on but any of the five resources is not enabled, kube-apiserver refuses to start and names the missing setting.

**Rationale**: Without that check the informers would never sync and every Pod would be rejected as "not yet ready". The check uses the merged resource configuration in `cmd/kube-apiserver/app`, not string matching on the flag, so `api/alpha=true` works too. It is skipped when the plugin is disabled.

## R16. Namespace exemption

**Decision**: The plugin guards all `Namespace` creates and updates, including `status` and `finalize`. If the new object has `image-verification.k8s.io/skip: "true"` and the old one did not, the user must be allowed verb `use` on `policy.k8s.io` resource `imageverificationexemptions`, name = the namespace. The check is made with an **empty** namespace attribute.

**Rationale**: RBAC treats requests on a Namespace object as inside that namespace, so a RoleBinding could satisfy a check that set it. An empty namespace requires a ClusterRoleBinding. The virtual resource follows the existing `signers`/`attest` pattern. This check does not wait for policy informers. Only the exact value `"true"` exempts.

## R17. Reporting

**Decision**: One audit annotation, written once per request in a `defer`, containing JSON for all policies. Warnings go through `warning.AddWarning`. Controller-level suppression uses a second LRU keyed by namespace, controller owner UID and message hash. Contract: [contracts/observability.md](./contracts/observability.md).

**Rationale**: `AddAuditAnnotation` keeps the first value for a key and drops later ones (checked), so incremental writes would lose data. `Store.Update` can repeat validation after a conflict; in that rare case the first attempt's record is kept.

Messages are assembled from a fixed reason list plus policy name, image and digest. Library errors, URLs, CEL error text and response bodies go nowhere, because redirect URLs can carry signed tokens and CEL errors can quote attestation content (FR-026).

## R18. Residual risks for owner review

1. **`Ignore` with a wildcard registry host** (such as `**`): a tenant can host a registry that serves nodes but not the API server, and so obtain fail-open. FR-032 requires `Ignore` to cover this and SC-003 says tenants must not be able to do it; both cannot hold. The plan follows FR-032 and adds a write-time warning for this combination. SC-003 holds with `Fail`, or for `Ignore` while the named registries are available.
2. **D1 to D11** in the spec have not been confirmed by the product and security owners.
3. **The fork (R6)** and new dependencies need SIG Architecture and SIG Auth approval, and the feature needs a KEP, before merging upstream.
