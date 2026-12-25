# Implementation Plan: Image Signature and Attestation Verification Policy

**Feature** `001-image-verification-policy` · **Checkout** detached HEAD · **Date** 2026-12-24 · **Input** [Feature specification](spec.md)

## Summary

Add a gated kube-apiserver validating admission plugin that evaluates selected Pod images against every applicable namespaced binding. The plugin verifies registry evidence for an immutable digest, preserves submitted Pod references and reports violations separately from dependency failures. Operators can roll out the same policy in Audit, Warn and Enforce modes.

## Technical Context

| Area | Design |
|---|---|
| Platform | Go 1.27.0, Kubernetes monorepo, kube-apiserver, staged API machinery and client-go |
| Dependencies | Existing admission matchers, CEL, distribution/reference, Kubernetes credential providers and component-base metrics. Add pinned Go registry and Sigstore libraries behind a verifier interface. |
| Storage | Generic registry/etcd for built-in resources, apiextensions storage for optional bundle CRDs, bounded in-memory TTL cache per apiserver |
| Scope | Pod CREATE/UPDATE, including init and ephemeral containers. Namespace-indexed bindings, each evaluated with its own trust inputs. No work on nodes. |
| Performance | One 10-second verification budget shared across all remote calls. Cancel on client disconnect. Bounded concurrency, bounded evidence bytes, page counts and CEL cost. Zero evidence reads on an equivalent unexpired pinned-image hit. |
| Testing | Table-driven Go unit tests, fake clocks and transports, real apiserver/etcd integration tests with RBAC, local TLS registry and private trust fixtures |

## Constitution Check

Before research, .specify/memory/constitution.md contained an unratified template with no substantive gates. Apply repository contributor rules. After design, staging owns external types, staging has no imports from the root module, and generated outputs come exclusively from generators. Use hack/pin-dependency.sh and hack/update-vendor.sh for dependencies, make update for generated changes and the repository license header for new Go files. The design includes behavioral and authorization tests. Both checks pass without exceptions.

## Project Structure

| Area | Existing or planned paths |
|---|---|
| External and internal APIs | staging/src/k8s.io/api/verificationpolicy/v1alpha1, pkg/apis/verificationpolicy/{install,v1alpha1,validation} |
| Storage and discovery | pkg/registry/verificationpolicy, pkg/controlplane/{instance.go,import_known_versions.go}, pkg/controlplane/apiserver/aggregator.go |
| Feature gate and startup | pkg/features/kube_features.go, pkg/kubeapiserver/options/{admission.go,plugins.go} |
| Validation and evidence | plugin/pkg/admission/imageverification with local configuration, matching, verification, cache and metrics |
| Clients and schemas | Generated staging/src/k8s.io/client-go clients/informers/listers, OpenAPI and protobuf via repository generators |
| Integration and examples | test/integration/apiserver/imageverification with isolated testdata including bundle CRDs, policies and signed registry fixtures |
| Design artifacts | [Research](research.md), [data model](data-model.md), [interface contract](contracts/admission.md), [validation guide](quickstart.md) |

### Integration sequence

1. Register the gate, distinct API group, conversions, REST strategies, scheme, storage provider and discovery priority. Validate trust unions, match constraints, patterns and CEL on CREATE and UPDATE. Generate round-trip, discovery and client artifacts. Bundle CRDs remain optional unless selected.
2. Register a default-enabled plugin implementing the validating admission interface and gate inspection. Pass validated flags and operator-only configuration through admission initialization. Gate off must avoid starting feature-specific informers. Gate on must wait for required caches to sync before treating a namespace as unbound. Surface unhealthy selection state as an error. Keep gate-disabled clients and existing policy/v1 storage compatible.
3. Restrict namespace exemption transitions and mandatory binding creation, modification and removal using extra cluster-scoped authorization verbs on synthetic resources in policy.k8s.io (manageexemptions and managemandatorybindings). Compare old and new objects, including patch and server-side apply. Disallow binding deletecollection to ensure per-object checks. Check namespace create/update, removal and namespace finalization paths for privilege consistency. Authorize binding writers for use of the policy and read of the selected parameter. Reject cross-namespace refs, including on updates. Validate selected endpoint authorization again at use time.
4. Snapshot effective inputs, apply namespace exemption first and intersect policy and binding matches. Resolve the submitted digest or tag with the effective registry identity. Try matching Pod secrets in order, then ServiceAccount secrets, then authorized instance credentials. Treat authentication challenge redirects, bearer-token realms and registry redirects as separate destinations. Scope tokens to repository pull and never forward credentials across origins. Enforce operator HTTPS destination, DNS/address and redirect checks on each connection. Use anonymous access only for publicly readable content.
5. Retrieve OCI referrers and cosign digest.sig/digest.att artifacts with pagination and media-type checks. Verify with maintained libraries, binding the signed payload or in-toto subject to the resolved digest. For keyless, validate the chain at authenticated signing time and verify inclusion evidence against the configured log trust, then match issuer and SAN from one identity entry. Bootstrap TUF from operator-provisioned metadata, refresh under expiry and detect trust revision changes. Apply attestation rules independently. Successful exhaustive lookup with no qualifying evidence is a violation. Incomplete retrieval is an operational error unless independent evidence already proves the requirement.
6. Apply the cache and aggregate per-binding outcomes as specified in the data model and contract. Use injected clocks, registry transports and trust providers for deterministic expiry, outage and rotation tests. Exercise production HTTP and verification code in integration tests. Follow the validation guide before enabling the feature in an Alpha test cluster.
