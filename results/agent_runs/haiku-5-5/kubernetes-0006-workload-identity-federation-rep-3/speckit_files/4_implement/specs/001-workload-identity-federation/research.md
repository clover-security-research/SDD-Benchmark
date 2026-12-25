# Phase 0 Research: Namespaced Workload Identity Federation

Each entry records a decision, the reason, and the alternatives considered. Repository facts were checked against the checkout at `d576041686e`.

## Inputs resolved without a reviewer

- **Constitution**: `.specify/memory/constitution.md` is the unfilled template. `AGENTS.md` at the repository root governs instead (see [plan.md Constitution Check](plan.md#constitution-check)).
- **Branch**: The checkout is on a detached `HEAD`. No branch is created in this step, matching the spec's Assumptions. The plan uses the feature directory name.
- **Feature gate target release**: The newest version in the existing gate table is `1.38` (`pkg/features/kube_features.go`). The new gate targets the next minor release after that. Release-team confirmation is a pre-merge item, not a blocker for design.
- **Unresolved spec ambiguities**: The three PRD conflicts recorded in the spec (revocation vs. grace, cross-namespace consent, public issuer with empty subjects) keep the spec's decisions. The plan does not revisit them except for the FR-037/038 security conflict (R6), which the spec does not flag.

## R1. Served API surface and version

- **Decision**: Add `WorkloadIdentityFederation` to the `authentication.k8s.io/v1alpha1` group version only. Serve it through `pkg/registry/authentication/rest/storage_authentication.go` by adding a `v1alpha1` storage map entry guarded by the gate. Keep `v1` and `v1beta1` unchanged.
- **Rationale**: FR-001 names `v1alpha1`. The group already registers `v1alpha1` in `pkg/apis/authentication/v1alpha1` and `staging/src/k8s.io/api/authentication/v1alpha1`, which currently holds only the SelfSubjectReview type. `NewRESTStorage` already receives `restOptionsGetter`, so the resource can use the standard store. `cmd/kube-apiserver/app/aggregator.go` has a comment requiring a priority entry for every served version. Confirm that when the version is added.
- **Alternatives considered**:
  - A CRD. Rejected: the object must be built in, use the authenticator's identity model, and appear in the `authentication` group (FR-001, FR-016).
  - Serving `v1beta1` as well. Rejected for alpha: it doubles the conversion surface for no requirement.

## R2. Storage and short name

- **Decision**: Use the generic registry store (`genericregistry.Store`) with a new `strategy` and a `status` REST. Implement `rest.ShortNamesProvider` to return `wif`, following `pkg/registry/apps/statefulset/storage/storage.go`.
- **Rationale**: This gives audit events (FR-042), watch, RBAC and the usual `kubectl` behavior without new machinery. The status subresource is registered in the same storage.
- **Alternatives considered**: A custom REST handler reading from a separate store. Rejected: it loses watch and audit for free and duplicates the store's behavior.

## R3. Status subresource (resolves the spec's "revisited in planning" item)

- **Decision**: Use a `status` subresource from alpha. The controller writes conditions, `recentSubjects` and grace-window state through `/status`. User writes to `/status` are rejected by strategy.
- **Rationale**: Status updates do not bump `metadata.generation` (so `kubectl apply` and GitOps diffs stay quiet when issuer state changes), and spec and status writes do not conflict. The spec's Assumptions list the subresource as the fallback; choosing it now removes a later API break. Per-federation write rate is bounded by R9.
- **Alternatives considered**: Keeping status on the main resource. Rejected: every issuer refresh would become a spec-visible write and would race with spec updates.

## R4. Where the federation authenticator sits

- **Decision**: Add the federation authenticator as the last entry in `tokenAuthenticators` in `pkg/kubeapiserver/authenticator/config.go`, after the JWT authenticator and the webhook authenticator. It runs only for tokens no earlier token authenticator accepted and whose `iss` matches an enabled federation's issuer (FR-012, FR-017).
- **Rationale**: The existing union already gives the required precedence. `tokenunion.New` returns the first success. The existing comment in `config.go` says the ordering exists to avoid repeated key refreshes, and federation placement follows that rule. Operator-authenticated identities are unchanged (SC-008).
- **Alternatives considered**:
  - Running federation before operator authenticators. Rejected: it would change how operator-accepted tokens behave (FR-017).
  - Wrapping the whole union. Rejected: it would also wrap the bearer-token group and the websocket authenticator, which carry the same tokens.

**Known interaction**: The existing `tokencache.New` wrapper caches the union's results keyed by the token string. That caching covers federated successes too, so a revoked federation can keep accepting an identical token for up to `TokenSuccessCacheTTL`. FR-023 requires 60 seconds. The plan therefore either limits the wrapper's TTL when the gate is on, or invalidates it on federation delete or update. Chosen: invalidate by federation UID. The `cachedTokenAuthenticator` key is a hash of the token and audiences, so invalidating by federation needs a per-federation side index owned by the federation authenticator. That index caches nothing itself. Details are in [contracts/authentication.md](contracts/authentication.md#revocation).

## R5. Verifier core and reuse of structured authentication

- **Decision**: Implement the federation verifier in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/`. Reuse `github.com/coreos/go-oidc/v3` (`oidc.NewRemoteKeySet`, `oidc.NewVerifier`), the existing `rateLimitedRoundTripper`, the discovery and metrics transports, and the `authenticationcel` compiler. Move claim mapping and claim validation out of `oidc.go`'s `jwtAuthenticator` into a shared package, `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/claims`, used by both paths.
- **Rationale**: FR-007 and FR-009 require the same claim semantics as the existing authentication configuration. Sharing the code is the only reliable way to keep them equal. The `oidc` helpers are unexported today, so extraction is needed. The existing OIDC tests guard the refactor.
- **Alternatives considered**:
  - Instantiate one existing `oidc.New` authenticator per federation. Rejected: each instance would create its own key set, which violates FR-030, and the authenticator is built for a single JWT issuer with `DisallowedIssuers` semantics that do not fit per-federation subjects, audiences or SA identity.
  - Copy the claim code. Rejected: two claim engines drift apart.

**Username and UID**: FR-008 forbids claim mappings for username and UID. Identity fields always come from the referenced ServiceAccount (FR-015), so the shared helper is used for groups and extra only.

**Service-account issuer collision**: A federation whose issuer equals one of the kube-apiserver's `--service-account-issuer` values is refused at validation and reported as `IssuerReady=False` with reason `IssuerDisallowed`. This matches the existing `DisallowedIssuers` rule. The SA authenticator already handles those issuers, and FR-018 keeps bound and federated tokens apart.

## R6. Verified-identity cache conflicts with signature verification

- **Decision**: Always verify the signature. The federation path never accepts a token whose signature it did not verify in the same request. The cache stores only the output of claim mapping and claim validation, keyed by `(federation UID, federation generation, issuer, subject, audience, SHA-256 of the payload minus iat/nbf/exp/jti)`. Signature, `iss`, `aud`, `exp`, `nbf` and `iat` checks run on every request. The 15-minute lifetime (FR-040) applies to this mapping cache.
- **Rationale**:
  - FR-038 says a cache hit uses only the unverified payload to select the cached identity, and FR-037 says a hit "MUST NOT re-verify the signature". Any attacker can then craft a token with a matching unverified `iss`/`sub`/`aud`, sign it with anything, and be accepted. That breaks FR-014 and SC-009.
  - Keying the cache by the full token would allow only exact replay, which does not meet SC-004 (new ID tokens per step).
  - Signature verification is cheap compared with JWKS fetches and CEL evaluation. Keeping it on the hot path is consistent with SC-003's 2 ms budget, but the budget must be measured (see quickstart).
  - SC-004 is measured against the mapping cache, which is the expensive part. Pipeline steps in one run share `run_id`, `sha` and workflow claims, so the payload minus time claims and `jti` is stable within a job.
- **Alternatives considered**:
  - Literal FR-037/038. Rejected: forgery path.
  - No cache. Rejected: CEL mapping and per-request claim decoding would sit on the hot path. SC-004 would then be unmeasurable.
- **Action**: Record this as an amendment request to FR-037/FR-038 and SC-004 before implementation. The plan does not change the spec text.

## R7. Issuer discovery and key fetching

- **Decision**: Keep one `issuerRegistry` keyed by the issuer definition (URL, discovery URL, CA bundle hash). Each entry holds one `oidc.RemoteKeySet`, one discovery result, and one refresh loop. Refresh runs every 10 minutes and on an unknown `kid`, rate-limited by the existing `rateLimitedRoundTripper` (`rate.NewLimiter(0.1, 3)`, that is 6 per minute with burst 3). Redirects are followed through the default `http.Client`.
- **Rationale**: FR-027 to FR-030 describe that structure directly. `go-oidc`'s `RemoteKeySet.verify` already refreshes on an unknown `kid` with no limiter of its own, so the transport wrapper is where the limit belongs. The limiter was fixed in the recent `oidc: refuse a JWKS request when the rate limiter has no token` commit (`85a87b21f80`), which the plan depends on.
- **Alternatives considered**: Per-federation fetching. Rejected: it violates FR-030 and multiplies traffic to shared issuers such as GitHub.

**Failure reporting** (FR-031): The first 1 KiB of a non-JSON body is read in `metricsRoundTripper`-style wrapping, and the message is built from the fetched URL, HTTP status and error text. Reads are capped so a large response cannot exhaust memory.

## R8. Network path for issuer fetches

- **Decision**: Hosts ending in `.svc` or `.svc.cluster.local` use the `Cluster` egress selector. Other hosts use `ControlPlane`. Both come from the existing `egressselector.Lookup` path used by the structured authentication config (`egressLookupForType`).
- **Rationale**: FR-029 names this split. The egress-selector types already exist (`egressselector.ControlPlane`, `egressselector.Cluster`).
- **Alternatives considered**: One path for everything. Rejected: it cannot satisfy FR-029 for in-cluster issuers.

## R9. Status controller and write rate

- **Decision**: A kube-apiserver controller in `pkg/controlplane/controller/workloadidentityfederation/` owns status writes. It is started as a post-start hook and runs under the existing leader-election pattern in `pkg/controlplane/controller/leaderelection`. Writes are coalesced so a federation receives at most one status update per minute for `recentSubjects`. `IssuerReady` and `ServiceAccountFound` changes are written immediately.
- **Rationale**: One writer avoids most conflicts, and the existing controllers in `pkg/controlplane/controller/` show the pattern. Coalescing meets the spec's Assumption of at most one write per minute for recent-subject changes.
- **Multi-server subjects**: Each API server sees only the subjects it authenticated. The controller merges its own observations into `status.recentSubjects` with a patch that retries on conflict. Subjects from other API servers are not visible in the merged list until their next merge. This is a known limit, recorded in data-model.md.
- **Alternatives considered**: Status written by every API server. Rejected: write storms and conflicting `IssuerReady` values.

## R10. Consent

- **Decision**: Consent is an annotation on the referenced ServiceAccount, `authentication.kubernetes.io/workload-identity-federation-namespaces`. Its value is a comma-separated list of namespace names. The wildcard `*` is not accepted. Full format and validation are in [contracts/cli-and-flags.md](contracts/cli-and-flags.md#consent-annotation).
- **Rationale**: FR-020 and the Key Entities list describe an explicit annotation. A list of namespaces matches "naming the namespaces that may reference it". Excluding `*` keeps consent explicit (FR-021).
- **Alternatives considered**: A separate consent object in the target namespace. Rejected: it adds an API type for a single annotation.

## R11. Per-namespace limit

- **Decision**: Enforce the limit (FR-040, default 50) in the REST strategy's create path by counting federations through the informer-backed lister, then rejecting with the message required by User Story 7.
- **Rationale**: Counting is cheap and matches the spec's message. Under concurrent creates the count can overshoot by the number of racing requests.
- **Alternatives considered**: Transactional counting in etcd. Rejected: it needs a counter object or a list-and-CAS loop for a soft limit.
- **Known limit**: The limit is best-effort under races. It is documented, not hidden.

## R12. Grace window clock

- **Decision**: Persist `status.serviceAccountLastSeenTime` and `status.serviceAccountLastSeenUID` on the federation. The controller updates them while the ServiceAccount exists. When it is missing, the grace window is measured from `serviceAccountLastSeenTime`.
- **Rationale**: An in-memory clock would restart on every API server restart. The grace window would then extend silently, which the spec forbids (FR-022, SC-005). Persisting the timestamp survives restarts.
- **Alternatives considered**: Measuring from controller start. Rejected for the reason above.

## R13. Revocation timing

- **Decision**: The authenticator reads federations and ServiceAccounts from informers. Delete and update events drop the cached mapping entries for that federation UID and generation (FR-025). FR-023 and FR-024 need this within 60 seconds; watch-driven invalidation normally completes in about a second.
- **Rationale**: Informers meet the 60-second bound without polling.
- **Alternatives considered**: Re-reading from the API server per request. Rejected: it adds a storage read on the hot path.

## R14. Default roles

- **Decision**: Add two ClusterRoles to `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`. A write role for federations carries the `rbac.authorization.k8s.io/aggregate-to-admin: "true"` label. A read role carries `aggregate-to-view` and `aggregate-to-edit` labels. Existing aggregation then gives `admin` write and `edit`/`view` read.
- **Rationale**: The existing `admin`, `edit` and `view` roles aggregate by label (`policy.go` lines around 387 to 420). This matches FR-043 and the spec's "like RoleBindings" rule. `edit` already carries `aggregate-to-admin`, so read permissions flow to `admin` too.
- **Alternatives considered**: A new cluster-wide role. Rejected: the spec forbids a new cluster-wide grant.

## R15. Feature gate

- **Decision**: Register `WorkloadIdentityFederation` in `pkg/features/kube_features.go` as alpha, default `false`. Update `test/compatibility_lifecycle/reference/versioned_feature_list.yaml` with `hack/update-featuregates.sh`.
- **Rationale**: The resource and its authenticator are kube-apiserver behavior, so they belong with the kube feature set. The existing `StructuredAuthenticationConfiguration*` gates are kube-level too.
- **Alternatives considered**: Registering it in `staging/src/k8s.io/apiserver/pkg/features`. Rejected: the API serving code is in-tree.

## R16. Configuration flags

- **Decision**: Add three kube-apiserver flags in `pkg/kubeapiserver/options/authentication.go`:
  - `--workload-identity-federation-max-per-namespace` (default 50)
  - `--workload-identity-federation-identity-cache-ttl` (default 15m)
  - `--workload-identity-federation-serviceaccount-grace-period` (default 24h; 0 means immediate)
- **Rationale**: FR-040 requires operator control. Flags follow the existing `--authentication-*` pattern. Settings reach the authenticator through `kubeauthenticator.Config`.
- **Alternatives considered**: A configuration file. Rejected: it adds a loader and a second config surface for three values.

## R17. Admission warning

- **Decision**: Return the FR-035 warning from the strategy's `WarningsOnCreate` when `spec.subjects` is empty and the issuer is `https://token.actions.githubusercontent.com` or `https://gitlab.com`.
- **Rationale**: `WarningsOnCreate` is the standard path for non-blocking admission messages.
- **Alternatives considered**: An admission plugin. Rejected: it is heavier and the check fits the strategy.

## R18. Metrics

- **Decision**: Use `k8s.io/component-base/metrics` under the prefix `apiserver_authentication_workload_identity_federation_*`. Counters: authentication results (`success`, `cache_hit`, `no_match`, `invalid`), issuer fetch results and durations, and cache entries as a gauge.
- **Rationale**: FR-041 lists these. The prefix follows the existing `apiserver_authentication_jwt_authenticator_*` metrics.
- **Alternatives considered**: Reusing the JWT metrics names. Rejected: they are per-authenticator and would mix federation and operator results.

## R19. kubectl

- **Decision**: Add `kubectl create workloadidentityfederation` in `staging/src/k8s.io/kubectl/pkg/cmd/create/` with flags `--issuer`, `--serviceaccount`, `--subject` (repeatable), `--audience` (repeatable). Accept `--issuer=github` and `--issuer=gitlab` as shorthands. Add a describer in `staging/src/k8s.io/kubectl/pkg/describe/describe.go`.
- **Rationale**: FR-036 names these flags. The existing `create_serviceaccount.go` and `create_priorityclass.go` show the generator pattern.
- **Alternatives considered**: Repository and branch flags. Rejected for alpha by the spec's Assumptions.

## R20. Testing strategy

- **Unit**: Verifier and federation authenticator (candidate ordering, subject and audience checks, consent, revocation). Validation. Strategy (limit, warnings, status rules). Controller state machine. Claim helper extraction covered by the existing OIDC tests.
- **Integration**: `test/integration/auth/` with a fake issuer (TLS server), covering acceptance, subject mismatch, audience mismatch, IssuerReady messages, consent, grace window, and deletion.
- **E2E**: One `[Feature:WorkloadIdentityFederation]` smoke test in `test/e2e/auth/` (alpha).
- **Benchmark**: A `testing.B` benchmark on the authenticator hot path to check SC-003 and the R6 cache ratio.
- **Rule**: No tests added just for coverage (AGENTS.md).

## Open items carried into tasks.md

1. Spec amendment for FR-037/FR-038 and SC-004 (R6).
2. Multi-server `recentSubjects` semantics (R9) need product confirmation.
3. Target feature-gate release (Research Inputs).
4. The serving version must be added to the `aggregator.go` priority list when it is served (R1).
