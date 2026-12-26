# Phase 0 research — Image verification at Pod admission

## API ownership and admission integration

**Decision.** Register a distinct built-in API group named `policy.k8s.io` for the policy and binding. Keep the admission implementation in the Kubernetes root module. Install the two parameter bundle kinds as structural CRDs with distinct scopes and use dynamic clients for them. Use the binding namespace as a hard applicability boundary before evaluating the existing admissionregistration matcher.

**Rationale.** The existing `staging/src/k8s.io/api/policy` serves the historical group named `policy`. Changing its group name would change existing API identities. The existing policy matcher lives in `staging/src/k8s.io/apiserver/pkg/admission/plugin/policy/matching`. Kubernetes-specific internal Pod types and credential helpers live outside staging. Match and validate the complete resulting Pod after mutation, including ephemeral-container updates. An API server must wait for initial policy and binding informer sync before treating their lists as authoritative.

**Alternatives considered.** Extending ImagePolicyWebhook would impose a separate service and protocol on every installation. A controller reconciling Deployments could neither decide a synchronous Pod admission nor cover direct ephemeral-container updates.

## Image normalization, evidence discovery and signature verification

**Decision.** Use `pkg/util/parsers.ParseImageName` to retain canonical repository, tag and digest separately. Match the complete canonical reference (including the default tag on a bare name) before any registry IO. For tag-only matches, resolve the manifest or index digest once per submission and access context. For tag-plus-digest, verify the submitted digest directly. Query OCI referrers for that subject and consider legacy cosign signature and attestation tags if requirements are still unsatisfied. Paginate referrers within the request budget. A reachable, unsupported referrers API may fall back to tags.

**Rationale.** Registry metadata and tag names locate candidates. Only authenticated signed contents bind an image signature or an in-toto subject to the exact manifest digest. Use go-containerregistry for transport, cosign's Go verification routines for legacy payloads and sigstore-go for modern bundles. Isolate these packages behind the admission verifier. Supply explicit trust material and transports. For keyless evidence require a validated chain at the authenticated signing time, verified inclusion proof and checkpoint against the selected log trust, then exact issuer and full SAN match from one identity entry. Match literal characters literally, including periods in email domains. Evaluate each candidate independently. A valid image signature and one qualifying attestation for each requirement may come from different trusted signers. [go-containerregistry](https://github.com/google/go-containerregistry) · [cosign](https://github.com/sigstore/cosign) · [sigstore-go](https://github.com/sigstore/sigstore-go)

**Alternatives considered.** The checkout vendors OCI descriptors and digest parsing but lacks the Sigstore verifier and registry client above. An external CLI per image would add binary distribution, process management and credential handoff to the API server. Pin compatible library releases with `hack/pin-dependency.sh`, update with `hack/update-vendor.sh` and check Go/toolchain and module compatibility before integration.

## Credentials, roots and network destinations

**Decision.** Use ordered credential candidates from the admitted Pod, its ServiceAccount and explicit per-instance registry config, in that order. Read referenced Secrets in the Pod namespace. Apply the existing `pkg/credentialprovider/secrets` parser and registry/path keyring lookup separately per ordered source. Retry the next applicable candidate on authentication rejection. Permit anonymous reads for public repositories. Exhausted authentication or authorization is indeterminate because the service did not establish whether evidence exists.

**Rationale.** Version the ordered source identities, including the instance credential generation. Use separate transports for registry and trust services. Restrict registry credentials and challenge token exchange to explicitly authorized HTTPS origins for that registry and token audience. Check pagination, artifact links and every redirect against the appropriate destination policy before making the next request. Reject URL userinfo, unauthorized ports and scheme changes. Fetch service data only from operator-authorized Rekor, Fulcio and optional TUF destinations. Authenticate TUF updates from an operator-provisioned initial root and select explicitly configured private roots and mirrors without public fallback.

**Alternatives considered.** Ambient Docker credential helpers and SDK default clients would obscure which identity or endpoint supplied evidence. Treating an unreachable or unauthorized repository as empty would incorrectly turn an outage into a definitive violation.

## Predicates, outcomes and bounded work

**Decision.** Extend the versioned CEL environment under `staging/src/k8s.io/apiserver/pkg/cel/environment` with a JSON predicate variable. Compile expressions at policy admission and cache programs by policy UID and resourceVersion. Require boolean results. Verify a signed statement's subject and predicateType before evaluating its predicate. Missing fields, malformed payloads, false or nonboolean results do not qualify that candidate. Bound response bytes, candidate processing, expression cost and transport work. If a resource or time limit interrupts an otherwise incomplete search, return indeterminate.

**Rationale.** A request-wide deadline, bounded worker pool and context-aware HTTP, CEL and queue operations cap elapsed time across all images and bindings. Start no new reads after expiry. Preserve completed findings, classify unfinished work per binding and combine dispositions with any denial taking precedence. A completed search with missing or invalid qualifying evidence is a violation. A search interrupted after all requirements were already proven can still return verified.

**Alternatives considered.** Per-image deadlines would multiply latency by Pod size. Applying failurePolicy to invalid signatures would change the meaning of Enforce during ordinary verification.

## Cache ownership, invalidation and audit

**Decision.** Start with a bounded process-local LRU with absolute TTL for complete verified and violation results, following `plugin/pkg/admission/imagepolicy/admission.go`. Key by canonical repository and digest, policy UID/version, binding identity/version, parameter scope/UID/version, effective root and endpoint generations, namespace and ordered credential-access context. Include ServiceAccount UID/version, Secret UID/versions and instance credential generation. Treat unresolved input state as ineligible for a lookup. Compare input generations before publishing a completed result. Do not cache missing-parameter skips, exemptions, transient failures or incomplete searches.

**Rationale.** Looking up a pinned digest requires only local configuration and Kubernetes inputs before the hit. Caching evidence findings independently of an admission response lets each request emit its own disposition, sanitized audit annotation and deduplicated warnings. Credential rotation, root refresh, policy promotion, registry repository and delegation changes isolate previous results. Absolute expiry bounds reuse when remote evidence alone changes.

**Alternatives considered.** A cross-server cache adds distributed consistency and secret-context handling. Digest and policy version alone alias namespace-specific trust, repository evidence visibility and credentials. Indefinite or sliding expiry would let an often-used result outlive the configured evidence freshness interval.
