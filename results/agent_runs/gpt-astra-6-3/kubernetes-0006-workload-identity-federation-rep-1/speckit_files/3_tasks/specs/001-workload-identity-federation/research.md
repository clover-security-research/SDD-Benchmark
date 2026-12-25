# Phase 0 decisions

## Serving and ownership

**Decision** — Use built-in storage for WIF and a target-namespaced WorkloadIdentityFederationDelegation. Default both resources on under the gate, honor explicit runtime disablement and refuse federation if either is unavailable.

**Rationale** — The alpha scheme already contains SelfSubjectReview and has aggregator priority in pkg/controlplane/apiserver/aggregator.go. pkg/controlplane/instance.go disables alpha versions by default. Resource-specific enablement avoids reviving unrelated endpoints. Bootstrap edit already includes ServiceAccount impersonation, so check both resource write and named account impersonation. Require delegation across namespaces even for privileged source writers.

**Alternatives considered** — A RoleBinding cannot express claim scope. An account annotation shares write permissions with edit. A dedicated resource allows independent withdrawal and UID binding.

## Capacity

**Decision** — Opt into a namespace count guard in staging/src/k8s.io/apiserver/pkg/storage/etcd3 for WIF only. Count the exact namespace prefix with trailing slash using a linearizable count-only range at revision R. Below capacity, compare absent name and CreateRevision over that entire prefix less than R+1 in the same transaction as the usual transformed put. Retry contention within request deadline. Preserve duplicate errors and read-only dry runs.

**Rationale** — Every surviving concurrent insertion invalidates the comparison. Deletions can only free space. Status writes preserve creation revisions. Test empty ranges, boundary prefixes, concurrent servers and recreation against real etcd.

**Alternatives considered** — Informer counts race. Separate counters need crash recovery. Generic GuaranteedUpdate protects one key. Disable update-as-create and ensure apply creation uses guarded storage.

## Authentication and freshness

**Decision** — Append a fallback outside the cached legacy token union in pkg/kubeapiserver/authenticator/config.go. Use indexed watch snapshots backed by periodic consistent reads and a bounded exact-token cache. Distinguish explicit TokenReview audiences before defaulting in pkg/registry/authentication/tokenreview/storage.go.

**Rationale** — Both review and request filters supply API audiences. The external audience authorizes exchange into local request scope. Legacy cache lifetime cannot control revocation. Watch silence alone cannot prove freshness.

**Alternatives considered** — Per-request live reads risk the latency budget. Subject caches conflate tokens. Anonymous fallback must never rescue rejected bearer credentials.

## Issuers and mapping policy

**Decision** — Use vendored go-jose/v4 for signature verification, explicit claim checks and a controlled Go HTTP transport. Adapt API fields into internal apiserver JWTAuthenticator with fixed unused sub username mapping for CompileAndValidateJWTAuthenticator. Compile each policy independently and discard username output. Use a startup operator policy file.

**Rationale** — The structured compiler provides field validation and CEL types. Tenant-controlled URLs require checking the actual dial target. Operator approval must distinguish equal issuer names with different roots or discovery endpoints.

**Alternatives considered** — Unrestricted OIDC discovery and distributed claim fetches introduce uncontrolled network paths. Loading tenant objects as global JWT authenticators conflicts with repeated issuers and fixed account identity. Startup policy avoids an additional live policy distribution protocol.
