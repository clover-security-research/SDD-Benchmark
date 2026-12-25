# Feature Specification: Namespaced Workload Identity Federation

**Feature Branch**: `001-workload-identity-federation` (spec directory name only; no git branch was created because no `before_specify` hook is registered)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) below: Namespaced Workload Identity Federation (`WorkloadIdentityFederation`). Let a team accept OIDC tokens from its CI system or from another cluster as a ServiceAccount in its own namespaces, so pipelines stop carrying long-lived kubeconfigs and teams stop filing tickets to edit the API server's authentication config."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Namespace admin lets a CI pipeline deploy without a stored kubeconfig (Priority: P1)

A namespace admin creates a federation in their own namespace that trusts a CI system's identity tokens for one repository branch and maps them to an existing deployer ServiceAccount. The pipeline then authenticates with the short-lived ID token its CI system already issues, and the team can delete the long-lived kubeconfig stored in the CI secrets.

**Why this priority**: This is the core value of the feature. Without it, nothing else in the feature is usable, and it removes the leaked-kubeconfig risk that three design partners already hit in 2026.

**Independent Test**: In a cluster with the feature enabled, a namespace admin creates a federation for a CI issuer, subject `repo:<org>/<repo>:ref:refs/heads/main` and a `deployer` ServiceAccount. A token from that issuer for that subject authenticates and can perform exactly what the ServiceAccount's RoleBindings allow. A token for any other subject is rejected.

**Acceptance Scenarios**:

1. **Given** a namespace admin with admin rights in `claims-api`, a `deployer` ServiceAccount there, and a federation trusting the GitHub issuer for subject `repo:vantor/claims-api:ref:refs/heads/main`, **When** the pipeline on `main` presents its ID token as a bearer token, **Then** the request is authenticated as `system:serviceaccount:claims-api:deployer` and is authorized by that ServiceAccount's RBAC.
2. **Given** the same federation, **When** a token from the same issuer for subject `repo:vantor/claims-api:ref:refs/heads/feature-x` is presented, **Then** the request is rejected with `401 Unauthorized`.
3. **Given** a token with a valid signature whose `aud` does not contain any of the federation's audiences, **When** it is presented, **Then** the request is rejected with `401 Unauthorized`.
4. **Given** a token whose `exp` is more than 60 seconds in the past, **When** it is presented, **Then** the request is rejected with `401 Unauthorized`, even if the same subject authenticated successfully a few minutes earlier.

---

### User Story 2 - Revoking a federation or its ServiceAccount ends access quickly (Priority: P1)

A namespace admin or incident responder deletes a federation, or deletes the ServiceAccount it points at, and all federated tokens that relied on it stop working within 60 seconds. This matches how bound ServiceAccount tokens are revoked today.

**Why this priority**: Replacing long-lived credentials is only safe if the team can cut off access fast during an incident. Without it the feature trades one leaked-secret risk for another.

**Independent Test**: Authenticate with a federated token, delete the federation, and time how long until the same token is rejected. Repeat with deleting the ServiceAccount instead.

**Acceptance Scenarios**:

1. **Given** a federated token that is currently authenticating, **When** its federation is deleted, **Then** the next request carrying that token is rejected within 60 seconds of the deletion.
2. **Given** a federated token that is currently authenticating, **When** the ServiceAccount it maps to is deleted and the GitOps re-sync grace period (Assumptions) does not apply, **Then** the next request carrying that token is rejected within 60 seconds of the deletion.
3. **Given** a federation whose spec is updated so that its subjects no longer match a token, **When** that token is presented after the update, **Then** it is rejected within 60 seconds of the update.

---

### User Story 3 - Central CI platform deploys into product teams' namespaces (Priority: P2)

A CI platform team with admin rights only in its own namespace creates one federation per GitHub organization that points at the `deployer` ServiceAccount of each product team that has onboarded. The CI platform team gets no rights in the product namespaces beyond what the product team has granted to the ServiceAccount.

**Why this priority**: Two design partners run central CI platforms serving 100+ product teams. Without this, every product team must understand OIDC and the CI platform team needs cluster-level rights.

**Independent Test**: In `ci-system`, an admin creates a federation whose `serviceAccountRef` names `claims-api/deployer`. The target namespace must have opted in (see FR-012). A token matching the federation authenticates as `claims-api/deployer`. The `ci-system` admin cannot read or write anything in `claims-api` unless the product team's RBAC grants it to that ServiceAccount.

**Acceptance Scenarios**:

1. **Given** `claims-api/deployer` has opted in to federation from `ci-system`, **When** a federation in `ci-system` referencing it is created and a matching token is presented, **Then** the request authenticates as `claims-api/deployer`.
2. **Given** `payments/deployer` has not opted in to federation from `ci-system`, **When** a federation in `ci-system` referencing it is created, **Then** the federation reports that the reference is not permitted and no token authenticates through it.
3. **Given** the `ci-system` admin has no RBAC in `claims-api`, **When** they create the cross-namespace federation, **Then** they gain no permissions in `claims-api` by doing so.

---

### User Story 4 - Cluster-dedicated issuer and reuse of existing group RoleBindings (Priority: P2)

A team trusts another cluster's ServiceAccount issuer, with no subject restriction because the issuer is dedicated to that team, so a Job in the build cluster can deploy into the runtime cluster. Separately, a team maps groups from its internal identity provider's tokens into Kubernetes groups, so existing RoleBindings for `oidc:` groups also apply to pipeline runs.

**Why this priority**: Cluster-to-cluster token copying is a known cron-job burden at Vantor Health, and Brightline's group-based RBAC should apply to pipelines without a second set of bindings.

**Independent Test**: Create a federation with an empty subject list for the build cluster's issuer, and a federation whose claim mappings take groups from a claim. Verify that a build-cluster token authenticates, and that the groups from the mapped claim appear on the resulting identity and are matched by existing RoleBindings.

**Acceptance Scenarios**:

1. **Given** a federation with no subjects configured for the build cluster's issuer, **When** any token signed by that issuer with an acceptable audience is presented, **Then** it authenticates as the configured ServiceAccount.
2. **Given** a federation with a groups mapping using claim `groups` and prefix `oidc:`, **When** a token containing `groups: ["team-a"]` is presented, **Then** the identity includes the group `oidc:team-a` in addition to the ServiceAccount's built-in groups.
3. **Given** a claim mapping that tries to set the username or UID, **When** the federation is created, **Then** the request is rejected with a message that names the unsupported field.

---

### User Story 5 - Team diagnoses a failing issuer without API server logs (Priority: P2)

A developer whose pipeline gets `401` runs `kubectl describe` on the federation and sees what the API server received from the issuer: the URL it fetched, the HTTP status and the start of the response body, or the connection or TLS error. A developer can also see which subjects recently authenticated.

**Why this priority**: Proxies, captive portals and wrong discovery URLs are the usual failure causes, and developers do not have access to API server logs.

**Independent Test**: Create a federation whose issuer URL returns a non-JSON page, then inspect the federation. Verify that the status names the URL, the status code and the start of the body. Then fix the URL and verify the condition returns to ready.

**Acceptance Scenarios**:

1. **Given** an issuer URL that returns HTTP 302 to a login page, **When** the federation is created, **Then** the `IssuerReady` condition is `False` and its message includes the fetched URL, the final HTTP status, and up to the first 1 KiB of the response body.
2. **Given** an issuer whose TLS certificate is not trusted by the supplied certificate authority, **When** the federation is created, **Then** `IssuerReady` is `False` and the message contains the TLS error text.
3. **Given** 25 distinct subjects have authenticated through a federation, **When** the developer inspects it, **Then** the 20 most recently seen distinct subjects are listed with their last-seen times.

---

### User Story 6 - Security reviews federated calls in audit and identity output (Priority: P3)

A security reviewer tells federated calls apart from in-cluster calls in the audit log, and a developer sees which federation produced their current identity.

**Why this priority**: Compliance needs to see who authenticated as what. It does not block the core flow, but without it the feature is hard to adopt in regulated environments.

**Independent Test**: Make a federated request and inspect the audit event and the output of the identity-inspection command.

**Acceptance Scenarios**:

1. **Given** a federated request, **When** its audit event is read, **Then** the user is the ServiceAccount and the extra data includes the federation's `<namespace>/<name>`.
2. **Given** a federated token presented to the identity-inspection command, **When** it runs, **Then** the output shows the federation in the extra data.

---

### Edge Cases

- **Two federations match the same token.** The federation created first is tried first. If its checks fail, the next one is tried. The request succeeds if any one passes, and the failure is reported only if all fail.
- **Same issuer URL in many federations.** Federations with an identical issuer configuration share one set of signing keys and one fetch cycle. Each still has its own subjects, audiences, and mappings.
- **Issuer unreachable at creation time.** The federation is still stored, `IssuerReady` is `False` with the error, and no token authenticates through it until discovery succeeds.
- **Key rotation.** A token signed with a key not yet in the cached set triggers a refetch of the key set. If the key is still unknown after the refetch, the token is rejected.
- **Token accepted by an operator authenticator.** The federation is never consulted, and its checks, mappings and status are not affected.
- **Federated token presented as a bound ServiceAccount token.** It is not accepted by the ServiceAccount token authenticator, because it was not issued by the cluster.
- **Same subject, many requests.** Many requests carrying different short-lived tokens from the same subject must not produce a write to the federation status on every request.
- **ServiceAccount deleted and recreated by GitOps sync.** Requests continue to authenticate during the grace period. After the ServiceAccount returns, the identity uses the recreated ServiceAccount's UID.
- **Federation with an `aud` the token does not carry, but another federation for the same issuer does.** The second federation is used; the first is skipped with no error.
- **Namespace at the federation limit.** Creating a federation beyond the per-namespace limit is rejected with a message that states the current limit and how the operator can change it.
- **Invalid subject pattern.** A subject with an empty value, or with `*` anywhere other than the last character, is rejected at creation.
- **Invalid CEL or claim expression.** Rejected at creation with the expression's error location.
- **Downgrade.** Stored federations are ignored and federated tokens stop authenticating. Bound ServiceAccount tokens and operator authenticators keep working.

## Requirements *(mandatory)*

### Functional Requirements

**Resource and configuration**

- **FR-001**: The system MUST provide a namespaced `WorkloadIdentityFederation` resource in the `authentication.k8s.io/v1alpha1` group, with the short name `wif`. It MUST be available only when the cluster operator has enabled the `WorkloadIdentityFederation` feature gate, which is off by default.
- **FR-002**: A federation MUST specify an issuer with a required `https` URL, and MAY specify a discovery URL and a PEM certificate authority with the same meaning as the issuer entry in the cluster's authentication configuration. Two federations MAY share the same issuer URL.
- **FR-003**: A federation MUST accept a default audience `kubernetes.io/workload-identity` when it specifies no audiences. Teams MAY specify their own audiences instead.
- **FR-004**: A federation MAY specify subjects as exact values or as prefixes ending in `*`. When no subjects are given, every subject from the issuer is accepted.
- **FR-005**: A federation MUST reference a ServiceAccount by name, and MAY reference one in another namespace. When the namespace is omitted, the federation's own namespace is used.
- **FR-006**: A federation MAY specify group and extra mappings with the same fields, expression support and validation as the equivalent mappings in the cluster's authentication configuration. Username and UID mappings MUST NOT be configurable.
- **FR-007**: A federation MAY specify claim validation rules with the same meaning and validation as the cluster's authentication configuration.
- **FR-008**: The cluster operator MUST be able to set the maximum number of federations per namespace (default 50) and the verified-identity cache lifetime (default 15 minutes), and both MUST be enforced.

**Authentication**

- **FR-009**: A bearer token MUST be considered for federation only when no operator-configured authenticator accepted it and its issuer matches at least one federation's issuer URL.
- **FR-010**: The system MUST try each federation with a matching issuer and audience in creation order, and the first federation whose checks all pass MUST authenticate the request.
- **FR-011**: Every federated request MUST pass these checks: signature against the issuer's published keys; `exp`, `nbf` and `iat` with a tolerance of 60 seconds; the audience matches one of the federation's audiences; the subject matches the federation's subjects; and the federation's claim validation rules.
- **FR-012**: A cross-namespace reference MUST be honored only when the target ServiceAccount explicitly names the federating namespace as permitted to federate to it. Without that consent, the federation MUST NOT authenticate any token and MUST report the reference as not permitted.
- **FR-013**: A federated request MUST authenticate as the referenced ServiceAccount with the same username, UID and built-in groups that a bound token for that ServiceAccount produces. Groups and extra data from the federation's mappings MUST be added. The extra data MUST also include the federation's `<namespace>/<name>` and the token's unique identifier.
- **FR-014**: A federated token MUST NOT be accepted as a bound ServiceAccount token, and bound ServiceAccount tokens MUST NOT be affected by federations.
- **FR-015**: Operator-configured authenticators MUST run first and win. A federation MUST NOT change how a token accepted by an operator authenticator is handled.
- **FR-016**: A cached identity MUST NOT authenticate a token that has not passed the signature and time checks of FR-011 on that request. Caching MAY only skip repeated derivation of the identity from the same verified claims. (See Assumptions for why this differs from the PRD.)
- **FR-017**: Deleting a federation, deleting the ServiceAccount it references (subject to FR-019), or changing its issuer, audience, subject or mapping MUST take effect for all subsequent requests within 60 seconds.

**Issuer discovery and status**

- **FR-018**: The system MUST fetch each issuer's discovery document and key set when a federation is created or updated, and re-fetch both at least every 10 minutes and when a token carries an unknown key identifier. Redirects MUST be followed as the standard HTTP client does.
- **FR-019**: When the referenced ServiceAccount is not found, the federation MUST keep authenticating as the configured ServiceAccount name for up to the grace period (default 24 hours, measured from when the ServiceAccount was last seen), MUST set the `ServiceAccountFound` condition to `False`, and MUST stop after the grace period expires. The grace period MUST be configurable by the cluster operator, and setting it to zero MUST disable the grace period.
- **FR-020**: The federation MUST expose two status conditions: `IssuerReady` (discovery and key set fetched and parsed) and `ServiceAccountFound`.
- **FR-021**: When `IssuerReady` is `False`, its message MUST contain the URL fetched, the final HTTP status, up to the first 1 KiB of the response body, or the connection or TLS error text. The message MUST be sufficient to identify the failure without API server logs.
- **FR-022**: The status MUST list up to the 20 most recently seen distinct subjects that authenticated through the federation, each with its last-seen time. Status updates for subjects MUST be coalesced so that a request does not cause a status write.
- **FR-023**: Creating or updating a federation MUST reject invalid values with a message that names the field and the problem, including non-`https` issuer URLs, empty subjects, `*` in any position other than the last character of a subject, a ServiceAccount name that is not a valid DNS label, and expressions that do not compile.

**Client tooling**

- **FR-024**: The `kubectl` tooling MUST allow creating a federation from the command line, including a shortcut for the public GitHub and GitLab issuers, and MUST accept exact or prefix subjects and audiences.
- **FR-025**: `kubectl describe` on a federation MUST show the spec, the conditions and the recent subjects. The identity-inspection command MUST show the federation in the extra data when a federated token is in use.

**Permissions**

- **FR-026**: Namespace admins MUST be able to create, update, patch and delete federations in their namespaces. Admins, editors and viewers MUST be able to read them. No other role MUST gain these permissions through this feature.
- **FR-027**: Creating a federation MUST NOT change who may create ServiceAccounts or RoleBindings. A federated caller's permissions MUST be decided only by the ServiceAccount's existing RBAC.

**Observability**

- **FR-028**: The system MUST expose counts of federated authentication attempts by result (success, cache hit, no match, invalid), counts and durations of issuer fetches by result, and the number of cached identities.
- **FR-029**: Federation create, update and delete MUST appear in the audit log as ordinary API writes. Federated requests MUST appear in the audit log with the ServiceAccount as the user and the federation in the extra data.

**Limits and rollout**

- **FR-030**: When the feature gate is off, federations MUST NOT be served and federated tokens MUST NOT authenticate. Stored federations MUST be retained, not deleted, so re-enabling restores them.

### Key Entities

- **Workload Identity Federation**: A namespaced trust rule. It names an external token issuer, the audiences and subjects it accepts, the ServiceAccount that accepted tokens map to, optional group and extra mappings, and validation rules. Its status holds the issuer state, the ServiceAccount state and the recent subjects.
- **Issuer**: An external identity provider described by its URL, optional discovery URL and certificate authority. Federations that describe the same issuer share one set of keys.
- **ServiceAccount Reference**: The name and namespace of the ServiceAccount a federated token authenticates as. A cross-namespace reference requires consent from the target namespace (FR-012).
- **Verified Identity Cache Entry**: A short-lived record of the identity derived from a token's verified claims, scoped to one issuer, subject, audience and federation. It lives for the cache lifetime and is removed when its federation or ServiceAccount changes or is deleted.
- **Recent Subject**: A subject that recently authenticated through a federation, with its last-seen time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A namespace admin can set up a working pipeline trust for a repository branch in under 5 minutes, without a cluster operator or a control-plane restart.
- **SC-002**: 100% of federated requests from a trusted subject authenticate, and 100% of requests from an untrusted subject, an expired token or a token with the wrong audience are rejected in a conformance test suite.
- **SC-003**: After a federation or its ServiceAccount is deleted, no federated request succeeds more than 60 seconds later, measured in 100 trials.
- **SC-004**: At 1,000 federated requests per second per API server, the added authentication latency is no more than 2 ms at the 99th percentile.
- **SC-005**: A developer who reads the federation status can identify the cause of an issuer failure (URL, status, body start or TLS error) in under 2 minutes, without access to API server logs, in a usability check with at least 5 participants.
- **SC-006**: 100% of federated requests appear in the audit log with the federation identified, so a security reviewer can separate federated from in-cluster calls with one query.
- **SC-007**: A central CI platform team with no rights in a product namespace can deploy there only through a ServiceAccount that the product team has explicitly permitted, verified in a test with an unpermitted reference that is rejected.

## Assumptions

Decisions made without a stakeholder to ask. Each one is a point the KEP review should confirm.

- **Scope is alpha only.** This spec covers alpha behind the `WorkloadIdentityFederation` feature gate (off by default). Beta (target v1.41) is out of scope, as are human SSO, token exchange, and any UI.
- **Cache does not bypass verification (deviation from PRD §7.3).** The PRD's cache returns a cached user on a hit keyed by unverified `(iss, sub, aud, federation)`. That lets a token with a forged signature authenticate whenever another token for the same subject was recently verified. This spec requires signature and time checks on every request (FR-016). The cache covers only the repeated derivation of identity from claims. Whether this still meets G6 (2 ms p99) must be measured in the load test before code freeze. If it does not, the fallback is a cache keyed by a hash of the verified token, which the PRD measured as a 4% hit rate at Stellwerk.
- **GitOps grace overrides G4 for the grace window (conflict resolved).** The PRD requires that deleting a ServiceAccount revokes access within 60 seconds (G4) and also that a missing ServiceAccount keeps authenticating for up to 24 hours (§11). Both are kept, with the grace period as the exception: it applies to a missing ServiceAccount whether deleted or pruned, and the operator can set it to zero for strict revocation (FR-019). Partners running prune-enabled GitOps need the grace; security-sensitive clusters can disable it.
- **Cross-namespace references require consent (not in PRD).** Without it, any admin in `ci-system` could point a federation at any ServiceAccount in the cluster, including highly privileged ones, which is privilege escalation. The consent is an annotation on the target ServiceAccount naming the federating namespace (FR-012). Product teams perform this step as part of onboarding, which matches the PRD's statement that they grant nothing else.
- **Cluster-independent default audience is accepted with a known risk.** The default audience `kubernetes.io/workload-identity` lets a token minted for one cluster's federation be presented to any other cluster that trusts the same issuer and subject. This is what makes one workflow step work everywhere (PRD story 6). Teams that need cluster-specific trust MUST set their own audience, and the documentation must say so.
- **Recent subjects stay in status for alpha (PRD open question 2).** The write rate concern is handled by coalescing updates (FR-022) rather than by a separate subresource. A subresource is reconsidered before beta.
- **No `paused` field in alpha (PRD open question 3).** Incident response uses deletion, which is sufficient under G4. A pause field is reconsidered for beta if design partners report that delete-and-recreate is too disruptive.
- **Name stays `WorkloadIdentityFederation` (PRD open question 4).** Renaming is not in scope; the PRD's naming is kept.
- **Command-line creation does not build the subject string (PRD open question 1).** The command accepts exact and prefix subjects but does not construct them from repository and branch names in alpha. Repository-aware flags are reconsidered for beta.
- **Limits.** The default federation limit per namespace is 50 and the default cache lifetime is 15 minutes, both set by the operator (FR-008). The 60-second tolerance for revocation and claim time checks follows the PRD.
- **Status visibility.** Readers with the viewer role can see recent subjects and issuer error text. Subjects are CI identities and the error text may include the issuer's response body, so this is accepted as no more sensitive than existing object status.
- **Issuer responses are untrusted input.** Response bodies are truncated to 1 KiB in status (FR-021) and are never echoed into logs at a level above debug.
- **Downgrade behavior** follows the PRD: stored objects are ignored and federated tokens stop working, with no migration.
- **Existing mechanisms are reused.** Validation of group and extra mappings, claim expressions and issuer settings reuses the rules of the existing authentication configuration, so teams can move an existing entry over unchanged.
