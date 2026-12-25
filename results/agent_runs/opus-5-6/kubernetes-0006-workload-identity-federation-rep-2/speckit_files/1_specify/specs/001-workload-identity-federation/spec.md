# Feature Specification: Namespaced Workload Identity Federation

**Feature Branch**: `001-workload-identity-federation`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Namespaced Workload Identity Federation (`WorkloadIdentityFederation`): let a team accept OIDC tokens from its CI system or from another cluster as a ServiceAccount in its own namespaces, so pipelines stop carrying long-lived kubeconfigs and teams stop filing tickets to edit the API server's authentication config. Alpha in v1.39, off by default."

This specification departs from the PRD in several places where the PRD's design would let a caller gain access it should not have, or where its requirements contradict each other. Every departure is listed under [Departures from the PRD](#departures-from-the-prd) and needs sign-off from the PRD owners.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Trust a CI repository for a team's own ServiceAccount (Priority: P1)

The Vantor claims-api namespace admin trusts the team's GitHub repository, `main` branch only, to act as the `claims-api/deployer` ServiceAccount. The pipeline presents the short-lived ID token its CI system already issues. The team deletes the kubeconfig stored in its CI secrets.

**Why this priority**: This is the core of the feature. On its own it removes long-lived credentials and platform tickets for the most common case.

**Independent Test**: In a cluster with the feature on, a user holding only the namespace `admin` role creates a federation. A matching token then acts as the ServiceAccount, and every non-matching token is refused.

**Acceptance Scenarios**:

1. **Given** a ready federation for `repo:vantor/claims-api:ref:refs/heads/main`, **When** a workflow on `main` calls the cluster with an ID token minted for that federation, **Then** it is authenticated as `system:serviceaccount:claims-api:deployer` and has exactly that ServiceAccount's permissions.
2. **Given** the same federation, **When** a workflow from another branch, another repository or another GitHub organization presents a token, **Then** the request is refused as unauthenticated.
3. **Given** a token was accepted a moment ago, **When** someone presents a different token with the same issuer, subject and audience but an invalid signature or a past expiry, **Then** it is refused.
4. **Given** a federation, **When** a token minted for another cluster or for another federation is presented, **Then** it is refused.
5. **Given** a user with only `edit` or `view` in the namespace, **When** they try to create, change or delete a federation, **Then** they are denied, but they can read it.
6. **Given** a federation for a public issuer, **When** the admin leaves out subjects or enters `*`, **Then** creation is refused with a message explaining what to enter.

---

### User Story 2 - Revoke access quickly (Priority: P1)

During an incident, a namespace admin deletes the federation or the ServiceAccount and relies on all federated access through it ending within a minute.

**Why this priority**: Self-service trust is not safe to offer without dependable revocation.

**Independent Test**: Authenticate continuously with a valid token, delete either object, and measure when requests start being refused.

**Acceptance Scenarios**:

1. **Given** a pipeline that is authenticating successfully, **When** the federation is deleted, or edited so that the token no longer matches, **Then** every API server refuses the token within 60 seconds.
2. **Given** the same pipeline, **When** the ServiceAccount is deleted, **Then** every API server refuses the token within 60 seconds and the federation reports that its ServiceAccount was not found.
3. **Given** a GitOps sync deletes and recreates the ServiceAccount, **When** the new ServiceAccount exists, **Then** federated access resumes within 10 seconds without editing the federation, using the new ServiceAccount's identity.

---

### User Story 3 - Diagnose a failing issuer (Priority: P2)

A developer whose workflow gets `401` describes the federation and sees whether the issuer could be reached, what went wrong, and whether the ServiceAccount exists, without API server logs.

**Why this priority**: Misconfigured issuers, proxies and captive portals are the usual failures. Without this, the platform tickets come back as support tickets.

**Independent Test**: Point federations at issuers that fail in different ways, and check that a user with `view` can tell the failures apart.

**Acceptance Scenarios**:

1. **Given** an issuer behind a proxy that returns an HTML login page, **When** a developer describes the federation, **Then** they see the URL fetched, the HTTP status, the content type and a statement that JSON was expected, but none of the response body.
2. **Given** an issuer with a certificate the cluster does not trust, a name that does not resolve, or a mismatched issuer name, **When** the federation is described, **Then** each is reported as a distinct cause.
3. **Given** an issuer at a destination the operator has not permitted, **When** the federation is described, **Then** it says the destination is not permitted and the operator must allow it, without revealing whether anything is listening there.
4. **Given** a working federation, **When** it is described, **Then** recently authenticated subjects and their last-seen times are listed.

---

### User Story 4 - Deploy into product teams' namespaces from a central CI platform (Priority: P2)

The Stellwerk Delivery Platform team has `admin` only in `ci-system`. It creates federations there that target the `deployer` ServiceAccount of each onboarded product team. A product team onboards by creating that ServiceAccount, marked as accepting the named federation, together with its RoleBinding.

**Why this priority**: Two design partners need it for 100+ teams. It builds on Story 1 and carries the greatest cross-tenant risk.

**Independent Test**: Create a cross-namespace federation as an admin of only the source namespace. Verify it is refused before the target ServiceAccount consents, works after, and stops when consent is withdrawn.

**Acceptance Scenarios**:

1. **Given** a federation in `ci-system` targeting `shop/deployer`, **When** `shop/deployer` does not name that federation as accepted, **Then** no token authenticates through it and its status says that consent is missing.
2. **Given** `shop/deployer` names `ci-system/github-shop` as accepted, **When** a matching token is presented, **Then** it authenticates as `system:serviceaccount:shop:deployer`.
3. **Given** working cross-namespace access, **When** the product team withdraws consent, **Then** access ends within 60 seconds.
4. **Given** a tenant admin targets a ServiceAccount in `kube-system`, **When** a token matching the federation is presented, **Then** it is refused.
5. **Given** a user who can edit a ServiceAccount but cannot issue tokens for it, **When** they try to add consent, **Then** the change is denied.

---

### User Story 5 - Deploy from a build cluster to a runtime cluster (Priority: P2)

A Vantor runtime-cluster team trusts the build cluster's ServiceAccount issuer, which is reachable only on the internal network, so that a Job there can deploy without copied tokens.

**Why this priority**: It replaces a cron job that copies credentials, and it exercises internal and in-cluster issuers.

**Independent Test**: Permit the internal issuer host once, create a federation, and deploy with a projected token from the other cluster.

**Acceptance Scenarios**:

1. **Given** the operator has permitted the build cluster's issuer host, **When** a namespace admin creates a federation naming the Job's ServiceAccount as subject, **Then** the Job's projected token authenticates.
2. **Given** a dedicated issuer, **When** the admin enters `*` as the only subject, **Then** it is accepted with a warning that every workload in that cluster will be trusted.
3. **Given** the operator has not permitted an internal host, **When** a federation names it, directly or through a redirect or key-document link, **Then** no connection is made to it.

---

### User Story 6 - Reuse one workflow step across clusters (Priority: P2)

Stellwerk copies the same workflow step into repositories that deploy to any of 140 clusters. Only the server address and federation name vary, and the step derives the right token audience from them.

**Why this priority**: It keeps onboarding cheap without making a token for one cluster usable on another.

**Independent Test**: Use an identical step with two servers. Both deployments succeed, and swapping the tokens fails.

**Acceptance Scenarios**:

1. **Given** two clusters with their own federation audiences, **When** the same step runs with each server address, **Then** both succeed with no per-cluster audience setting in the workflow.
2. **Given** a token minted for the first cluster, **When** it is replayed to the second, **Then** it is refused, even if both have identical federations.

---

### User Story 7 - Reuse existing group-based RoleBindings (Priority: P3)

A Brightline team maps groups from its internal issuer's token to Kubernetes groups, so existing RoleBindings for `oidc:` groups also apply to pipeline runs. The operator first authorizes the team to assert those specific groups.

**Why this priority**: It eases migration for one partner. Other stories do not need it, and groups are a privilege-bearing input.

**Independent Test**: Create the same federation with and without the group authorization, and check both the write and the groups on the resulting identity.

**Acceptance Scenarios**:

1. **Given** an admin authorized to assert `oidc:claims-deployers`, **When** they create a federation that lists it as an allowed group and a token carries it, **Then** the resulting identity includes that group.
2. **Given** an admin not authorized for `oidc:platform-admins`, **When** they create or edit a federation listing it, **Then** the write is denied and names the missing permission.
3. **Given** a token or mapping that yields a group not on the federation's list, **When** the token is accepted, **Then** that group is left out of the identity.
4. **Given** any user, **When** a federation lists a group starting with `system:`, **Then** the write is refused.

---

### User Story 8 - Audit federated access (Priority: P3)

A security reviewer determines from the audit log which requests were federated, through which federation, and which external workload made them.

**Why this priority**: Many external workloads can share one ServiceAccount, so the ServiceAccount name alone does not identify the caller.

**Independent Test**: Make federated and in-cluster requests as the same ServiceAccount and distinguish them from audit events alone.

**Acceptance Scenarios**:

1. **Given** a federated request, **When** its audit event is read, **Then** it shows the ServiceAccount, the federation, the external issuer and subject, and the token ID if the token had one.
2. **Given** a federated token, **When** the caller runs `kubectl auth whoami` or a webhook reviews the token, **Then** the same identity and federation details appear.

### Edge Cases

- **Several federations match a token**: The default audience names one federation, so only that one is considered. For custom audiences, see FR-018.
- **Another tenant copies a team's issuer, subjects and audience**: It cannot claim the default audience of a federation it does not own. For custom audiences the oldest matching federation wins, so a newcomer cannot take over existing traffic.
- **Two federations name the same issuer but different discovery locations or CAs**: Their keys are never shared; keys obtained for one cannot validate tokens for the other.
- **A federation names this cluster's own ServiceAccount issuer**: Refused.
- **The operator also configures the same issuer**: The operator's decision is final for tokens carrying an audience the operator configured for that issuer. Tokens for a federation audience are unaffected, so teams can migrate one at a time.
- **The issuer is temporarily unreachable**: Previously fetched keys stay in use and status reports the failure. With no keys ever fetched, tokens are refused.
- **The issuer rotates its keys**: A token signed by an unknown key triggers a rate-limited refresh. Forged key IDs cannot cause unbounded traffic to the issuer.
- **The issuer responds slowly, endlessly, or redirects in a loop**: The fetch is abandoned at fixed limits and does not delay federations using other issuers.
- **A host name resolves to a permitted address when checked and a forbidden one when used**: The address actually connected to is the one checked.
- **The token has no token ID**: It is accepted if otherwise valid; the credential ID is omitted.
- **API servers disagree about an issuer's reachability**: Status is written on change, not on every fetch, and does not flap continuously.
- **The cluster has no federation audience configured**: Federations without a custom audience are refused at creation, with an explanation.
- **The feature is turned off or the cluster downgraded**: Stored federations have no effect and federated tokens are refused.

## Requirements *(mandatory)*

### Functional Requirements

**Resource and permissions**

- **FR-001**: The system MUST offer a namespaced resource `WorkloadIdentityFederation` (short name `wif`) in `authentication.k8s.io/v1alpha1`, available only when the `WorkloadIdentityFederation` feature gate is on. The gate MUST be off by default.
- **FR-002**: The built-in `admin` role MUST be able to create, update, patch and delete federations; `admin`, `edit` and `view` MUST be able to get, list and watch them. None of these roles may write status.
- **FR-003**: Creating, changing or deleting a federation MUST take effect without a control-plane restart.
- **FR-004**: The number of federations per namespace MUST be limited, by default to 50, and operators MUST be able to change the limit with `--workload-identity-federation-max-per-namespace`.
- **FR-005**: Invalid federations MUST be refused at write time with a message naming the field and the fix.

**Issuer, audience and subjects**

- **FR-006**: A federation MUST name an issuer URL and MAY give a discovery URL and CA certificates, with the same meaning and validation as in `AuthenticationConfiguration`. Several federations MAY name the same issuer URL. The cluster's own ServiceAccount issuers MUST be refused.
- **FR-007**: Operators MUST be able to set a federation audience for the cluster that is unique to it, by convention the external server URL used by clients. The system MUST NOT fall back to a value shared between clusters.
- **FR-008**: Each federation's default audience MUST be `<cluster federation audience>/federations/<namespace>/<name>`. It is always accepted for that federation, and MUST be shown in the federation's status.
- **FR-009**: A federation MAY list additional custom audiences. A custom audience equal to or beginning with the cluster's federation audience MUST be refused. If the cluster has no federation audience, at least one custom audience MUST be required.
- **FR-010**: A federation MUST list at least one subject. Each entry is an exact value or a prefix ending in `*`; `*` is allowed only as the last character. An empty list MUST be refused and never means "any subject".
- **FR-011**: A lone `*` MUST be accepted only for issuers not known to be shared by unrelated customers, and MUST return a warning. The system MUST recognize at least the public GitHub Actions and GitLab.com issuers as shared.
- **FR-012**: For known shared issuers, a prefix entry MUST include a complete organization or group name followed by its `/` separator, so `repo:vantor/*` is accepted and `repo:*` and `repo:vantor*` are refused. Subjects in other formats MUST be entered as exact values.
- **FR-013**: A federation MAY define claim validation rules with the same expression language, limits and validation as `AuthenticationConfiguration`.

**Authentication**

- **FR-014**: Operator-configured authenticators MUST run first and their acceptance MUST be final. A token whose issuer and audience both match an operator-configured JWT authenticator MUST NOT be considered for federation, even if the operator's authenticator refused it.
- **FR-015**: For every distinct token, before granting any identity, the system MUST verify the signature against the keys of that federation's own issuer configuration, the issuer, the expiry (required), not-before and issued-at times (at most 60 seconds of skew), the audience, the subject and all claim validation rules. Only the asymmetric signing algorithms permitted for operator-configured issuers are allowed.
- **FR-016**: The system MUST NOT grant or reuse an identity based on claims from a token that has not itself been verified. A stored result MUST be reused only for the byte-identical token, and for no longer than the existing token cache lifetime (10 seconds by default).
- **FR-017**: A token carrying a federation's default audience MUST be evaluated only against that federation.
- **FR-018**: A token matching only custom audiences MUST be evaluated against the matching federations from oldest to newest, with ties broken by namespace then name, and the first whose checks all pass MUST be used.
- **FR-019**: The resulting identity MUST have the username, UID and groups a bound token for the referenced ServiceAccount has, plus only the groups and extra attributes permitted by FR-026 to FR-029. Username and UID MUST NOT be configurable.
- **FR-020**: The identity's extra attributes MUST include the federation (`authentication.k8s.io/federation` = `<namespace>/<name>`), the external issuer and subject, and, when the token has an ID, `authentication.kubernetes.io/credential-id` = `JTI=<jti>`.
- **FR-021**: The ServiceAccount MUST exist at the time of authentication. There MUST be no grace period during which a missing ServiceAccount authenticates.
- **FR-022**: Deleting or changing the federation, deleting the ServiceAccount, or withdrawing consent MUST end the affected access on every API server within 60 seconds. A recreated ServiceAccount MUST be usable within 10 seconds.
- **FR-023**: Refused callers MUST receive an ordinary unauthenticated response that does not reveal which federations exist or which check failed. Tokens MUST NOT be written to logs, status, metrics or audit events.

**Cross-namespace consent**

- **FR-024**: A federation MAY reference a ServiceAccount in another namespace. It MUST NOT authenticate as that ServiceAccount unless the ServiceAccount itself names the federation (`<namespace>/<name>`) as accepted. Wildcards MUST NOT be supported in consent. Consent MUST be checked at authentication time, not only when the federation is written.
- **FR-025**: Adding or changing consent on a ServiceAccount, including at creation, MUST require permission to issue tokens for that ServiceAccount. The built-in `edit` and `admin` roles already have it.

**Groups and extra attributes**

- **FR-026**: A federation MAY map groups using the same fields and expressions as `AuthenticationConfiguration`, and MUST then also list, literally, every group it may assert. Mapped groups not on the list MUST be dropped from the identity.
- **FR-027**: Creating a federation that lists groups, or changing the spec of one that does, MUST require the requester to hold the existing `impersonate` permission for every listed group. Built-in namespace roles MUST NOT gain this permission.
- **FR-028**: Groups beginning with `system:` MUST be refused in the list and MUST never be added by a mapping.
- **FR-029**: A federation MAY map extra attributes with the same fields and validation as `AuthenticationConfiguration`, including the reservation of `kubernetes.io` and `k8s.io` keys. Creating a federation with such mappings, or changing the spec of one that has them, MUST require the existing `impersonate` permission for each extra key.

**Issuer fetching**

- **FR-030**: The system MUST fetch an issuer's discovery document and keys when a federation is created or its issuer changes, refresh them every 10 minutes, and refresh on an unknown key ID subject to rate limiting. Federations with identical issuer URL, discovery URL and CA MUST share one fetch; others MUST NOT share keys.
- **FR-031**: By default, fetches MUST reach only publicly routable addresses. Operators MUST be able to permit specific internal hosts or domains, including in-cluster Service names. Loopback, link-local (including cloud metadata), multicast and unspecified addresses MUST be refused even for permitted hosts.
- **FR-032**: FR-031 MUST be enforced for every connection: the discovery URL, each redirect and the key-document URL. It MUST apply to the address actually connected to. If the API server cannot see that address, for example because a proxy or egress tunnel resolves the name, the host MUST be explicitly permitted by the operator.
- **FR-033**: Every hop MUST use HTTPS with certificate verification. At most 5 redirects MUST be followed. Each fetch MUST have a total time limit of 30 seconds and a response size limit of 1 MiB. Requests MUST NOT carry any cluster credential.
- **FR-034**: The issuer named in the discovery document MUST equal the federation's issuer URL.
- **FR-035**: Permitted in-cluster Service hosts MUST be reached over the cluster egress path; other hosts MUST use the API server's own network, consistent with `AuthenticationConfiguration`.

**Status and tooling**

- **FR-036**: Status MUST include the conditions `IssuerReady` and `ServiceAccountFound`. A missing cross-namespace consent MUST be reported in a separate condition, using the same wording whether or not the target ServiceAccount exists. For cross-namespace references without consent, `ServiceAccountFound` MUST be `Unknown`.
- **FR-037**: When `IssuerReady` is `False`, the condition MUST give a distinct reason (at least: destination not permitted, name resolution, connection, TLS, HTTP status, not JSON, issuer mismatch, no usable keys, size or time limit exceeded), the URL of the failing hop without its query string, and, if a response arrived, its HTTP status and content type. It MUST NOT contain any part of a response body or values parsed from it, other than the failing hop's URL.
- **FR-038**: Status MUST list up to 20 distinct most recently authenticated subjects with last-seen times. Only fully verified tokens may add entries. The list is best effort, MUST appear within 2 minutes, and MUST cause at most one status write per federation per minute per API server.
- **FR-039**: `kubectl describe wif` MUST show the spec, accepted audiences, conditions and recent subjects. `kubectl auth whoami` MUST show the federation.
- **FR-040**: `kubectl create workloadidentityfederation NAME` MUST accept `--issuer`, `--service-account`, repeatable `--subject` and repeatable `--audience`. `--issuer=github` and `--issuer=gitlab` MUST expand to the public issuer URLs. `--subject` MUST be required.

**Integration and operations**

- **FR-041**: Federated tokens MUST be accepted by TokenReview with the same identity as direct requests, and MUST NOT be accepted by the ServiceAccount token authenticator. Existing ServiceAccount tokens MUST behave as before.
- **FR-042**: The system MUST expose metrics for authentication results (`apiserver_federation_authentication_total`: success, no_match, invalid) and issuer fetch counts and durations (`apiserver_federation_issuer_fetch_total`, `apiserver_federation_issuer_fetch_duration_seconds`). Labels MUST NOT contain tenant-supplied or token-supplied values.
- **FR-043**: When the feature is off or after a downgrade, stored federations MUST be ignored and federated tokens refused.

### Key Entities *(include if feature involves data)*

- **Workload Identity Federation**: A namespace's statement of trust. It has an issuer, subjects, optional extra audiences, one ServiceAccount reference, optional validation rules, and optional group and extra mappings. Status holds the accepted audiences, conditions and recent subjects.
- **Issuer**: An external system that signs tokens, identified by URL plus optional discovery URL and CA. Federations with identical values share its keys.
- **ServiceAccount**: The existing identity a federated caller assumes. To be used from another namespace it carries a consent entry naming the accepted federation.
- **Cluster federation audience**: An operator-set value unique to the cluster, from which each federation's default audience is derived.
- **Permitted issuer destinations**: The operator's list of internal hosts or domains that issuer fetches may reach.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A namespace admin can set up trust for a public CI issuer and complete a first deployment in under 5 minutes, with no platform ticket and no control-plane restart.
- **SC-002**: A pipeline can deploy with no long-lived cluster credential stored in its CI system.
- **SC-003**: After a federation or ServiceAccount is deleted, or consent is withdrawn, 100% of affected requests are refused within 60 seconds.
- **SC-004**: At 1,000 federated requests per second per API server, authentication adds no more than 2 ms to request latency at the 99th percentile, with every distinct token fully verified.
- **SC-005**: 100% of forged, altered, expired, wrong-audience and wrong-subject tokens are refused, including when a valid token for the same subject was accepted immediately before.
- **SC-006**: A user with rights in only one namespace cannot obtain, through a federation, any identity in another namespace without that namespace's consent, or any group the operator did not authorize.
- **SC-007**: A user with `view` can identify the cause of each failure reason in FR-037 from the federation alone, without server logs.
- **SC-008**: No federation causes a connection to a loopback, link-local or unpermitted internal address, and no response content from any destination is visible to users.
- **SC-009**: The same workflow step deploys to any number of clusters by changing only the server address and federation name, and no default-audience token accepted by one cluster is accepted by another.
- **SC-010**: From the audit log alone, a reviewer can attribute 100% of federated requests to a federation and an external subject.

## Assumptions

### Departures from the PRD

| PRD | This specification | Why |
|-----|--------------------|-----|
| §7.3: identity cache keyed by unverified `(iss, sub, aud, federation UID)`, 15 min; cache TTL flag, `cache_hit` result and cache entries metric | Every distinct token is verified; only the existing exact-token cache is used. The flag and cache metrics are dropped (FR-015, FR-016) | A cache hit would skip signature and expiry checks. Anyone who knows a subject, which is often guessable, could forge a token and be let in. Performance work must target verification itself (SC-004). |
| FR5: any namespace may reference any ServiceAccount; product teams grant nothing | The target ServiceAccount must name the federation (FR-024, FR-025) | Otherwise any namespace admin could become any ServiceAccount, including those in `kube-system`. Consent goes on the ServiceAccount teams already create, so onboarding gains no extra object. |
| FR6: groups and extra mapped freely | Groups listed literally; `impersonate` permission required; `system:` groups refused (FR-026 to FR-029) | A namespace admin controls both issuer and mapping, so could assert `system:masters` or any `oidc:` admin group. Migrated `jwt[]` entries need one added field and a one-time operator grant. |
| FR3: shared default audience `kubernetes.io/workload-identity` | Default audience unique to cluster and federation (FR-007 to FR-009) | With a shared value, any party receiving a token for one cluster could replay it to the other 139. It also let another tenant's older federation capture a team's traffic. |
| FR4: empty subjects accept everyone | Subjects required; `*` explicit and refused for shared public issuers (FR-010 to FR-012) | An omitted field on a GitHub federation would admit every repository on GitHub. |
| §11: 24-hour grace for a missing ServiceAccount | No grace; quick recovery on recreation (FR-021, FR-022) | It contradicts G3 and G4: deleting the ServiceAccount would not revoke access for a day. Pipelines may see `401` during the sync gap and should retry. |
| FR11: up to 1 KiB of response body in status | Reason, URL, HTTP status and content type only (FR-037) | It would let tenants read internal services through the API server's network position. |
| §7.2: any destination, default redirect handling | Public destinations by default, operator-permitted internal hosts, checks on every hop (FR-031 to FR-033) | Tenants choose the URL, so the control plane must not become a proxy into internal networks or cloud metadata. Internal issuers need a one-time operator action per host or domain, not per team. |
| Persona/story 2: one federation per GitHub org for many teams | One federation per target ServiceAccount (FR-004, FR-018) | The PRD's data model has a single ServiceAccount reference. Operators with central platforms serving over 50 teams raise the per-namespace limit. |
| FR8: every token the operator did not accept is a candidate | Tokens matching an operator's issuer and audience are excluded (FR-014) | Otherwise a federation could admit a token that the operator's rules deliberately refused. |

### Resolved open questions

- `kubectl create wif` does not get `--repo` or `--branch` in alpha; `--subject` suffices.
- Recent subjects stay in status with throttled writes. A separate subresource can be reconsidered for beta.
- There is no `paused` field in alpha. Deleting the federation is the incident response; it can be reapplied from its manifest.
- The name `WorkloadIdentityFederation` is kept.

### Other assumptions

- Creating a federation for a ServiceAccount in the same namespace needs no additional check, because the built-in `admin` role can already issue tokens for those ServiceAccounts. Operators granting federation writes through custom roles should treat them as equivalent.
- A custom audience is less protective than the default: the team is responsible for not sharing it between clusters, and an older federation with the same issuer, audience and subject takes precedence. User documentation must say so.
- The issuer's own controls decide who can obtain a token for a given subject. Prefixes such as `repo:org/repo:*` also cover non-branch contexts such as pull requests; user documentation must recommend exact subjects.
- The list of known shared issuers is maintained with the project and cannot be exhaustive, so the `*` warning applies to all other issuers.
- The `federated-kubeconfig` action is outside this repository. It must derive the audience from the server address and the federation's namespace and name, or accept an explicit audience. This changes its planned interface and needs coordination before publication.
- The PRD's claimed cost of 1.1 ms per verification is unconfirmed. If SC-004 is missed, full verification is kept and the target is revisited.
- Token exchange, human SSO, a UI and replacing `AuthenticationConfiguration` are out of scope.
- Issuer fetching and claim evaluation build on the repository's existing OIDC support. `.specify/memory/constitution.md` is an unfilled template, so `AGENTS.md` is the governing guidance.
