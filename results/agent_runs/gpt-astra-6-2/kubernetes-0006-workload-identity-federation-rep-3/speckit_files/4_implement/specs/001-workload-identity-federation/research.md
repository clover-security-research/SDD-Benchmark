# Research decisions

## Authentication order and audiences

**Decision.** In `pkg/kubeapiserver/authenticator/config.go`, keep the existing operator token union and its cache first. Compose federation outside that cache, before bearer/websocket adaptation and anonymous fallback. Preserve accepted request-header and certificate identities and existing error semantics. Mark explicit TokenReview audiences in the synthetic request context in `pkg/registry/authentication/tokenreview/storage.go`. For direct calls and reviews with omitted audiences, accepting the policy audience authorizes use at the local API server. Return its configured API audiences. For an explicit review, return only the nonempty intersection of requested, token and policy audiences.

**Rationale.** Direct API requests already carry local API audiences in context. Treating them as an additional external issuer requirement would defeat the portable default. Generic token cache hits would bypass federation revocation checks.

**Alternatives considered.** Changing global API audiences would affect native credentials. Running federation before structured authentication would change operator precedence.

## Verification and network ownership

**Decision.** Use the vendored OIDC/JOSE signature and key parsing primitives and structured-authentication CEL compiler. Build a separate verifier lifecycle because federation supplies the username and UID. Maintain one asynchronous discovery/JWKS worker per canonical issuer URL, effective discovery URL, CA trust digest and applicable operator transport policy generation. Refresh every ten minutes with jitter, coalesce unknown-key refreshes and limit to one per tuple per minute. Require successful initial discovery, matching issuer metadata, approved signing algorithms and usable keys. Mark unavailable on failed refresh and retry with bounded backoff. Cancel unused workers.

**Rationale.** Sharing the trusted key material is independent of tenant-specific rules. Verify signatures using established libraries and apply claim types, time, audiences and mapping checks before producing an identity.

**Alternatives considered.** One worker per policy multiplies traffic. A raw URL-only cache would mix trust roots. Use explicit operator allowlists over automatic acceptance of tenant-selected destinations.

## Target selection and delegated trust

**Decision.** Use an operator-owned versioned file and target ServiceAccount annotation as specified in the contracts. Bind consent to both object UIDs. Treat the local account and all eligible foreign consents as candidates for implicit namespace references. Require exactly one. An explicit namespace narrows the choice to that namespace.

**Rationale.** Namespace writers can grant permissions only through ordinary authorized changes. Operator approval separately bounds external trust and privilege-bearing mappings. Existing ServiceAccount update rights suffice for target owners.

**Alternatives considered.** RoleBindings cannot express trusted subjects or bind consent to a policy incarnation. An additional consent API adds another lifecycle and authorization surface.

## Freshness and observable state

**Decision.** Index watch events by issuer, policy and target name. Establish a fresh consistent baseline for policies and accounts before serving. As a simple alpha baseline repeat consistent paginated lists in the background, anchored to list start time, at intervals below 60 seconds. Atomically publish complete snapshots with intervening watch changes replayed by resourceVersion. Discard incomplete or overtaken rebuilds. Expire each source at 55 seconds from the last proven baseline start, even on an apparently healthy watch. Fail closed if either lease expires. Coalesce status reports using status resourceVersion conflicts and a bounded recent-subject merge.

**Rationale.** Watches deliver fast changes but a stalled watch can retain a deleted account indefinitely. Status may lag and must never authorize a request.

**Alternatives considered.** A generic 15-minute identity cache violates revocation. Per-request API reads increase latency and recursive load. Benchmark snapshot costs alongside the hot path before alpha release.

## Atomic namespace limit

**Decision.** Extend the native storage create path with an opt-in cap. In etcd3 perform a linearizable count-only range over the namespace resource prefix (including trailing slash), obtaining revision R. Below the limit, transactionally compare absence of the requested key and every extant prefix key's create_revision < R+1 before putting the ordinary serialized/transformed object. A concurrent insert forces recount. Deletes can only free space. Apply this guard to every absent-to-present storage operation including server-side apply. Preserve existing-key AlreadyExists precedence, dry-run checks and context-bounded retries. Handle the empty range using etcd's missing-key revision zero. Exercise the transaction against real etcd. Reject excess with Forbidden and the configured limit.

**Rationale.** A single per-object put does not serialize competing creates of different names. The range guard needs no counter reconciliation on restore, deletion or downgrade.

**Alternatives considered.** Informer counts, per-process locks and ordinary list-then-create admission race across API servers. A persistent reservation counter requires atomic repair and release. Benchmark concurrent create contention.
