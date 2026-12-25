# Feature Specification: Namespaced Workload Identity Federation

**Feature Branch**: `001-workload-identity-federation` (no branch created; the checkout is on a detached HEAD)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: PRD "Namespaced Workload Identity Federation (`WorkloadIdentityFederation`)": let a team accept OIDC tokens from its CI system or from another cluster as a ServiceAccount in its own namespaces, so pipelines stop carrying long-lived kubeconfigs and teams stop filing tickets to edit the API server's authentication config.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Namespace admin trusts a CI repository for a ServiceAccount (Priority: P1)

A namespace admin creates a federation object in their namespace that trusts an external OIDC issuer (for example GitHub Actions), limits it to specific subjects (for example one repository's `main` branch) and points it at a ServiceAccount in the same namespace. A pipeline then presents its CI-issued ID token as a bearer token and acts as that ServiceAccount, with exactly the permissions the ServiceAccount already has.

**Why this priority**: This is the core value: removing long-lived CI credentials and the platform ticket. Without it nothing else matters.

**Independent Test**: With the feature enabled, create a ServiceAccount with a RoleBinding and a federation for a test issuer. Present a valid token from that issuer and verify the request is authorised exactly as the ServiceAccount. Then present a token with a non-matching subject, wrong audience, or bad signature and verify each is rejected.

**Acceptance Scenarios**:

1. **Given** a federation trusting issuer I for subject S as ServiceAccount `claims-api/deployer`, **When** a pipeline sends a valid I-signed token with subject S and the default audience, **Then** the request authenticates as `system:serviceaccount:claims-api:deployer` with that ServiceAccount's UID and groups, and RBAC decides what it may do.
2. **Given** the same federation, **When** a token has a different subject, an audience the federation does not accept, an invalid signature, or is outside its validity window (60 s clock skew allowed), **Then** the request is rejected as unauthenticated.
3. **Given** a federation that lists no audiences, **When** a token for the default audience `kubernetes.io/workload-identity` arrives, **Then** it is accepted; a token for any other audience is accepted only if the federation lists it.
4. **Given** a federation whose subjects include a prefix entry ending in `*`, **When** tokens arrive with subjects matching the prefix and not matching it, **Then** only the matching ones authenticate.
5. **Given** a valid federated token, **When** the request is audited or inspected with `kubectl auth whoami` or TokenReview, **Then** the user shows the ServiceAccount identity plus extra attributes naming the federation (`<namespace>/<name>`) and the token's credential ID.

---

### User Story 2 - Revocation and resilience (Priority: P1)

An admin deletes a federation, or the referenced ServiceAccount is deleted. All federated access through that federation ends promptly, including for tokens that were recently accepted.

**Why this priority**: A trust mechanism without fast revocation is a security regression; this is goal G4 and gates alpha.

**Independent Test**: Authenticate successfully, delete the federation (and separately the ServiceAccount), and verify that the next requests, and all requests after 60 seconds at the latest, fail.

**Acceptance Scenarios**:

1. **Given** recently authenticated federated callers, **When** the federation is deleted or its trust-relevant spec is changed, **Then** every subsequent request that depended on the old trust is rejected within 60 seconds.
2. **Given** recently authenticated federated callers, **When** the referenced ServiceAccount is deleted, **Then** requests are rejected within 60 seconds and `ServiceAccountFound` reports `False`.
3. **Given** a ServiceAccount deleted and recreated (new UID), **When** the next federated request arrives, **Then** it authenticates as the new ServiceAccount, never with the old UID.

---

### User Story 3 - Team debugs a failing issuer without server logs (Priority: P1)

A developer whose pipeline gets `401` describes the federation and sees whether the issuer is reachable and, if not, what the API server actually received (URL fetched, HTTP status and the first 1 KiB of the body, or the connection/TLS error), plus recent subjects that did authenticate.

**Why this priority**: Goal G5 and the top debugging ask from design partners (proxies, captive portals, wrong discovery URLs).

**Independent Test**: Point a federation at an endpoint returning an HTML error page, an unreachable host and a host with an untrusted certificate; verify the `IssuerReady` condition for each shows the specific cause, and that `kubectl describe` shows spec, conditions and recent subjects.

**Acceptance Scenarios**:

1. **Given** an issuer whose discovery endpoint returns a non-2xx or non-JSON response, **When** the fetch fails, **Then** `IssuerReady=False` and the message contains the URL, the HTTP status and at most the first 1 KiB of the body.
2. **Given** a dial or TLS failure, **Then** the message contains that error text.
3. **Given** several federations sharing one issuer, **When** a fetch completes, **Then** every one of them shows the same result.
4. **Given** a federation that has authenticated callers, **Then** `status.recentSubjects` lists up to the last 20 distinct subjects with last-seen time.
5. **Given** a developer with `view` or `edit` in the namespace, **When** they run `kubectl describe wif`, **Then** they see spec, conditions and recent subjects.

---

### User Story 4 - Central CI platform deploys into product namespaces (Priority: P2)

A CI platform team with admin rights only in `ci-system` creates one federation per GitHub org that targets the `deployer` ServiceAccount of each onboarded product team. The product team consents by an explicit, namespace-local action on its own ServiceAccount; the CI platform team receives nothing else.

**Why this priority**: Key partner need (100+ teams), but it depends on the basic flow and carries the highest privilege-escalation risk, so it has to be built with the consent rule below.

**Independent Test**: Create a federation in namespace A referencing a ServiceAccount in namespace B. Verify authentication fails until namespace B's ServiceAccount explicitly allows that federation, succeeds afterwards, and fails again when consent is withdrawn.

**Acceptance Scenarios**:

1. **Given** a federation in `ci-system` referencing `team-a/deployer` and no consent on that ServiceAccount, **When** a matching token arrives, **Then** it is rejected and the federation reports why in a condition.
2. **Given** the ServiceAccount carries consent naming that specific federation, **When** a matching token arrives, **Then** it authenticates as `system:serviceaccount:team-a:deployer`.
3. **Given** consent is removed, **Then** access ends within 60 seconds.
4. **Given** a reference to a same-namespace ServiceAccount, **Then** no extra consent is needed, because the admin could already run workloads as that ServiceAccount.

---

### User Story 5 - Cluster-to-cluster trust (Priority: P2)

A build-cluster owner trusts the build cluster's ServiceAccount issuer so a Job there deploys into the runtime cluster. The issuer is dedicated to the team, so the federation accepts any subject by saying so explicitly.

**Why this priority**: Replaces a cron job copying tokens, but is a narrower audience than CI.

**Independent Test**: Federate a second test issuer reachable only on an internal network with a custom CA; verify tokens from it authenticate.

**Acceptance Scenarios**:

1. **Given** an issuer with a custom CA, **When** the federation supplies the CA bundle, **Then** discovery and key fetches succeed using it and not the system roots.
2. **Given** discovery served behind a redirect, **When** the redirect target is `https` and permitted, **Then** it is followed.

---

### User Story 6 - Map issuer claims to Kubernetes groups (Priority: P2)

A team maps group claims (and extra attributes) from its token onto Kubernetes groups so existing RoleBindings for those groups apply, using the same mapping and validation-rule syntax as the cluster authentication config.

**Why this priority**: Lets teams migrate existing `jwt[]` entries, but is gated by the operator group policy below.

**Independent Test**: Federate a token carrying a groups claim with an operator-allowed prefix; verify the group appears on the user. Try to map to a reserved or non-allowed group and verify the object is rejected.

**Acceptance Scenarios**:

1. **Given** a mapping that yields a group inside an operator-allowed prefix, **Then** the user carries the group in addition to the ServiceAccount groups.
2. **Given** a mapping that could yield a `system:`-prefixed group, or a group outside the operator-allowed prefixes, **Then** creation is rejected when determinable statically, and any such value produced at runtime fails authentication.
3. **Given** a mapping that yields an extra key in a reserved Kubernetes domain, **Then** it is rejected, so mappings can never forge the federation or credential-ID attributes.
4. **Given** a claim validation rule that evaluates false, **Then** the token is rejected.

---

### User Story 7 - Operator control and coexistence (Priority: P2)

A cluster operator enables the feature per cluster, sets the per-namespace limit and cache lifetime, restricts which issuers may be fetched, and sets the allowed group prefixes. Existing authenticators keep priority.

**Why this priority**: Required to ship safely; small independent surface.

**Independent Test**: With the gate off the resource is not served and federated tokens are not accepted. With it on, verify precedence, limits, issuer restrictions and metrics.

**Acceptance Scenarios**:

1. **Given** the gate is off (default), **Then** the API is not served and federated tokens fail.
2. **Given** a token accepted by any operator-configured authenticator, **Then** it is handled exactly as without the feature.
3. **Given** a federation whose issuer equals the cluster's own service-account issuer or an operator-configured issuer, **Then** it is rejected, so federation can never re-accept tokens the built-in authenticators refused.
4. **Given** the namespace limit (default 50) is reached, **Then** further creations are rejected with a message stating the limit.
5. **Given** a federation whose issuer host is on the operator's deny rules (loopback, link-local and cloud-metadata addresses by default, in-cluster Service names unless the operator allows them), **Then** the API server never contacts it and `IssuerReady=False` states the policy reason.
6. **Given** federated traffic, **Then** the metrics in FR-024 are exposed.

---

### User Story 8 - Same workflow step works on every cluster (Priority: P3)

A platform with many clusters uses one workflow step, requesting the default audience once, against any cluster that has a federation for the repository.

**Independent Test**: Use one token against two clusters each with a federation; both accept it.

**Acceptance Scenarios**:

1. **Given** two clusters with federations trusting the same subject, **When** one token with the default audience is sent to each, **Then** both authenticate it.

---

### Edge Cases

- **Several federations match one token**: they are tried in order of creation time, ties broken by namespace then name; the first whose checks all pass wins. A broad federation created earlier can therefore capture tokens intended for a narrower one; the admin guidance states this, and the matched federation always appears in `extra`.
- **Token without `jti`**: authenticates; the credential-ID attribute is omitted.
- **Unknown signing key**: triggers a rate-limited key refresh; floods of unknown-key tokens must not make the API server hammer the issuer.
- **Unauthenticated callers sending garbage tokens**: no outbound fetch is triggered by an unknown issuer; per-request work stays bounded.
- **Issuer unreachable after a prior success**: previously fetched keys continue to verify tokens until a refresh succeeds; the condition turns `False` meanwhile.
- **Issuer fetch returns an enormous body**: reading is capped; only 1 KiB is surfaced.
- **Federation updated mid-request-burst**: cached identity for the old spec is dropped.
- **Cached identity vs. token validity**: a cached result never makes an expired, tampered or unsigned token valid.
- **`*` in the middle of a subject, empty entry, non-`https` issuer, non-DNS-label ServiceAccount name, uncompilable expression**: rejected at creation.
- **Downgrade or gate off**: stored objects are ignored; federated tokens stop working; no stored data is lost.
- **Cluster-wide lockout of the object by RBAC**: `view`/`edit` can read, only `admin` can write.

## Requirements *(mandatory)*

### Functional Requirements

**API and validation**

- **FR-001**: The system MUST provide a namespaced `WorkloadIdentityFederation` resource (short name `wif`) in `authentication.k8s.io/v1alpha1`, served only when the `WorkloadIdentityFederation` feature gate (alpha, off by default) is on.
- **FR-002**: `spec.issuer` MUST have a required `https` `url`, an optional `discoveryURL` and an optional PEM `certificateAuthority`, with the meaning those fields have in the cluster authentication config. Several federations MAY share an issuer URL.
- **FR-003**: `spec.audiences` is optional. When empty the federation MUST accept the default audience `kubernetes.io/workload-identity`; teams MAY list others.
- **FR-004**: `spec.subjects` MUST be a non-empty list of exact `sub` values or prefixes ending in a single trailing `*`. A bare `*` means "any subject" and is the explicit way to accept a dedicated issuer's whole population. (Decision: PRD allowed an empty list to mean any; see Assumptions.)
- **FR-005**: `spec.serviceAccountRef` MUST have a `name` (DNS label) and an optional `namespace` defaulting to the federation's namespace.
- **FR-006**: `spec.claimMappings` MAY define `groups` and `extra` using the same fields, expression support and validation as the cluster authentication config. Username and UID MUST NOT be configurable.
- **FR-007**: `spec.claimValidationRules` MAY be given with the same semantics as the cluster authentication config.
- **FR-008**: Creation and updates MUST be rejected with an actionable message for any validation failure, including `*` anywhere but last, empty subjects entries, expression compile errors, and exceeding the per-namespace limit (default 50, operator-configurable).

**Authentication**

- **FR-009**: A bearer token MUST be considered for federation only if no operator-configured authenticator accepted it and its issuer matches at least one federation. Operator-configured authenticators always win and are unaffected.
- **FR-010**: Candidate federations MUST be tried in a deterministic order (creation time, then namespace, then name); the first whose checks all pass is used.
- **FR-011**: On every request, including those served from any cache, the system MUST verify the token's signature against the issuer's current keys and its validity window (`exp`, `nbf`, `iat`, 60 s skew), and MUST check audience, subject match and claim validation rules. Caching MAY only reuse derived results (for example claim-mapping output) that are keyed on all token content that influences them, and never the decision to trust unverified token content.
- **FR-012**: The resulting user MUST equal what a bound token for the referenced ServiceAccount yields: username `system:serviceaccount:<ns>:<name>`, the ServiceAccount's UID, groups `system:serviceaccounts`, `system:serviceaccounts:<ns>`, `system:authenticated`, plus mapped groups and extra, plus extra `authentication.k8s.io/federation=<namespace>/<name>` and, when the token has a `jti`, `authentication.kubernetes.io/credential-id=JTI=<jti>`.
- **FR-013**: Mapped groups MUST NOT start with `system:` and MUST fall inside an operator-configured allow-list of group prefixes; with no allow-list configured, group mappings are rejected. Mapped extra keys MUST NOT use reserved Kubernetes domains.
- **FR-014**: If the referenced ServiceAccount does not exist, authentication MUST fail and `ServiceAccountFound` MUST be `False`. No grace period applies. (Decision: PRD's 24 h grace contradicts G4; see Assumptions.)
- **FR-015**: A federation referencing a ServiceAccount in a different namespace MUST only authenticate when that ServiceAccount carries an explicit consent naming the federation (namespace and name), writable only by those who can edit that ServiceAccount. A federation condition MUST say when consent is missing.
- **FR-016**: A federation whose issuer equals the cluster's own service-account issuer or an operator-configured authenticator's issuer MUST NOT authenticate anyone.
- **FR-017**: A federated token MUST never be accepted by the built-in ServiceAccount token authenticator, and TokenReview MUST accept federated tokens with the same resulting identity.

**Revocation and performance**

- **FR-018**: Deleting or changing the trust-relevant spec of a federation, deleting the ServiceAccount, or withdrawing cross-namespace consent MUST end access for all affected tokens within 60 seconds.
- **FR-019**: Federated authentication MUST add no more than 2 ms p99 at 1,000 federated requests per second per API server, including for tokens minted fresh for every request (no per-token-hash cache reliance). Federations with the same issuer MUST share key material and fetching.
- **FR-020**: Verified-identity reuse (FR-011) MUST have a configurable lifetime (default 15 minutes) that never outlives the token it was derived from, and MUST be invalidated per FR-018.

**Issuer fetching**

- **FR-021**: The system MUST fetch discovery (or `discoveryURL`) and keys on create/update, refresh every 10 minutes and on an unknown key (rate-limited), using the federation's CA when set else system roots, following redirects only to permitted `https` locations, and reading bounded response sizes. In-cluster Service-name issuers use the cluster network path, others the API server's own network, as in the cluster authentication config.
- **FR-022**: The system MUST refuse to contact issuer hosts forbidden by operator policy (default: loopback, link-local and cloud-metadata addresses; in-cluster Service names unless the operator enables them), re-checking after each redirect and after name resolution, and MUST report the refusal in `IssuerReady`.
- **FR-023**: Every fetch result MUST be recorded in `IssuerReady` for every federation using that issuer: success, or URL fetched with HTTP status and at most the first 1 KiB of body, or the dial/TLS error. Body excerpts MUST be shown only when the response came from a permitted host, and MUST be sanitised for display.

**Status, tooling, observability**

- **FR-024**: Metrics MUST exist for authentication outcomes (success, cache hit, no match, invalid), issuer fetch outcomes and duration, and cached-identity entry count, with the names given in the PRD (`apiserver_federation_authentication_total`, `apiserver_federation_issuer_fetch_total`, `apiserver_federation_issuer_fetch_duration_seconds`, `apiserver_federation_cache_entries`).
- **FR-025**: `status.recentSubjects` MUST list the last 20 distinct subjects with last-seen time; updates MUST be batched and rate-limited per federation so authentication traffic does not translate into one write per request.
- **FR-026**: `kubectl describe wif` MUST show spec, conditions and recent subjects; `kubectl auth whoami` MUST show the federation in `extra`; `kubectl create workloadidentityfederation` MUST create the object from `--issuer` (`github`, `gitlab` or a URL), `--service-account`, repeatable `--subject` and `--audience`.
- **FR-027**: Audit events for federated requests MUST show the ServiceAccount user and the federation extra; federation writes are audited like any other object.

**Permissions**

- **FR-028**: Default `admin` MUST be able to create, update, patch and delete federations; `admin`, `edit` and `view` MUST be able to get, list and watch them. No other default role changes.
- **FR-029**: Operator flags MUST control the per-namespace limit, the cache lifetime, the allowed group prefixes and the issuer host policy.

### Key Entities

- **WorkloadIdentityFederation**: a namespaced trust declaration: issuer, accepted audiences, accepted subjects, target ServiceAccount, optional claim mappings and validation rules; has status.
- **Issuer**: an external OIDC identity provider identified by URL, optional discovery URL and CA; shared by any number of federations; has keys and a fetch result.
- **Federation status**: `IssuerReady` and `ServiceAccountFound` (plus cross-namespace consent state) conditions, and up to 20 recent subjects with last-seen time.
- **Consent**: an explicit marker on a ServiceAccount allowing a named federation from another namespace to act as it.
- **Federated identity**: the resulting user; indistinguishable from the ServiceAccount's own except for the federation and credential-ID extra attributes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A namespace admin can go from nothing to a working pipeline login, using only namespace-level permissions, in under 15 minutes and with zero control-plane changes or restarts.
- **SC-002**: After deleting a federation or its ServiceAccount, 100% of tokens previously accepted through it are rejected within 60 seconds.
- **SC-003**: At 1,000 federated requests per second per API server, with every request carrying a distinct token, federated authentication adds no more than 2 ms at the 99th percentile.
- **SC-004**: In 100% of tested cases (invalid signature, expired token, wrong audience, non-matching subject, replay of a known subject with a forged payload), the token is rejected.
- **SC-005**: For each of the tested issuer failure types (HTTP error page, non-JSON, unreachable, TLS failure, policy refusal), a developer can identify the cause from the object alone, without server logs.
- **SC-006**: A namespace admin can never obtain access to a ServiceAccount in another namespace, nor any `system:` group, without a consent or operator allow-list outside their own control (verified by negative tests).
- **SC-007**: With the gate off, behaviour of all existing authenticators is byte-for-byte unchanged in the existing authentication test suites.
- **SC-008**: Design-partner pipelines no longer need long-lived tokens: at least three of the four partners run a federated pipeline in a test cluster before alpha.

## Assumptions

- Target users are the five PRD personas; no UI is built.
- Human SSO, token exchange and replacing the cluster authentication config are out of scope.
- The PRD open questions are resolved for alpha as: no `--repo`/`--branch` helper flags (subjects are given explicitly); `recentSubjects` stays in status with batched writes (FR-025); no `spec.paused` (deletion revokes within 60 s); the name stays `WorkloadIdentityFederation`.
- **Deliberate deviations from the PRD**, each because the PRD text conflicts with its own goals or opens a privilege escalation:
  1. *Verification on every request* (FR-011). The PRD cache returns a user on `(iss, sub, aud, federation)` hit after only reading an unverified payload, so anyone who knows a subject could forge an unsigned token and be authenticated for 15 minutes, and expired tokens would be accepted. Cached data is limited to derived results, and the signature and time checks always run. This makes G6 harder; the 1.1 ms measured cost is for verification plus mapping, so the 2 ms target is retained as a requirement to be proven in planning, with the mapping step cached and verification kept cheap.
  2. *No 24 h ServiceAccount-deletion grace* (FR-014). It keeps access alive for a deleted ServiceAccount and directly contradicts G4's 60 s revocation. GitOps users should retry pipelines across a re-sync; a bounded grace could be proposed later, not in alpha.
  3. *Cross-namespace consent* (FR-015). Without it any namespace admin could federate as any ServiceAccount in the cluster, including highly privileged ones. This conflicts with the PRD's claim that product teams grant nothing else, so onboarding includes one consent marker on the `deployer` ServiceAccount.
  4. *Group mapping allow-list* (FR-013). Otherwise an admin who controls an issuer could mint `system:masters` or any `oidc:` group. Story 4 works once the operator lists `oidc:`.
  5. *Explicit `*` for any subject* (FR-004). Empty-means-any on a public issuer such as GitHub would let every GitHub user authenticate.
  6. *Issuer host policy and redirect limits* (FR-021 to FR-023). The PRD lets a namespace admin make the API server fetch arbitrary URLs and echo response bodies to every reader, a server-side request forgery and information-disclosure path. The defaults block loopback, link-local and metadata addresses; operators can widen them.
  7. *Own-issuer exclusion* (FR-016), so a federation cannot revive tokens the built-in authenticators rejected, such as those of deleted ServiceAccounts.
- The default audience is cluster-independent by design (story 8), so a token minted for one cluster is valid on any cluster that trusts the same subject. Admins limit this with narrow subjects, or with their own audiences.
- Operators who need private-network or in-cluster issuers explicitly enable them through the issuer host policy.
- Downgrade behaviour is as in the PRD: objects are ignored, federated tokens stop working.
- The PRD milestone dates (KEP draft 2026-12-18 is already past) are program management data and out of scope for this specification.
- Depends on the existing cluster authentication config semantics (issuer fields, claim mappings, CEL environment, claim validation rules), ServiceAccount and RBAC behaviour, audit, and TokenReview.
