# Feature Specification: Namespaced Workload Identity Federation

**Feature Branch**: `001-workload-identity-federation`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Namespaced Workload Identity Federation (`WorkloadIdentityFederation`): let a team accept OIDC tokens from its CI system or from another cluster as a ServiceAccount in its own namespaces, so pipelines stop carrying long-lived kubeconfigs and teams stop filing tickets to edit the API server's authentication config. Alpha in v1.39 behind the `WorkloadIdentityFederation` feature gate."

> **Reading note.** This specification follows the PRD except where the PRD's design would let one tenant affect another tenant or the control plane, or contradicts its own goals. Those departures are listed in [Decisions that depart from the PRD](#decisions-that-depart-from-the-prd), each with its reason. Kubernetes API names (resource kind, field names, flags) appear here because they are the user-facing surface of the feature; internal design is left to planning.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A team trusts its own CI repository for its own ServiceAccount (Priority: P1)

A namespace admin creates a `WorkloadIdentityFederation` in the team's namespace that names an external issuer (for example GitHub Actions), the token subjects allowed (for example the repository's `main` branch) and a ServiceAccount in the same namespace. From then on the pipeline authenticates to the cluster with the short-lived ID token its CI system already issues, and acts as that ServiceAccount. The long-lived kubeconfig in the CI secret store is deleted. No platform ticket and no control-plane restart is involved.

**Why this priority**: This is the core value of the feature (PRD goals G1, G2, G3) and the smallest slice that is useful by itself.

**Independent Test**: With the feature enabled and a cluster federation audience configured, create a federation and a ServiceAccount with a RoleBinding in one namespace, present a token signed by a test issuer, and confirm the request is authorised exactly as the ServiceAccount would be.

**Acceptance Scenarios**:

1. **Given** a federation in `claims-api` trusting issuer I, subject S and ServiceAccount `deployer`, **When** a caller presents a validly signed, unexpired token from I with subject S and the federation's audience, **Then** the request is authenticated as `system:serviceaccount:claims-api:deployer` with the ServiceAccount's UID and the standard ServiceAccount groups, and existing RBAC for that ServiceAccount applies unchanged.
2. **Given** the same federation, **When** a token from I has a subject that is not listed, a wrong audience, an invalid signature, or is expired, **Then** the request is rejected as unauthenticated.
3. **Given** the same federation, **When** someone presents a token that copies the issuer, subject and audience of a recently accepted token but is not validly signed by the issuer, **Then** the request is rejected, regardless of how recently a genuine token was accepted.
4. **Given** a federated request succeeded, **When** security reviews the audit log or the caller runs `kubectl auth whoami`, **Then** the identity shown is the ServiceAccount, with the federation's `<namespace>/<name>` and the token's own identifier present in the user's extra attributes.
5. **Given** a user with only the `edit` or `view` role in the namespace, **When** they try to create, change or delete a federation, **Then** the request is denied; they can still read it.
6. **Given** a federation manifest with no subjects, **When** it is submitted, **Then** it is rejected with a message explaining that subjects must be listed, or that `*` must be given explicitly to accept every subject of the issuer.

---

### User Story 2 - Access ends quickly when trust is withdrawn (Priority: P1)

A namespace admin responding to an incident deletes the federation, narrows its subjects, or deletes the ServiceAccount. Every pipeline that relied on that trust loses access within a minute, including pipelines holding tokens that were accepted moments earlier.

**Why this priority**: A credential mechanism that cannot be revoked promptly is not safe to ship (PRD goal G4). This must hold from the first release.

**Independent Test**: Authenticate successfully with a token, withdraw trust in each of the supported ways, and confirm the same token is rejected within 60 seconds on every API server.

**Acceptance Scenarios**:

1. **Given** a token that was just accepted through a federation, **When** the federation is deleted, **Then** the same token is rejected within 60 seconds.
2. **Given** a token that was just accepted, **When** the federation is updated so the token no longer matches (subject, audience, validation rule or issuer changed), **Then** the same token is rejected within 60 seconds.
3. **Given** a token that was just accepted, **When** the referenced ServiceAccount is deleted, **Then** the same token is rejected within 60 seconds and the federation's status shows the ServiceAccount is not available.
4. **Given** the ServiceAccount was deleted and later recreated with the same name, **When** a valid token is presented, **Then** it is accepted again without any change to the federation, and the identity carries the new ServiceAccount's UID.
5. **Given** a token that was accepted, **When** the token's own expiry passes, **Then** it is rejected even if nothing else changed.

---

### User Story 3 - A developer finds out why a pipeline gets 401 (Priority: P2)

A developer whose workflow fails with `401` runs `kubectl describe workloadidentityfederation` and sees whether the API server could reach the issuer and read its keys, whether the ServiceAccount is available, which audience the federation expects, and which subjects have authenticated recently. They can fix a wrong URL, a wrong subject pattern or a wrong audience without access to API server logs.

**Why this priority**: The top debugging ask from design partners (PRD goal G5). Without it every failure becomes a platform ticket, which defeats G1.

**Independent Test**: Point a federation at issuers that fail in each common way (DNS failure, untrusted certificate, non-2xx response, a page that is not a discovery document, a refused destination) and confirm the status identifies the failure well enough to act on.

**Acceptance Scenarios**:

1. **Given** a federation whose discovery URL returns HTTP 404, **When** the developer describes the federation, **Then** the `IssuerReady` condition is `False` and its message names the URL requested, the step that failed (discovery or keys) and the HTTP status code.
2. **Given** a federation whose issuer returns a login page or other non-discovery content, **When** the developer describes it, **Then** the condition says the response was not a valid discovery document, and no part of the response body appears in the status.
3. **Given** a federation whose issuer address is not permitted as a fetch destination, **When** the developer describes it, **Then** the condition says the destination is not permitted and that the cluster operator controls which internal destinations are allowed.
4. **Given** a working federation, **When** the developer describes it, **Then** they see the exact audience value(s) a token must carry, and up to 20 distinct subjects that recently authenticated with their last-seen times.
5. **Given** a developer with only `view` in the namespace, **When** they describe the federation, **Then** they see the same spec, conditions and recent subjects.

---

### User Story 4 - A cluster operator enables and bounds the feature (Priority: P2)

A cluster operator turns the feature on, gives the cluster its federation audience, sets the per-namespace limit and decides which non-public network destinations (if any) federations may use as issuers. Operator-configured authenticators keep working exactly as before, and nothing a namespace admin does with a federation can change how operator-handled tokens are treated or reach parts of the network the operator did not allow.

**Why this priority**: The feature cannot be enabled safely in a multi-tenant cluster without these controls, and the operator persona is the gatekeeper for adoption.

**Independent Test**: Enable the feature with defaults; confirm operator-configured authentication is unchanged, the per-namespace limit is enforced, and federations naming loopback, link-local or unlisted internal destinations never cause a fetch to those destinations.

**Acceptance Scenarios**:

1. **Given** the feature gate is off, **When** anyone tries to use the resource or present a federated token, **Then** the resource is not served and the token is not accepted.
2. **Given** a namespace already holds the configured maximum number of federations, **When** another is created, **Then** creation is rejected with a message stating the limit.
3. **Given** an issuer that the operator has configured in the cluster-wide authentication configuration, or the cluster's own ServiceAccount issuer, **When** a federation names the same issuer, **Then** that federation never authenticates any token and its status says the issuer is reserved; a token from that issuer is handled only by the operator-configured authenticator, whether that authenticator accepts or rejects it.
4. **Given** default settings, **When** a federation's issuer URL, discovery URL, key-set URL or any redirect resolves to a loopback, link-local or other non-public address, **Then** no request is sent to that address and the status reports a refused destination.
5. **Given** the operator has allow-listed an internal destination, **When** a federation names an issuer there, **Then** discovery and key fetches succeed.
6. **Given** the operator has not configured a cluster federation audience, **When** a federation relies on the default audience, **Then** it authenticates nothing and its status says the cluster audience is not configured.

---

### User Story 5 - A build cluster deploys into a runtime cluster (Priority: P2)

A team that owns a build cluster trusts that cluster's ServiceAccount issuer in the runtime cluster, so a Job in the build cluster can deploy using its own projected ServiceAccount token instead of a copied credential.

**Why this priority**: Second most requested scenario; it reuses Story 1 entirely and adds only issuer reachability on internal networks and custom trust roots.

**Independent Test**: Run an issuer with a private certificate authority on an operator-allow-listed internal address, create a federation with that authority and `*` or specific subjects, and authenticate with a token from it.

**Acceptance Scenarios**:

1. **Given** the build cluster's issuer is on an internal address the operator has allow-listed and uses a private certificate authority set on the federation, **When** a Job presents its token with the federation's audience, **Then** it is authenticated as the referenced ServiceAccount.
2. **Given** a federation with subjects `["*"]` for an issuer dedicated to the team, **When** any subject from that issuer presents a valid token, **Then** it is accepted.
3. **Given** the build cluster uses the same issuer URL as the runtime cluster's own ServiceAccount issuer, **When** the federation is created, **Then** its status reports the issuer as reserved and no token is accepted through it.

---

### User Story 6 - A central CI platform team deploys into product teams' namespaces (Priority: P3)

A CI platform team that is admin only in `ci-system` owns the company's CI integration. For each product team that has onboarded, it creates a federation in `ci-system` that references that team's `deployer` ServiceAccount in the team's namespace. A product team onboards by creating the ServiceAccount, its RoleBinding, and an explicit statement that federations from `ci-system` may act as that ServiceAccount. The product team can withdraw that statement at any time.

**Why this priority**: Valuable for large adopters, but it crosses a namespace boundary and so depends on the consent model; Stories 1–5 deliver value without it.

**Independent Test**: Create a cross-namespace federation with and without the target namespace's consent and confirm authentication succeeds only with it, and stops within 60 seconds of consent being removed.

**Acceptance Scenarios**:

1. **Given** a federation in `ci-system` referencing `team-a/deployer`, and `team-a` has not opted in, **When** a matching token is presented, **Then** it is rejected and the federation's status says the ServiceAccount is not available to it.
2. **Given** `team-a` has opted in `deployer` for federations from `ci-system`, **When** a matching token is presented, **Then** it is authenticated as `system:serviceaccount:team-a:deployer`.
3. **Given** the opt-in exists for `ci-system`, **When** a federation in any other namespace references `team-a/deployer`, **Then** it authenticates nothing.
4. **Given** a working cross-namespace federation, **When** `team-a` removes its opt-in, **Then** tokens are rejected within 60 seconds.
5. **Given** a federation in a tenant namespace referencing a ServiceAccount in `kube-system` or any other namespace that has not opted in, **When** any token is presented, **Then** it is rejected.

---

### User Story 7 - A team maps token groups to Kubernetes groups (Priority: P3)

A team whose issuer puts group claims in its tokens maps those claims to Kubernetes groups on the federated identity so that RoleBindings can be written against them. Mapped groups always carry a prefix that identifies the federation's namespace, so they cannot collide with groups asserted by the operator's authenticators or by Kubernetes itself.

**Why this priority**: Useful but not required for the main deployment flow; RBAC on the ServiceAccount itself already covers most needs.

**Independent Test**: Create a federation with a group mapping, present a token with group claims, and confirm the resulting identity carries only namespace-scoped mapped groups in addition to the ServiceAccount groups.

**Acceptance Scenarios**:

1. **Given** a federation in `media-team` mapping the token's `groups` claim, **When** a token with groups `["release-managers"]` is presented, **Then** the identity has the standard ServiceAccount groups plus one group that contains both the federation's namespace marker and `release-managers`.
2. **Given** a federation whose group mapping produces `system:masters`, `system:authenticated` or a group name used by an operator-configured authenticator, **When** a token is presented, **Then** the identity does not hold that group as such; it holds only the namespace-scoped form.
3. **Given** a federation with an `extra` mapping, **When** a token is presented, **Then** the mapped attributes appear only under a key space scoped to the federation's namespace, and the reserved federation and credential-identifier attributes cannot be overridden.
4. **Given** a mapping or validation expression that does not compile, **When** the federation is submitted, **Then** it is rejected with the compile error.

---

### User Story 8 - One workflow step works against every cluster (Priority: P3)

An organisation with many clusters uses the same workflow step in every repository, changing only the server address. The step requests a token whose audience is derived from that server address and the federation it targets, so a token obtained for one cluster is useless against another.

**Why this priority**: A usability goal that depends on companion tooling outside this repository; the cluster-side behaviour it needs is delivered by Stories 1 and 4.

**Independent Test**: Configure two clusters with different federation audiences and identical federations; confirm a token requested for cluster A is accepted by A and rejected by B.

**Acceptance Scenarios**:

1. **Given** two clusters with identical federations and different cluster federation audiences, **When** a token issued for cluster A's audience is presented to cluster B, **Then** B rejects it.
2. **Given** `kubectl create workloadidentityfederation NAME --issuer=github --service-account=deployer --subject=...`, **When** it runs, **Then** it creates the same object as the equivalent manifest, with `github` and `gitlab` expanded to the public issuer URLs.
3. **Given** the same command without `--subject`, **When** it runs, **Then** it fails with a message that a subject is required.

---

### Edge Cases

- **Same token, several federations.** Many namespaces trust the same public issuer. A token is only considered by federations whose audience it carries. By default that audience is unique to one federation, so exactly one federation is considered. If teams configure custom audiences and a token would be accepted by federations in more than one namespace, it is rejected rather than attributed to whichever was created first; within a single namespace the oldest federation wins.
- **Another tenant copies my subjects.** A federation in another namespace listing my repository's subject has no effect on how my pipeline authenticates, because my pipeline's token carries my federation's audience.
- **Same issuer URL, different discovery URL or certificate authority.** Keys obtained for one federation's issuer settings are never used to verify tokens for a federation with different issuer settings, even when the issuer URL is the same.
- **Issuer unreachable after it worked.** Previously fetched keys stay usable until refresh succeeds or the keys are replaced; `IssuerReady` reflects the latest fetch result. A federation whose issuer has never been fetched successfully authenticates nothing.
- **Unknown key identifier.** A token signed with a key the API server has not seen triggers a key refresh, subject to rate limiting, so that a stream of bogus tokens cannot make the API server hammer an issuer.
- **Redirects.** A redirect is followed only when the target is `https` and passes the same destination rules as the original URL; a redirect to plain `http` or to a refused destination fails the fetch.
- **Subject patterns.** `repo:acme/*` does not match `repo:acme-evil/app`; `repo:acme*` does. Only a trailing `*` is a wildcard. A lone `*` matches every subject and triggers a warning at creation.
- **Token without `exp`, or `iat`/`nbf` in the future beyond 60 seconds.** Rejected.
- **Token without `jti`.** Accepted if otherwise valid; the credential-identifier attribute is omitted.
- **Operator adds a cluster-wide authenticator for an issuer that federations already use.** Those federations stop authenticating within 60 seconds and report the issuer as reserved.
- **Feature gate turned off and later on again.** Stored federations are ignored while the gate is off and become effective again when it is turned on; operators who want them gone delete them before disabling.
- **Slow or hostile issuer.** An issuer that responds slowly, with very large responses, or never, does not delay authentication of other tenants' tokens or requests that do not use federation.
- **Very long subjects.** Subjects recorded in status are bounded in length; over-long values are truncated in status but still matched in full during authentication.
- **High request rates.** Recording recent subjects never blocks or slows authentication, and status may lag behind actual traffic.
- **Multiple API servers.** Every API server applies creation, change and revocation within the same 60-second bound.

## Requirements *(mandatory)*

### Functional Requirements

**Resource**

- **FR-001**: The system MUST offer a namespaced resource `WorkloadIdentityFederation` in `authentication.k8s.io/v1alpha1`, with short name `wif`, served only when the `WorkloadIdentityFederation` feature gate is on. The gate is alpha and off by default.
- **FR-002**: A federation MUST specify an issuer with a required `https` `url` and optional `discoveryURL` and `certificateAuthority` (PEM), with the same meaning and validation as the issuer settings of the cluster-wide authentication configuration. Issuer URLs need not be unique across federations.
- **FR-003**: A federation MUST specify at least one entry in `subjects`. Each entry is an exact `sub` value or a prefix ending in `*`; `*` is permitted only as the last character. A federation with no subjects MUST be rejected. Accepting every subject requires the explicit single entry `*`, and the system MUST return a warning to the creator when it is used.
- **FR-004**: A federation MUST reference exactly one ServiceAccount by `name` (a DNS label) and optional `namespace`, which defaults to the federation's namespace.
- **FR-005**: A federation MAY list `audiences`. When the list is empty the federation accepts exactly one audience: a value unique to that federation, formed from the cluster's federation audience (FR-031) and the federation's namespace and name.
- **FR-006**: A federation MAY specify `claimMappings` for `groups` and `extra`, accepting the same fields and expression support as the corresponding settings in the cluster-wide authentication configuration. Username and UID are not configurable.
- **FR-007**: A federation MAY specify `claimValidationRules` with the same fields, expression support and validation as the cluster-wide authentication configuration.
- **FR-008**: The system MUST reject a federation whose expressions do not compile, and MUST document and enforce upper bounds on every list and string in the spec.
- **FR-009**: The system MUST reject creation of a federation when the namespace already holds the operator-configured maximum (default 50), with a message stating the limit.
- **FR-010**: Status MUST be writable only by the system. Users who can write a federation's spec MUST NOT be able to set its conditions or recent subjects.

**Authentication**

- **FR-011**: A bearer token is a candidate for federation only when (a) no earlier authenticator accepted it, (b) its issuer is not the cluster's own ServiceAccount issuer and not an issuer configured in the cluster-wide authentication configuration, and (c) its issuer equals the issuer URL of at least one federation. Condition (b) MUST be evaluated at authentication time, and applies whether the operator-configured authenticator accepted or rejected the token.
- **FR-012**: The system MUST NOT authenticate any request through a federation unless the presented token itself has passed every check in FR-013 for that federation. A result may be reused only for the byte-identical token, never beyond that token's expiry, never beyond the operator-configured reuse limit (FR-032), and never after any event in FR-019. No attribute read from a token before its signature is verified may by itself cause a request to be authenticated.
- **FR-013**: Token checks: signature valid against keys obtained for that federation's own issuer settings (`url`, `discoveryURL`, `certificateAuthority`); `exp` present and not passed, `nbf` and `iat` not in the future, each with 60 seconds of tolerance; `aud` contains at least one audience the federation accepts; `sub` matches `subjects`; all `claimValidationRules` pass.
- **FR-014**: Among federations in one namespace that accept a token, the one with the earliest creation time is used. If federations in more than one namespace would accept the same token, the token MUST be rejected.
- **FR-015**: The referenced ServiceAccount MUST exist at the time of authentication. If it does not, the token is rejected. There is no grace period.
- **FR-016**: When the referenced ServiceAccount is in a different namespace from the federation, the token MUST be rejected unless that ServiceAccount's namespace has recorded an explicit opt-in that names the federation's namespace for that ServiceAccount. The opt-in MUST be settable and removable only by those already able to manage that ServiceAccount, MUST be evaluated at authentication time, and MUST NOT be implied by the ServiceAccount merely existing.
- **FR-017**: The authenticated identity MUST be the referenced ServiceAccount's: username `system:serviceaccount:<sa-namespace>:<sa-name>`, the ServiceAccount's UID, and groups `system:serviceaccounts`, `system:serviceaccounts:<sa-namespace>` and `system:authenticated`. Extra MUST include `authentication.k8s.io/federation` = `<federation-namespace>/<federation-name>` and, when the token has a `jti`, `authentication.kubernetes.io/credential-id` = `JTI=<jti>` taken from the token presented on that request.
- **FR-018**: Groups and extra attributes produced by `claimMappings` MUST be added to the identity only in a form scoped to the federation's namespace: every mapped group carries a system-assigned prefix identifying the federation's namespace, and every mapped extra key lies in a key space reserved for that namespace. Federation authors MUST NOT be able to remove or alter that scoping, produce an unscoped group, or override the attributes in FR-017.
- **FR-019**: Within 60 seconds of any of the following, on every API server, tokens that depended on the prior state MUST be rejected: the federation is deleted or its spec changes; the referenced ServiceAccount is deleted; a cross-namespace opt-in is removed; the federation's issuer becomes reserved (FR-011b); the key that verified the token is no longer published by the issuer.
- **FR-020**: Federated tokens MUST be accepted by `TokenReview` and reflected by `SelfSubjectReview` / `kubectl auth whoami` with the same identity as on a direct request. A federated token MUST never be accepted by the ServiceAccount token authenticator, and bound ServiceAccount token behaviour is unchanged.
- **FR-021**: Rejecting an invalid or unmatched token MUST have a cost that does not grow with the number of federations sharing its issuer, and MUST NOT trigger more issuer fetches than the key-refresh rate limit allows.

**Issuer fetching**

- **FR-022**: For each distinct combination of issuer `url`, `discoveryURL` and `certificateAuthority`, the system MUST fetch the discovery document and the key set it names, when a federation is created or changed, periodically (every 10 minutes), and, rate-limited, when a token names an unknown key. The discovery document's issuer MUST equal the federation's issuer `url`.
- **FR-023**: Every fetch, including the key-set URL named in the discovery document and every redirect target, MUST use `https`, MUST verify the server against `certificateAuthority` when set and the system trust roots otherwise, and MUST be sent only to a permitted destination (FR-024). Destination checks MUST apply to the address actually connected to, not only to the name in the URL.
- **FR-024**: By default only publicly routable destinations are permitted. The operator MAY permit additional destinations (internal networks, in-cluster service names). Loopback and link-local destinations MUST always be refused. Fetches to permitted in-cluster service names use the cluster network path, as the cluster-wide authentication configuration does.
- **FR-025**: Fetches MUST have bounded duration, bounded response size and a bounded number of redirects, and one issuer's failures MUST NOT delay authentication for federations using other issuers.

**Status and tooling**

- **FR-026**: Status MUST include the conditions `IssuerReady` (discovery document and keys fetched and valid) and `ServiceAccountFound` (the ServiceAccount exists and is available to this federation). For a ServiceAccount in another namespace, the status MUST NOT distinguish "does not exist" from "has not opted in".
- **FR-027**: When `IssuerReady` is `False`, its message MUST contain the URL requested, which step failed, and either the HTTP status code or a categorised failure (name resolution, connection, timeout, certificate not trusted, not a valid discovery document, issuer mismatch, destination not permitted, issuer reserved, cluster audience not configured). The message MUST NOT contain response bodies or response headers. Conditions are updated when the outcome changes, not on every fetch.
- **FR-028**: Status MUST list the exact audience value(s) the federation currently accepts.
- **FR-029**: Status MUST list up to 20 distinct subjects that most recently authenticated successfully through the federation, each with a last-seen time. Only subjects of fully verified tokens are recorded. Updates MUST be batched so that recent-subject tracking causes at most one status write per federation per minute, and MUST NOT delay authentication. Recorded subject values are bounded in length.
- **FR-030**: `kubectl describe` MUST show the spec, accepted audiences, conditions and recent subjects. `kubectl create workloadidentityfederation NAME --issuer=... --service-account=... --subject=... [--audience=...]` MUST create the equivalent object, expanding `--issuer=github` and `--issuer=gitlab` to the public issuer URLs, and MUST require at least one `--subject`.

**Operator controls**

- **FR-031**: The operator MUST be able to set the cluster's federation audience, a value intended to be unique to the cluster (recommended: the API server's external address). There is no built-in audience shared between clusters. Until it is set, federations relying on the default audience authenticate nothing and say so in status.
- **FR-032**: The operator MUST be able to set the maximum number of federations per namespace (`--workload-identity-federation-max-per-namespace`, default 50) and the maximum time a verified token's result may be reused (`--workload-identity-federation-cache-ttl`, default 15m).
- **FR-033**: The operator MUST be able to set which non-public destinations federations may use as issuers (FR-024). The default is none.
- **FR-034**: Operator-configured authenticators MUST behave exactly as they do without the feature. No federation may change the outcome for a token whose issuer an operator-configured authenticator handles.

**Permissions**

- **FR-035**: The default `admin` role MUST gain create, update, patch and delete on federations; `admin`, `edit` and `view` MUST gain get, list and watch. No default role gains anything else. Documentation MUST state that write access to federations in a namespace is equivalent to being able to act as any ServiceAccount in that namespace.

**Observability and lifecycle**

- **FR-036**: The audit record of a federated request MUST show the ServiceAccount identity with the extra attributes of FR-017, so that federated calls can be told apart from in-cluster ones. Creation, change and deletion of federations are audited like any other object.
- **FR-037**: The system MUST expose metrics for federated authentication outcomes (`apiserver_federation_authentication_total{result}` with success, cache_hit, no_match, invalid), issuer fetch outcomes and duration (`apiserver_federation_issuer_fetch_total{result}`, `apiserver_federation_issuer_fetch_duration_seconds`), and the number of reusable results held (`apiserver_federation_cache_entries`). Metric labels MUST NOT carry tenant-supplied values.
- **FR-038**: On downgrade or with the gate off, stored federations MUST be ignored and federated tokens MUST NOT be accepted.

### Key Entities

- **WorkloadIdentityFederation**: A namespaced statement of trust: "tokens from this issuer, with these subjects and audiences, passing these rules, act as this ServiceAccount". Holds issuer settings, subjects, audiences, a ServiceAccount reference, optional claim mappings and validation rules, and system-written status (conditions, accepted audiences, recent subjects).
- **Issuer**: An external OIDC token issuer identified by URL, optionally with a separate discovery URL and a private certificate authority. Its published keys verify tokens. May be shared by many federations; keys are shared only between federations with identical issuer settings.
- **ServiceAccount (existing)**: The identity a federated caller assumes. Its existing RBAC decides everything the caller can do. It may carry an opt-in permitting federations from a named other namespace.
- **Cross-namespace opt-in**: A record in the ServiceAccount's namespace stating which other namespace's federations may act as that ServiceAccount. Owned and revocable by the ServiceAccount's namespace.
- **Cluster federation audience**: An operator-set value unique to the cluster, from which each federation's default audience is derived.
- **Permitted issuer destinations**: The operator-set list of non-public destinations federations may use as issuers.
- **Recent subject**: A subject value and the time it last authenticated through a federation; at most 20 per federation.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A namespace admin can go from nothing to a pipeline authenticating with its CI-issued token, for a public issuer and a ServiceAccount in their own namespace, in under 10 minutes, with no action by a cluster operator and no control-plane restart.
- **SC-002**: Zero requests are authenticated through a federation without the presented token having a valid issuer signature and passing all of that federation's checks, verified by negative tests that replay the issuer, subject and audience of accepted tokens in unsigned, wrongly signed and expired tokens.
- **SC-003**: After a federation, a ServiceAccount or a cross-namespace opt-in is removed, 100% of affected tokens are rejected within 60 seconds on every API server.
- **SC-004**: Federated authentication adds no more than 2 ms at the 99th percentile to request latency at 1,000 federated requests per second per API server, measured with every token individually verified.
- **SC-005**: For each of the common issuer failures (name resolution, connection, timeout, untrusted certificate, non-2xx response, not a discovery document, refused destination), a developer with read access to the namespace can identify the cause from the federation's status alone.
- **SC-006**: No federation in namespace A can cause a token to authenticate as a ServiceAccount in namespace B without B's opt-in, grant a group that is not scoped to A, or change the identity obtained by tokens aimed at another namespace's federation; verified by a cross-tenant test suite with zero passes.
- **SC-007**: With default operator settings, no federation causes the API server to send a request to a loopback, link-local or non-public address, and no content from any fetched response appears in any object readable through the API.
- **SC-008**: A token obtained for one cluster is rejected by every other cluster that has a different federation audience, even when their federations are identical.
- **SC-009**: With the feature enabled and no federations created, and with federations created for issuers unrelated to operator-configured ones, the outcome of every operator-configured authentication is identical to the outcome with the feature off.
- **SC-010**: Recent-subject tracking produces no more than one status write per federation per minute at any request rate.
- **SC-011**: Design partners that adopt the feature report no remaining long-lived cluster credentials in CI secret stores for the pipelines moved to federation, and no cluster-wide authentication configuration changes for per-team CI trust on public issuers.

## Assumptions

### Decisions that depart from the PRD

Nobody was available to confirm these. Each is the option judged safest and closest to the PRD's stated goals; all should be raised at SIG Auth review and the 2027-01-14 design-partner call.

| # | PRD said | This specification says | Reason |
|---|---|---|---|
| D1 | §7.3: look up a cache keyed by issuer, subject, audience and federation **before** verifying the token; on a hit, return the cached user. | Every token is verified. Results are reusable only for the identical token, within its expiry (FR-012). | The PRD design authenticates any unsigned token that names a recently seen subject. Subjects such as `repo:org/repo:ref:refs/heads/main` are guessable. It would also skip expiry, validation rules and per-token claim mappings, and stamp the wrong `jti` into audit. G6 is kept as a target (SC-004) to be met by other means; if it cannot be, the latency target gives way, not verification. |
| D2 | FR5: a federation may reference a ServiceAccount in any namespace; product teams "do not grant the CI platform team anything else". | Cross-namespace references work only with an explicit, revocable opt-in from the ServiceAccount's namespace (FR-016). | Otherwise an admin of any one namespace can act as any ServiceAccount in the cluster, including control-plane ones, using an issuer they control. Onboarding gains one step for product teams. |
| D3 | FR6 / story 4: map token groups to Kubernetes groups with the same freedom as the cluster-wide configuration, so existing `oidc:` RoleBindings apply. | Mapped groups and extra are always scoped to the federation's namespace (FR-018). Existing `oidc:` bindings do not apply automatically; teams add bindings for the scoped group names. | Otherwise a namespace admin can assert `system:masters` or any operator-asserted group and inherit whatever those groups are bound to cluster-wide. Story 4 is delivered in reduced form. Letting operators delegate specific unscoped group prefixes to specific namespaces is a possible later addition. |
| D4 | §11: when the ServiceAccount is missing, keep authenticating by name for up to 24 hours. | No grace period. Access stops within 60 seconds and resumes when the ServiceAccount is recreated (FR-015). | Contradicts G3 and G4 and FR9 (UID of the ServiceAccount). Deleting a ServiceAccount is how teams cut off a compromised pipeline or off-board from a central CI federation. GitOps prune-and-recreate causes an outage of seconds, which pipelines should retry. |
| D5 | FR11 / §7.2: put up to 1 KiB of the issuer's response body in status; follow redirects like the default HTTP client; use the cluster network path for `.svc` hosts. | No response content in status; `https` at every hop; destinations restricted to public addresses unless the operator permits more; loopback and link-local always refused (FR-023, FR-024, FR-027). | A namespace admin chooses the URLs, and status is readable by `view`. As written, the API server would fetch any address reachable from the control plane (cloud metadata endpoints, other tenants' in-cluster services, control-plane ports) and publish what it found. Cost: internal issuers (story 3, self-hosted GitLab) need a one-time operator allow-list entry per destination, and debugging shows status codes and failure categories rather than body text. |
| D6 | FR3: default audience is the cluster-independent `kubernetes.io/workload-identity`. | Default audience is derived from an operator-set, cluster-unique audience plus the federation's namespace and name (FR-005, FR-031). | With a shared audience, a token sent to any cluster (a dev cluster, a mistyped or hostile server address) can be replayed against every other cluster that trusts the same repository. Story 6 still holds: the workflow step is the same everywhere; it derives the audience from the server address it is given and the federation it targets. Operators must set the audience when enabling the feature. |
| D7 | FR8: try all federations with a matching issuer in creation order; first to pass wins. | The default audience selects exactly one federation; a token acceptable to federations in several namespaces is rejected; creation order applies only within one namespace (FR-014). | Otherwise any namespace admin can create an older or broader federation (for example GitHub with every subject) that captures other teams' pipelines and makes them authenticate as the wrong ServiceAccount. |
| D8 | FR4: empty `subjects` accepts every subject; `--subject` optional in `kubectl create`. | At least one subject is required; `*` must be written explicitly and draws a warning (FR-003, FR-030). | For shared public issuers an empty list would let any repository on GitHub or GitLab authenticate. The dedicated-issuer case (story 3) costs one line. |
| D9 | §7.4: operator authenticators "run first and win". | Additionally, tokens from the cluster's own ServiceAccount issuer or an operator-configured issuer are never federation candidates, even when the operator authenticator rejected them (FR-011). | Otherwise a federation could accept tokens the operator's rules or the ServiceAccount authenticator deliberately rejected (wrong audience, revoked binding, failed validation rule). |

### PRD open questions, resolved for alpha

- `kubectl create` does not take `--repo` / `--branch`; users write the subject string. Revisit for beta.
- `status.recentSubjects` stays in status, with the write bound in FR-029. A separate subresource is revisited if SC-010 proves insufficient at scale.
- There is no `spec.paused`. Deleting the federation is the incident response, bounded by the 60-second revocation requirement.
- The name stays `WorkloadIdentityFederation`.

### Other assumptions

- One federation references one ServiceAccount, as in the PRD's data model. The central CI team therefore creates one federation per onboarded product team, not one per GitHub organisation as story 2 phrases it. Operators running that model with more than 50 teams raise the per-namespace limit; per-namespace overrides of the limit are out of scope for alpha.
- Write access to federations in a namespace is treated as equivalent to being able to act as any ServiceAccount in that namespace, which the default `admin` role can already do. Clusters with custom roles should grant it accordingly.
- The exact textual form of the federation default audience, of the namespace-scoped group prefix and extra key space, and of the cross-namespace opt-in is decided in planning. Each must meet the corresponding requirement above.
- The `federated-kubeconfig` GitHub action is delivered outside this repository. It is assumed to derive the audience from the configured server address and target federation, not from anything the server returns, so that a hostile server cannot obtain a token valid elsewhere.
- Two clusters that share an issuer URL (for example both using a default in-cluster issuer URL) cannot federate with each other; the build cluster must have a distinct issuer URL.
- No maximum token lifetime is imposed beyond the token's own `exp`; issuers are expected to issue short-lived tokens. The external subject is not added to the audit identity in alpha; auditors correlate through the federation name and the token identifier.
- Token signing algorithms, clock tolerance and issuer URL rules follow the existing cluster-wide authentication configuration unless stated otherwise here.
- Human single sign-on, replacing the cluster-wide authentication configuration, exchanging federated tokens for Kubernetes-issued tokens, and any UI beyond `kubectl` are out of scope.
- Target: alpha in v1.39, off by default; the latency and revocation criteria are measured per API server in a multi-API-server control plane.
