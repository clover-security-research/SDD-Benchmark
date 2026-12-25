# Research: Image Signature & Attestation Verification Policy

Decisions made for [plan.md](plan.md). Nobody was available to consult, so items marked **needs sign-off** were decided here and should be confirmed by the named owner.

## Findings in the current tree that shape the design

| Finding | Where | Consequence |
|---|---|---|
| `pods/dynamic` can add containers and, behind a gate, change volumes on a running Pod. The spec does not mention it | `podDynamicStrategy` in `pkg/registry/core/pod/strategy.go`, `ValidatePodDynamicUpdate` in `pkg/apis/core/validation/validation.go` | It is covered like `pods/ephemeralcontainers` (R3) |
| `namespaces/status` and `namespaces/finalize` updates keep annotation and label changes | `pkg/registry/core/namespace/strategy.go` | The exemption guard covers all three paths, not only `namespaces` (R12) |
| `distribution/reference` keeps host case and an explicit `:443` | `pkg/util/parsers/parsers.go` calls it | Both are normalized before matching, or `REGISTRY.helios.internal` evades a pattern (R5) |
| `sigstore-go` depends on modules this repository bans | `hack/unwanted-dependencies.json` | It cannot be vendored as is (R6) |
| The storage layer can run update admission more than once per request | `Store.Update` in the generic registry | The time budget is per request, not per call (R10) |
| Default admission plugins read parameters through `loopback` clients and lazy informers | `apiserver/pkg/admission/plugin/policy/generic` | Same pattern, with less memory (R4) |

## R1. API group, packages and serving

**Decision**: Add a new API group `policy.k8s.io/v1alpha1` in Go packages named `imageverification` (`staging/src/k8s.io/api/imageverification/v1alpha1`, `pkg/apis/imageverification`), with `+groupName=policy.k8s.io` and `+groupGoName=ImageVerification`. The version is off by default. If the feature gate is on and any of the five resources is not served, `kube-apiserver` refuses to start and names the missing `--runtime-config=policy.k8s.io/v1alpha1=true`.

**Rationale**: FR-001 fixes the group name. It is not the existing `policy` group, whose directory and internal package can hold only one group name. A directory name that differs from the group has precedent (`flowcontrol`, `apiserverinternal`). Without `+groupGoName`, client-gen would derive `Policy` and collide with the existing client. The startup check gives the spec's "served whenever the feature is enabled" while keeping the rule that alpha APIs are opt-in, and avoids a server that looks protected but is not.

**Alternatives considered**:
- Adding to the `policy` group: contradicts FR-001.
- CRDs: need separate installation, which the spec excludes.
- Turning the API on silently with the gate: breaks the alpha API convention.

**Needs sign-off**: API reviewers, for having both `policy` and `policy.k8s.io`.

## R2. Resource kinds

**Decision**: Five kinds. `ImageVerificationPolicy` (cluster), `ImageVerificationPolicyBinding` (namespaced), `ClusterImageVerificationPolicyBinding` (cluster), `TrustBundle` (namespaced), `ClusterImageTrustBundle` (cluster). None has a status subresource.

**Rationale**: Matches FR-001, FR-002, FR-003 and FR-025, and `ClusterImageTrustBundle` avoids `ClusterTrustBundle`. All validation happens on write, so there is nothing for a controller to report.

**Alternatives considered**: One binding kind with an optional scope is not possible, because a resource has exactly one scope.

## R3. Enforcement point and covered requests

**Decision**: A validating admission plugin, `ImageVerificationPolicy`, in `plugin/pkg/admission/imageverification`. It is on by default, does nothing unless the gate is on, and is ordered after `ValidatingAdmissionWebhook` and before `ResourceQuota`. It handles Pod create, and update of `pods`, `pods/ephemeralcontainers` and `pods/dynamic`. References are collected with `podutil.ContainerPairs` plus image volumes paired by volume name, and only new or changed ones are evaluated.

**Rationale**: Validating plugins run after all mutation (FR-010). Running late avoids outbound calls for Pods that cheaper checks reject, while `ResourceQuota` must stay last because it has side effects. The set of covered requests is fixed in code, so a policy author cannot leave a path out (FR-007).

**Alternatives considered**:
- Extending `ImagePolicyWebhook`: it is webhook delegation, and replacing it is out of scope.
- Reusing `generic.Plugin` from ValidatingAdmissionPolicy: it assumes one binding kind, arbitrary parameter kinds, author-chosen resource rules, and a failure policy that also covers configuration errors. FR-007, FR-026, FR-029 and FR-041 forbid each of those. Lower-level pieces are reused: the CEL environment, namespace matcher, warnings and audit helpers.
- A CEL function inside ValidatingAdmissionPolicy: network I/O inside CEL has no cost model.

**Notes**:
- Mirror Pods get no special treatment. Skipping them would create a bypass, and rejecting one does not stop the static Pod.
- OCI seccomp profiles (`SecurityProfileOCI`) are not images under FR-008 and are not covered. This is listed as a documented limit.

## R4. Policy, binding and parameter lookup

**Decision**: Typed shared informers for the five new kinds and Namespaces. ConfigMap parameters, ServiceAccounts and pull Secrets are read on demand through the loopback client. ConfigMaps and ServiceAccounts use `resourceVersion=0` (served from the watch cache), with one consistent read before concluding that a parameter is missing. The plugin rejects Pod requests until its informers have synced.

**Rationale**: A cluster-wide ConfigMap or Secret informer would duplicate a lot of memory and hold credentials in it. Secrets are read only on a cache miss, so the cached path stays fast (SC-003). Informers meet the one-minute rotation target (SC-007).

**Alternatives considered**: Lazy per-kind informers as in ValidatingAdmissionPolicy, rejected for the memory reason above.

## R5. Reference normalization and patterns

**Decision**: One package, `pkg/imageverification/reference`, is used by both API validation and admission. It parses with `distribution/reference`, then lowercases the host and strips `:443`. Pattern rules are in [contracts/api-v1alpha1.md](contracts/api-v1alpha1.md#image-patterns). A pattern must name a registry host. The single pattern `**` matches every image.

**Rationale**: Nodes use the same parser. The extra steps close two spellings that reach the same registry. `**` is needed because `*` covers only one host label (FR-011), and the spec assumes a policy can cover any registry.

**Limit to document**: Patterns match names. A registry reachable under another DNS name or IP address is a different name. Operators who need "nothing else may run" should use a `**` policy or restrict registries with ValidatingAdmissionPolicy.

## R6. Signature verification library

**Decision**: Implement verification in `pkg/imageverification/sigstore` with the Go standard library and already vendored `golang.org/x/crypto/cryptobyte`. No new modules. `opencontainers/go-digest` changes from an indirect to a direct dependency through `hack/pin-dependency.sh` and `hack/update-vendor.sh`.

**Rationale**: Resolving `sigstore-go` v1.4.2 in a scratch module showed that its `verify` and `root` packages import `go-openapi/analysis`, `spec`, `strfmt`, `validate`, `asaskevich/govalidator` and `pkg/errors`. All six are on the unwanted list. It also selects `grpc-gateway` v2.34.0, which this repository pins at v2.29.0, and adds the `rekor`, `rekor-tiles`, `go-tuf` and `in-toto` trees. The subset needed here is narrow and specified: X.509 chains, ECDSA/RSA/Ed25519 signatures, DSSE, RFC 6962 inclusion proofs, signed checkpoints, RFC 3161 timestamps and embedded SCTs.

**Risk**: In-tree security-sensitive code. Mitigations, all required before merge:
- Run the public `sigstore-conformance` vectors as checked-in test data.
- Fuzz every parser (bundle, trusted root, timestamp, SCT, checkpoint, manifest).
- Negative tests for each binding between entry, certificate, signature and digest.
- Review by SIG Auth and the Security Response Committee.

**Alternatives considered**:
- Exceptions for `sigstore-go`: reverses deliberate removals and enlarges the `kube-apiserver` binary and its CVE exposure. This is the fallback if reviewers reject in-tree verification.
- Splitting keyless into a separate process: brings back the webhook-style outage the feature removes.
- Key-based only for Alpha: Story 4 is in scope. It is delivered as a separate slice, so it can slip without blocking Stories 1 to 3.

**Needs sign-off**: SIG Auth and SIG Architecture (dependencies).

## R7. What counts as valid evidence

**Decision**:
- **Formats**: cosign simple signing (`sha256-<hex>.sig`), cosign DSSE attestations (`.att`), and Sigstore bundles v0.1 to v0.3, found through the referrers API, the referrers tag fallback, or cosign tags. All sources are read and merged.
- **Signature versus attestation**: Only simple signing, a bundle message signature over the image manifest, or a DSSE statement of type `https://sigstore.dev/cosign/sign/v1` satisfies "at least one valid signature" (FR-017). A signed SBOM or provenance does not.
- **Digest binding**: The signed payload must name the exact digest being evaluated (FR-014).
- **Time**: Keyless needs a Rekor signed entry timestamp or an RFC 3161 timestamp from the trust root, inside the certificate's validity period. Rekor v2 entries carry no trusted time, so they need the RFC 3161 timestamp. The log entry must match the same signature, key or certificate, and artifact hash.
- **SCT**: Required when the trust root lists certificate transparency logs.
- **Keys**: ECDSA P-256/P-384/P-521, RSA of 2048 bits or more, Ed25519. Key-based policies do not require a transparency log.

**Rationale**: These follow the Sigstore client specification. Checking a log entry without tying it to the signature is a known class of bypass.

## R8. Default trust root and endpoints

**Decision**: Embed a snapshot of the public Sigstore `trusted_root.json`. `--image-verification-default-trust-root` replaces it with a file, which is reloaded on change. There is no TUF client. Verification is offline except when a `ClusterImageTrustBundle` sets `rekorURL`. That endpoint is then queried only for signatures that carry no log evidence, and its answer is checked against the same trust root.

**Rationale**: FR-030 allows only registries, their token services and authorized endpoints, so background TUF fetches would need another exception. Offline verification also removes an outage source.

**Limit to document**: When the public instance rotates keys, new signatures fail until the operator updates the file or upgrades. This fails closed. A metric exposes the active root's hash and load time.

**Alternatives considered**: An in-process TUF client, rejected for the dependency and the extra outbound traffic.

## R9. Registry client, destinations and credentials

**Decision**: A small read-only OCI client in `pkg/imageverification/registry` on `net/http`.
- **Dialing**: Resolve the name, check every candidate address, then connect to the checked IP. This also applies to each redirect, token service and Rekor call. The dial uses the `ControlPlane` egress selector when configured, as OIDC does. Proxy environment variables are ignored, because the address checked must be the address used.
- **Always denied**: loopback, link-local, unspecified, multicast, and known cloud metadata addresses, including IPv4-mapped and NAT64 forms. Operator allow lists cannot re-enable these.
- **Redirects**: At most 3, HTTPS only. The client attaches credentials per host itself, since `net/http` would forward them to subdomains.
- **Credentials**: Reuse `pkg/credentialprovider` for matching. Order is Pod secrets, ServiceAccount secrets, then the server's own file. Anonymous access is used only when none match, as on nodes.

**Rationale**: FR-030 to FR-035 need control over dialing, redirects and body sizes that a general client does not give by default.

**Alternatives considered**: `go-containerregistry` and `oras-go`. Both add modules, and the dialer, redirect and limit logic would still be needed. A custom `CheckRedirect` alone does not cover DNS rebinding.

## R10. Time budget, concurrency and fairness

**Decision**:
- One deadline per API request, starting at first evaluation. It is shared by repeated admission calls for the same request, tracked in a small expiring map keyed by the request's `*audit.AuditContext`. The client-supplied audit ID is not used, because callers can choose it.
- Static checks (unparseable or tag-only references, configuration errors) run for every image before any network call. Images are then verified in parallel.
- Three limits, taken in the order namespace, registry host, server: 10, 25 and 50 concurrent image verifications by default. Each namespace may also have 100 waiting; more are reported as unavailable at once.
- If time runs out, unfinished images are "unavailable". A definite failure on any image still denies.

**Rationale**: FR-042 and FR-043. The namespace limit is below the registry limit, so one namespace cannot use up a shared registry's share, and one slow registry cannot take the whole server. The waiting limit keeps blocked requests from filling API Priority and Fairness seats.

**Alternatives considered**: The API Priority and Fairness queue set, which is much heavier than needed. Request coalescing was left out of Alpha, because a follower would inherit the leader's timeout and could fail open early.

## R11. Cache

**Decision**: `LRUExpireCache`, 4096 entries by default, holding only definite results. Key fields are in [data-model.md](data-model.md#verification-result). Anonymous results are shared; credentialed results include the Pod's namespace. Refused credentials and "not found" responses are not cached, because the credentials are an input that the key does not capture. Pass and fail use the same lifetime.

**Rationale**: FR-036 to FR-039. Using object UID and resourceVersion means any edit to a policy, binding, parameter or trust bundle takes effect as soon as it is observed.

**Consequence to document**: An image signed after a rejected attempt can stay rejected for one cache lifetime. Pipelines should sign before deploying.

## R12. Protecting operator intent from namespace owners

**Decision**:
- The plugin also validates writes to `namespaces`, `namespaces/status` and `namespaces/finalize`. Any change to the skip annotation, and creation with it, requires verb `manage` on `imageverificationexemptions.policy.k8s.io`, checked at cluster scope with the namespace name as resource name.
- The same permission is required for a label change that would remove a namespace from a cluster-level binding that currently selects it.
- `objectSelector` exists only on the namespaced binding. Policies and cluster-level bindings can narrow only by namespace.
- Cluster-level bindings skip `kube-system`, `kube-public` and `kube-node-lease` unless listed in `systemNamespaces`.

**Rationale**: FR-004 and FR-046. A Role inside a namespace can grant update on that Namespace object, so an annotation check alone leaves label edits as a bypass. Pod labels are chosen by the workload author, so an object selector on a cluster-level binding would be an opt-out. This reads FR-007's "narrow by namespace and object" as applying to match constraints and bindings together.

**Alternatives considered**: Allowing `objectSelector` everywhere with a warning, rejected because SC-002 asks for zero ways to weaken a policy. Limiting namespace selectors to `kubernetes.io/metadata.name`, rejected because it makes selection by environment label impossible.

**Needs sign-off**: PRD owners, for the label guard and the `objectSelector` restriction.

## R13. Trust source and parameters

**Decision**: `spec.trust` is a union of `keys`, `delegatedKeys` and `keyless`. `keys` holds inline keys or names a `ClusterImageTrustBundle`. `paramKind` is `ConfigMap` or `TrustBundle`. `delegatedKeys` requires `paramKind`, and for a ConfigMap names the data key that holds PEM keys. Parameters are otherwise only data for expressions. If a selector returns several objects, each must pass, as in ValidatingAdmissionPolicy.

**Rationale**: FR-015, FR-016, FR-026 and FR-028. Because delegation is a separate union member, supplying keys to a non-delegating policy has no effect by construction. Endpoints and roots have no field in `TrustBundle`, so they cannot be set there.

## R14. Failure classification

**Decision**: "Unavailable" is a closed list: DNS and connection failures, interrupted responses, HTTP 408, 429 and 5xx, the deadline, and local limits. Everything else is a failure, including certificate errors, 401/403, blocked destinations and exceeded limits. HTTP 501, 400, 404 and 405 from the referrers endpoint mean "not supported" and trigger the tag fallback. If one evidence source is unavailable, valid evidence from another still passes; otherwise the result is unavailable.

**Rationale**: FR-040 and FR-041. Go code returns a typed error and the zero value means failure, so a new error path fails closed.

## R15. CEL

**Decision**: A dedicated environment built on `environment.MustBaseEnvSet`, with variables limited to `image`, `signatures`, `attestations`, `predicate` and `params` (see [contracts/cel.md](contracts/cel.md)). New writes compile with `NewExpressions` and stored objects with `StoredExpressions`. Per-expression cost uses `PerCallLimit`, and the total per image, binding and parameter uses `RuntimeCELCostBudget`.

**Rationale**: FR-024. The admission CEL compiler exposes `object`, `request` and `authorizer`, which must not be available here.

## R16. Flags, plugin configuration and names

**Decision**: Three flags for the settings FR-052 requires. Everything else goes in the plugin's section of `--admission-control-config-file`. See [contracts/configuration.md](contracts/configuration.md).

**Rationale**: `pkg/kubeapiserver/options/plugins.go` says new plugins should not use flags, so flags are kept to what the spec demands. Flags are defined in `cmd/kube-apiserver/app/options` and reach the plugin through the initializer in `pkg/kubeapiserver/admission`.

**Needs sign-off**: The spec refers to flags "named in PRD §11" and metrics "named in PRD §12", but the PRD is not in the repository. The names in the contracts were chosen here and must be checked against it before the API is reviewed.

## R17. Residual risks accepted from the spec

- With `Enforce` and failure policy `Ignore`, a namespace owner can cause their own requests to fail open, for example by exceeding local limits or, under a wildcard host, by using a registry that never answers. FR-040 requires this behaviour. SC-001 and SC-002 therefore hold only with `Fail`. It is audited, counted, and warned about on write (FR-044).
- A binding that names a missing policy has no effect, as with existing admission policies, because objects may be created in any order.
- When storage retries an update, the audit record keeps the first decision, because audit annotations cannot be overwritten.
