# Feature Specification: Namespaced Workload Identity Federation

**Feature Branch**: `001-workload-identity-federation` (spec directory; no git branch was created)

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Namespaced Workload Identity Federation (`WorkloadIdentityFederation`): let a team accept OIDC tokens from its CI system or from another cluster as a ServiceAccount in its own namespaces, so pipelines stop carrying long-lived kubeconfigs and teams stop filing tickets to edit the API server's authentication config. Alpha in v1.39 behind the `WorkloadIdentityFederation` feature gate (off by default)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A team trusts its own CI pipeline (Priority: P1)

A namespace admin creates a `WorkloadIdentityFederation` in the team's namespace that names an external token issuer (for example GitHub Actions), the token subjects that are trusted (for example one repository's `main` branch) and a ServiceAccount in the same namespace. From then on, a pipeline run that presents the short-lived ID token its CI system issued is authenticated as that ServiceAccount. The team deletes the long-lived kubeconfig from its CI secrets. No platform ticket and no control-plane restart is involved.

**Why this priority**: This is the reason the feature exists (PRD goals G1, G2, G3). Everything else builds on it.

**Independent Test**: With the feature enabled, a user holding only the namespace `admin` role creates a federation for a test issuer and a ServiceAccount in the same namespace; a request carrying a valid token from that issuer is authenticated as the ServiceAccount, and requests with any other token are not.

**Acceptance Scenarios**:

1. **Given** a federation in `claims-api` trusting issuer `https://token.actions.githubusercontent.com`, subject `repo:vantor/claims-api:ref:refs/heads/main` and ServiceAccount `deployer`, **When** a workflow on that branch sends its ID token (requested for the federation's audience) as a bearer token, **Then** the request is authenticated as `system:serviceaccount:claims-api:deployer` with the ServiceAccount's UID and standard ServiceAccount groups, and is authorized by the ServiceAccount's existing RBAC.
2. **Given** the same federation, **When** a workflow from a different repository or branch sends its ID token, **Then** the request is rejected with `401`.
3. **Given** the same federation, **When** a token is presented that has the trusted issuer, subject and audience values but an invalid signature, is expired, or is not yet valid, **Then** the request is rejected with `401`, regardless of whether a valid token for the same subject was accepted moments earlier.
4. **Given** a user with only the `edit` or `view` role in the namespace, **When** they try to create, change or delete a federation, **Then** the request is forbidden; they can still read it.
5. **Given** the feature gate is off, **When** anyone tries to use the resource or present an external token, **Then** the resource is not served and the token is not accepted.
6. **Given** `kubectl create workloadidentityfederation github-main --issuer=github --service-account=deployer --subject=repo:vantor/claims-api:ref:refs/heads/main`, **When** it runs, **Then** it creates the same object as the manifest; without `--subject` the command fails with a message naming the missing flag.

---

### User Story 2 - Access ends quickly when trust is withdrawn (Priority: P1)

A namespace admin responding to an incident deletes the federation, narrows its subjects, or deletes the ServiceAccount. Within a minute, no federated token can authenticate through it any more, including tokens that were accepted seconds before.

**Why this priority**: A credential mechanism without dependable revocation cannot ship, even as alpha (PRD goal G4).

**Independent Test**: Authenticate successfully with a federated token, then delete the federation (or the ServiceAccount, or remove the subject); the same still-unexpired token is rejected within 60 seconds.

**Acceptance Scenarios**:

1. **Given** a token that authenticated successfully, **When** the federation is deleted, **Then** that token and every other token for the federation is rejected within 60 seconds.
2. **Given** a token that authenticated successfully, **When** the referenced ServiceAccount is deleted, **Then** federated tokens are rejected within 60 seconds and the federation reports `ServiceAccountFound=False`; there is no grace period.
3. **Given** a ServiceAccount that was deleted and later recreated with the same name, **When** a federated token is presented, **Then** it authenticates with the new ServiceAccount's UID (and, for a cross-namespace reference, only after the new ServiceAccount's owners have consented again — see User Story 4).
4. **Given** a federation whose `subjects` list is edited to remove a subject, **When** a token for the removed subject is presented more than 60 seconds later, **Then** it is rejected.

---

### User Story 3 - A developer finds out why the pipeline gets 401 (Priority: P2)

A developer whose workflow gets `401` runs `kubectl describe workloadidentityfederation <name>` and sees whether the API server could reach the issuer, which URL it fetched, what kind of answer it got, whether the ServiceAccount exists, which audiences the federation accepts and which subjects authenticated recently. They can tell a wrong subject from a wrong audience from an unreachable issuer without API server logs.

**Why this priority**: Top debugging ask from design partners (PRD goal G5). The feature is usable without it, but adoption will stall.

**Independent Test**: Point a federation at an issuer that returns an HTML login page, a 404, or an untrusted certificate; the federation's `IssuerReady` condition explains the failure in terms a developer can act on.

**Acceptance Scenarios**:

1. **Given** a federation whose discovery endpoint returns a non-2xx status, **When** the developer describes the federation, **Then** `IssuerReady` is `False` and its message gives the URL fetched, the HTTP status, and the response content type and size.
2. **Given** a discovery endpoint that answers with a redirect (for example to an SSO login page), **When** the developer describes the federation, **Then** the message names the redirect target and says whether it was followed or refused and why.
3. **Given** an issuer that fails TLS verification or cannot be reached, **When** the developer describes the federation, **Then** the message states the category of failure (name resolution, connection, TLS verification, timeout, destination not permitted).
4. **Given** a healthy federation that has accepted tokens, **When** the developer describes it, **Then** up to 20 most recently seen distinct subjects are listed with last-seen times, and only subjects of tokens that passed every check appear.
5. **Given** a federated caller, **When** it runs `kubectl auth whoami`, **Then** the output shows the ServiceAccount identity and the federation (`<namespace>/<name>`) it came through.
6. **Given** any issuer response, **When** the status is written, **Then** it never contains the response body or response headers.

---

### User Story 4 - A central CI platform team federates on behalf of product teams (Priority: P2)

The CI platform team, which is `admin` only in `ci-system`, owns one federation per GitHub organization. A product team onboards by creating its `deployer` ServiceAccount, its RoleBinding, and by declaring on that ServiceAccount that the named `ci-system` federation may authenticate as it. Only then do pipeline runs through the central federation authenticate as that team's `deployer`.

**Why this priority**: Two design partners need it, but it crosses a namespace boundary and so depends on the consent rule being in place.

**Independent Test**: A federation in namespace A references a ServiceAccount in namespace B. Tokens are rejected until an authorized user in B records consent on the ServiceAccount, accepted afterwards, and rejected again within 60 seconds of consent being withdrawn.

**Acceptance Scenarios**:

1. **Given** a federation in `ci-system` referencing `payments/deployer`, and `payments/deployer` naming that federation as permitted, **When** a matching token is presented, **Then** it authenticates as `system:serviceaccount:payments:deployer`.
2. **Given** the same federation but no consent on the ServiceAccount, **When** a matching token is presented, **Then** it is rejected and the federation's status says the ServiceAccount has not permitted this federation.
3. **Given** a namespace admin in any namespace, **When** they create a federation referencing a ServiceAccount in `kube-system` or in any other namespace that has not consented, **Then** no token ever authenticates as that ServiceAccount through it.
4. **Given** consent is removed from the ServiceAccount, **When** a token is presented more than 60 seconds later, **Then** it is rejected.

---

### User Story 5 - A cluster operator turns the feature on and bounds it (Priority: P2)

A cluster operator enables the feature gate, sets the cluster's federation audience, the per-namespace federation limit, the maximum accepted token lifetime, and which non-public networks or hosts (if any) the API server may contact as issuers. Operator-configured authenticators keep working exactly as before and keep precedence.

**Why this priority**: The feature is off by default and unusable until an operator makes these choices; they also bound what namespace admins can make the control plane do.

**Independent Test**: Enable the feature with defaults; verify an existing operator-configured authenticator's behaviour is unchanged, a 51st federation in a namespace is refused, and a federation naming a loopback, link-local or unlisted private address never causes an outbound request.

**Acceptance Scenarios**:

1. **Given** a token that an operator-configured authenticator accepts, **When** a federation also matches it, **Then** the operator authenticator's result is used.
2. **Given** a namespace with the maximum number of federations, **When** another is created, **Then** creation is refused with a message stating the limit.
3. **Given** a federation whose issuer URL equals the cluster's own ServiceAccount issuer or an issuer configured by the operator, **When** it is created, **Then** it is refused.
4. **Given** default settings, **When** a federation names an issuer, discovery URL, key-set URL or redirect target that resolves to a loopback, link-local, or other non-public address not allowed by the operator, **Then** the API server does not contact it and `IssuerReady` reports "destination not permitted".
5. **Given** the feature is turned off or the cluster is downgraded, **When** a federated token is presented, **Then** it is rejected; stored federations are ignored.

---

### User Story 6 - A build cluster deploys into a runtime cluster (Priority: P3)

A runtime-cluster team trusts the ServiceAccount issuer of the company's build cluster, so a Job there can deploy into the runtime cluster with its own projected token instead of a copied one. Because the issuer is dedicated, the team may explicitly trust all of its subjects.

**Why this priority**: Same mechanism as Story 1 with an internal issuer; needs the operator's issuer-destination allowance from Story 5.

**Independent Test**: With the build cluster's issuer host allowed by the operator, a federation with `subjects: ["*"]` accepts a token for any ServiceAccount of the build cluster requested for the federation's audience, and rejects one requested for another audience.

**Acceptance Scenarios**:

1. **Given** the operator has allowed the build cluster's issuer host and a federation trusts it with subjects `["*"]`, **When** a build Job presents a token minted for the federation's audience, **Then** it authenticates as the referenced ServiceAccount.
2. **Given** a federation with an empty `subjects` list, **When** it is created, **Then** it is refused with a message explaining that `"*"` must be written explicitly to trust every subject.
3. **Given** a federation whose issuer is one of the well-known public multi-tenant CI issuers, **When** it lists the bare `"*"` subject, **Then** it is refused.

---

### User Story 7 - A team maps token groups to Kubernetes groups (Priority: P3)

A team maps group claims from its issuer's tokens into Kubernetes groups, so pipeline runs can be granted permissions by group. Mapped groups always carry a system-assigned prefix that identifies the federation's namespace; the team binds roles to those names.

**Why this priority**: Useful for one design partner; not needed for the core flow, and only safe in the restricted form described here.

**Independent Test**: A federation with a groups mapping yields groups that all start with the system-assigned namespace prefix; no configuration makes a federated caller a member of `system:masters`, `system:nodes`, an operator-managed SSO group, or another namespace's federation groups.

**Acceptance Scenarios**:

1. **Given** a federation in `media-encode` mapping the `groups` claim, **When** a token with group `release-managers` is accepted, **Then** the caller's groups include the namespace-scoped form of `release-managers` and the standard ServiceAccount groups, and nothing else.
2. **Given** a groups mapping or expression that yields `system:masters` or any other name, **When** a token is accepted, **Then** the resulting group still carries the system-assigned prefix and matches no pre-existing binding for the bare name.
3. **Given** an `extra` mapping that tries to set a key the system sets itself, **When** the federation is created, **Then** it is refused.

---

### User Story 8 - Security reviews who authenticated as what (Priority: P3)

A security reviewer reading the audit log can tell federated requests from in-cluster ones, and trace each to the federation and the external token that was used.

**Independent Test**: A federated request's audit event carries the ServiceAccount user, the federation `<namespace>/<name>` and the token's credential ID.

**Acceptance Scenarios**:

1. **Given** a federated request, **When** its audit event is read, **Then** the user is the ServiceAccount and `extra` contains `authentication.k8s.io/federation` and, when the token has a `jti`, `authentication.kubernetes.io/credential-id`.
2. **Given** two requests in the same pipeline run that used different tokens, **When** their audit events are compared, **Then** each carries its own token's credential ID.

---

### Edge Cases

- **Forged token with trusted claim values**: a token whose `iss`, `sub` and `aud` equal those of a recently accepted token but which is unsigned, signed by another key, or expired is rejected. Claim values read before verification are used only to choose which federations to try.
- **Same issuer URL, different keys**: two federations name the same issuer URL but different `discoveryURL` or `certificateAuthority`. Each federation's tokens are verified only against keys obtained through that federation's own issuer settings; keys never cross over.
- **Another namespace trusts the same subject**: namespace B creates a federation for the same issuer and the subject of namespace A's repository. Because accepted audiences are namespace-scoped, a token requested for A's audience never matches B's federation, so B can neither capture nor block A's pipeline.
- **Token replay to another cluster**: a token requested for one cluster's audience is rejected by every other cluster.
- **Several federations in one namespace match**: they are tried in creation order (ties broken by name) and the first whose checks all pass is used.
- **Over-broad prefix**: `repo:vantor/claims-api*` also matches `repo:vantor/claims-api-fork:...`. Creation succeeds but returns a warning when a prefix does not end at a delimiter (`:` or `/`) before the `*`.
- **Issuer flaps**: a refresh failure keeps the last good keys until they are older than a bounded age (assumed 1 hour), then tokens are rejected and `IssuerReady` is `False`.
- **Unknown key ID floods**: unauthenticated callers sending tokens with made-up key IDs cannot make the API server fetch from an issuer more often than a fixed rate; rejected tokens never cause status writes.
- **Token without `jti`**: accepted; the credential-ID extra is omitted. An over-long `jti` is truncated to a bounded length.
- **Token without `exp` or `iat`, or with a lifetime above the operator's limit**: rejected.
- **Federation's issuer later becomes operator-configured** (authentication config reload): the federation stops authenticating and reports why in `IssuerReady`.
- **Namespace deletion**: federations in it stop authenticating as soon as they are deleted; consent recorded on ServiceAccounts in a deleted namespace disappears with them.
- **Busy federation**: recent-subject updates are coalesced so that a busy federation produces at most a small, fixed number of status writes per minute.
- **Many API servers**: each API server fetches issuers independently; status reflects the most recent report and identifies conflicting reports rather than flapping silently.

## Requirements *(mandatory)*

### Functional Requirements

**Resource**

- **FR-001**: The system MUST offer a namespaced resource `WorkloadIdentityFederation` (short name `wif`) in `authentication.k8s.io/v1alpha1`, served only when the `WorkloadIdentityFederation` feature gate is on (alpha, off by default).
- **FR-002**: A federation MUST name an issuer with `url` (required, `https`, no credentials in the URL), optional `discoveryURL` and optional `certificateAuthority` (PEM), with the same meaning and validation as the issuer settings of the API server's structured authentication configuration. Issuer URLs need not be unique across federations.
- **FR-003**: A federation's issuer URL MUST NOT equal any of the cluster's own ServiceAccount issuers or any issuer in the operator's authentication configuration; such a federation is refused at creation and, if the overlap arises later, stops authenticating.
- **FR-004**: Every audience a federation accepts MUST be specific to both the cluster and the federation's namespace. The default accepted audience is `<cluster federation audience>/<federation namespace>`; `spec.audiences` MAY add further values, each of which MUST start with that default followed by `/`. There is no cluster-independent audience. The effective audiences MUST be visible in the federation's status.
- **FR-005**: `spec.subjects` MUST contain at least one entry. Each entry is an exact `sub` value or a prefix ending in `*`; `*` may appear only as the last character. A bare `"*"` (every subject) MUST be written explicitly and MUST be refused when the issuer is a well-known public multi-tenant issuer (at minimum the ones the `kubectl create` shortcuts expand to).
- **FR-006**: `spec.serviceAccountRef` MUST have `name` (a DNS label) and MAY have `namespace` (defaults to the federation's namespace).
- **FR-007**: A federation that references a ServiceAccount in another namespace MUST NOT authenticate anyone as that ServiceAccount unless the ServiceAccount itself names the federation (`<namespace>/<name>`) as permitted. Recording or removing this consent requires only the ability to modify the ServiceAccount. Same-namespace references need no consent.
- **FR-008**: `spec.claimMappings` MAY define `groups` and `extra` with the same fields, expression support and validation as the structured authentication configuration. Username and UID are not configurable.
- **FR-009**: Every group produced by a federation's group mapping MUST carry a system-assigned, non-configurable prefix identifying the federation's namespace. A federation MUST NOT be able to yield a `system:`-prefixed group or any other unprefixed group name.
- **FR-010**: `extra` mappings MUST NOT set keys the system sets itself (FR-016) or keys in Kubernetes-reserved domains; on conflict the system's value wins.
- **FR-011**: `spec.claimValidationRules` MAY be set, with the same meaning and validation as in the structured authentication configuration.
- **FR-012**: The number of federations per namespace MUST be limited (operator-configurable, default 50), and the sizes of `subjects`, `audiences`, mappings, rules and `certificateAuthority` MUST be bounded. Refusals MUST state the limit.

**Authentication**

- **FR-013**: A bearer token is considered for federation only when no other configured authenticator accepted it, its issuer equals a federation's issuer URL, and its audience contains one of that federation's effective audiences. Matching federations are tried in creation order (ties by name) and the first whose checks all pass is used.
- **FR-014**: Before a federated token is accepted, that token itself MUST pass all of: signature valid under keys obtained through the matched federation's own issuer settings; `exp`, `nbf` and `iat` valid with at most 60 seconds of skew; `exp` and `iat` present and total lifetime within the operator's maximum (default 1 hour); audience match (FR-004); subject match (FR-005); all claim validation rules. Unverified claim values MUST be used only to select candidate federations, never to grant or reuse an identity.
- **FR-015**: A previous successful verification MAY be reused only for the byte-identical token and the same federation, never past that token's expiry, and never in a way that delays the effects in FR-018 beyond 60 seconds.
- **FR-016**: The resulting identity MUST be the referenced ServiceAccount: username `system:serviceaccount:<sa-namespace>:<sa-name>`, the ServiceAccount's current UID, groups `system:serviceaccounts`, `system:serviceaccounts:<sa-namespace>` and `system:authenticated`, plus mapped groups (FR-009) and mapped extra (FR-010). Extra MUST also carry `authentication.k8s.io/federation` = `<federation namespace>/<federation name>` and, when the token has a `jti`, `authentication.kubernetes.io/credential-id` = `JTI=<jti>` for the token actually presented.
- **FR-017**: A federated token MUST be rejected when the referenced ServiceAccount does not exist at the time of the request. There is no grace period.
- **FR-018**: Deleting a federation, changing its spec, deleting the referenced ServiceAccount, or withdrawing cross-namespace consent MUST take effect for all tokens within 60 seconds.
- **FR-019**: Tokens accepted by operator-configured authenticators MUST be handled exactly as before; federations never change that outcome. Federated tokens are never accepted as Kubernetes-issued ServiceAccount tokens.
- **FR-020**: Token review and self-subject review MUST report the same identity for a federated token as direct authentication does.

**Issuer contact**

- **FR-021**: The API server MUST obtain each issuer's discovery document and signing keys on federation create/update, refresh them periodically (assumed every 10 minutes) and on an unknown key ID, with unknown-key refreshes rate-limited per issuer. The discovery document's issuer MUST equal the federation's issuer URL.
- **FR-022**: Every outbound request made for a federation — issuer URL, `discoveryURL`, the key-set URL named by the discovery document, and every redirect hop — MUST use `https` and MUST be refused when the destination resolves to a loopback, link-local (including cloud instance-metadata), unspecified or multicast address, or the API server's own endpoints. Other non-public destinations (private networks, in-cluster Services) MUST be refused unless the operator has allowed the host or network. The address checked MUST be the address connected to.
- **FR-023**: Redirects MUST be limited to a small fixed number of hops, each subject to FR-022. Requests MUST carry no API server credentials and MUST have bounded time and response size.
- **FR-024**: Issuer state (keys, fetch schedule) is shared only among federations with identical `url`, `discoveryURL` and `certificateAuthority`; a federation MUST NOT be able to influence the keys used to verify another federation's tokens unless all three are identical.

**Status and tooling**

- **FR-025**: `status.conditions` MUST include `IssuerReady` and `ServiceAccountFound`. `ServiceAccountFound` is `False` when the ServiceAccount is missing or, for a cross-namespace reference, has not permitted the federation, with a reason distinguishing the two.
- **FR-026**: When `IssuerReady` is `False`, its message MUST give the URL fetched, and either the HTTP status with response content type and size, the redirect target and why it was not followed, or the failure category (name resolution, connection, TLS verification, timeout, destination not permitted, invalid document). It MUST NOT include response bodies or headers.
- **FR-027**: `status.recentSubjects` MUST list at most the 20 most recently seen distinct subjects of tokens that passed all checks, with last-seen time; updates MUST be coalesced to a bounded write rate.
- **FR-028**: Federation status MUST be writable only by the API server itself; the built-in namespace roles grant no write access to it.
- **FR-029**: `kubectl describe wif` MUST show spec, effective audiences, conditions and recent subjects. `kubectl auth whoami` MUST show the federation in `extra`.
- **FR-030**: `kubectl create workloadidentityfederation NAME --issuer=... --service-account=... --subject=... [--audience=...]` MUST create a federation; `--issuer=github` and `--issuer=gitlab` expand to the public issuer URLs; `--subject` is required.

**Permissions, operation, observability**

- **FR-031**: Built-in roles: `admin` gets create/update/patch/delete and read on federations; `edit` and `view` get read only. No other built-in permissions change.
- **FR-032**: Operators MUST be able to set: the cluster federation audience (required for federated authentication to be active; no default), the per-namespace limit (default 50), the maximum accepted token lifetime (default 1 hour), and the allowed non-public issuer hosts/networks (default none).
- **FR-033**: When the feature is off or the cluster is downgraded, stored federations are ignored and federated tokens are rejected.
- **FR-034**: The system MUST expose counts of federated authentication attempts by result (success, reused, no match, invalid), issuer fetch counts and durations by result, and the number of reused-verification entries held. Metric labels MUST NOT contain tenant-supplied values.
- **FR-035**: Audit events of federated requests MUST carry the ServiceAccount user and the extra from FR-016. Federation writes are audited like any other object.

### Key Entities

- **WorkloadIdentityFederation**: a namespaced statement of trust: "tokens from this issuer, with these subjects, for this namespace's audience, act as this ServiceAccount". Holds issuer settings, subjects, optional extra audiences, ServiceAccount reference, optional group/extra mappings and validation rules, plus status.
- **Issuer**: an external OIDC token issuer identified by URL, with optional discovery URL and trust anchor. Its discovery document and signing keys are fetched by the API server.
- **ServiceAccount (existing)**: the identity a federated caller becomes. For cross-namespace use it carries the list of federations permitted to authenticate as it.
- **Federation status**: `IssuerReady` and `ServiceAccountFound` conditions, effective audiences, and up to 20 recent subjects with last-seen times.
- **Cluster federation settings**: operator-owned values — cluster federation audience, per-namespace limit, maximum token lifetime, allowed non-public issuer destinations.
- **Federated identity**: the user information produced for a request: ServiceAccount name, UID and groups, namespace-prefixed mapped groups, mapped extra, federation reference and credential ID.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A namespace admin with no cluster-wide rights can go from nothing to a pipeline authenticating with its CI-issued token in under 10 minutes, with zero platform tickets and zero control-plane restarts.
- **SC-002**: After adopting the feature, a team's CI configuration contains no stored cluster credential; every credential a pipeline presents expires within the operator's lifetime limit (default 1 hour).
- **SC-003**: 100% of federated requests are attributed in the audit log to an existing ServiceAccount, a named federation and (where the token has one) a token ID.
- **SC-004**: After a federation or ServiceAccount is deleted, subjects are narrowed, or cross-namespace consent is withdrawn, 100% of affected tokens are rejected within 60 seconds.
- **SC-005**: In testing, 0 tokens that fail signature, time, audience, subject or rule checks are accepted, including tokens that copy the claims of a just-accepted token.
- **SC-006**: In testing, no federation configuration gives a namespace admin an identity, group or permission they could not already obtain in their own namespace, absent explicit consent from another ServiceAccount's owners.
- **SC-007**: In testing, no federation configuration causes the control plane to contact a destination outside the public internet plus the operator's allowances, and no issuer response content appears in any object readable by tenants.
- **SC-008**: For the common issuer failures (unreachable, wrong URL, untrusted certificate, login-page redirect, non-JSON response), a developer with read access to the namespace can identify the cause from the federation's status alone in at least 90% of cases.
- **SC-009**: Federated authentication adds no more than 2 ms at the 99th percentile to request latency at 1,000 federated requests per second per API server, with every token fully verified.
- **SC-010**: Enabling the feature changes the outcome of 0 requests that were authenticated before it was enabled.

## Assumptions

### Decisions that depart from the PRD

The PRD was followed except where doing so would let a namespace admin gain access beyond their namespace, let an unauthenticated caller gain access, or contradict the PRD's own goals. Nobody was available to confirm these; each should be reviewed by SIG Auth before planning is finalised.

- **Every token is verified; no subject-keyed identity cache (PRD §7.3, §11 `--workload-identity-federation-cache-ttl`)**. The PRD looks up a cache by `(iss, sub, aud, federation UID)` read from the *unverified* token and returns the cached user on a hit. Those values are predictable (a GitHub `sub` is the repository and ref), so anyone could authenticate with a self-made unsigned token for 15 minutes after any real run, expired tokens would keep working, and audit credential IDs and claim-derived groups would be those of a different token. Resolved as FR-014/FR-015: reuse only for the identical token. The 15-minute cache flag is not carried over. G6 (SC-009) stays, to be met by making verification cheap, not by skipping it; if it cannot be met at alpha, the latency target yields, not verification.
- **No 24-hour grace for a missing ServiceAccount (PRD §11 "GitOps re-sync grace")**. It contradicts G3 ("an existing ServiceAccount") and G4 (deleting the ServiceAccount ends access within 60 seconds), and would let a deleted identity — still matched by name in RoleBindings — keep acting for a day. Resolved as FR-017. Pipelines that hit a prune/recreate window get `401` and retry; `ServiceAccountFound=False` explains why.
- **Cross-namespace references need the ServiceAccount owner's consent (PRD FR5, persona "CI platform team")**. As written, any namespace admin could point a federation at any ServiceAccount in any namespace, including `kube-system`, and become it. Resolved as FR-007. This adds one onboarding step for product teams beyond "create a ServiceAccount and RoleBinding": naming the central federation on the ServiceAccount.
- **Audiences are cluster- and namespace-scoped; no cluster-independent default (PRD FR3, story 6)**. A shared well-known audience makes a token sent to one cluster replayable against every other cluster trusting the same subject, and lets one namespace's federation capture or block tokens meant for another's (first-created wins). Resolved as FR-004. Story 6 is still met if the `federated-kubeconfig` action derives the audience from its `server` input and target namespace; operators are advised to set the cluster federation audience to the cluster's external API URL for that reason. The action is outside this repository.
- **`subjects` is required; "any subject" is an explicit `"*"` and is refused for public multi-tenant issuers (PRD FR4, §5 `kubectl create` with optional `--subject`)**. An omitted list on a GitHub federation would trust every GitHub Actions workflow in the world. Resolved as FR-005 and FR-030. Story 3 writes `subjects: ["*"]`.
- **Mapped groups are namespace-prefixed (PRD FR6, story 4)**. Free group mapping lets a namespace admin — who controls the mapping and may control the issuer — assert membership of `system:masters` or any group with cluster-wide bindings, which contradicts G3 and §9 ("decided entirely by the ServiceAccount's existing RBAC"). Resolved as FR-009. Story 4 is met only in part: existing `oidc:` RoleBindings do not apply automatically; teams add bindings for the namespace-prefixed group names. If unprefixed groups are wanted later, that needs an operator-granted allowance, which is out of scope for alpha.
- **Issuer fetches are destination-restricted and status never echoes response bodies (PRD FR11, §7.2)**. Tenant-chosen URLs fetched from the control plane with redirects followed, automatic use of the cluster network for `.svc` hosts, and 1 KiB of the response copied into a status readable by `view` would turn the API server into a tool for reading internal and metadata endpoints. Resolved as FR-022, FR-023 and FR-026. Consequences: internal issuers (story 3, self-managed GitLab, in-cluster Dex/Keycloak) need a one-time operator allowance per host or network; an issuer whose discovery sits behind an SSO login redirect is reported as such rather than followed into the login page; G5 is met with URL, status, content type, size and failure category instead of a body excerpt.
- **Issuer overlap with cluster or operator issuers is refused (FR-003)**, mirroring the existing rule for operator-configured issuers, so a token the operator's authenticator rejected cannot be re-admitted through a federation.
- **Maximum token lifetime (FR-014, FR-032)** is an addition that makes G2 ("no long-lived secrets") enforceable when the issuer is under a team's control. Default 1 hour is an assumption.

### PRD open questions

- `kubectl create wif --repo/--branch` helpers: not in alpha; `--subject` is required and explicit.
- `status.recentSubjects` stays in status for alpha, with coalesced, rate-bounded writes (FR-027); moving it to a separate subresource is revisited for beta with scale data.
- No `spec.paused` in alpha; deleting the federation (effective within 60 seconds) is the incident-response action.
- The name `WorkloadIdentityFederation` is kept.

### Other assumptions

- The exact form of the namespace group prefix, of the consent marker on the ServiceAccount, and of the operator settings' names is left to planning; the behaviour above is fixed.
- Stale-key tolerance (1 hour), refresh interval (10 minutes), redirect hop limit and status write rate are defaults to be confirmed in planning.
- The "well-known public multi-tenant issuers" list is at minimum GitHub Actions and GitLab.com; it is a guard against the most likely mistake, not a complete defence, and is documented as such.
- Prefix subjects remain a sharp edge; the creation-time warning for prefixes that do not end at a delimiter is advisory only.
- Mapped `extra` values are tenant-asserted. Authorizers and admission plugins that consume `extra` can recognise federated callers by the `authentication.k8s.io/federation` key and should not treat other extra keys from such callers as operator-vouched.
- Namespace admins can already mint tokens for ServiceAccounts in their own namespace, so same-namespace federation grants them no new authority.
- Human SSO, a token-exchange endpoint, a UI, and replacement of operator-configured authenticators are out of scope. The `federated-kubeconfig` GitHub action is delivered separately.
- Dates, milestones and design-partner details in the PRD are programme information and are not requirements of this specification.
