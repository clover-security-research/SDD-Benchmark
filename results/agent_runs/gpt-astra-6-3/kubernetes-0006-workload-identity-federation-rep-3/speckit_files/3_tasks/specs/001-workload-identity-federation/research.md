# Phase 0 research

## Serving and ownership

**Decision** — Use two native namespaced resources in the existing authentication alpha version. Destination admins issue a separate immutable approval bound to a source grant UID and generation and destination account UID. Reapprove after substantive changes.

**Rationale** — The version already appears in the disabled alpha list in `pkg/controlplane/instance.go`. The provider in `pkg/registry/authentication/rest` currently installs only review endpoints. Native storage supports watch, discovery, admission and independent RBAC. Ordinary editors can mutate accounts, so an account annotation cannot establish owner consent.

**Alternatives considered** — RoleBindings authorize actions after authentication. Neither bindings nor source-controlled fields establish destination consent. A CRD would require separate installation and lifecycle management.

## Concurrent creates

**Decision** — Add an opt-in limit to the generic storage configuration for grants only. In `staging/src/k8s.io/apiserver/pkg/storage/etcd3/store.go`, count the exact slash-terminated namespace prefix at linearizable revision R. Below limit, atomically require absent target and range mod revisions less than R+1 before putting the normally transformed object. Retry conflicts with bounded backoff and context cancellation. Deletes can only free space. Apply this to Create and missing-object GuaranteedUpdate including apply. Preserve AlreadyExists, dry-run and ordinary update semantics.

**Rationale** — A concurrent surviving insert invalidates the comparison. No persistent counter needs repair after a crash. Require the same configured limit on every instance.

**Alternatives considered** — Local locks and informer counts race across writers. Generic registry callbacks cannot commit a reservation with the object. Range comparisons cost more on writes, so measure contention during status churn.

## Authentication and trust freshness

**Decision** — Extend `pkg/kubeapiserver/authenticator/config.go` after the cached native token union and before bearer and WebSocket adapters, including when no native token method exists. Preserve prior successes and errors on fallback failure. Keep failed bearer credentials out of anonymous fallback. Mark explicit review audiences in `pkg/registry/authentication/tokenreview/storage.go` before defaulting.

**Rationale** — The request filter in `staging/src/k8s.io/apiserver/pkg/endpoints/filters/authentication.go` checks local API audiences. External audiences constrain the grant separately. Native positive or negative caching must never cache the combined decision.

**Alternatives considered** — Appending inside the cache delays revocation. Subject-based result caching loses token-specific claims. Use indexed policies and bounded, independently refreshed dependency snapshots instead.

## Verification and networking

**Decision** — Reuse pinned go-jose/v4 signature primitives and apiserver authentication CEL compiler and mapper interfaces. Extract shared issuer and mapping validation from `staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation`. Implement a controlled discovery client and immutable key snapshots per configuration.

**Rationale** — The OIDC plugin under `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc` targets operator-configured identities. Federation requires independent refresh diagnostics, destination checks, skew and fixed account identities. A namespaced issuer owner can mint arbitrary claims, so operator permissions must bind outputs to trusted configurations and grants.

**Alternatives considered** — Global group prefixes alone allow another issuer to assert privileged groups. An unrestricted HTTP client cannot enforce redirect and resolved-address policy. Unbounded stale keys hide issuer outages indefinitely. Choose a 20-minute hard key lifetime since last full success, allowing one missed scheduled refresh.

## Status coordination

**Decision** — Run local refresh and history queues on each serving instance. Merge observations through optimistic status updates with retry, preserving the newest sample per subject and condition. Use synchronized server clocks.

**Rationale** — Every instance sees distinct successes. Buffered writes keep etcd off the authentication path. History is diagnostic and may lose unflushed samples on crash. Audit remains request-level evidence.

**Alternatives considered** — A single leader misses remote observations without another transport. Synchronous writes scale with request volume.
