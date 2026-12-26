# Feature Specification: Namespaced Workload Identity Federation

**Feature Branch**: `001-workload-identity-federation`

**Created**: 2026-12-26

**Status**: Draft

**Input**: PRD "Namespaced Workload Identity Federation (`WorkloadIdentityFederation`)": let a team accept OIDC tokens from its CI system or from another cluster as a ServiceAccount in its own namespaces, so pipelines stop carrying long-lived kubeconfigs and teams stop filing tickets to edit the API server's authentication config. Alpha in v1.39, off by default.

> **Read first**: this specification intentionally departs from the PRD in several places where the PRD text would let a namespace admin or an unauthenticated caller gain access they should not have, or where it contradicts its own goals. Every departure is listed under [Departures from the PRD](#departures-from-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Trust a CI repository for a team ServiceAccount (Priority: P1)

A namespace admin trusts one branch of the team's repository to act as the team's `deployer` ServiceAccount. The pipeline presents the short-lived ID token its CI system already issues, and the team deletes the kubeconfig stored in its CI secrets.

**Why this priority**: This is the core value: no stored credential, no platform ticket, no control-plane restart. Every other story builds on it.

**Independent Test**: With a test issuer, create a federation in a namespace, present a matching token, and confirm the request runs as the ServiceAccount with exactly its permissions.

**Acceptance Scenarios**:

1. **Given** a federation in `claims-api` trusting `repo:vantor/claims-api:ref:refs/heads/main` for `deployer`, **When** a job on that branch presents a valid token issued for that federation, **Then** the request is authenticated as `system:serviceaccount:claims-api:deployer` and existing RBAC decides what it may do.
2. **Given** the same federation, **When** a job on another branch, or in another repository, presents a token, **Then** it is rejected.
3. **Given** the same federation has recently authenticated a valid token, **When** a caller presents a token with identical issuer, subject and audience claims but an invalid signature, **Then** it is rejected.
4. **Given** the same federation, **When** a previously accepted token is presented after its expiry plus the allowed clock skew, **Then** it is rejected.
5. **Given** a namespace admin with no cluster-wide rights, **When** they create, change or delete a federation for a public issuer, **Then** it takes effect without operator action or an API server restart.
6. **Given** a federation manifest with no subjects, **When** it is submitted, **Then** it is rejected with a message explaining how to list subjects.

---

### User Story 2 - End access quickly (Priority: P1)

A namespace admin or incident responder deletes a federation or its ServiceAccount, and every pipeline relying on it loses access promptly.

**Why this priority**: Fast revocation is what makes delegating trust to teams acceptable. It cannot follow later.

**Independent Test**: Authenticate continuously with a valid token, delete the federation or ServiceAccount, and measure how long requests keep succeeding on every API server.

**Acceptance Scenarios**:

1. **Given** a working federation, **When** it is deleted, **Then** its tokens are rejected by every API server within 60 seconds.
2. **Given** a working federation, **When** its ServiceAccount is deleted, **Then** its tokens are rejected within 60 seconds and the federation reports the ServiceAccount as unavailable.
3. **Given** a deleted ServiceAccount, **When** a GitOps tool recreates it under the same name, **Then** the federation works again without being edited, and callers carry the new ServiceAccount's UID.
4. **Given** a federation is narrowed (for example, a subject is removed), **When** 60 seconds have passed, **Then** tokens allowed only by the old definition are rejected.

---

### User Story 3 - Central CI platform deploys into product namespaces (Priority: P2)

A CI platform team that is admin only in `ci-system` creates federations there that act as the `deployer` ServiceAccount of product teams. Each product team opts in on the ServiceAccount it already creates when onboarding.

**Why this priority**: Two design partners depend on it for 100+ teams, but it extends the same-namespace case and must not be delivered without the consent control.

**Independent Test**: As admin of only `ci-system`, target a ServiceAccount in another namespace; confirm it fails before that ServiceAccount opts in, works afterwards, and stops when consent is withdrawn.

**Acceptance Scenarios**:

1. **Given** `payments/deployer` declares that federations in `ci-system` may use it, **When** a matching token for a `ci-system` federation targeting it is presented, **Then** the request runs as `payments/deployer`.
2. **Given** a ServiceAccount in another namespace that has not opted in, including any in `kube-system`, **When** a federation targets it, **Then** no token authenticates through that federation.
3. **Given** consent was given, **When** the product team withdraws it, **Then** access ends within 60 seconds.
4. **Given** a target that is missing and another that exists but has not opted in, **When** the CI platform team reads both federations, **Then** the reported state is the same for both, so it does not reveal which ServiceAccounts exist elsewhere.

---

### User Story 4 - Diagnose a failing issuer (Priority: P2)

A developer whose workflow gets `401` describes the federation and sees whether the issuer is reachable, what kind of response came back, and whether the ServiceAccount is usable.

**Why this priority**: This is the most requested debugging aid and avoids replacing one kind of platform ticket with another.

**Independent Test**: Point federations at issuers with different faults and confirm that a user with `view` can identify each fault from `kubectl describe` alone.

**Acceptance Scenarios**:

1. **Given** discovery returns an HTML login page, **When** the developer describes the federation, **Then** they see which fetch failed, the HTTP status, the content type, and that JSON was expected, but none of the response body.
2. **Given** a DNS, connection, TLS or issuer-mismatch failure, **When** the developer describes the federation, **Then** the message names that specific failure and the configured URL.
3. **Given** a destination the cluster does not permit, **When** the developer describes the federation, **Then** the message says the destination is not permitted and that the operator controls this, and no connection was attempted.
4. **Given** successful use, **When** the developer describes the federation, **Then** they see up to 20 recent subjects with last-seen times.

---

### User Story 5 - Deploy from a build cluster to a runtime cluster (Priority: P2)

A build-cluster owner trusts that cluster's ServiceAccount issuer from the runtime cluster, replacing the cron job that copies tokens between clusters.

**Why this priority**: It removes copied credentials for a design partner. It reuses story 1 and adds only operator-approved internal destinations.

**Independent Test**: With two clusters, permit the build cluster's issuer host on the runtime cluster and authenticate a Job's projected token.

**Acceptance Scenarios**:

1. **Given** the operator has permitted the build cluster's internal issuer host, **When** a Job presents a projected token issued for the runtime cluster's federation, **Then** it authenticates as the configured ServiceAccount.
2. **Given** a dedicated issuer, **When** the admin writes the explicit match-all subject `*`, **Then** every subject from that issuer is accepted.
3. **Given** the operator has not permitted the internal host, **When** the federation is used, **Then** no fetch is made and the status explains why.
4. **Given** an ordinary build-cluster token issued only for the build cluster's own API, **When** it is presented to the runtime cluster, **Then** it is rejected.

---

### User Story 6 - Reuse one workflow step across clusters (Priority: P3)

A platform team copies the same workflow step into many repositories and changes only which cluster and which federation it addresses.

**Why this priority**: It is a convenience at fleet scale; stories 1-5 work without it.

**Independent Test**: Use one step template against two clusters, changing only its inputs, and confirm that each token works only where it was addressed.

**Acceptance Scenarios**:

1. **Given** two clusters with identical federations and default audiences, **When** the same step template addresses each in turn, **Then** both deployments succeed.
2. **Given** a token obtained for cluster A, **When** it is replayed against cluster B, **Then** cluster B rejects it.
3. **Given** two federations in one cluster that trust the same repository for different ServiceAccounts, **When** a job addresses one of them, **Then** it always acts as that federation's ServiceAccount, regardless of creation order.

---

### User Story 7 - Carry issuer groups into pipeline runs (Priority: P3)

A team maps groups from the company's internal issuer so existing RoleBindings for `oidc:` groups also apply to pipelines. The cluster operator approves this once per issuer, not per team.

**Why this priority**: One design partner needs it. It is also the most sensitive option, because groups can grant rights beyond the ServiceAccount.

**Independent Test**: Try to map groups with and without an operator approval and compare the resulting identity.

**Acceptance Scenarios**:

1. **Given** the operator approved the internal issuer's `groups` claim with prefix `oidc:`, **When** a federation uses exactly that issuer trust, claim and prefix, **Then** callers also receive the prefixed groups.
2. **Given** no matching approval, **When** a namespace admin submits a group mapping, **Then** it is rejected and the message names the missing approval.
3. **Given** any configuration, **When** a token would yield a group starting with `system:` through mapping (for example `system:masters`), **Then** authentication through that federation fails.
4. **Given** an approval for the internal issuer, **When** a namespace admin uses the same issuer URL with their own discovery URL or certificate authority, **Then** the approval does not apply.

### Edge Cases

- **Another tenant names the same issuer and subject.** Its federation has a different default audience, so it cannot intercept or block the first tenant's tokens.
- **Several federations share a custom audience and all match.** The token is rejected as ambiguous unless exactly one federation matches; creation order never decides.
- **A token carries several audiences.** All federations addressed by any of them are considered, and the same exactly-one rule applies.
- **An issuer redirects or changes its DNS answer to a forbidden address.** The destination rules apply to the address actually connected to on every hop, so the fetch is refused.
- **An issuer is slow, returns a huge body, or fails.** The fetch is bounded, and other federations, operator-configured authentication and API server readiness are unaffected.
- **An issuer rotates keys.** An unknown key ID triggers a rate-limited refresh. A flood of forged key IDs cannot cause an unbounded number of outbound requests.
- **An issuer is temporarily unavailable.** Last successfully fetched keys keep working for up to one hour, while the status reports the failure.
- **An operator withdraws an approval or permitted destination.** Existing federations are re-evaluated; they do not keep working because they were valid when created.
- **A token has no expiry, issue time, or subject.** It is rejected. A missing token ID does not cause rejection; the credential ID is then omitted.
- **A ServiceAccount is being deleted.** It is treated as it is for bound ServiceAccount tokens today.
- **A namespace already exceeds a newly lowered limit.** Existing federations keep working and can be updated or deleted; new ones are refused.
- **The feature is turned off or the cluster is downgraded.** Federated tokens stop working. Stored federations become active again if the feature is re-enabled, which release notes must state.

## Requirements *(mandatory)*

### Functional Requirements

#### Resource and validation

- **FR-001**: The system MUST offer a namespaced `WorkloadIdentityFederation` resource in `authentication.k8s.io/v1alpha1`, short name `wif`, only when the `WorkloadIdentityFederation` feature is enabled. The feature MUST be off by default.
- **FR-002**: A federation MUST name one issuer: a required `https` URL, an optional discovery URL, and an optional certificate authority, validated as in `AuthenticationConfiguration`. Several federations MAY use the same issuer. The issuer URL MUST NOT be one of the cluster's own ServiceAccount issuers.
- **FR-003**: A federation MUST list at least one subject. Each entry is an exact value or a prefix ending in `*`; `*` is allowed only as the last character. Accepting every subject requires the explicit entry `*`.
- **FR-004**: For recognised public multi-tenant issuers (at minimum the public GitHub Actions and GitLab issuers), the system MUST reject subject prefixes that do not fix the complete organization or top-level group, including its trailing separator. `*`, `repo:*` and `repo:vantor*` are rejected; `repo:vantor/*` is accepted. Exact values are always accepted.
- **FR-005**: A federation MUST reference exactly one ServiceAccount by name, with an optional namespace that defaults to the federation's own.
- **FR-006**: A federation MAY define claim validation rules with the same fields, expression support and validation as `AuthenticationConfiguration`.
- **FR-007**: The system MUST limit federations per namespace (default 50, operator-configurable) and refuse creation above the limit with a message stating the limit.

#### Audience and federation selection

- **FR-008**: When a federation lists no audiences, its only accepted audience MUST be derived from an operator-set cluster audience identifier plus the federation's namespace and name. The effective audience MUST be visible in the federation's status.
- **FR-009**: If the operator has not set a cluster audience identifier, creating a federation without explicit audiences MUST be rejected with a message naming both remedies. No audience shared across clusters may be used as a default.
- **FR-010**: Teams MAY list their own audiences, which replace the default. The system MUST reject values that fall under the cluster audience identifier but belong to another federation, and values that the API server or an operator-configured authenticator already accepts.
- **FR-011**: A token MUST authenticate only if exactly one federation passes all checks. If more than one passes, the token MUST be rejected and the ambiguity made visible to operators through metrics and logs.

#### Authentication

- **FR-012**: Operator-configured authenticators MUST run first, and their acceptance is final. A token whose issuer and audience belong to an operator-configured authenticator MUST NOT be accepted by a federation, even if that authenticator rejected it.
- **FR-013**: For every token, the system MUST verify the signature against the federation's issuer keys before relying on any claim for an authentication result. Unverified claims may be used only to find candidate federations.
- **FR-014**: For every request, the system MUST enforce expiry, not-before and issue time (60-second skew), audience, subject, and claim validation rules. Tokens without an expiry, issue time or subject, or not signed with a supported asymmetric algorithm, MUST be rejected.
- **FR-015**: A prior result MAY be reused only for the byte-identical token, never beyond the token's validity, and never for more than 60 seconds or in a way that delays FR-016. Matching issuer, subject and audience alone MUST NOT be sufficient for reuse.
- **FR-016**: Deleting or changing a federation, deleting its ServiceAccount, withdrawing consent, or withdrawing an operator approval MUST take effect on all API servers within 60 seconds.
- **FR-017**: The ServiceAccount MUST exist at authentication time. There MUST be no grace period for a missing ServiceAccount. A ServiceAccount recreated under the same name MUST work without editing the federation, subject to FR-020.
- **FR-018**: The resulting identity MUST have the ServiceAccount's standard username, current UID and standard groups, plus only the approved groups and extra values under FR-022 to FR-024. Username and UID MUST NOT be configurable.
- **FR-019**: The identity's extra information MUST include `authentication.k8s.io/federation` (`<namespace>/<name>`) and, when the token has an ID, `authentication.kubernetes.io/credential-id` (`JTI=<jti>`) for the token actually presented. Claim mappings MUST NOT be able to set or override these.

#### Cross-namespace consent

- **FR-020**: A federation targeting a ServiceAccount in another namespace MUST NOT authenticate anyone unless that ServiceAccount itself declares that the federation's namespace, or that specific federation, may use it. Consent MUST be evaluated at authentication time, not only on write.
- **FR-021**: Consent MUST be settable only by someone allowed to modify the ServiceAccount, and MUST default to none. A federation's status MUST NOT distinguish a missing foreign ServiceAccount from one that has not consented.

#### Claim mappings

- **FR-022**: Group mapping MUST be refused unless it matches an operator approval. An approval MUST fix the full issuer trust (URL, discovery URL and certificate authority), the source claim, and a non-empty prefix; it MAY be restricted to namespaces. Expression-based group mapping MUST be refused, because it could assert groups the issuer never issued.
- **FR-023**: A mapped group beginning with `system:` MUST cause authentication through that federation to fail, whatever the operator approved.
- **FR-024**: Extra mappings MUST support the same fields and expressions as `AuthenticationConfiguration`, and MUST be limited to keys the operator has approved. Keys under `k8s.io` and `kubernetes.io` MUST always be refused.
- **FR-025**: Approvals MUST NOT be modifiable by namespace-level roles, and MUST be checked both on write and at authentication time.

#### Issuer fetching

- **FR-026**: The system MUST fetch discovery and key documents when a federation is created or its issuer changes, refresh them every 10 minutes, and refresh on an unknown key ID subject to rate limits. The issuer named in the discovery document MUST exactly match the federation's issuer URL.
- **FR-027**: Every fetch, including the key document and each redirect hop, MUST use `https` with certificate verification. Redirects MUST be limited to 5 hops, and no cluster credentials may be sent.
- **FR-028**: Fetches MUST NOT connect to loopback, link-local (including cloud metadata services), unspecified or multicast addresses. No setting may permit these.
- **FR-029**: Fetches to private or otherwise non-public addresses, to cluster-internal Service names, and to the cluster's own control-plane endpoints MUST be refused unless the operator has permitted that destination.
- **FR-030**: Destination rules MUST apply to the address actually connected to on every hop. Where the API server cannot determine that address, such as through a proxy or cluster egress, the destination host MUST be explicitly operator-permitted.
- **FR-031**: Permitted cluster-internal Service hosts MUST be reached through the cluster egress path when one is configured. Other hosts use the API server's own network.
- **FR-032**: Fetches MUST be bounded in duration, response size and concurrency, so that one tenant's issuer cannot delay others, block request handling, or affect API server readiness.
- **FR-033**: Keys may be shared between federations only when issuer URL, discovery URL and certificate authority are all identical. After failed refreshes, the last good keys MUST stop being used after one hour.

#### Status and tooling

- **FR-034**: The status MUST include an `IssuerReady` and a `ServiceAccountFound` condition. A failing `IssuerReady` MUST identify the configured URL, the stage that failed, and the HTTP status and content type or the failure category (destination not permitted, DNS, connection, TLS, too large, not valid JSON, issuer mismatch).
- **FR-035**: Status, events and user-visible errors MUST NOT contain response bodies, response header values other than the content type, full redirect targets, resolved addresses, or tokens. A redirect may be reported by host name only.
- **FR-036**: The status MUST list the last 20 distinct subjects that successfully authenticated, with last-seen times. Updates MUST be batched to at most one write per federation per minute per API server, and MUST NOT delay authentication.
- **FR-037**: `kubectl describe wif` MUST show the spec, effective audience, conditions and recent subjects. `kubectl auth whoami` MUST show the federation.
- **FR-038**: `kubectl create workloadidentityfederation` MUST accept an issuer, a ServiceAccount, one or more required subjects, and optional audiences. `github` and `gitlab` MUST expand to the public issuer URLs.

#### Permissions, audit and operations

- **FR-039**: The default `admin` role MUST be able to create, update, patch and delete federations. `admin`, `edit` and `view` MUST be able to get, list and watch them. None of these roles may write federation status.
- **FR-040**: Audit events for federated requests MUST contain the ServiceAccount identity, the federation, and the verified external issuer and subject.
- **FR-041**: `TokenReview` MUST return the same identity for a federated token as direct authentication does, under the same checks. Bound ServiceAccount token behaviour MUST NOT change.
- **FR-042**: The system MUST expose metrics for authentication results (including rejected and ambiguous), issuer fetch results and durations, and reused results. Metric labels MUST NOT contain tenant-controlled values such as subjects or URLs.
- **FR-043**: Operators MUST be able to configure the per-namespace limit, cluster audience identifier, permitted non-public issuer destinations, and group and extra approvals.

### Key Entities

- **Workload identity federation**: A namespace-owned statement that tokens from one issuer, for listed subjects and audiences, may act as one ServiceAccount. Has a status with conditions, effective audience and recent subjects.
- **Issuer trust**: The combination of issuer URL, discovery URL and certificate authority. All three determine whose signatures are believed.
- **ServiceAccount consent**: A declaration on a ServiceAccount naming the outside namespaces or federations that may use it. Owned by the target namespace.
- **Operator federation policy**: Cluster-level settings covering the audience identifier, limits, permitted destinations, and group and extra approvals.
- **Federated identity**: The ServiceAccount identity produced for a request, annotated with its federation and credential ID.
- **Recent subject**: An external subject that authenticated successfully, with its last-seen time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A namespace admin can go from no federation to a first successful pipeline deployment from a public CI issuer in under 5 minutes, with no operator involvement on a cluster where the feature is set up.
- **SC-002**: After a federation or ServiceAccount is deleted, or consent is withdrawn, 100% of affected requests are rejected within 60 seconds.
- **SC-003**: Federated authentication adds no more than 2 ms at the 99th percentile at 1,000 federated requests per second per API server, with a distinct token per job step and full verification of each new token.
- **SC-004**: In security testing, 0 forged, altered, expired, misaddressed or cross-cluster replayed tokens are accepted, including immediately after a matching valid token.
- **SC-005**: In security testing, a user who is admin of a single namespace gains 0 permissions outside it through federations, without consent from the target or operator approval.
- **SC-006**: In security testing, 0 issuer fetches reach a forbidden destination, and 0 bytes of a response body are readable through the API.
- **SC-007**: For each failure category in FR-034, a user with only `view` can name the cause from the federation's description, without API server logs.
- **SC-008**: A central CI team can onboard a product team with one federation and one added declaration on the product team's ServiceAccount, with no cluster-wide rights.
- **SC-009**: For any federated request, a security reviewer can identify the ServiceAccount, federation and external subject from the audit log alone.
- **SC-010**: With the feature off, authentication behaviour is unchanged.

## Assumptions

### Departures from the PRD

These need confirmation in SIG Auth review. Each is a decision made without stakeholders available.

| PRD text | Decision here | Reason |
|----------|---------------|--------|
| §7.3: cache by `(iss, sub, aud, federation UID)`, looked up before verification, for 15 minutes; `--workload-identity-federation-cache-ttl` | Every new token is verified; reuse is only for the identical token, for at most 60 seconds. The flag is dropped (FR-013 to FR-015). | Those values come from an unverified token. Anyone who knows a repository name could forge a token and be accepted. It would also ignore expiry, changed claims and token ID. |
| FR5, §3: any namespace may be referenced; product teams grant nothing else | The target ServiceAccount must opt in (FR-020, FR-021). | Otherwise any namespace admin could act as any ServiceAccount, including privileged ones in `kube-system`. The opt-in lives on the ServiceAccount that teams already create. |
| FR6: groups and extra work exactly as in `AuthenticationConfiguration` | Operator approval is required, group expressions are refused, and `system:` groups never pass (FR-022 to FR-025). | That configuration is written by cluster admins. A namespace admin could otherwise assert `system:masters` or any human group. An approval is needed once per issuer, not per team. |
| §11: 24-hour grace after ServiceAccount deletion | No grace (FR-017). | It contradicts G3 and G4 and keeps a deliberately deleted identity alive. Recreation by GitOps restores access automatically; pipelines should retry during a sync. |
| FR3: shared default audience `kubernetes.io/workload-identity` | The default audience is specific to the cluster and federation (FR-008 to FR-010). | A shared value lets a token sent to one cluster be replayed against all others. |
| FR8: first match by creation time wins | Exactly one match is required (FR-011). | Another tenant could capture a pipeline's tokens, and one repository could not reliably target two ServiceAccounts. |
| FR4: empty subjects accept everyone | Subjects are required; `*` is explicit and refused for public multi-tenant issuers (FR-003, FR-004). | On public GitHub, an omitted field would admit every repository in the world. |
| FR11, §7.2: first 1 KiB of the response body in status | Structured diagnostics without the body (FR-034, FR-035). | Tenants choose the URL, so the API server would become a way to read internal services. |
| §7.2: default redirect behaviour, any reachable host | `https` on every hop, forbidden addresses, operator permission for internal hosts (FR-027 to FR-030). | Same risk. Internal build-cluster, Dex, Keycloak and self-managed GitLab issuers need a one-time operator permission. |
| Story 2: one federation per GitHub org for all teams | One federation per target ServiceAccount (FR-005). | The PRD's own data model holds a single reference, and an org-wide rule would let any repository deploy as any team. Central teams with more than 50 targets need a higher limit. |

### PRD open questions

- `--repo` and `--branch` flags are deferred. `--subject` covers the need, and subject formats vary with issuer settings.
- Recent subjects stay in the status, with batched writes. A separate subresource can be reconsidered for beta using alpha write-rate data.
- There is no pause field. Deleting the federation is the revocation mechanism.
- The name `WorkloadIdentityFederation` is kept.

### Other assumptions and dependencies

- Creating a federation in one's own namespace is not an escalation for default roles, because `edit` and `admin` can already request tokens for, and impersonate, ServiceAccounts there. Operators granting federation write access through custom roles should treat it as equivalent to token creation.
- Permissions come from the ServiceAccount's RBAC, plus RBAC for any operator-approved mapped groups. The latter is an explicit exception to G3 needed for the group-mapping story.
- Operators choose an audience identifier that is unique per cluster and identical on all of its API servers. The external API server URL is recommended.
- The `federated-kubeconfig` action is delivered outside this repository. It needs a federation input in addition to `server`, and derives the default audience from both, with an audience override. The PRD's example step therefore gains one input.
- The one-hour stale-key limit, five-redirect limit and one-minute status batching are chosen defaults that planning may tune, provided the success criteria hold.
- The PRD reports about 1.1 ms for verification and mapping, below the 2 ms target on average but reported as missing it at peak. Planning must benchmark SC-003 early. If it is missed, optimization must not weaken FR-013 to FR-015.
- SC-003 excludes time spent in operator-configured authenticators that run earlier, such as a remote webhook.
- Human SSO, token exchange, a graphical interface, and replacing `AuthenticationConfiguration` are out of scope.
- Existing OIDC verification, claim expression, ServiceAccount, audit and egress capabilities are available for reuse. How to structure this is left to planning.
- The project constitution is still an unfilled template, so only the repository's `AGENTS.md` constraints apply.
- Alpha targets v1.39 (code freeze 2027-03-19) and beta v1.41.
