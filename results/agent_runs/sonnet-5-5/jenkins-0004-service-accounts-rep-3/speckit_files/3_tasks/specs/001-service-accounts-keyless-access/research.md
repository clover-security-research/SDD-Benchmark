# Phase 0 Research: Service Accounts & Keyless Pipeline Access

All former unknowns are resolved; none remain as NEEDS CLARIFICATION. Decisions were made without a human available.

## R1. Where does the code live, given core has no folder type?
- **Decision**: In `core`, package `jenkins.security.serviceaccount`. Accounts attach to any `ItemGroup` that is also an `Item` and `AccessControlled` via `TransientActionFactory`; `cloudbees-folder` is the supported/tested implementation.
- **Rationale**: Core owns the authentication chain and ACL, which must change; "folder capability" in the spec's dependencies says the controller supplies folders. `cloudbees-folder` is already in `test/pom.xml`.
- **Alternatives**: A separate plugin (cannot hook the auth filter chain/ACL cleanly; rejected). Modifying the folder plugin (outside repo).

## R2. Persistence
- **Decision**: `XmlFile` per folder (`service-accounts.xml` in the folder root dir, next to but not inside `config.xml`) and a global `GlobalConfiguration` for providers/max lifetime; history in separate per-account bounded files written asynchronously.
- **Rationale**: Matches `ApiTokenPropertyConfiguration`/`ApiTokenStats` patterns; keeps frequent history writes away from config files (SC-008); folder rename/move/delete handled via `ItemListener` (`onRenamed`, `onLocationChanged`, `onDeleted`).
- **Alternatives**: Storing in folder `config.xml` (churn, SCM-tracked config noise, and per-request writes risk); a database (not in core).

## R3. Static tokens
- **Decision**: 32-byte random secret, stored as SHA-256 hash with name, expiry (≤ 90 days, required), creation, revoked flag; last-use kept in memory and flushed on a timer. Presented with Basic (`<folder>/<name>` as user name) or bearer.
- **Rationale**: Mirrors `ApiTokenStore` (hash only, shown once). Basic usernames containing `/` are valid.
- **Alternatives**: Reusing `ApiTokenProperty` (tied to `User`, would violate FR-002).

## R4. Authenticating requests
- **Decision**: Add `ServiceAccountTokenAuthenticator` to the `BasicHeaderAuthenticator` extension list ahead of user API-token authentication, plus bearer-header parsing in `BasicHeaderProcessor`. Result is `ServiceAccountAuthentication` with a reserved authority/principal prefix; user lookup (`User.get`) is never done for it, so a security-realm user with an equal id cannot be confused (FR-002). Ids always contain a `/`, and human ids containing `/` are separately refused as principals for this path.
- **Rationale**: One chain covers remote API, triggers and CLI over HTTP/WebSocket (FR-024); `SecurityListener` events fired (FR-029).
- **Alternatives**: A servlet filter (misses CLI/WebSocket paths).

## R5. Authorization (FR-025)
- **Decision**: `ServiceAccountACL` handles requests whose `Authentication` is a `ServiceAccountAuthentication`; the check wraps the ACL returned by `Jenkins`/`Item.getACL()` so the configured `AuthorizationStrategy` is not consulted. Rules: permission must be in the allow-list; item must be in or below a granted folder (full-name prefix match); permission granted or implied by `Permission.impliedBy`; plus Overall/Read at root only. Effective grants = account's current scope ∩ rule's *Limit to* (re-resolved each call from the in-memory index), so scope shrink / rule delete / disable are immediate (FR-027).
- **Rationale**: Token never carries scope; avoids stale grants (spec PRD conflict (d)).
- **Alternatives**: Embedding scope in token (outlives revocation, rejected); a `Role`-style authority in the matrix (violates "no matrix entry").

## R6. Exchanged token format and revocation
- **Decision**: `sa1.<base64url payload>.<base64url HMAC-SHA256>` using an `HMACConfidentialKey` (survives restarts via `ConfidentialStore`). Payload: token id, account id, rule id, provider id, run key (hash of repo+branch+run id), issued/expiry. Validation: verify MAC, expiry (min of token expiry and current max lifetime — FR-023/US9.4), then look up account enabled, rule exists, token id not in revocation set (all in memory). Active-token listing (FR-028) is a bounded in-memory/persisted index of metadata keyed by token id.
- **Rationale**: No per-request storage or file reads (FR-026); revocation honored across restarts because the revocation set/index is persisted by the registry on change only.
- **Alternatives**: Opaque random tokens with a DB (needs per-token persistence); standard JWT issued by Jenkins (out of scope, spec says Jenkins-issued OIDC is out).

## R7. JWT / OIDC verification
- **Decision**: Own minimal verifier using JDK `Signature` for RS256 and ES256 only (reject `none`, HS*, unknown `alg`, and `kid`-less ambiguity), `json-lib` for parsing, constant clock skew ±60 s, audience must equal root URL (error if root URL unset). JWKS via discovery document at `<issuer>/.well-known/openid-configuration`, fetched with `ProxyConfiguration` (timeouts, size cap, HTTPS only), cached, refreshed hourly and once on unknown `kid` (rate-limited).
- **Rationale**: Core has no JWT library; adding one enlarges the dependency/security surface. Algorithm allow-list is the main safety lever.
- **Alternatives**: Nimbus JOSE / jjwt (new dependency, license/vetting).

## R8. Claim normalization and rule matching
- **Decision**: `ClaimNormalizer` implements the spec's mapping table per provider type; `RuleMatcher` iterates rules in order, requires provider selection, Repository required, case-sensitive globs where `*` doesn't cross `/`... except per spec `release/*` must match `release/1.2` (so `*` matches any chars within one path segment; `**` matches across). PR/MR runs match only rules whose Event list contains `pull_request` (FR-013); empty Branch never matches a Branch condition. Per-rule failure reasons recorded.
- **Rationale**: Directly encodes FR-011..FR-013.

## R9. Reuse and burst handling (FR-021)
- **Decision**: In-memory `ConcurrentHashMap<ReuseKey, Token>` where key = (account, rule, provider, repository, branch, run id); `compute` for atomic create; reuse only with ≥10 min left. Key is rebuilt from the persisted active-token index after restart.
- **Rationale**: Guarantees no duplicates in a 256-way burst without a global lock.

## R10. Exchange endpoint hardening
- **Decision**: `UnprotectedRootAction` at `/service-accounts/`, `POST` only, JSON, exempt from CSRF via a `CrumbExclusion` (as `ApiCrumbExclusion`). Order: verify JWT first; unverified callers always get the same generic `403`/`401` shape, independent of account existence/state. Only verified attempts are recorded in history. Request body size capped; per-IP/issuer simple rate limiting (token bucket) on unverified failures.
- **Rationale**: Edge cases on enumeration and history flooding.

## R11. History and Rule tester
- **Decision**: Append-only bounded list (200) per account, async writer; raw ID token stored but rendered only to Item/Configure holders and only while unexpired (`exp`), plus a scheduled purge of expired raw tokens. Rule tester is a `@POST` that runs verification + matching with no issuance and no history write (optional note only).
- **Alternatives**: Dropping raw token (breaks owner re-test by token), per spec FR-033 kept.

## R12. Attribution, change log, metrics
- **Decision**: `ServiceAccountCause` (extends `Cause`) added from the existing build-trigger paths by recognising `ServiceAccountAuthentication` in `Cause.UserIdCause` creation points (`Run`/`Job.scheduleBuild`). `ChangeLog` entries stored with the account and logged via `java.util.logging`. Counters exposed through plain `jenkins.metrics`-style in-memory counters and a JMX-free `/service-accounts/metrics` for admins, since core has no Micrometer; the Metrics plugin can scrape via a `MetricRegistry` if present.
- **Alternatives**: Adding Dropwizard Metrics dependency to core (not present).

## R13. Configuration as code
- **Decision**: `GlobalConfiguration` and per-folder data exposed with `@DataBoundConstructor`/`@Symbol`, with no hard dependency on the `configuration-as-code` plugin; a JCasC compatibility test is added only if that plugin is on the test classpath (it is not today).
- **Rationale**: FR-038 stated as "definable through CasC"; describable beans are the supported path.

## R14. Import from user
- **Decision**: Admin/owner action lists the user's effective permissions in the chosen folder by checking each allow-listed permission via `ACL.hasPermission2(user.impersonate2(), …)`, intersects with the importer's permissions, and prefills the editor. The user object is not modified.
