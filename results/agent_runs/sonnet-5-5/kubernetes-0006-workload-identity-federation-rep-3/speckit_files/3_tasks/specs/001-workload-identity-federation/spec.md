# Feature Specification: Namespaced Workload Identity Federation

**Feature Branch**: `001-workload-identity-federation` (no branch created; no `before_specify` hook is registered)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Namespaced Workload Identity Federation (`WorkloadIdentityFederation`): let a team accept OIDC tokens from its CI system or from another cluster as a ServiceAccount in its own namespaces, so pipelines stop carrying long-lived kubeconfigs and teams stop filing tickets to edit the API server's authentication config. Alpha, off by default, behind the `WorkloadIdentityFederation` feature gate."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Trust a CI repository as a ServiceAccount (Priority: P1)

A namespace admin declares, in their own namespace, that tokens issued by an external OIDC issuer (for example GitHub Actions) for a specific subject (for example one repository's `main` branch) authenticate as a named ServiceAccount in that same namespace. The pipeline then calls the cluster with the short-lived ID token its CI system already issues. No platform ticket, no control-plane restart, no long-lived kubeconfig.

**Why this priority**: This is the core value (G1, G2). Without it nothing else matters.

**Independent Test**: Enable the feature, create a ServiceAccount with a RoleBinding and a federation naming a test issuer and subject, send a valid token from that issuer, and confirm the request authenticates as that ServiceAccount and is authorized only by its existing RBAC.

**Acceptance Scenarios**:

1. **Given** a federation for issuer I, subject S, ServiceAccount `claims-api/deployer`, **When** a request carries a valid, unexpired token from I with subject S and the default audience, **Then** the caller is `system:serviceaccount:claims-api:deployer` with that ServiceAccount's UID and groups, plus `authentication.k8s.io/federation=claims-api/<name>` and a credential-id extra derived from the token's `jti`.
2. **Given** the same federation, **When** the token's subject is not S, the audience is not accepted, the signature is invalid, or the token is expired or not yet valid (beyond 60 s skew), **Then** the request is rejected as unauthenticated.
3. **Given** the federation's subjects list is empty, **When** any subject from the issuer presents a valid token, **Then** it is accepted (see Assumption A3 for the safeguards).
4. **Given** the feature gate is off, **When** a client tries to create a federation, **Then** the resource is not served and federated tokens are not accepted.
5. **Given** an operator-configured authenticator accepts a token, **When** a federation also matches its issuer, **Then** the operator authenticator's result is used unchanged.

---

### User Story 2 - Revoke access quickly (Priority: P1)

An admin deletes a federation, or the referenced ServiceAccount is deleted, and every federated token stops working within 60 seconds, including tokens previously cached as verified.

**Why this priority**: A trust mechanism that cannot be withdrawn quickly is a liability (G4). It also constrains how the performance cache may behave.

**Independent Test**: Authenticate successfully, delete the federation (separately: the ServiceAccount), and confirm the same token is rejected within 60 s.

**Acceptance Scenarios**:

1. **Given** a token that authenticated moments ago, **When** the federation is deleted, **Then** the token is rejected within 60 s.
2. **Given** the same, **When** the referenced ServiceAccount is deleted, **Then** the token is rejected within 60 s and is not accepted as a ServiceAccount of the same name that was later recreated unless it is again found at the time of the request.
3. **Given** a federation is updated (subjects, audiences, mappings, issuer, ServiceAccount), **When** the update is stored, **Then** previously accepted identities are re-evaluated against the new spec within 60 s.

---

### User Story 3 - See why an issuer is not working (Priority: P1)

A developer whose pipeline gets `401` runs `kubectl describe workloadidentityfederation` (or `wif`) and sees the spec, conditions, and recent subjects. When the issuer cannot be reached or parsed, the condition message states what the API server got: the URL fetched, the HTTP status and the first 1 KiB of the body, or the dial/TLS error.

**Why this priority**: The top debugging ask (G5); without it teams fall back to platform tickets.

**Independent Test**: Point a federation at an issuer that returns an HTML captive-portal page with HTTP 200, one that returns 502, and one with a bad certificate; confirm each yields an `IssuerReady=False` message that identifies the cause.

**Acceptance Scenarios**:

1. **Given** an issuer URL returning a non-2xx response, **When** the API server fetches discovery, **Then** `IssuerReady=False` and the message contains the URL, status and up to 1 KiB of the body.
2. **Given** an unreachable host or TLS failure, **Then** the message contains the error text.
3. **Given** a healthy issuer, **Then** `IssuerReady=True`. Several federations on the same issuer all show the same fetch result.
4. **Given** the referenced ServiceAccount does not exist, **Then** `ServiceAccountFound=False`.
5. **Given** tokens have authenticated through a federation, **Then** `status.recentSubjects` lists up to the 20 most recent distinct subjects with last-seen time.

---

### User Story 4 - Central CI platform deploys into product namespaces (Priority: P2)

A CI platform team with admin rights only in `ci-system` creates one federation per GitHub org that points at the `deployer` ServiceAccount in each onboarded product team's namespace. Product teams onboard by creating the ServiceAccount, its RoleBinding, and the consent described below. They do not understand OIDC.

**Why this priority**: Key for two design partners, but P1 works without it.

**Independent Test**: As a user with admin only in `ci-system`, create a federation referencing `team-a/deployer`. Confirm it is rejected until `team-a` grants consent, and works afterwards.

**Acceptance Scenarios**:

1. **Given** a federation referencing a ServiceAccount in another namespace and no consent from that namespace, **When** the federation is created or updated, **Then** it is rejected with a message naming the missing permission and where to grant it.
2. **Given** the target namespace has granted consent to the federation's creator, **Then** the federation is accepted and federated callers authenticate as the target ServiceAccount.
3. **Given** consent is later revoked, **Then** federated authentication through that federation stops within 60 s. (Consent is evaluated when the federation is written *and* when it is used.)

---

### User Story 5 - Map issuer claims to groups and extra (Priority: P2)

A team moves an existing claim-mapping setup (groups, extra, validation rules) from the cluster authentication configuration into a federation, unchanged, so existing RoleBindings for `oidc:` groups apply to pipelines as well.

**Why this priority**: Needed for Brightline's migration; not needed for the basic flow.

**Independent Test**: Apply a federation with group mappings by claim+prefix and by expression plus a validation rule, then verify the resulting user's groups, extra, and rejection when the validation rule fails.

**Acceptance Scenarios**:

1. **Given** a groups mapping, **Then** the caller gets those groups in addition to the ServiceAccount's standard groups. Username and UID cannot be mapped.
2. **Given** an invalid expression, **Then** the federation is rejected at write time with the compile error.
3. **Given** a mapping that would produce a group beginning with `system:` or an extra key in a reserved Kubernetes namespace, **Then** the federation is rejected at write time, or the value is dropped at request time (see Assumption A5).
4. **Given** a validation rule that evaluates false for a token, **Then** that federation does not match.

---

### User Story 6 - Cluster-to-cluster trust (Priority: P2)

A build-cluster owner trusts the build cluster's ServiceAccount issuer, with no subject restriction, so Jobs there can deploy into the runtime cluster. The issuer may be in-cluster, on an internal network, or private-CA signed.

**Why this priority**: Vantor's primary need; depends on the issuer-fetch path of P1.

**Independent Test**: Federate a second test cluster's issuer with a custom CA and verify a token from that cluster authenticates.

**Acceptance Scenarios**:

1. **Given** an issuer with a custom CA, **Then** discovery and keys are fetched using that CA.
2. **Given** discovery behind a redirect, **Then** it is followed, subject to the destination rules in FR-017.
3. **Given** an unknown signing key id in a token, **Then** the keys are refreshed (rate-limited) before rejecting.

---

### User Story 7 - Same workflow against every cluster (Priority: P2)

A pipeline requests a token for the default federation audience and uses the same step against any cluster whose federation accepts that audience.

**Why this priority**: Operational convenience at 140-cluster scale, but with security trade-offs (Assumption A4).

**Independent Test**: Create federations with no audiences on two clusters; the same token authenticates against both. A federation listing only a custom audience rejects it.

**Acceptance Scenarios**:

1. **Given** no `audiences`, **Then** only `kubernetes.io/workload-identity` is accepted.
2. **Given** custom audiences, **Then** the default audience is not accepted unless listed.

---

### User Story 8 - Quick creation and operator control (Priority: P3)

A user creates a federation with a single `kubectl create` command using `--issuer=github|gitlab`, `--service-account`, `--subject`, `--audience`. `kubectl auth whoami` shows the federation. An operator can cap federations per namespace and tune the verified-identity cache lifetime.

**Why this priority**: Convenience and administration.

**Independent Test**: Run the create command and compare the resulting object to the hand-written YAML; set the cap to 2 and create a third.

**Acceptance Scenarios**:

1. **Given** `--issuer=github`, **Then** the URL is the public GitHub Actions issuer. `--issuer=gitlab` likewise expands to GitLab's public issuer.
2. **Given** `--issuer=github` or `gitlab` without `--subject`, **Then** the command refuses and asks for a subject (see Assumption A3).
3. **Given** the per-namespace cap is reached, **Then** further creates are rejected with a message stating the cap.

---

### Edge Cases

- A token whose `iss` matches no federation, or that is malformed: rejected as unauthenticated, no federation work done beyond a cheap lookup.
- Several federations (any namespace) match the same issuer and audience: tried in creation order; the first whose checks all pass decides. A federation whose subject, validation rule or ServiceAccount check fails does not block later ones.
- Two federations with identical issuer settings share fetched keys and results; a change to one does not affect the other's results.
- The issuer flaps or goes down after keys were fetched: already-fetched keys keep validating until they age out; the condition reflects the latest fetch.
- A federated token presented to the ServiceAccount token authenticator is never accepted there.
- A token with a `jti` absent: authentication still succeeds; the credential-id extra is omitted.
- A cached identity must never outlive the token's own expiry or the federation's/ServiceAccount's existence.
- Downgrade or gate disabled: stored objects remain, are ignored, and federated tokens stop working.
- A federation created while the gate is on that references a ServiceAccount that does not exist yet: accepted, `ServiceAccountFound=False`, tokens rejected until it exists.
- Status updates from heavy traffic must not overwhelm the API server (see FR-021).

## Requirements *(mandatory)*

### Functional Requirements

**Resource and validation**

- **FR-001**: With the gate on, the cluster MUST serve a namespaced `WorkloadIdentityFederation` resource (short name `wif`) in the `authentication.k8s.io` group, version `v1alpha1`. With the gate off it MUST NOT be served and MUST NOT affect authentication.
- **FR-002**: A federation MUST specify an issuer with a required `https` URL and optional discovery URL and optional PEM certificate authority, with the same meaning as in the cluster authentication configuration. Issuer URLs need not be unique.
- **FR-003**: `audiences` MUST be optional; when empty, only `kubernetes.io/workload-identity` is accepted.
- **FR-004**: `subjects` MUST be optional: each entry an exact value or a prefix ending in a single trailing `*`; entries non-empty, `*` allowed only last. Empty means any subject.
- **FR-005**: `serviceAccountRef` MUST have a required name (a DNS label) and an optional namespace defaulting to the federation's own.
- **FR-006**: `claimMappings` MUST support `groups` and `extra`, and `claimValidationRules`, with the same fields, expression language, environment and validation as the cluster authentication configuration. Username and UID MUST NOT be configurable. Invalid expressions MUST be rejected at write time.
- **FR-007**: A namespace MUST NOT exceed the configured number of federations (default 50); the operator can change the limit.

**Authentication**

- **FR-008**: A federation MUST be considered only after every operator-configured authenticator has declined the token, and MUST NOT alter how a token accepted by those is handled.
- **FR-009**: Candidate federations are those whose issuer URL equals the token's `iss`, whose audiences include one of the token's audiences, and whose subjects match. They are tried in creation-time order (ties broken deterministically); the first whose checks all pass wins.
- **FR-010**: Checks MUST include: signature against the issuer's keys; `exp`/`nbf`/`iat` with 60 s skew; audience; subject; validation rules. **Every presented token MUST be cryptographically verified on every request**; no cached outcome may substitute for verifying the presented token's signature and time claims (see Assumption A2).
- **FR-011**: The resulting user MUST equal what a bound token for the referenced ServiceAccount yields today (username, UID, `system:serviceaccounts`, `system:serviceaccounts:<ns>`, `system:authenticated`), plus mapped groups and extra, `authentication.k8s.io/federation=<namespace>/<name>`, and (when `jti` exists) `authentication.kubernetes.io/credential-id=JTI=<jti>`.
- **FR-012**: Authentication MUST fail if the referenced ServiceAccount does not currently exist. There is no grace period for deleted ServiceAccounts (see Assumption A6).
- **FR-013**: Mapped groups MUST NOT be able to grant reserved identities: any group starting with `system:` MUST be rejected or dropped, and mappings MUST NOT be able to set or override the federation and credential-id extra keys or other keys in reserved Kubernetes namespaces.
- **FR-014**: A cross-namespace `serviceAccountRef` MUST require consent from the target namespace: creating or updating the federation MUST be rejected unless the requester holds an explicit permission on the target ServiceAccount that only that namespace's admins can grant. Consent MUST also be re-checked at authentication time against the creator recorded at write time, or an equivalent mechanism with the same effect (see Assumption A1). Same-namespace references need no extra permission.
- **FR-015**: Federated tokens MUST NOT be accepted by the ServiceAccount token authenticator, and MUST be accepted by TokenReview and `kubectl auth whoami` (showing the federation in `extra`). Audit events MUST show the ServiceAccount user and the federation extra.

**Issuer fetching**

- **FR-016**: The API server MUST fetch discovery (default `{url}/.well-known/openid-configuration`, or the discovery URL) and the keys it names, when a federation is created or updated, every 10 minutes, and on unknown key id (rate-limited). Federations with identical issuer settings MUST share one fetch loop and key set.
- **FR-017**: Fetches MUST use the federation's CA if provided, else system roots, follow redirects, and use the in-cluster egress path for `.svc` / `.svc.cluster.local` hosts and the API server's default network otherwise, as the authentication configuration does. Because namespace users now choose where the API server connects, fetch destinations and every redirect hop MUST be restricted: loopback, link-local (including cloud metadata) and unspecified addresses MUST be refused; in-cluster (`.svc`) targets MUST be permitted only when the operator has allowed them; the operator MUST be able to further allow or deny destinations (see Assumption A7).
- **FR-018**: The outcome of each fetch MUST be written to `IssuerReady` on every federation using that issuer: success, or failure with URL, HTTP status and up to 1 KiB of body, or error text. Condition messages MUST be limited to this, so they cannot be used to read more than 1 KiB of any response.

**Status and tooling**

- **FR-019**: `status.conditions` MUST include `IssuerReady` and `ServiceAccountFound`.
- **FR-020**: `status.recentSubjects` MUST hold the last 20 distinct subjects with last-seen time.
- **FR-021**: Status updates driven by authentication MUST be rate-limited per federation so that heavy CI traffic does not generate unbounded API writes; recent-subject freshness may lag by up to the limiting interval.
- **FR-022**: `kubectl describe wif` MUST show spec, conditions and recent subjects. `kubectl create workloadidentityfederation` MUST support `--issuer` (`github`, `gitlab`, or a URL), `--service-account`, `--subject`, `--audience`.

**Caching, revocation, performance**

- **FR-023**: The system MAY cache the outcome of expensive claim evaluation per (issuer, subject, audience, federation) but a cache entry MUST: never outlive the verified token's expiry; be invalidated on update/deletion of the federation and on deletion of the referenced ServiceAccount; apply only to tokens whose other claims used by mappings and validation rules are unchanged; and expire after the operator-configured TTL (default 15 minutes).
- **FR-024**: Deleting or changing a federation, or deleting its ServiceAccount, MUST end access for all tokens within 60 seconds.
- **FR-025**: Federated authentication MUST add at most 2 ms p99 latency at 1,000 federated requests per second per API server.

**Permissions and operations**

- **FR-026**: The `admin` role MUST be able to create, update, patch, delete; `admin`, `edit`, `view` MUST be able to get, list, watch. No change to who may create ServiceAccounts or RoleBindings.
- **FR-027**: The following MUST be exposed: the feature gate (alpha, off by default), per-namespace limit and cache TTL operator settings, and metrics for authentication results (success, cache hit, no match, invalid), issuer fetch results and durations, and cache size.
- **FR-028**: Existing operator-configured authentication MUST keep working unchanged; the feature is additive.

### Key Entities

- **WorkloadIdentityFederation**: Namespaced trust declaration. Holds issuer, audiences, subjects, ServiceAccount reference, claim mappings, validation rules; status has conditions and recent subjects.
- **Issuer**: An external OIDC token source, identified by URL, discovery URL and CA. Shared state (keys, last fetch result) is common to federations with the same triple.
- **ServiceAccount (target)**: The identity a federated caller becomes. All permissions come from its existing RBAC.
- **Verified-identity cache entry**: Short-lived record of evaluated claim results, bounded as in FR-023.
- **Subject seen**: A subject value and its last-seen time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A namespace admin can go from nothing to a working pipeline login in under 15 minutes without any cluster-operator action or API server restart.
- **SC-002**: After deleting a federation or its ServiceAccount, 100% of previously accepted tokens are rejected within 60 s.
- **SC-003**: Federated authentication adds no more than 2 ms p99 at 1,000 federated requests/s per API server, with at least 90% of requests from repeated subjects.
- **SC-004**: In usability checks, 90% of developers diagnose the three common issuer failures (captive portal, proxy error, TLS/CA) from `describe` output alone, without server logs.
- **SC-005**: A token that is forged, altered, expired, for another audience or from a non-matching subject is rejected in 100% of tested cases, including ones that duplicate a recently accepted subject.
- **SC-006**: No test shows a federation granting an identity other than its referenced ServiceAccount plus mapped non-reserved groups and extra.
- **SC-007**: A namespace admin without consent from another namespace cannot authenticate as any ServiceAccount there, in 100% of tested cases.
- **SC-008**: Platform-ticket volume for CI-trust changes at design partners drops by at least 80% after adoption.
- **SC-009**: With the gate off or after downgrade, authentication behaviour is identical to a cluster without the feature.

## Assumptions

- **A1 (decision; departs from PRD)**: FR5 as written lets any admin of any namespace point a federation at any ServiceAccount cluster-wide (including highly privileged ones in `kube-system`) and trust a subject they control, which is privilege escalation. The spec therefore requires target-namespace consent (FR-014). The mechanism (for example a dedicated verb on the target ServiceAccount, granted by a RoleBinding the product team already creates) is left to planning. Consent given to the creator, not the CI platform in general, was chosen to avoid granting extra rights beyond the RoleBinding the PRD's onboarding flow already includes. Needs SIG Auth sign-off.
- **A2 (decision; departs from PRD §7.3)**: The PRD's cache returns a cached user on a key match derived from *unverified* token contents, which would let anyone who can forge a token body with a known issuer, subject and audience take over the identity. Every token is verified (FR-010); the cache is limited to saving claim evaluation (FR-023). Whether this meets the 2 ms budget (FR-025) must be proven in benchmarking; if not, the budget or design is revisited, not the verification.
- **A3 (decision)**: Empty `subjects` is permitted (PRD FR4) because dedicated issuers need it, but on a shared public issuer (GitHub, GitLab) it admits every tenant of that service. Mitigation: `kubectl create` requires `--subject` for the `github` and `gitlab` shortcuts, and the API returns a warning when an empty list is used. Rejecting empty subjects on well-known public issuers server-side is deferred.
- **A4 (accepted risk)**: The default audience is the same on every cluster, so a token minted for one cluster is valid on any cluster with a matching federation and subject. Accepted for the one-step-workflow goal; docs recommend a cluster-specific audience for sensitive clusters.
- **A5 (decision)**: Reserved group and extra values are rejected at write time where statically detectable and dropped at request time otherwise.
- **A6 (decision; departs from PRD §11)**: The 24-hour "GitOps re-sync grace" would keep authenticating as a deleted ServiceAccount (without its UID, and with whatever RBAC a recreated or pre-bound name gets), contradicting G4's 60-second revocation. G4 wins; the grace period is excluded. Pipelines recover when the ServiceAccount reappears (event `ServiceAccountFound=True`). Re-sync tolerance is a candidate follow-up with explicit opt-in.
- **A7 (decision)**: Restricting fetch destinations (FR-017) is new relative to the PRD, which would let namespace users trigger API-server requests to internal addresses and read parts of the responses through status. Exact operator settings are for planning.
- **A8 (decisions on PRD open questions)**: `--repo`/`--branch` flags: not in alpha. `recentSubjects`: stays in status, with rate-limited writes (FR-021), subresource deferred to beta. `spec.paused`: not added; delete or edit suffices given FR-024. Name stays `WorkloadIdentityFederation`.
- **A9**: Operator-configured authenticators always take precedence and run first; the PRD's non-goals (human SSO, token exchange, UI, replacing the authentication configuration) stay out of scope.
- **A10**: Release milestones (alpha v1.39, beta v1.41) and the external `federated-kubeconfig` action are outside this feature's deliverable. A KEP will follow.
- **A11**: Per-federation creator identity needed by A1 is recorded by the system at write time and is not user-settable.
