# Feature Specification: Namespaced Workload Identity Federation

**Feature Branch**: `001-workload-identity-federation` (directory name; no git branch was created, see Assumptions)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Namespaced Workload Identity Federation (`WorkloadIdentityFederation`) PRD: let a team accept OIDC tokens from its CI system or from another cluster as a ServiceAccount in its own namespaces, so pipelines stop carrying long-lived kubeconfigs and teams stop filing tickets to edit the API server's authentication config."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Pipeline deploys as a ServiceAccount without a stored secret (Priority: P1)

A namespace admin in a product team trusts the `main` branch of one GitHub repository to act as the team's `deployer` ServiceAccount. The namespace admin creates one federation object in their namespace. The CI pipeline requests a short-lived ID token from its CI system and presents it to the cluster as a bearer token. The cluster accepts it and the pipeline performs the deployment with exactly the permissions the `deployer` ServiceAccount already has. No kubeconfig secret is stored in the CI system, and the team does not ask the platform team to change the cluster's authentication config.

**Why this priority**: This is the core value of the feature (G1, G2, G3). Without it nothing else matters, and it is the smallest slice that removes long-lived CI credentials.

**Independent Test**: In a cluster with the feature enabled, create a `deployer` ServiceAccount with a RoleBinding in a test namespace, create a federation trusting a test issuer for one subject, and present a token signed by that issuer with the matching subject. The request succeeds and acts as the ServiceAccount. Present a token with a different subject and the request is rejected.

**Acceptance Scenarios**:

1. **Given** a federation in namespace `claims-api` that trusts GitHub with subject `repo:vantor/claims-api:ref:refs/heads/main` and references ServiceAccount `deployer`, **When** a pipeline presents a valid, unexpired ID token for that subject, **Then** the request is authenticated as `system:serviceaccount:claims-api:deployer` and is authorized by that ServiceAccount's existing RoleBindings.
2. **Given** the same federation, **When** a token with subject `repo:vantor/claims-api:ref:refs/heads/feature-x` is presented, **Then** the request is rejected with an authentication failure and no identity is established.
3. **Given** a federation that is created, **When** the namespace admin lists federations in the namespace, **Then** the federation is visible with its spec and status.

---

### User Story 2 - Team sees why its issuer is not working (Priority: P1)

A developer's workflow fails with `401`. The developer runs `kubectl describe workloadidentityfederation <name>` (or the short name `wif`) and sees, without access to API server logs, whether the cluster could reach the issuer, which URL it fetched, the HTTP status returned, and the first part of the response body or the connection/TLS error. This lets the team fix proxies, captive portals and wrong discovery URLs on its own.

**Why this priority**: Debuggability is the top support ask (G5) and failed issuer setup is the most common failure mode. Without it every issuer problem becomes a platform ticket, which defeats the feature.

**Independent Test**: Create a federation whose issuer URL returns a non-JSON page (for example a login redirect). Describe the federation. The `IssuerReady` condition is `False` and its message names the fetched URL, the HTTP status and the start of the response body.

**Acceptance Scenarios**:

1. **Given** a federation whose issuer discovery endpoint returns HTTP 302 to a login page, **When** the team describes the federation, **Then** `IssuerReady` is `False` and its message contains the URL fetched, the status code, and up to the first 1 KiB of the response body.
2. **Given** a federation whose issuer host cannot be reached, **When** the team describes it, **Then** `IssuerReady` is `False` and the message contains the dial or TLS error text.
3. **Given** a healthy issuer, **When** the team describes the federation, **Then** `IssuerReady` is `True` and the message identifies when the issuer keys were last refreshed.
4. **Given** a federation that has authenticated several tokens, **When** the team describes it, **Then** the last 20 distinct subjects that authenticated through it are listed with their last-seen times.

---

### User Story 3 - Central CI platform deploys into product namespaces without cluster rights (Priority: P2)

A CI platform team administers only its own `ci-system` namespace. It creates one federation there per GitHub organization and references the `deployer` ServiceAccount of each product team that has onboarded. A product team onboards by creating its `deployer` ServiceAccount, its RoleBinding, and an explicit consent annotation naming `ci-system` as allowed to reference that ServiceAccount. The CI platform team receives no RBAC in product namespaces.

**Why this priority**: Two design partners need this to scale to 100+ teams, but it depends on the core flow from User Story 1 and adds a consent check.

**Independent Test**: Create a federation in namespace `ci-system` that references `deployer` in namespace `team-a`. Without consent, creation or authentication through it is refused. After the product team adds consent, the federation authenticates as `team-a/deployer`. Remove consent and the access stops.

**Acceptance Scenarios**:

1. **Given** a federation in `ci-system` referencing `team-a/deployer` and no consent on that ServiceAccount, **When** the federation is created, **Then** its `ServiceAccountFound` condition is `False` with a message stating that the ServiceAccount does not allow federation from `ci-system`, and no token authenticates through it.
2. **Given** the consent annotation is added to `team-a/deployer` naming `ci-system`, **When** a valid token reaches the federation, **Then** the request is authenticated as `system:serviceaccount:team-a:deployer`.
3. **Given** the consent is removed, **When** the next request arrives, **Then** it is rejected, and the federation's `ServiceAccountFound` condition reflects the refusal.

---

### User Story 4 - Cluster-to-cluster deployment from a build cluster's ServiceAccount issuer (Priority: P2)

A build cluster's ServiceAccount token issuer is trusted by a runtime cluster. The runtime cluster's namespace admin creates a federation with the build cluster's issuer URL and no subject restriction, because the issuer is dedicated to that team. A Job running in the build cluster presents its projected ServiceAccount token, and it deploys into the runtime cluster. No token is copied between clusters.

**Why this priority**: Removes a cron-job token copy for one design partner. It reuses the core flow, so it is P2.

**Independent Test**: Configure a federation with a dedicated test issuer and no subject list. Present a token from that issuer with any subject and the required audience. The request is authenticated as the referenced ServiceAccount.

**Acceptance Scenarios**:

1. **Given** a federation with an issuer URL and an empty subject list, **When** tokens with any subject from that issuer are presented with a matching audience, **Then** each is authenticated as the referenced ServiceAccount.
2. **Given** the same federation, **When** a token from that issuer lacks the federation's audience, **Then** it is rejected.

---

### User Story 5 - Issuer groups map to Kubernetes groups (Priority: P2)

A team that already binds RoleBindings to `oidc:` groups from its internal issuer maps the groups claim of that issuer's pipeline tokens to Kubernetes groups in the federation. Pipeline requests then receive the same group-based permissions the team already uses, in addition to the ServiceAccount's own permissions.

**Why this priority**: It removes a second set of RBAC definitions for pipelines. It is valuable but not required for basic onboarding.

**Independent Test**: Create a federation with a `groups` claim mapping using a prefix. Present a token that carries groups. The request's groups include the mapped values alongside the ServiceAccount groups.

**Acceptance Scenarios**:

1. **Given** a federation with `claimMappings.groups` using claim `groups` and prefix `oidc:`, **When** a token with groups `["release-managers"]` is presented, **Then** the request carries the group `oidc:release-managers` in addition to `system:serviceaccounts`, `system:serviceaccounts:<namespace>` and `system:authenticated`.
2. **Given** a federation whose `claimMappings` try to set the username or UID, **When** it is created, **Then** it is rejected with a validation error naming the unsupported field.

---

### User Story 6 - Access is revoked quickly and safely across pipeline and cluster changes (Priority: P2)

A security owner or namespace admin deletes a federation after a suspected leak, or deletes the ServiceAccount it references. Within 60 seconds, every token that was accepted through that federation is refused. During a GitOps sync that prunes and recreates the ServiceAccount, in-flight pipelines keep working for a bounded grace window.

**Why this priority**: Revocation is a security requirement (G4) and the grace window is needed for real GitOps setups, but both are refinements of the core flow.

**Independent Test**: Authenticate through a federation, delete it, and confirm that a token that was accepted a moment earlier is refused within 60 seconds. Separately, delete the referenced ServiceAccount and confirm the grace behavior described below.

**Acceptance Scenarios**:

1. **Given** a federation that has authenticated tokens recently, **When** it is deleted, **Then** subsequent presentations of those tokens are refused within 60 seconds.
2. **Given** a federation whose referenced ServiceAccount is deleted, **When** the ServiceAccount is not recreated, **Then** after the grace window (see FR-022) tokens are refused and `ServiceAccountFound` is `False`.
3. **Given** a federation whose referenced ServiceAccount was deleted and recreated within the grace window, **When** a pipeline presents a valid token, **Then** the request succeeds and `ServiceAccountFound` returns to `True`.

---

### User Story 7 - Operator controls the feature and keeps existing trust (Priority: P3)

A cluster operator enables the feature gate on a cluster, sets the per-namespace limit and the verified-identity cache lifetime, and is confident that operator-configured authenticators (including the existing `AuthenticationConfiguration` entries for human SSO) behave exactly as before. A federation can never change how an operator-accepted token is handled.

**Why this priority**: Required for safe rollout but operators mostly interact with it once.

**Independent Test**: With the feature gate off, the resource is not served and federated tokens are rejected. With it on, a token accepted by an existing operator authenticator produces the same identity as before, with or without a federation present for the same issuer.

**Acceptance Scenarios**:

1. **Given** the feature gate is off, **When** a client lists federations, **Then** the server reports that the resource type is not found, and a federated-style token is rejected.
2. **Given** the feature gate is on and an operator authenticator accepts a token, **When** a federation with the same issuer also exists, **Then** the identity comes from the operator authenticator.
3. **Given** the per-namespace limit is reached, **When** another federation is created in that namespace, **Then** the request is rejected with a message stating the limit and how to change it.

---

### User Story 8 - Security reviews who authenticated as what (Priority: P3)

A security reviewer reads the audit log and can tell that a request was made by a federated token, which federation accepted it, and which issuer subject it came from, while the request is still recorded as the ServiceAccount.

**Why this priority**: Compliance requirement, satisfied by the identity design already, but must be verified.

**Independent Test**: Make one request with a federated token and one with a bound ServiceAccount token for the same ServiceAccount. Compare the audit events.

**Acceptance Scenarios**:

1. **Given** a federated request, **When** its audit event is read, **Then** the user is the ServiceAccount and the extra data includes the federation as `<namespace>/<name>` and the token's credential ID.
2. **Given** a create, update or delete of a federation, **When** the audit log is read, **Then** the write appears like any other object write.

---

### Edge Cases

- A token whose issuer matches several federations: the first federation (by creation time) whose checks all pass authenticates; if none pass, the request is rejected, and the failure reason from the first candidate is recorded in the server log, not returned in full to the caller.
- The issuer is unreachable at creation time: the federation is still stored, `IssuerReady` is `False`, and tokens are rejected until the issuer is fetched successfully. Creation is not blocked by issuer reachability.
- The issuer rotates signing keys: a token signed with a key the server has not seen triggers a single refresh of the keys; a token with a still-unknown key is rejected, and the refresh is rate-limited so an attacker cannot force unbounded fetches.
- The issuer serves discovery behind a redirect: redirects are followed; the final URL appears in the status message when it fails.
- An issuer returns a non-JSON or non-2xx response: `IssuerReady` is `False`, the message contains the status and the first 1 KiB of the body, and previously fetched keys remain in use until they expire from the refresh policy.
- A token is valid but its subject does not match `subjects`: rejected; the subject is not added to `recentSubjects`.
- A federation with an empty `subjects` list against a shared public issuer (GitHub or GitLab) accepts every workflow from that issuer: the create request succeeds but returns an admission warning stating that any subject from the issuer is accepted.
- A federation is updated while tokens are in use: cached identities for the federation are dropped, and the next presentation is re-verified against the new spec.
- The referenced ServiceAccount is in a namespace that does not allow federation from this namespace: creation is accepted, `ServiceAccountFound` is `False`, and no token authenticates through it.
- The token's `iss` matches no federation: the request is handled by the existing authenticators and, if none accepts it, rejected as today.
- A token is issued for an audience other than the default and the federation lists no audiences: rejected, because the default audience is the only one accepted when none are configured.
- The federation's referenced ServiceAccount is deleted and a different ServiceAccount with the same name is created later: the grace window applies only to the name; a new ServiceAccount's UID is used once it appears, and tokens are validated against it, not the old UID.
- Downgrade: after the feature gate is turned off, stored federation objects are ignored and federated tokens stop working; they are not deleted.

## Requirements *(mandatory)*

### Functional Requirements

**API and validation**

- **FR-001**: The system MUST provide a namespaced resource `WorkloadIdentityFederation` in the `authentication.k8s.io/v1alpha1` API group, with short name `wif`, served only when the `WorkloadIdentityFederation` feature gate is enabled.
- **FR-002**: A federation MUST specify an issuer with a required `https` URL, and MAY specify a discovery URL and a PEM certificate authority, with the same meaning as the matching fields of the existing `AuthenticationConfiguration` issuer.
- **FR-003**: Multiple federations MUST be allowed to share the same issuer URL.
- **FR-004**: A federation MAY specify audiences. When none are specified, the only accepted audience MUST be `kubernetes.io/workload-identity`. When audiences are specified, a token MUST include at least one of them.
- **FR-005**: A federation MAY specify subjects as exact values or as prefixes ending in `*`. When no subjects are specified, every subject from the issuer MUST be accepted.
- **FR-006**: A federation MUST reference one ServiceAccount by name, and MAY reference a ServiceAccount in another namespace. When no namespace is given, the federation's own namespace is used.
- **FR-007**: A federation MAY specify claim mappings for groups and extra values, with the same fields, prefix behavior and expression support as the equivalent mappings in the existing authentication configuration.
- **FR-008**: A federation MUST NOT allow claim mappings to set the username or UID; these always come from the ServiceAccount.
- **FR-009**: A federation MAY specify claim validation rules with the same meaning as in the existing authentication configuration.
- **FR-010**: Validation MUST reject: a non-`https` issuer URL; an empty subject entry; a `*` anywhere other than the last character of a subject; a ServiceAccount name that is not a DNS label; claim expressions that do not compile; and a namespace that already holds the maximum number of federations.
- **FR-011**: Validation errors MUST name the offending field and state the accepted form (for example: "spec.subjects[2]: '*' is allowed only as the last character").

**Authentication**

- **FR-012**: A bearer token MUST be considered for federation only if no operator-configured authenticator accepted it and its issuer matches at least one federation's issuer URL.
- **FR-013**: Candidate federations MUST be tried in order of creation time (oldest first). The first federation whose checks all pass MUST authenticate the request. If none pass, the request MUST be rejected.
- **FR-014**: Token checks MUST include: signature verification against the issuer's published keys; expiry, not-before and issued-at with 60 seconds of allowed clock skew; audience match (FR-004); subject match (FR-005); and claim validation rules (FR-009).
- **FR-015**: A successfully authenticated federated request MUST be identified exactly as a bound token for the referenced ServiceAccount is identified today: the username `system:serviceaccount:<sa-namespace>:<sa-name>`, the ServiceAccount's UID, and the groups `system:serviceaccounts`, `system:serviceaccounts:<sa-namespace>` and `system:authenticated`, plus any groups and extra values from claim mappings.
- **FR-016**: The identity of a federated request MUST carry extra values `authentication.k8s.io/federation` set to `<federation namespace>/<federation name>` and `authentication.kubernetes.io/credential-id` set to `JTI=<token ID>` when the token has an ID.
- **FR-017**: Operator-configured authenticators MUST run before federation and MUST take precedence. A federation MUST NOT change how a token accepted by an operator-configured authenticator is handled.
- **FR-018**: A federated token MUST NOT be accepted as a Kubernetes-issued ServiceAccount token, and a bound ServiceAccount token MUST NOT be accepted through a federation.
- **FR-019**: Federated tokens MUST be accepted by token review and by self-identity queries in the same way as other bearer tokens, and the self-identity result MUST include the federation extra value (FR-016).

**Cross-namespace consent**

- **FR-020**: A federation referencing a ServiceAccount in a different namespace MUST be authenticated only if that ServiceAccount carries an explicit consent annotation listing the federation's namespace. Without consent, the federation's `ServiceAccountFound` condition MUST be `False` with a message naming the missing consent, and no token MUST authenticate through it.
- **FR-021**: Consent MUST be granted by the owner of the referenced ServiceAccount's namespace. Creating a federation MUST NOT by itself grant any access to the target namespace, and no RBAC role in the target namespace MUST be required of the federation's author.

**Revocation and lifecycle**

- **FR-022**: When the referenced ServiceAccount is not found, the federation MUST keep authenticating as `system:serviceaccount:<ns>:<name>` for a grace window of 24 hours from the last time the ServiceAccount was seen, and MUST set `ServiceAccountFound` to `False` for that period. The grace window MUST be configurable per cluster, and setting it to zero MUST make deletion take effect immediately.
- **FR-023**: Deleting a federation MUST stop all tokens accepted through it within 60 seconds.
- **FR-024**: Deleting a referenced ServiceAccount MUST, after the grace window, stop all tokens accepted through the federation within 60 seconds of expiry of the window.
- **FR-025**: When a federation is updated or deleted, identities cached for it MUST be dropped; the next presentation of a token MUST be re-verified against the current spec.
- **FR-026**: A new ServiceAccount created under a previously referenced name MUST be validated by its own UID; identities bound to the old UID MUST NOT be accepted.

**Issuer discovery and status**

- **FR-027**: On create and update, the system MUST fetch the issuer's discovery document (from the discovery URL if set, otherwise from the issuer URL's well-known path), then the key set it names, and MUST refresh both at least every 10 minutes and whenever a token presents an unknown key identifier, subject to a rate limit.
- **FR-028**: Redirects during discovery and key fetches MUST be followed.
- **FR-029**: Issuer fetches MUST use the configured certificate authority when set, and the system roots otherwise. Hosts ending in `.svc` or `.svc.cluster.local` MUST be reached through the cluster-internal network path; other hosts MUST be reached through the API server's own network path.
- **FR-030**: Federations sharing an issuer definition (URL, discovery URL and certificate authority) MUST share one set of fetched keys and one refresh loop.
- **FR-031**: The `IssuerReady` condition MUST reflect the latest fetch: `True` when discovery and keys were fetched and parsed; `False` otherwise. When `False`, its message MUST contain the URL fetched, the HTTP status when one was received, and up to the first 1 KiB of the response body when it is not valid key data, or the connection or TLS error text when none was received.
- **FR-032**: Every federation using an issuer definition MUST receive the result of that issuer's fetch in its `IssuerReady` condition.
- **FR-033**: The `ServiceAccountFound` condition MUST reflect whether the referenced ServiceAccount exists, is consented to (FR-020), and is within the grace window (FR-022).
- **FR-034**: `status.recentSubjects` MUST list the last 20 distinct subjects that authenticated through the federation, each with its last-seen time. A subject that is refused MUST NOT be listed.
- **FR-035**: Creating a federation with no subjects against a shared public issuer MUST succeed and MUST return an admission warning that every workflow from that issuer is accepted.
- **FR-036**: `kubectl describe` for a federation MUST show the spec, all conditions and the recent subjects. `kubectl create workloadidentityfederation` MUST accept an issuer, a ServiceAccount, subjects and audiences as flags; `--issuer=github` and `--issuer=gitlab` MUST expand to the public issuer URLs.

**Performance and cache**

- **FR-037**: Verified identities MUST be cached by the key (federation identifier and generation, issuer, subject, audience, and a digest of the remaining payload), for a configurable lifetime defaulting to 15 minutes. The cache stores only the result of claim mapping and claim validation. A cache hit MUST NOT skip signature verification.
- **FR-038**: Signature, issuer, audience, expiry, not-before and issued-at checks MUST run on every request before a cached mapping is used. The cache key is built from the verified payload. A token whose cached identity exists MUST still be rejected if its own expiry has passed.

**Operator configuration and metrics**

- **FR-039**: The feature MUST be controlled by a feature gate `WorkloadIdentityFederation`, alpha and disabled by default.
- **FR-040**: The operator MUST be able to set the maximum number of federations per namespace (default 50), the verified-identity cache lifetime (default 15 minutes), and the ServiceAccount grace window (default 24 hours).
- **FR-041**: The system MUST expose counters for authentication results (success, cache hit, no match, invalid), issuer fetch results and durations, and the number of cache entries.
- **FR-042**: Creation, update and deletion of federations MUST be recorded in the audit log like other object writes.

**Permissions**

- **FR-043**: The default `admin` role MUST be able to create, update, patch and delete federations in its namespace. The default `admin`, `edit` and `view` roles MUST be able to read federations in their namespace.
- **FR-044**: No existing permission to create ServiceAccounts or RoleBindings MUST change.
- **FR-045**: The authentication path MUST NOT require any additional permission for the server itself beyond what the server's own reads of federations and ServiceAccounts need.

### Key Entities

- **Federation**: A namespaced trust statement. Holds an issuer reference, optional audiences and subjects, a ServiceAccount reference, optional claim mappings and validation rules, and status (conditions and recent subjects). Many federations can share one issuer.
- **Issuer definition**: The triple of issuer URL, discovery URL and certificate authority. Federations with the same definition share fetched keys and one refresh schedule.
- **ServiceAccount reference**: The name and namespace of the ServiceAccount that a federated request authenticates as. Cross-namespace references require the target ServiceAccount's consent.
- **Consent annotation**: An annotation on a ServiceAccount naming the namespaces that may reference it from a federation.
- **Verified identity**: The result of a successful federated verification, keyed by issuer, subject, audience and federation, and kept for the cache lifetime.
- **Recent subject**: A subject that authenticated through a federation, with its last-seen time, kept in the federation's status.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A namespace admin can take a pipeline from zero to deploying as a ServiceAccount with no cluster-operator involvement and no control-plane restart, in under 10 minutes.
- **SC-002**: With the feature enabled, zero pipelines in a migrated repository need a stored long-lived token to deploy, as shown by the absence of a kubeconfig secret in the CI system after migration.
- **SC-003**: At 1,000 federated requests per second against one API server, the added latency for federated authentication is no more than 2 ms at the 99th percentile.
- **SC-004**: Under a load shape where each pipeline step uses a new ID token for the same subject, at least 90% of federated requests that pass signature verification skip claim mapping and claim validation through the verified-identity cache.
- **SC-005**: After a federation is deleted, or its ServiceAccount is deleted and not recreated, 100% of tokens accepted through it are refused within 60 seconds of the deletion taking effect.
- **SC-006**: A team that gets a `401` from a federated request can identify the cause (issuer unreachable, non-JSON response, wrong discovery URL, subject mismatch, or audience mismatch) from `kubectl describe` alone, for every issuer failure type listed in FR-031, without access to API server logs.
- **SC-007**: For a federated request, the audit record names the ServiceAccount as the user and the federation in the extra values in 100% of sampled events.
- **SC-008**: An operator-authenticated token produces the same identity before and after the feature is enabled, in 100% of tested cases.
- **SC-009**: A cross-namespace federation without the target namespace's consent authenticates zero requests.

## Assumptions

The following decisions were made without a human reviewer, because the feature request was unattended. Each one is a candidate for review at the design-partner call on 2027-01-14.

- **Feature directory and numbering**: `specs/001-workload-identity-federation`. Sequential numbering was used because `.specify/init-options.json` sets `feature_numbering` to `sequential` and no feature directories existed. The short name is `workload-identity-federation`.
- **Git branch**: No `before_specify` hook is registered (no `.specify/extensions.yml`), so no git branch was created by this step. The repository is on a detached `HEAD`.
- **Naming (PRD open question 4)**: Keep `WorkloadIdentityFederation`, as the PRD specifies and the `kubectl` and short-name flow depends on it. `ServiceAccountFederation` was rejected because the object is a trust statement about an issuer, not about a ServiceAccount.
- **kubectl subject construction (PRD open question 1)**: Not in alpha. `kubectl create` accepts `--subject` verbatim. Repository, branch and environment flags can be added in beta once the `sub` formats for each CI system are validated.
- **Recent subjects storage (PRD open question 2)**: Kept in `status` for alpha. Updates are coalesced so a federation is written at most once per minute for recent-subject changes; a status subresource is the fallback if write churn shows up in the Stellwerk-scale test. This is revisited in planning.
- **Pause field (PRD open question 3)**: Not added in alpha. Incident response uses deletion, or removing the subject list, or removing the ServiceAccount consent. A `spec.paused` field is reconsidered for beta.
- **Conflict: revocation vs. GitOps grace**: PRD goal G4 requires access to end within 60 seconds of deleting the ServiceAccount, while PRD §11 keeps a deleted ServiceAccount's federation working for up to 24 hours. This spec keeps the 24-hour grace as the default because the design partners need it for Argo CD and Flux prune cycles (FR-022), makes it configurable to zero for teams that prefer strict revocation, and scopes the 60-second guarantee (FR-024) to after the window. The PRD owner must confirm this before the KEP.
- **Conflict: cross-namespace consent**: The PRD says a central CI platform team can reference product namespaces' ServiceAccounts without any grant from those namespaces, but PRD §3 and §9 also say the CI platform team should not be given more than it needs. This spec requires an explicit consent annotation on the referenced ServiceAccount (FR-020, FR-021), so a `ci-system` admin cannot point a federation at a ServiceAccount in another team's namespace, including one bound to powerful roles. This adds one step to onboarding (the product team adds an annotation), which is recorded as a cost.
- **Public issuers with empty subjects**: The PRD allows an empty subject list for any issuer. For shared public issuers such as GitHub and GitLab, an empty list accepts workflows from any repository on that host. The spec keeps this allowed (the PRD's build-cluster use case needs it for dedicated issuers) but adds an admission warning (FR-035) so the choice is visible.
- **Default audience**: `kubernetes.io/workload-identity` only when none is configured, as the PRD specifies. The audience is not cluster-specific, so one workflow step works against every cluster.
- **Cache key**: Subject-keyed verified-identity cache with a 15-minute default, as the PRD specifies (FR-037, FR-038). The cache is not shared across federations because the federation identifier is part of the key.
- **Clock skew**: 60 seconds, as the PRD specifies.
- **Issuer refresh limits**: Ten-minute refresh and a rate limit on unknown-key refreshes. The exact rate is decided in planning.
- **Permissions**: `admin` gets write access to federations in its namespace; `admin`, `edit` and `view` get read access. This matches the PRD's "like RoleBindings" rule, and no new cluster-wide role is introduced.
- **Downgrade**: Stored federation objects are ignored and not deleted, so re-enabling the gate restores them.
- **Users and environment**: Design partners are operators of clusters that run CI from GitHub, GitLab or another cluster's ServiceAccount issuer. Human SSO is out of scope and continues to use the existing authentication configuration.
- **Out of scope**: token exchange for Kubernetes-issued tokens, a graphical interface, and human single sign-on.
- **Dependencies**: The existing structured authentication configuration (issuer, claim mapping and validation semantics), the existing ServiceAccount identity model, and the existing protection against repeated key-set refreshes for OIDC token verification.
