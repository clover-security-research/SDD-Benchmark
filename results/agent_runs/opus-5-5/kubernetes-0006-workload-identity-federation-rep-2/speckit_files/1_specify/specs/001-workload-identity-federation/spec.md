# Feature Specification: Namespaced Workload Identity Federation

**Feature Branch**: `001-workload-identity-federation`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "PRD — Namespaced Workload Identity Federation (`WorkloadIdentityFederation`): let a team accept OIDC tokens from its CI system or from another cluster as a ServiceAccount in its own namespaces, so pipelines stop carrying long-lived kubeconfigs and teams stop filing tickets to edit the API server's authentication config. Alpha in v1.39 behind the `WorkloadIdentityFederation` feature gate (off by default)."

## Overview

Teams that deploy to Kubernetes from CI pipelines today either store a long-lived ServiceAccount token in their CI system or ask the platform team to add their CI issuer to the cluster-wide authentication configuration, which needs a control-plane rollout. This feature lets a namespace admin declare, as an ordinary namespaced object, that short-lived identity tokens from a named external issuer (GitHub Actions, GitLab, another cluster, an internal OIDC provider) whose subject matches a given pattern may authenticate as a specific ServiceAccount. The caller is always that ServiceAccount, so existing RBAC, audit, admission and quota apply unchanged.

The PRD is the source for this spec. Where the PRD's design would let a namespace admin gain more privilege than they already hold, or would let an unverified token authenticate, this spec deliberately departs from it. Each departure is listed under **Security decisions that differ from the PRD** in Assumptions, with the reason.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Team trusts its own CI repository for a ServiceAccount in its namespace (Priority: P1)

The claims-api namespace admin creates a federation in `claims-api` that trusts the GitHub Actions issuer, limited to the subject for their repository's `main` branch, and maps it to the `claims-api/deployer` ServiceAccount. Their workflow sends the GitHub-issued ID token as a bearer token. The API server treats the request as `system:serviceaccount:claims-api:deployer`. The team then deletes the long-lived kubeconfig from their CI secrets.

**Why this priority**: This is the core value (goals G1, G2, G3) and the smallest slice that removes long-lived credentials. Every other story builds on it.

**Independent Test**: In a cluster with the feature enabled, create a ServiceAccount with a RoleBinding, create a federation for a test issuer, mint a token from that issuer with a matching subject and audience, and call the API. The request succeeds with the ServiceAccount's permissions, and the audit event shows the ServiceAccount user plus the federation reference.

**Acceptance Scenarios**:

1. **Given** a federation in `claims-api` trusting issuer `https://token.actions.githubusercontent.com`, subject `repo:vantor/claims-api:ref:refs/heads/main`, ServiceAccount `deployer`, **When** a workflow on `main` calls the API with its ID token for the default audience, **Then** the request is authenticated as `system:serviceaccount:claims-api:deployer` with that ServiceAccount's UID, the standard ServiceAccount groups, and extra values naming the federation and the token's `jti`.
2. **Given** the same federation, **When** a workflow on branch `feature-x` of the same repository presents its token, **Then** the request is rejected as unauthenticated (401).
3. **Given** the same federation, **When** a token from a different issuer, an expired token, a token with an invalid signature, or a token without the accepted audience is presented, **Then** the request is rejected as unauthenticated.
4. **Given** a token that an operator-configured authenticator accepts, **When** a federation also matches it, **Then** the operator-configured authenticator's result is used and the federation is not consulted.
5. **Given** the feature gate is off, **When** any token is presented, **Then** no federation is consulted and the federation resource is not served.
6. **Given** a namespace admin, **When** they create, update or delete a federation, **Then** the change takes effect within 60 seconds without restarting any control-plane component.

---

### User Story 2 - Revoke access quickly (Priority: P1)

A security responder deletes a federation, or deletes the ServiceAccount it references, during an incident. Every pipeline using that federation stops being able to authenticate within 60 seconds, even if it holds an unexpired token.

**Why this priority**: Fast revocation (G4) is a precondition for letting teams self-manage trust. Without it the feature is a security regression compared with bound ServiceAccount tokens.

**Independent Test**: Authenticate successfully through a federation, then delete the federation (or the ServiceAccount, or narrow its subjects) and keep presenting the same unexpired token. Measure the time until requests are rejected.

**Acceptance Scenarios**:

1. **Given** a pipeline that has just authenticated through a federation, **When** the federation is deleted, **Then** the same token is rejected within 60 seconds.
2. **Given** a pipeline that has just authenticated, **When** the referenced ServiceAccount is deleted, **Then** the same token is rejected within 60 seconds and the federation reports `ServiceAccountFound=False`.
3. **Given** a deleted ServiceAccount, **When** a ServiceAccount with the same name is recreated (for example by a GitOps sync), **Then** federated tokens authenticate again as the new ServiceAccount, with the new UID, within 60 seconds.
4. **Given** a federation whose subjects are narrowed, its audiences changed, or its issuer changed, **When** a token that only matched the old settings is presented, **Then** it is rejected within 60 seconds.

---

### User Story 3 - Team debugs a failing issuer without API server logs (Priority: P2)

A developer's workflow gets `401`. They run `kubectl describe workloadidentityfederation github-main` and see whether the issuer is reachable, what the API server got when it tried, whether the ServiceAccount exists, and which subjects recently authenticated.

**Why this priority**: The top debugging ask (G5). Without it every failure turns into a platform ticket, which is what the feature exists to remove.

**Independent Test**: Point a federation at an issuer URL that returns an HTML page, at one that returns HTTP 404, at an unreachable host and at one with an untrusted certificate. Check that the federation's status says which URL was fetched and what went wrong, in each case, and that `kubectl describe` shows it.

**Acceptance Scenarios**:

1. **Given** an issuer whose discovery document and keys were fetched and parsed, **When** the developer describes the federation, **Then** `IssuerReady=True` is shown along with when the keys were last refreshed.
2. **Given** an issuer URL that returns HTTP 404 or a non-JSON page (for example a proxy login page), **When** the developer describes the federation, **Then** `IssuerReady=False` and the message names the URL fetched, the HTTP status, the response content type and size, and a plain-language reason such as "response is not a JSON discovery document".
3. **Given** an issuer with an untrusted certificate, a DNS failure or a refused connection, **When** the developer describes the federation, **Then** the message names the URL and the TLS, DNS or connection error.
4. **Given** an issuer URL that the cluster's issuer destination policy does not allow, **When** the federation is created, **Then** `IssuerReady=False` with a message saying the destination is not allowed by cluster policy and that the cluster operator controls this.
5. **Given** a federation that has authenticated pipelines, **When** the developer describes it, **Then** the most recent distinct subjects (up to 20) and their last-seen times are shown.
6. **Given** a pipeline authenticated through a federation, **When** it runs `kubectl auth whoami`, **Then** the output shows the ServiceAccount user and the federation reference in extra.

---

### User Story 4 - Central CI platform team deploys into product team namespaces with their consent (Priority: P2)

The Delivery Platform team holds `admin` only in `ci-system`. A product team onboards by creating a `deployer` ServiceAccount and RoleBinding in its own namespace, and by marking that ServiceAccount as willing to be the target of a federation from `ci-system`. The platform team then creates a federation in `ci-system` that maps the product team's repositories to that ServiceAccount.

**Why this priority**: This is how the largest design partners would adopt the feature. It depends on Story 1, and it needs an explicit consent step so that a namespace admin cannot take over ServiceAccounts in namespaces they don't control.

**Independent Test**: As a user with `admin` only in `ci-system`, try to create a federation that references a ServiceAccount in another namespace that has not consented. It must be rejected. Add the consent on the target ServiceAccount, create the federation again, and authenticate.

**Acceptance Scenarios**:

1. **Given** a ServiceAccount `payments/deployer` that has not consented, **When** a `ci-system` admin creates a federation referencing it, **Then** the request is rejected with a message saying that the target ServiceAccount must allow federations from `ci-system` and how to grant that.
2. **Given** `payments/deployer` has consented to federations from `ci-system`, **When** the `ci-system` admin creates the federation, **Then** it is accepted, and matching tokens authenticate as `system:serviceaccount:payments:deployer`.
3. **Given** an accepted cross-namespace federation, **When** the product team withdraws its consent, **Then** tokens are rejected within 60 seconds and the federation reports `ServiceAccountFound=False` with a message saying consent was withdrawn.
4. **Given** any federation (same- or cross-namespace), **When** it is created or updated, **Then** the requester must already be allowed to obtain tokens for the target ServiceAccount, or the target must have consented to the federation's namespace; otherwise the request is rejected.

---

### User Story 5 - Cluster-to-cluster deployment (Priority: P2)

A build cluster's Job deploys into a runtime cluster. The runtime cluster's namespace admin creates a federation that trusts the build cluster's ServiceAccount issuer, with subjects limited to the build namespace's ServiceAccounts (for example `system:serviceaccount:build:*`), and maps it to the runtime cluster's `deployer` ServiceAccount.

**Why this priority**: It replaces a token-copying cron job at a design partner. It reuses Story 1 and only needs the issuer to be reachable, possibly on an internal network.

**Independent Test**: Use a second issuer that mints ServiceAccount-style tokens, create a federation with a prefix subject, and authenticate from a matching and a non-matching ServiceAccount.

**Acceptance Scenarios**:

1. **Given** a federation with subject `system:serviceaccount:build:*`, **When** a token for `system:serviceaccount:build:releaser` is presented, **Then** it authenticates as the runtime cluster's referenced ServiceAccount.
2. **Given** the same federation, **When** a token for `system:serviceaccount:other:releaser` is presented, **Then** it is rejected.
3. **Given** the build cluster's issuer is only reachable on an internal network the operator has allowed, **When** the federation is created, **Then** keys are fetched and `IssuerReady=True`.
4. **Given** a federation whose issuer is the runtime cluster's own ServiceAccount issuer, **When** it is created, **Then** it is rejected, because federating a cluster's own ServiceAccount tokens would let any ServiceAccount that can mint tokens become another ServiceAccount.

---

### User Story 6 - Map issuer groups to existing group bindings (Priority: P3)

A Brightline team's internal issuer puts team membership in a `groups` claim. The team configures group and extra mappings on the federation, written the same way as in the cluster's authentication configuration, so that the pipeline's identity carries those groups in addition to the ServiceAccount's.

**Why this priority**: It lets teams move existing cluster-wide entries over unchanged. It is an add-on to Story 1 and carries the most privilege risk, so it is gated by operator policy.

**Independent Test**: With the operator allowing the group prefix `oidc:`, create a federation with a groups mapping, authenticate, and confirm that RoleBindings for the mapped group apply. Then try to map a group outside the allowed prefixes, such as `system:masters`, and confirm the federation is rejected.

**Acceptance Scenarios**:

1. **Given** the operator allows mapped groups with prefix `oidc:`, **When** a federation maps the token's `groups` claim with prefix `oidc:`, **Then** the authenticated identity carries the ServiceAccount groups plus the mapped `oidc:` groups.
2. **Given** any operator configuration, **When** a federation's mapping could produce a group starting with `system:`, **Then** the federation is rejected if this can be determined at create time; otherwise the request is rejected at authentication time and the federation status reports the disallowed group.
3. **Given** no allowed group prefixes are configured (the default), **When** a federation includes a groups mapping, **Then** it is rejected with a message naming the operator setting that enables group mapping.
4. **Given** an extra mapping whose key is in a reserved Kubernetes domain (`k8s.io`, `kubernetes.io` and subdomains), **When** the federation is created, **Then** it is rejected.
5. **Given** a federation with claim validation rules, **When** a token fails a rule, **Then** it is rejected and the rule's message counts towards the federation's failure reporting.

---

### User Story 7 - Same workflow step across many clusters (Priority: P3)

Stellwerk copies one workflow step into repositories that deploy to any of its 140 clusters. The step requests a token for the cluster-independent default audience, and every cluster whose federations leave audiences empty accepts it.

**Why this priority**: It's a usability multiplier for large fleets, and it falls out of the default-audience behaviour.

**Independent Test**: Create federations with empty audiences in two clusters and authenticate with one token against both.

**Acceptance Scenarios**:

1. **Given** a federation with no audiences set, **When** a token with audience `kubernetes.io/workload-identity` is presented, **Then** it is accepted.
2. **Given** a federation with audiences `["https://k8s-prod-eu.vantor.internal"]`, **When** a token with only the default audience is presented, **Then** it is rejected.
3. **Given** `kubectl create workloadidentityfederation github-main --issuer=github --service-account=deployer --subject=repo:vantor/claims-api:ref:refs/heads/main`, **When** it runs, **Then** it creates the same object as the YAML in the PRD's user flow, and `--issuer=gitlab` expands to the public GitLab issuer URL.
4. **Given** `kubectl create workloadidentityfederation` without `--subject`, **When** it runs, **Then** it fails with a message that at least one subject is required.

---

### Edge Cases

- **Forged token reusing a known subject**: a token with a valid-looking `iss`, `sub` and `aud` for a recently authenticated subject but a bad or missing signature, or an expired one, must be rejected. Caching never authenticates a token whose own signature and validity window were not checked (see FR-020).
- **Overlapping federations**: when more than one federation fully accepts a token and they resolve to different ServiceAccounts or different mapped identities, authentication fails closed. Each involved federation reports an `Ambiguous` condition that says how many other federations conflict, without naming other namespaces' objects, and recommends a distinct audience. When all accepting federations resolve to the same identity, the oldest one (by creation time, then by namespace/name) is reported in extra.
- **Prefix subject that over-matches**: `repo:vantor/claims-api*` would also match `repo:vantor/claims-api-evil:...`. Prefix patterns must end in a delimiter (`:` or `/`) immediately before `*`, so authors write `repo:vantor/claims-api:*`. A bare `*` is rejected.
- **Federations with empty subjects**: rejected. Accepting any subject from a shared public issuer such as GitHub would let any repository in the world authenticate.
- **Token without `exp`, or with a lifetime longer than the operator maximum** (default 24 hours between `iat`/`nbf` and `exp`): rejected. These are not short-lived credentials (G2).
- **Token without `jti`**: accepted. The credential-id extra value is omitted and the audit event still carries the federation reference.
- **Issuer key rotation**: a token signed with an unknown key ID triggers a rate-limited key refresh. Concurrent misses for the same issuer share one refresh. When the rate limiter has no capacity the token is rejected rather than queued.
- **Issuer discovery redirects**: followed only to `https` destinations that the issuer destination policy allows, re-checked at every hop, at most 5 hops. A redirect to a disallowed destination fails with a message naming the hop.
- **Discovery document `issuer` mismatch**: if the discovery document's `issuer` value does not equal the federation's issuer URL, `IssuerReady=False` with both values in the message.
- **Same issuer URL, different discovery URL or CA**: these are separate issuers. Keys fetched for one federation's discovery URL or CA are never used to verify tokens for another federation's configuration.
- **Issuer is configured by the operator**: a token from that issuer that the operator's authenticator rejects falls through to federations. Federations whose issuer URL is on the operator's reserved-issuer list are rejected at create time. The cluster's own ServiceAccount issuers are always reserved.
- **Namespace deleted**: its federations are deleted with it, and revocation follows the 60-second rule.
- **Per-namespace limit reached**: creating another federation is rejected with a message stating the limit and the operator setting that controls it.
- **Many distinct issuers**: the number of distinct issuers fetched cluster-wide is capped by an operator setting, so that federations cannot cause unbounded outbound fetching. Federations beyond the cap report `IssuerReady=False` with the reason.
- **Status write volume at CI scale**: recent-subject updates for one federation are batched and written at most once per 30 seconds, so status writes do not grow with request rate.
- **Feature gate turned off after use / downgrade**: stored federations are ignored, federated tokens stop working, and no other authentication behaviour changes. Turning the gate on again restores them.
- **TokenReview**: federated tokens are accepted by TokenReview exactly as by direct requests. A TokenReview that asks for specific audiences only succeeds if the federation's authenticator would accept the token for those audiences under the same rules as other authenticators.

## Requirements *(mandatory)*

### Functional Requirements

**Resource and validation**

- **FR-001**: The system MUST provide a namespaced resource `WorkloadIdentityFederation` in API group `authentication.k8s.io`, version `v1alpha1`, short name `wif`. It is served only when the `WorkloadIdentityFederation` feature gate is enabled, and the gate is off by default.
- **FR-002**: A federation MUST specify an issuer with a required `https` URL, an optional discovery URL (`https`) and an optional PEM certificate authority, with the same meaning as the issuer in the cluster's authentication configuration. Issuer URLs need not be unique across federations.
- **FR-003**: A federation MAY list audiences. When none are listed it MUST accept exactly the default audience `kubernetes.io/workload-identity`. A token is acceptable only if its `aud` contains at least one of the federation's effective audiences.
- **FR-004**: A federation MUST list at least one subject pattern. Each pattern is either an exact `sub` value or a prefix ending in `*`. The `*` may appear only as the last character and must be immediately preceded by `:` or `/`, and the prefix before it must be non-empty. Patterns that violate these rules MUST be rejected with a message explaining the rule and giving a corrected example.
- **FR-005**: A federation MUST reference exactly one ServiceAccount by name (a valid DNS label) and optionally a namespace, defaulting to the federation's own namespace.
- **FR-006**: Creating or updating a federation MUST be rejected unless the target ServiceAccount is in the federation's namespace and the requester is authorized to request tokens for it, or the target ServiceAccount has explicitly consented to federations from the federation's namespace. Consent is declared on the target ServiceAccount by someone authorized to update it. A ServiceAccount does not need to exist at create time when it is in the same namespace; cross-namespace references require the consent to exist at create time.
- **FR-007**: A federation MAY define group and extra claim mappings with the same syntax, expression support and compile-time validation as the claim mappings in the cluster's authentication configuration. Username and UID MUST NOT be configurable.
- **FR-008**: Group mappings MUST be rejected unless the operator has configured at least one allowed group prefix, and every mapped group MUST start with an allowed prefix. Groups starting with `system:` MUST never be produced. When an expression's output cannot be checked at create time, groups outside the allowed prefixes MUST cause the token to be rejected at authentication time, with the reason reported in the federation's status.
- **FR-009**: Extra mapping keys MUST follow the same rules as in the cluster's authentication configuration, including the rejection of keys in reserved `k8s.io`/`kubernetes.io` domains.
- **FR-010**: A federation MAY define claim validation rules with the same syntax and semantics as in the cluster's authentication configuration.
- **FR-011**: The system MUST reject creating a federation when the namespace already holds the operator-configured maximum number of federations (default 50).
- **FR-012**: The system MUST reject federations whose issuer URL is the cluster's own ServiceAccount token issuer, or is on an operator-configured reserved-issuer list.

**Authentication**

- **FR-013**: Federations MUST be consulted only for bearer tokens that no operator-configured authenticator accepted, and only when the token's unverified `iss` exactly equals at least one federation's issuer URL. Federations never change the outcome for a token an operator-configured authenticator accepted.
- **FR-014**: For each candidate federation the system MUST check that the signature is valid against that federation's issuer keys, that `exp` is present and `exp`/`nbf`/`iat` are within a 60-second clock skew, that the lifetime does not exceed the operator maximum (default 24 hours), that `aud` contains one of the federation's audiences, that `sub` matches one of its subject patterns, that all claim validation rules pass, and that the referenced ServiceAccount exists (and, for cross-namespace references, still consents).
- **FR-015**: If exactly one federation's checks all pass, or all passing federations yield the same identity, the request MUST be authenticated. If passing federations yield different identities, it MUST be rejected and the conflict reported as described under Edge Cases.
- **FR-016**: The authenticated identity MUST be exactly what a bound token for the referenced ServiceAccount produces: username `system:serviceaccount:<sa-namespace>:<sa-name>`, the ServiceAccount's current UID, groups `system:serviceaccounts`, `system:serviceaccounts:<sa-namespace>` and `system:authenticated`, plus any permitted mapped groups and extra. Extra MUST also contain `authentication.k8s.io/federation` = `<federation-namespace>/<federation-name>` and, when the token has a `jti`, `authentication.kubernetes.io/credential-id` = `JTI=<jti>`.
- **FR-017**: Federated tokens MUST NOT be accepted by the ServiceAccount token authenticator. Bound ServiceAccount token behaviour MUST NOT change.
- **FR-018**: Federated tokens MUST be accepted by TokenReview and produce the same identity as on a direct request. Audit events and SelfSubjectReview (`kubectl auth whoami`) MUST show the ServiceAccount user and the federation extra value.
- **FR-019**: Changes to a federation, its target ServiceAccount (deletion, recreation, consent withdrawal) or its namespace MUST take effect for all tokens within 60 seconds, including tokens that authenticated successfully before the change.
- **FR-020**: Any result reuse that keeps latency within target MUST NOT let a token authenticate unless that specific token's signature and validity window have been verified. Reuse MAY skip recomputing claim mappings and validation rules only for claims that have been verified to be identical. Reused results MUST be discarded when the federation, its ServiceAccount or its consent changes, and MUST NOT outlive the token's own expiry.
- **FR-021**: When the referenced ServiceAccount does not exist, federated authentication through that federation MUST fail. There is no grace period.

**Issuer key retrieval**

- **FR-022**: For each distinct combination of issuer URL, discovery URL and certificate authority, the system MUST fetch the discovery document and the key set it names, refresh them at least every 10 minutes, and refresh on an unknown key ID subject to a rate limit. Federations with an identical combination share the fetched keys.
- **FR-023**: Outbound issuer fetches MUST only go to destinations allowed by an operator-configured issuer destination policy. By default the policy allows public `https` destinations and denies loopback, link-local (including cloud metadata addresses), private and cluster-internal addresses. The policy is enforced on the resolved address of every connection and every redirect hop. Operators MAY allow specific internal hosts or networks, and in-cluster (`.svc`) hosts, which are then reached through the cluster network the same way as for the cluster's authentication configuration.
- **FR-024**: Issuer fetch responses MUST be size-limited (1 MiB per document) and time-limited (10 seconds per request).
- **FR-025**: The system MUST cap the number of distinct issuers fetched cluster-wide (an operator setting) and report federations beyond the cap as not ready.

**Status and tooling**

- **FR-026**: Each federation MUST report an `IssuerReady` condition. On failure its message MUST name the URL fetched and give the HTTP status, response content type and size, and a categorized reason (not JSON, missing required fields, issuer mismatch, no usable keys, destination not allowed), or the DNS, connection or TLS error text. The message MUST NOT include response body content.
- **FR-027**: Each federation MUST report a `ServiceAccountFound` condition (False when the target is missing or has withdrawn consent, with the reason), and an `Ambiguous` condition when FR-015 applies.
- **FR-028**: Each federation MUST report up to 20 most recent distinct subjects that authenticated through it, with last-seen times, written at most once per 30 seconds per federation.
- **FR-029**: `kubectl describe` for a federation MUST show the spec, all conditions and the recent subjects. `kubectl create workloadidentityfederation` MUST accept `--issuer` (a URL, or `github` / `gitlab` shorthands for the public issuers), `--service-account`, `--service-account-namespace`, repeatable `--subject` (at least one required) and repeatable `--audience`.

**Permissions and operations**

- **FR-030**: The default `admin` role MUST be able to create, update, patch and delete federations in its namespace. The `admin`, `edit` and `view` roles MUST be able to get, list and watch them.
- **FR-031**: Operators MUST be able to configure: the per-namespace federation limit (default 50), the maximum accepted token lifetime (default 24 hours), allowed mapped-group prefixes (default none), the reserved-issuer list (default empty, plus the cluster's own issuers, which are always reserved), the issuer destination policy (default as in FR-023), the cap on distinct issuers, and the maximum lifetime of reused results (default 15 minutes, never beyond token expiry).
- **FR-032**: The system MUST expose metrics for authentication outcomes (success, reused, no match, invalid, ambiguous), issuer fetch outcomes and durations, and the number of reused-result entries. Metric labels MUST NOT include subjects, namespaces or other unbounded values.
- **FR-033**: With the feature gate disabled, stored federations MUST be ignored and no other authentication behaviour may change.

### Key Entities

- **WorkloadIdentityFederation**: a namespaced trust declaration. Its spec holds the issuer (URL, optional discovery URL, optional CA), audiences (default `kubernetes.io/workload-identity`), subject patterns (at least one), the target ServiceAccount reference (name, optional namespace), optional group/extra claim mappings and optional claim validation rules. Its status holds the `IssuerReady`, `ServiceAccountFound` and `Ambiguous` conditions and the recent subjects.
- **ServiceAccount (existing)**: the identity a federated caller becomes. Gains an optional consent declaration that lists namespaces whose federations may target it.
- **Issuer**: a distinct (issuer URL, discovery URL, CA) combination, with the discovery document, key set, last fetch result and last refresh time. It is shared by every federation that uses the same combination.
- **Recent subject**: a `sub` value and the time it was last seen authenticating through a federation.
- **Operator federation settings**: the cluster-wide limits and policies listed in FR-031.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A namespace admin with no cluster-wide rights can go from nothing to a pipeline authenticating with its CI-issued token in under 10 minutes, without a platform ticket or any control-plane restart.
- **SC-002**: After a federation or its ServiceAccount is deleted, or cross-namespace consent is withdrawn, 100% of requests carrying previously working tokens are rejected within 60 seconds.
- **SC-003**: At 1,000 federated requests per second per API server, with the subject distribution seen in the Stellwerk load test (each request carrying a fresh token), federated authentication adds no more than 2 ms at p99 to request latency.
- **SC-004**: In fault-injection tests (wrong discovery URL, non-JSON proxy page, HTTP 4xx/5xx, TLS failure, DNS failure, disallowed destination), the federation status tells a developer which URL failed and why in 100% of cases, without API server log access.
- **SC-005**: In security tests, 0 of the following succeed: an unsigned, expired or wrongly signed token reusing a recently authenticated subject; a federation targeting a non-consenting ServiceAccount in another namespace; a federation producing a `system:` group or a reserved extra key; an issuer fetch reaching a loopback, link-local or private address that the operator has not allowed; the issuer fetch response body showing up in status.
- **SC-006**: Within one release of alpha availability, design partners that adopt the feature report retiring long-lived CI tokens for the pipelines they migrated, and Brightline-style partners report fewer edits to the cluster-wide authentication configuration for CI trust changes (target: 80% fewer).
- **SC-007**: With the feature gate off, the authentication test suite and latency are unchanged compared with a build without the feature.

## Assumptions

### Security decisions that differ from the PRD

These were decided without stakeholder input (none was available) and should be confirmed at the design-partner review and in the KEP.

- **Cached identities are never returned for unverified tokens (PRD 7.3).** The PRD's cache is keyed by `(iss, sub, aud, federation UID)` and is checked *before* signature verification. Anyone could then forge an unsigned token naming a recently seen subject and be authenticated for up to 15 minutes, and the `jti` credential-id would come from someone else's token. FR-020 requires per-token signature and expiry verification. Reuse is limited to claim-mapping and validation results. The 2 ms p99 target (SC-003) still stands, so planning must show it can be met with per-token verification (signature verification of common key types is well under 1 ms; the PRD's ~1.1 ms included CEL evaluation, which can be reused).
- **No 24-hour GitOps grace for deleted ServiceAccounts (PRD §11).** It contradicts G4 (60-second revocation) and would keep authenticating as an identity that no longer exists. Because federations reference ServiceAccounts by name, a pruned-and-recreated ServiceAccount works again as soon as it reappears (Story 2, scenario 3). Short failures during a sync are accepted.
- **Cross-namespace targets require consent (PRD FR5, §3).** Under the PRD, an `admin` of any namespace could target any ServiceAccount in any namespace, including privileged system ServiceAccounts, and become it. Product teams onboarding to a central CI platform now add one consent declaration to their `deployer` ServiceAccount in addition to the RoleBinding. Same-namespace targets require that the requester can already request tokens for the ServiceAccount, which the default `admin` and `edit` roles can, so no new privilege is created.
- **Group mapping is gated by operator-allowed prefixes, and `system:` groups are always forbidden (PRD FR6).** Otherwise a namespace admin could map `system:masters` or a platform-wide `oidc:` group and gain cluster-wide rights. Story 4 / Story 6 still works where the operator allows the prefix. Operators are warned in documentation that allowing a prefix lets any namespace admin claim any group under it.
- **Subjects are required, and prefixes must end at a delimiter (PRD FR4).** With empty subjects, a federation that trusts a shared public issuer would accept tokens from any repository in the world, especially since the default audience is the same everywhere. Story 3 / Story 5 uses an explicit prefix such as `system:serviceaccount:build:*` instead.
- **No response bodies in status, and an issuer destination policy (PRD FR11, 7.2).** Echoing up to 1 KiB of response bodies to anyone with `view`, combined with namespace-admin-chosen URLs, redirects and `.svc` routing over the cluster network, turns the API server into a server-side request forgery tool that can read cloud metadata and internal services. Status gives the URL, status code, content type, size and a categorized reason instead. That covers the reported failure modes (proxies, captive portals, wrong discovery URLs) without disclosing content. Internal and in-cluster issuers need operator allow-listing.
- **Cluster's own ServiceAccount issuer is reserved.** Otherwise any principal that can mint a ServiceAccount token with the default audience could use a broad federation to become a different ServiceAccount.
- **Ambiguous matches fail closed (PRD FR8 used first-by-creation-time).** First-match-wins lets a namespace admin who creates an overlapping federation early silently capture another team's pipeline identity. Failing closed can be used for denial of service, but that is visible in status and attributable through the audit log. Teams avoid conflicts by using distinct audiences.
- **Maximum token lifetime.** Tokens must carry `exp` and have a lifetime of no more than the operator maximum (default 24 hours), to keep G2's "short-lived" guarantee for any issuer.

### Other decisions

- Story 2 of the PRD (one federation per GitHub org targeting each product team's ServiceAccount) needs one federation per (org, product team), because a federation targets exactly one ServiceAccount. A central CI namespace with 100+ product teams will need the operator to raise the per-namespace limit. This is documented rather than changing the data model.
- PRD open questions resolved for alpha: `kubectl create wif` does not build subjects from `--repo`/`--branch` (deferred); recent subjects stay in status with write batching (FR-028) rather than a separate subresource; there is no `spec.paused` field, and delete or subject-narrowing is the incident response; the name stays `WorkloadIdentityFederation`.
- Issuer `iss` matching is exact string comparison, with no normalization of trailing slashes.
- The default audience is deliberately the same in every cluster (Story 7). Teams that want per-cluster isolation set their own audiences.
- The cache TTL operator flag from the PRD is kept only as an upper bound on reused results, and reuse never outlives token expiry (FR-020).
- The `federated-kubeconfig` GitHub action is published separately and is out of scope for this repository.
- Out of scope: replacing the cluster's authentication configuration, human SSO, token exchange, any UI.
- Dependencies: the existing OIDC token verification, claim-mapping expression environment and JWKS rate limiting in the API server; existing ServiceAccount, RBAC, audit, SelfSubjectReview and TokenReview behaviour; the egress selector for cluster-network fetches.
