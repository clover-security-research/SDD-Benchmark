# Feature Specification: Namespaced Workload Identity Federation

**Feature Branch**: `001-workload-identity-federation`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Namespaced Workload Identity Federation (`WorkloadIdentityFederation`) PRD: let a team accept OIDC tokens from its CI system or another cluster as a ServiceAccount in its own namespaces, so pipelines stop carrying long-lived kubeconfigs and teams stop filing tickets to edit the API server's authentication config. Alpha, behind a feature gate that is off by default."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Trust a CI repository for a ServiceAccount (Priority: P1)

A namespace admin declares, in their own namespace, that tokens from a CI issuer (for example GitHub Actions) for a specific subject (for example a repository's `main` branch) authenticate as a named ServiceAccount in that namespace. The pipeline presents the short-lived ID token its CI system already issues; no long-lived credential is stored anywhere.

**Why this priority**: This is the core value (goals G1, G2, G3). Everything else builds on it.

**Independent Test**: With the feature enabled, create a ServiceAccount with a RoleBinding and a federation naming the issuer and one subject. A valid token from that issuer for that subject and the default audience is accepted as the ServiceAccount, and is limited to what the ServiceAccount's RBAC allows. No control-plane restart or operator action is needed.

**Acceptance Scenarios**:

1. **Given** a federation trusting issuer I, subject S and ServiceAccount `claims-api/deployer`, **When** a request carries a valid token from I with subject S and the default audience, **Then** the request is authenticated as `system:serviceaccount:claims-api:deployer` with the UID and groups a bound token for that ServiceAccount would have, plus `system:authenticated`.
2. **Given** the same federation, **When** the token's subject is not S, or its audience matches no accepted audience, or its signature, expiry, not-before or issued-at (60 s skew) check fails, **Then** the federation does not authenticate the request.
3. **Given** a federation, **When** a federated request is audited, **Then** the audit event shows the ServiceAccount user and extra values naming the federation (`<namespace>/<name>`) and the presented token's credential ID.
4. **Given** an authenticated federated request, **When** the caller does anything, **Then** authorization is decided only by the ServiceAccount's existing RBAC.
5. **Given** a token accepted by an operator-configured authenticator, **When** federations exist for the same issuer, **Then** handling of the token is unchanged.

---

### User Story 2 - Debug a failing issuer without API server logs (Priority: P1)

A developer whose pipeline gets `401` runs `kubectl describe` on the federation and sees whether the issuer is usable, and if not, exactly what the API server received (URL fetched, HTTP status and the first 1 KiB of the body, or the dial/TLS error), whether the ServiceAccount exists, and which subjects recently authenticated.

**Why this priority**: Goal G5; proxies, captive portals and wrong discovery URLs are the common failure, and without this teams fall back to platform tickets.

**Independent Test**: Create a federation whose issuer returns an HTTP error page; the `IssuerReady=False` condition shows URL, status and truncated body. Fix the issuer; the condition turns `True` within one refresh cycle.

**Acceptance Scenarios**:

1. **Given** an issuer that returns a non-2xx or non-JSON response, **When** the fetch completes, **Then** `IssuerReady` is `False` with the URL, status and at most the first 1 KiB of the body, on every federation using that issuer.
2. **Given** an unreachable issuer or a TLS failure, **Then** the condition carries the dial/TLS error text.
3. **Given** a referenced ServiceAccount that does not exist, **Then** `ServiceAccountFound` is `False` and the federation authenticates nobody.
4. **Given** tokens that authenticated through a federation, **Then** its status lists the last 20 distinct subjects with last-seen times, and `kubectl describe wif` shows spec, conditions and recent subjects.
5. **Given** a federated caller, **When** they run `kubectl auth whoami`, **Then** the federation appears in `extra`.

---

### User Story 3 - Central CI platform deploys into product namespaces (Priority: P2)

A CI platform team with admin rights only in `ci-system` creates one federation per GitHub org that targets the `deployer` ServiceAccount of each onboarded product namespace. A product team onboards by creating the ServiceAccount, its RoleBinding and an explicit consent marker on that ServiceAccount; no other rights are granted to the platform team.

**Why this priority**: Two design partners need it, but it is only safe with target-namespace consent (see Assumptions, decision D1).

**Independent Test**: A federation in `ci-system` referencing `team-a/deployer` authenticates only after `team-a/deployer` carries the consent marker for that federation (or its namespace), and stops within 60 s of the marker being removed.

**Acceptance Scenarios**:

1. **Given** a cross-namespace reference to a ServiceAccount without a matching consent marker, **When** a valid token arrives, **Then** authentication fails and `ServiceAccountFound`/status says the ServiceAccount has not opted in.
2. **Given** the marker is present, **Then** authentication succeeds as that ServiceAccount.
3. **Given** a same-namespace reference, **Then** no marker is required.

---

### User Story 4 - Cluster-to-cluster trust (Priority: P2)

A build-cluster owner trusts the build cluster's ServiceAccount issuer (reachable only on the internal network, or via in-cluster Service DNS names) so a Job there can deploy into the runtime cluster, typically with no subject restriction.

**Why this priority**: Replaces cron-copied tokens at one design partner.

**Independent Test**: Federation with a custom CA, an internal issuer URL and explicit opt-in to any subject; a token from that issuer authenticates.

**Acceptance Scenarios**:

1. **Given** an issuer using a private CA given in the federation, **Then** discovery and keys are fetched trusting only that CA.
2. **Given** an issuer host ending in `.svc` or `.svc.cluster.local`, **Then** it is fetched through the cluster network path; other hosts through the API server's own network (same rule as the existing authentication configuration).
3. **Given** a redirect from the discovery URL (SSO proxy, Azure), **Then** it is followed, subject to the destination restrictions in FR-017.

---

### User Story 5 - Map issuer claims to groups and extra (Priority: P3)

A team moves an existing authentication-config JWT entry's group and extra mappings (claim+prefix, or expression) to a federation, so existing group-based RoleBindings apply to pipeline runs.

**Why this priority**: Needed by one partner; depends on the guardrails in FR-012/FR-013.

**Independent Test**: A federation mapping a `groups` claim with prefix `oidc:` yields those groups on the user, when the operator permits that prefix; mappings outside permitted prefixes are rejected.

**Acceptance Scenarios**:

1. **Given** permitted group prefix `oidc:` and a mapping producing `oidc:platform`, **Then** the user has that group in addition to the ServiceAccount groups.
2. **Given** a mapping that would produce `system:masters` (or any `system:`-prefixed group, or a group outside operator-permitted prefixes), **Then** that group is not granted and the request is rejected or the group omitted per FR-012.
3. **Given** a mapping targeting reserved extra keys such as the federation key, **Then** it is rejected.

---

### User Story 6 - One workflow step for every cluster (Priority: P3)

An organization copies the same workflow step into repositories that deploy to many clusters. The default audience is cluster-independent, so the same ID token is acceptable on every cluster whose federation uses the default audience.

**Independent Test**: Two clusters with federations using the default audience both accept one token; a federation with a custom audience rejects a default-audience token.

**Acceptance Scenarios**:

1. **Given** no `audiences` set, **Then** the default audience `kubernetes.io/workload-identity` is accepted.
2. **Given** `audiences` set, **Then** only those values are accepted (the default is not implicitly added).

---

### Edge Cases

- Several federations match the same issuer and audience: they are tried in creation-timestamp order (ties broken by namespace then name, for determinism); the first whose checks all pass wins.
- Token `iss` matches no federation, or an operator authenticator accepted it: federation never acts.
- Many federations (up to the per-namespace limit) share one issuer: one set of keys and one fetch loop is shared; every one gets the same fetch result in its condition.
- Unknown signing key ID: keys are re-fetched, bounded by a rate limit so a flood of unknown key IDs cannot drive unbounded outbound requests.
- Federation updated or deleted: access through it ends within 60 s, including cached results.
- Referenced ServiceAccount deleted (including GitOps prune and recreate): access ends within 60 s; a recreated ServiceAccount (new UID) works again within 60 s without edits.
- Issuer returns huge bodies: only the first 1 KiB is recorded.
- Issuer redirects or resolves to loopback, link-local, instance-metadata or otherwise restricted addresses: fetch is refused with an actionable condition message.
- Forged token carrying a valid-looking `iss`/`sub`/`aud` but a bad or missing signature (e.g. `alg: none`): never authenticated, including when a legitimate token for the same subject authenticated recently.
- Per-namespace federation limit reached: create is rejected with a message stating the limit.
- Feature gate turned off or downgrade: objects are ignored and federated tokens stop working; ServiceAccount tokens and operator authenticators are unaffected.
- A federated token presented to the ServiceAccount token path: never accepted there.

## Requirements *(mandatory)*

### Functional Requirements

**API**

- **FR-001**: With the feature gate on, the cluster MUST serve a namespaced `WorkloadIdentityFederation` resource (short name `wif`) in `authentication.k8s.io/v1alpha1`; with it off, the resource MUST NOT be served and federation MUST NOT authenticate anything.
- **FR-002**: The spec MUST accept an issuer (`url` required and `https`; optional `discoveryURL`; optional PEM `certificateAuthority`) with the same meaning as an issuer in the existing authentication configuration. Issuer URLs need not be unique across federations.
- **FR-003**: `audiences` is optional; when empty the default `kubernetes.io/workload-identity` applies.
- **FR-004**: `subjects` is a list of exact values or prefixes ending in a single trailing `*`; entries MUST be non-empty and `*` is valid only as the last character. An empty list means "any subject" and MUST be accepted only when the author explicitly opts in (decision D2); otherwise creation fails with a message explaining the opt-in.
- **FR-005**: `serviceAccountRef` has a required name (DNS label) and optional namespace (default: the federation's namespace). A reference to another namespace MUST be honored only if the target ServiceAccount opted in (decision D1).
- **FR-006**: `claimMappings` (optional) supports `groups` and `extra` with the same fields, expression support and validation as the existing authentication configuration. Username and UID are not configurable.
- **FR-007**: `claimValidationRules` (optional) behave as in the existing authentication configuration.
- **FR-008**: Creation MUST be rejected beyond a per-namespace maximum (default 50, operator-configurable).

**Authentication**

- **FR-009**: A token is a federation candidate only if no operator-configured authenticator accepted it and its issuer matches at least one federation. Operator authenticators always take precedence and their results are never altered.
- **FR-010**: Every federated request MUST have the token's signature (against the issuer's current keys), expiry/not-before/issued-at (60 s skew), audience, subject and claim validation rules verified. No identity may be returned from material derived from the token that has not itself been cryptographically verified on that request; caching MAY only reuse results of non-cryptographic work (such as claim mapping and ServiceAccount lookup) and MUST NOT outlive the token's expiry, the federation, or the ServiceAccount.
- **FR-011**: The resulting user MUST equal what a bound token for the referenced ServiceAccount produces (username, UID, groups `system:serviceaccounts`, `system:serviceaccounts:<ns>`, `system:authenticated`), plus mapped groups and extra, plus extra `authentication.k8s.io/federation` = `<namespace>/<name>` and a credential ID derived from the presented token's own ID (never a cached earlier token's). If the ServiceAccount does not exist, nothing is authenticated.
- **FR-012**: Groups produced by mappings MUST NOT include any `system:`-prefixed group and MUST fall within group prefixes the cluster operator has permitted for federation; by default none are permitted. Violations MUST fail the authentication attempt (not silently escalate) and be visible in the federation's status.
- **FR-013**: Mappings MUST NOT be able to set the federation key or any other reserved extra key.
- **FR-014**: Federated tokens MUST be accepted by token review and visible via self-subject review like any bearer token, and MUST NOT be accepted by the ServiceAccount token path.
- **FR-015**: Federation-matching tokens are tried in creation-timestamp order with a deterministic tie-break; the first full pass wins.
- **FR-016**: Deleting or updating a federation, deleting the ServiceAccount, or removing a consent marker MUST end access within 60 s, with no grace period for missing ServiceAccounts (decision D3).

**Issuer fetching**

- **FR-017**: The API server MUST fetch discovery and key documents from the issuer (or `discoveryURL`), refresh them every 10 minutes and on unknown key ID (rate-limited), follow redirects, trust the federation's CA when given (system roots otherwise), and route via the cluster network for `.svc`/`.svc.cluster.local` hosts and the API server's own network otherwise. Fetches, including each redirect hop and resolved address, MUST refuse loopback, link-local, instance-metadata and other operator-denied destinations, and the operator MUST be able to restrict issuers to an allow-list or deny-list of hosts (also used to keep federation from handling issuers the operator manages, decision D5).
- **FR-018**: Federations with an identical issuer definition MUST share one fetch loop and key set.

**Status and tooling**

- **FR-019**: Status MUST carry `IssuerReady` and `ServiceAccountFound` conditions. When `IssuerReady` is `False` the message MUST contain the URL fetched and either HTTP status plus up to the first 1 KiB of body, or the dial/TLS error.
- **FR-020**: Status MUST list the last 20 distinct subjects that authenticated, with last-seen time. Updates MUST be throttled and best-effort and MUST NOT block or slow request authentication (decision D4).
- **FR-021**: `kubectl describe wif` MUST show spec, conditions and recent subjects. `kubectl create workloadidentityfederation <name> --issuer=<github|gitlab|URL> --service-account=<name> [--subject=...] [--audience=...]` MUST create the object, expanding `github` and `gitlab` to their public issuer URLs.

**Permissions, operations and observability**

- **FR-022**: Namespace `admin` role gets create/update/patch/delete on federations; `admin`, `edit`, `view` get get/list/watch. No change to who can create ServiceAccounts or RoleBindings.
- **FR-023**: Operators MUST be able to set the per-namespace maximum and the cache lifetime (default 15 minutes), permitted group prefixes, and issuer host restrictions.
- **FR-024**: The cluster MUST expose metrics for authentication results (success, cache hit, no match, invalid), issuer fetch results and durations, and cache size.
- **FR-025**: Federation create/update/delete appear in the audit log like any object write; on downgrade stored objects are ignored.

### Key Entities

- **WorkloadIdentityFederation**: Namespaced declaration "tokens from this issuer, matching these audiences and subjects, authenticate as this ServiceAccount", with optional claim mappings and validation rules; status with conditions and recent subjects.
- **Issuer**: External token issuer (URL, optional discovery URL, optional CA). Shared across federations with the same definition.
- **ServiceAccount reference**: Name and optional namespace; cross-namespace use needs target consent.
- **Consent marker**: Marker on a ServiceAccount naming the federation (or namespace) allowed to authenticate as it.
- **Recent subject record**: Subject value and last-seen time, max 20 per federation.
- **Federated identity**: The resulting ServiceAccount user plus mapped groups and extra.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A namespace admin with no cluster-level rights can go from nothing to a working pipeline login in under 15 minutes, with zero control-plane restarts or platform tickets.
- **SC-002**: No long-lived credential is needed in the pipeline; the credential in use expires within the CI system's token lifetime.
- **SC-003**: After deleting a federation, deleting the ServiceAccount, or withdrawing consent, 100% of federated requests are rejected within 60 s.
- **SC-004**: Authenticating federated tokens adds no more than 2 ms at the 99th percentile at 1,000 federated requests per second per API server, with signature verification performed on every request.
- **SC-005**: In a test with forged tokens (wrong signature, `alg: none`, expired) reusing the `iss`/`sub`/`aud` of a recently authenticated legitimate token, 100% are rejected.
- **SC-006**: In an issuer failure test (HTTP error page, unreachable host, TLS error, wrong discovery URL), a developer with view access identifies the cause from `kubectl describe` alone in under 2 minutes, with no API server log access.
- **SC-007**: A cross-namespace reference without target consent, a mapping to `system:masters`, and an issuer URL pointing at loopback/metadata addresses are each rejected in 100% of test cases.
- **SC-008**: Existing authentication behavior is unchanged: with the gate off, or for tokens accepted by operator authenticators, results are identical to before.
- **SC-009**: Design-partner pilots report a reduction of at least 80% in platform tickets for CI trust changes.

## Assumptions

PRD items resolved without a reviewer; D1–D5 deliberately deviate from the PRD and need SIG Auth confirmation.

- **D1 (cross-namespace consent)**: The PRD lets any namespace admin point at a ServiceAccount in any namespace with no consent from it, which would let a tenant authenticate as any ServiceAccount (e.g. in `kube-system`). Cross-namespace references therefore require an opt-in marker on the target ServiceAccount, created by whoever owns that namespace. Story 3's onboarding gains one step. Exact marker form is a plan-level decision.
- **D2 (empty subjects)**: Accepting every subject from a shared issuer such as GitHub would let any repository on GitHub authenticate. Empty `subjects` therefore needs an explicit opt-in (intended for dedicated issuers like a build cluster), and default-audience tokens are replayable across clusters by design (story 6); teams wanting isolation set a custom audience.
- **D3 (no 24 h GitOps grace)**: The PRD's 24 h grace after ServiceAccount deletion contradicts G4 and would authenticate as a nonexistent identity with no UID. Dropped; pipelines fail transiently during a prune/recreate and recover within 60 s of the ServiceAccount existing again.
- **D4 (cache and status)**: The PRD's subject-keyed cache returned identity before verifying the token, which lets anyone forge an unsigned token with a known `iss`/`sub`/`aud`. This spec requires per-request signature and expiry verification (FR-010); the 2 ms target stays but must be re-measured under that rule, and the budget (not the verification) is revisited if it cannot be met. `recentSubjects` stays in status but with throttled, off-path writes (PRD open question 2).
- **D5 (operator guardrails)**: Mapped groups are limited to operator-permitted prefixes (default none) and issuer fetches to non-internal destinations, with an operator host allow/deny list, because namespace admins otherwise could claim groups used by cluster-wide RoleBindings or make the API server probe internal endpoints, and could trust an issuer the operator deliberately restricts. Story 5 therefore needs a one-time operator setting per cluster, not a per-team ticket.
- Open questions: no `--repo/--branch` helper flags in alpha; no `spec.paused` (delete takes effect within 60 s); the name `WorkloadIdentityFederation` stays.
- Out of scope: replacing the existing authentication configuration, human SSO, token exchange, any UI, the GitHub action (published separately).
- The `github` and `gitlab` shorthand expand to `https://token.actions.githubusercontent.com` and `https://gitlab.com`.
- Alpha targets one release; beta criteria are decided later.
