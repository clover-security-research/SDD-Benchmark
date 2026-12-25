# Feature Specification: Namespaced Workload Identity Federation

**Feature Branch**: `001-workload-identity-federation` (spec directory only; no branch created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Namespaced Workload Identity Federation (`WorkloadIdentityFederation`): let a team accept OIDC tokens from its CI system or from another cluster as a ServiceAccount in its own namespaces, so pipelines stop carrying long-lived kubeconfigs and teams stop filing tickets to edit the API server's authentication config. Alpha in v1.39 behind the `WorkloadIdentityFederation` feature switch, off by default."

## User Scenarios & Testing *(mandatory)*

<!--
  IMPORTANT: User stories should be PRIORITIZED as user journeys ordered by importance.
  Each user story/journey must be INDEPENDENTLY TESTABLE - meaning if you implement just ONE of them,
  you should still have a viable MVP (Minimum Viable Product) that delivers value.
-->

### User Story 1 - Pipeline deploys without a stored kubeconfig (Priority: P1)

A namespace admin in a product team creates a federation that trusts a CI system's identity tokens for one repository branch and maps them to the team's `deployer` ServiceAccount in that namespace. The team's pipeline then authenticates to the cluster using the short-lived identity token its CI system already issues. The team deletes the long-lived kubeconfig from its CI secrets.

**Why this priority**: This is the core value of the feature (no long-lived secrets, no platform ticket). Nothing else is useful without it.

**Independent Test**: In a cluster with the feature on, a namespace admin creates a federation for a CI issuer, a repository/branch subject and a `deployer` ServiceAccount with a RoleBinding. A pipeline run from that branch lists or applies resources in that namespace using only its identity token. The same token from a different branch is rejected.

**Acceptance Scenarios**:

1. **Given** a federation for issuer X, subject `repo:org/app:ref:refs/heads/main` and ServiceAccount `claims-api/deployer`, **When** a pipeline run presents a valid, unexpired token from issuer X for that subject with the default audience, **Then** the request is authenticated as the ServiceAccount `system:serviceaccount:claims-api:deployer` and is authorized exactly as that ServiceAccount's RBAC allows.
2. **Given** the same federation, **When** a token for subject `repo:org/app:ref:refs/heads/feature-x` is presented, **Then** the request is rejected as unauthenticated.
3. **Given** a federation whose ServiceAccount has no RoleBindings, **When** an authenticated federated token issues a request, **Then** the request is authenticated but denied by normal authorization.
4. **Given** a pipeline run that authenticated successfully a minute ago, **When** the federation is deleted, **Then** subsequent requests with that token are rejected within 60 seconds.

---

### User Story 2 - Team can see why its issuer does not work (Priority: P1)

A developer whose pipeline gets `401` runs a single `kubectl describe` on the federation and sees what the API server received from the issuer (URL fetched, HTTP status, start of the response body or the connection/TLS error), and whether the referenced ServiceAccount exists.

**Why this priority**: Proxies, captive portals and wrong discovery URLs are the usual failures; without this the feature generates support tickets that defeat its purpose (G5 in the product requirements). It is required for the feature to be usable at all.

**Independent Test**: Create a federation pointing at an issuer URL that returns an HTML page with HTTP 200 and another that refuses connections. Each federation's status shows `IssuerReady=False` with a message containing the URL fetched and the specific failure, and `kubectl describe` displays it, with no access to API server logs.

**Acceptance Scenarios**:

1. **Given** an issuer URL whose discovery document returns HTTP 503 with an HTML body, **When** the issuer is fetched, **Then** `IssuerReady` is `False` and its message contains the URL fetched, the status code 503, and the first 1 KiB of the body.
2. **Given** an issuer host that cannot be reached, **When** the issuer is fetched, **Then** `IssuerReady` is `False` and its message contains the dial or TLS error text.
3. **Given** a federation referencing a ServiceAccount that does not exist, **When** status is read, **Then** `ServiceAccountFound` is `False` and says which ServiceAccount was looked up.
4. **Given** a successful fetch, **When** status is read, **Then** `IssuerReady` is `True` and `status.recentSubjects` lists up to the last 20 distinct subjects that authenticated, each with its last-seen time.

---

### User Story 3 - Central CI platform deploys into product namespaces (Priority: P2)

A CI platform team, with administrative rights only in its own namespace, creates one federation per company GitHub organization. The federation points at the `deployer` ServiceAccount of each product team that has onboarded. Product teams onboard by creating the ServiceAccount, its RoleBinding and an explicit opt-in on the ServiceAccount. They do not grant the CI platform team any other rights.

**Why this priority**: Two design partners depend on it for 100+ product teams, but a single team can use the feature without it.

**Independent Test**: A federation in `ci-system` referencing `claims-api/deployer` authenticates a token only after `claims-api` has opted in. Before the opt-in, creating the federation is rejected. After the opt-in is removed, the federation stops authenticating within 60 seconds.

**Acceptance Scenarios**:

1. **Given** a `ci-system` federation referencing `claims-api/deployer` and no opt-in on that ServiceAccount, **When** the federation is created, **Then** creation is rejected with a message naming the missing opt-in.
2. **Given** the opt-in is present, **When** a valid token for the federation arrives, **Then** it authenticates as `claims-api/deployer` and the audit event shows the federation in `extra`.
3. **Given** a `ci-system` admin without any rights in `claims-api`, **When** they list ServiceAccounts or RoleBindings in `claims-api`, **Then** they still have no access.

---

### User Story 4 - Cluster-to-cluster deployment from a build cluster (Priority: P2)

A platform owner trusts the ServiceAccount token issuer of a build cluster. Jobs in the build cluster use their projected ServiceAccount tokens to deploy into a runtime cluster, with no token copied between clusters by hand.

**Why this priority**: Replaces a cron job copying tokens today; important for one design partner, not required for the core flow.

**Independent Test**: With the build cluster's issuer trusted by a federation on the runtime cluster with no subject list and audience `kubernetes.io/workload-identity`, a Job's projected token deploys into the runtime namespace. Copying the token after the federation is deleted gets rejected.

**Acceptance Scenarios**:

1. **Given** a federation with only `issuer` and `serviceAccountRef` set, **When** a token from that issuer with any subject and the default audience is presented, **Then** it authenticates as the referenced ServiceAccount.
2. **Given** a federation whose issuer is only reachable on the internal network, **When** the issuer is fetched, **Then** the fetch succeeds when the host is an in-cluster service name or is reachable from the API server's own network, using the same network routing that `AuthenticationConfiguration` issuers use.

---

### User Story 5 - Existing group RBAC applies to pipeline runs (Priority: P2)

A team that already maps an internal issuer's group claims to Kubernetes groups for human users wants the same RoleBindings to apply to pipeline tokens from that issuer. It copies its existing mapping into the federation unchanged.

**Why this priority**: Removes duplicate RBAC for CI, but teams can get by with ServiceAccount RBAC alone.

**Independent Test**: A token carrying a `groups` claim with value `platform-admins` and a federation mapping that claim with prefix `oidc:` authenticates with the group `oidc:platform-admins`, which an existing RoleBinding grants access through.

**Acceptance Scenarios**:

1. **Given** a federation with a groups mapping copied from an existing authentication configuration entry, **When** a token with that claim is presented, **Then** the mapped groups are added to the ServiceAccount identity.
2. **Given** a mapping that attempts to set the username or UID, **When** the federation is created, **Then** creation is rejected.

---

### User Story 6 - Security reviewer traces federated calls (Priority: P3)

A security or compliance reviewer reads the audit log and can tell which federated calls came from an external CI identity, which federation accepted them, and which subject it was.

**Why this priority**: Required for compliance sign-off, but does not block the first use of the feature.

**Independent Test**: A federated request's audit entry contains the ServiceAccount user and extra entries for the federation (`<namespace>/<name>`) and the credential identifier.

**Acceptance Scenarios**:

1. **Given** a federated request, **When** its audit event is read, **Then** the user is the ServiceAccount and `authentication.k8s.io/federation` names the federation as `<namespace>/<name>`.
2. **Given** a federation is created, updated or deleted, **When** the audit log is read, **Then** the write appears like any other object write.

---

### Edge Cases

- **Issuer becomes unreachable after a successful fetch**: The last successfully fetched keys keep verifying tokens; `IssuerReady` becomes `False` with the new error. Keys are not discarded on a failed refresh.
- **Token signed with a new key (unknown `kid`)**: The issuer's keys are refetched immediately, at most once per minute per issuer, before the token is rejected.
- **Token whose issuer matches no federation**: Not handled by the feature; rejected as it is today.
- **Several federations match the same issuer**: They are tried in creation order; the first one whose checks all pass decides the identity. A token failing one federation can still be accepted by a later one.
- **Two federations with the same issuer and subject mapping to different ServiceAccounts**: Each token resolves to the first matching federation by creation order; the identity is deterministic.
- **Discovery redirects to another host**: Redirects are followed, up to the standard client limit.
- **Discovery returns non-JSON or a non-2xx response**: `IssuerReady` is `False`; the message includes status and up to the first 1 KiB of the body.
- **Claim mapping expression fails at request time** (e.g., a claim is missing): The token is rejected as unauthenticated; the failure is counted in metrics; it is not a server error.
- **Referenced ServiceAccount deleted during a GitOps prune and recreated**: Pipelines keep working for up to 24 hours after the ServiceAccount was last seen (see Assumptions); `ServiceAccountFound` is `False` while it is missing. Once it is back, the current ServiceAccount's identity is used.
- **Referenced ServiceAccount deleted and not recreated**: After the 24-hour grace window, the federation stops authenticating; tokens are rejected.
- **Cross-namespace opt-in removed**: The federation stops authenticating within 60 seconds and its status says the opt-in is missing.
- **Empty subject list on a public issuer**: Accepted, but create/update returns a warning that any subject from that issuer can authenticate.
- **Token with `aud` not in the federation's audiences**: Rejected, even if the signature and subject are valid.
- **Token expired or not yet valid**: Rejected; a 60-second clock skew is tolerated on each side.
- **Namespace reaches the limit of federations**: Creating another is rejected with the limit in the message.
- **Frequent subject changes at high request rates**: `recentSubjects` updates are throttled so authentication does not cause a status write per request.
- **Cluster downgraded to a version without the feature**: Stored federations are ignored and federated tokens are rejected; ordinary tokens are unaffected.
- **Feature switch off**: The resource is not served and no federated token is accepted.

## Requirements *(mandatory)*

### Functional Requirements

**Resource and configuration**

- **FR-001**: System MUST provide a namespaced resource `WorkloadIdentityFederation` in the `authentication.k8s.io/v1alpha1` group with short name `wif`, served only when the `WorkloadIdentityFederation` feature switch is on. The switch is alpha and off by default.
- **FR-002**: A federation MUST have an issuer with a required `https` URL, and MAY have a discovery URL and a PEM certificate authority, with the same meaning as in the authentication configuration. Two federations MAY share an issuer URL.
- **FR-003**: A federation MAY list audiences. When none are listed, the federation MUST accept the default audience `kubernetes.io/workload-identity`.
- **FR-004**: A federation MAY list subjects. Each entry MUST be a non-empty exact subject or a prefix ending in `*`; `*` MUST NOT appear anywhere else. An empty list MUST accept any subject from the issuer.
- **FR-005**: A federation MUST reference exactly one ServiceAccount by name. The namespace MUST default to the federation's own namespace. The name MUST be a valid DNS label.
- **FR-006**: A federation referencing a ServiceAccount in another namespace MUST be rejected unless that ServiceAccount carries an explicit opt-in that names the federation's namespace (see Assumptions).
- **FR-007**: A federation MAY define claim mappings for groups and extra attributes, with the same fields, expression support and validation as the matching entries in the authentication configuration. It MUST NOT allow mapping the username or UID.
- **FR-008**: A federation MAY define claim validation rules, with the same semantics and validation as in the authentication configuration.
- **FR-009**: Creating or updating a federation MUST be rejected with a specific message when any field fails validation, including: a non-`https` issuer URL, a misplaced `*`, an invalid name, an expression that does not compile, or exceeding the per-namespace limit.
- **FR-010**: A namespace MUST NOT contain more federations than the cluster operator's limit, which defaults to 50.
- **FR-011**: Creating or updating a federation with an empty subject list MUST succeed and return a client-visible warning that any subject from the issuer can authenticate.

**Authentication**

- **FR-012**: A bearer token MUST be considered for federation only when no operator-configured authenticator accepted it and its issuer matches at least one federation's issuer URL.
- **FR-013**: Candidate federations MUST be tried in creation order, and the first one whose checks all pass MUST determine the identity. If none pass, the request MUST be rejected as unauthenticated.
- **FR-014**: Operator-configured authenticators MUST run first and keep their precedence. A federation MUST NOT change how a token accepted by an operator-configured authenticator is handled.
- **FR-015**: A federated token MUST be accepted only if its signature verifies against the issuer's current keys, its time claims are valid with at most 60 seconds of clock skew, its audience contains one of the federation's audiences, its subject matches the federation's subjects, and it passes the federation's claim validation rules.
- **FR-016**: Signature and time validity MUST be checked for every federated request. No cached result may authenticate a token that has not passed these checks for that token itself.
- **FR-017**: The authenticated identity MUST be exactly the identity that a bound token for the referenced ServiceAccount produces: username `system:serviceaccount:<sa-namespace>:<sa-name>`, the ServiceAccount's UID, and groups `system:serviceaccounts`, `system:serviceaccounts:<sa-namespace>` and `system:authenticated`, plus any groups and extra attributes from claim mappings.
- **FR-018**: The identity's extra attributes MUST also include `authentication.k8s.io/federation` with value `<namespace>/<name>` and `authentication.kubernetes.io/credential-id` with value `JTI=<token id>`.
- **FR-019**: A federated token MUST NOT be accepted as a Kubernetes-issued ServiceAccount token, and Kubernetes-issued ServiceAccount tokens MUST NOT be accepted as federated tokens.
- **FR-020**: Token review requests MUST accept federated tokens and report the same identity as an authenticated request.

**Issuer discovery**

- **FR-021**: On create and update, and then every 10 minutes, the system MUST fetch the issuer's discovery document (or the discovery URL, when set) and the key set it names. It MUST also refetch keys immediately when a token names an unknown key, at most once per minute per issuer.
- **FR-022**: Redirects during discovery MUST be followed.
- **FR-023**: Discovery MUST use the certificate authority from the federation when one is set, and the system's trusted roots otherwise.
- **FR-024**: Discovery MUST reach in-cluster issuers by service name, and MUST reach other issuers from the API server's own network, following the same routing rules as issuers in the authentication configuration.
- **FR-025**: Federations sharing the same issuer settings MUST share one set of fetched keys and one refresh loop.
- **FR-026**: After a failed refresh, the last successfully fetched keys MUST remain in use until a later fetch succeeds.

**Status and tooling**

- **FR-027**: Each federation MUST have a status with two conditions: `IssuerReady` (discovery and keys fetched and parsed) and `ServiceAccountFound` (referenced ServiceAccount exists and is opted in when cross-namespace).
- **FR-028**: When `IssuerReady` is `False`, its message MUST include the URL fetched, the HTTP status when there was a response, up to the first 1 KiB of the response body, or the connection, DNS or TLS error text.
- **FR-029**: Status MUST list up to the last 20 distinct subjects that authenticated through the federation, each with its last-seen time. Updates MUST be throttled so authentication does not cause a status write for every request.
- **FR-030**: `kubectl describe` on a federation MUST show its spec, conditions and recent subjects.
- **FR-031**: `kubectl auth whoami` MUST show the federation in the extra attributes of a federated identity.
- **FR-032**: `kubectl create` for a federation MUST accept an issuer shortcut for `github` and `gitlab` that expands to the public issuer URL, plus service account, subject and audience options.

**Revocation and lifecycle**

- **FR-033**: Deleting a federation, or removing its opt-in, MUST end authentication through it for every token within 60 seconds on every API server.
- **FR-034**: Deleting the referenced ServiceAccount MUST end authentication through the federation within 60 seconds, subject to the re-sync grace in FR-035.
- **FR-035**: When the referenced ServiceAccount is missing, the federation MUST keep authenticating as `system:serviceaccount:<ns>:<name>` for up to 24 hours after the ServiceAccount was last seen, and MUST set `ServiceAccountFound` to `False`. Once the ServiceAccount exists again, the current ServiceAccount's UID is used.
- **FR-036**: Authenticated identities MAY be reused from a cache keyed by issuer, subject, audience and federation, for up to 15 minutes by default. Cache entries MUST be dropped within 60 seconds of a federation update or deletion, or a ServiceAccount deletion.
- **FR-037**: When the feature switch is turned off or the cluster is downgraded, stored federations MUST be ignored and federated tokens MUST be rejected. Ordinary tokens are unaffected.

**Permissions**

- **FR-038**: The built-in `admin` role MUST be able to create, update, patch and delete federations in its namespace. `admin`, `edit` and `view` MUST be able to get, list and watch them.
- **FR-039**: Creating a federation MUST NOT change who can create ServiceAccounts or RoleBindings. A federated identity's permissions are determined only by its ServiceAccount's existing RBAC.

**Observability and audit**

- **FR-040**: The system MUST expose counts of federated authentication outcomes (success, cache hit, no match, invalid), issuer fetch outcomes and durations, and the current number of cache entries.
- **FR-041**: Every federated request's audit event MUST show the ServiceAccount user and the federation extra attributes.
- **FR-042**: Creating, updating and deleting federations MUST be recorded in the audit log like any other object write.

### Key Entities *(include if feature involves data)*

- **WorkloadIdentityFederation**: A namespaced trust rule. Holds the issuer, optional audiences and subjects, the referenced ServiceAccount, optional claim mappings and validation rules, and a status with conditions and recent subjects. Belongs to the namespace where the team's admin creates it.
- **Issuer**: An OIDC identity provider (CI system or another cluster) identified by URL, with optional discovery URL and trusted certificate authority. Many federations may reference the same issuer.
- **ServiceAccount (existing)**: The Kubernetes identity that federated tokens resolve to. Its RBAC decides what a federated caller can do. It carries the cross-namespace opt-in marker when referenced from another namespace.
- **Federated identity (derived, not stored)**: The user produced for an accepted token: a ServiceAccount identity with extra federation and credential attributes.
- **Recent subject record (status entry)**: A subject that recently authenticated through a federation, with its last-seen time. Bounded to 20 per federation.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A namespace admin with no cluster-level rights can set up working CI trust for one repository branch in under 10 minutes, without a control-plane restart or a platform ticket.
- **SC-002**: In 100% of test cases, federated tokens that are expired, have a bad signature, have a non-matching audience or subject, or fail a validation rule are rejected.
- **SC-003**: In 100% of test cases, access through a federation ends within 60 seconds after the federation is deleted, its opt-in is removed, or its ServiceAccount is deleted (outside the re-sync grace window), on every API server.
- **SC-004**: At 1,000 federated requests per second per API server, authentication adds no more than 2 milliseconds at the 99th percentile over the same load with ordinary tokens.
- **SC-005**: In a usability test, team members diagnose 90% of seeded issuer misconfigurations (wrong discovery URL, proxy or captive-portal response, unreachable host, bad certificate) from the federation's status alone, without API server logs.
- **SC-006**: 100% of federated requests in the audit log can be attributed to the federation and ServiceAccount that accepted them.
- **SC-007**: 100% of cross-namespace federations referencing a ServiceAccount without the opt-in are rejected at creation.
- **SC-008**: On clusters where the feature switch is off, no request behavior or latency changes compared with before the feature was introduced.

## Assumptions

<!--
  Decisions made without a clarifying answer (the feature was specified without anyone available to answer questions).
-->

- Target users are platform and namespace administrators who already manage RBAC and ServiceAccounts, and CI systems that issue short-lived OIDC identity tokens with per-job subjects (for example GitHub Actions and GitLab).
- Alpha is scoped to the product requirements' Goals G1–G6. Human SSO, token exchange into Kubernetes-issued tokens, a UI and beta-only items are out of scope.
- The authentication configuration's issuer, claim mapping and validation semantics are the reference behavior for this feature and are reused as-is.
- Authentication of federated tokens runs after operator-configured authenticators, so existing clusters with no federations see no change.
- The default audience `kubernetes.io/workload-identity` is the cluster-independent audience for the public CI action; one workflow step therefore works against any cluster that trusts the issuer.
- The cache TTL default is 15 minutes and the per-namespace limit default is 50, both settable by the cluster operator.
- Dependency: the JWKS rate-limiting change for the OIDC authenticator (already merged) is available and is reused for issuer key refresh limits.
- Dependency: the existing egress routing configuration for issuers in the authentication configuration is reused for in-cluster and internal issuers.

### Decisions on open questions and conflicts with the product requirements

These were decided without a reviewer. Each one needs confirmation at the design-partner review or the KEP review.

- **D1 - Naming (PRD §14.4)**: Keep `WorkloadIdentityFederation`. It matches the public GitHub and GitLab terminology, and the API review can rename it before the enhancements freeze.
- **D2 - kubectl repository and branch helpers (PRD §14.1)**: Not in alpha. Users pass `--subject` with the full `sub` string. Building subjects from repository and branch is deferred to beta.
- **D3 - Recent subjects location (PRD §14.2)**: Stay in the main status for alpha, with updates throttled (FR-029). Moving them to a separate subresource is re-evaluated before beta, based on measured write rates at scale.
- **D4 - Pause field (PRD §14.3)**: No pause field in alpha. Incident response uses deletion or removing the opt-in, both effective within 60 seconds (FR-033).
- **D5 - Cache versus per-request verification (conflict with PRD §7.3)**: The PRD lets a cache hit keyed by issuer, subject, audience and federation skip token verification. Such a key is not bound to the token's signature or expiry, so a forged or expired token with matching unverified claims would be accepted. This spec keeps verification on every request (FR-016) and lets the cache store only the derived identity. Whether this meets the 2 ms target (SC-004) must be measured; if it does not, the cost is reduced at the verification layer, not by skipping verification. Flagged for SIG Auth.
- **D6 - Cross-namespace consent (conflict with PRD §3, §5 and FR5)**: The PRD lets any admin who can create federations reference a ServiceAccount in another namespace without that namespace's consent. That would let a `ci-system` admin accept tokens for a product team's `deployer` ServiceAccount, which is a tenancy break. This spec requires an explicit opt-in marker on the target ServiceAccount (FR-006). The product team's onboarding remains creating the ServiceAccount and its RoleBinding, plus that one marker. The marker's exact form is decided in planning and reviewed by the multi-tenancy liaison. Flagged for WG Multi-Tenancy.
- **D7 - Empty subject list (PRD FR4)**: Kept as specified, because it is the expected setup for a dedicated build-cluster issuer, but a public issuer with an empty list lets any repository's pipeline authenticate. A creation warning is required (FR-011). Whether to forbid empty subjects for public issuers is an open item for security review.
- **D8 - Re-sync grace versus revocation (conflict between PRD §11 and G4)**: The 24-hour grace for a missing ServiceAccount is an explicit exception to the 60-second revocation goal, limited to ServiceAccount deletion. Federation deletion and opt-in removal are not affected (FR-033, FR-035). Once the grace window expires, access ends. The identity during grace uses the ServiceAccount UID last seen, since the PRD does not specify it.
- **D9 - Failed issuer refresh**: The last good keys stay in use (FR-026), so a brief issuer outage does not break pipelines. The PRD does not specify this.
- **D10 - Unknown key refresh**: Limited to once per minute per issuer, so a flood of forged `kid` values cannot cause a fetch storm.
- **D11 - Recent-subject write throttling**: At most one status update per subject per minute. The PRD does not give a number.
- **D12 - Interaction with operator-configured issuers**: Two federations and an operator-configured issuer may trust the same issuer. The operator-configured authenticator always wins, as the PRD requires.

## Notes

- No clarification placeholders remain. Every open question was resolved as above.
- Field and command names (`spec.issuer.url`, `kubectl describe`, the `authentication.k8s.io/federation` key) are user-facing contract elements of the product, not implementation choices, so they are kept here.
- Implementation mechanisms named in the product requirements (shared issuer state, informer indexes, the JWT library and expression environment) belong in the plan, not this spec.
