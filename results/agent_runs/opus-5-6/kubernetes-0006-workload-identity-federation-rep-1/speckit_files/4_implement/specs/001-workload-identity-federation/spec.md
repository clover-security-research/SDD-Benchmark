# Feature Specification: Namespaced Workload Identity Federation

**Feature Branch**: `001-workload-identity-federation`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Namespaced Workload Identity Federation (`WorkloadIdentityFederation`): let a team accept OIDC tokens from its CI system or from another cluster as a ServiceAccount in its own namespaces, so pipelines stop carrying long-lived kubeconfigs and teams stop filing tickets to edit the API server's authentication config."

**Read first**: this spec departs from the PRD in ten places, mostly where the PRD's design would let one tenant act as another or contradicts its own goals. They are listed under [Changes from the PRD](#changes-from-the-prd).

## Terms

- **Federation**: a `WorkloadIdentityFederation` object. It says "tokens from this issuer, for these subjects, authenticate as this ServiceAccount".
- **Issuer / subject / audience**: the `iss`, `sub` and `aud` claims of an OIDC ID token.
- **Shared issuer**: an issuer that signs tokens for many unrelated organisations, such as GitHub Actions or gitlab.com.
- **Issuer settings**: the issuer URL, discovery URL and CA bundle together. Two federations with the same URL but a different discovery URL or CA have different issuer settings.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Trust one repository to deploy as a ServiceAccount (Priority: P1)

A namespace admin on the Vantor claims-api team trusts the `main` branch of their GitHub repository to deploy as `claims-api/deployer`. They create one object in their own namespace. The pipeline then uses the short-lived ID token its CI system already issues, and the stored kubeconfig is deleted.

**Why this priority**: This is the feature. Everything else extends it.

**Independent Test**: With a test issuer, create a ServiceAccount, a RoleBinding and a federation. Present a matching token and confirm the caller has exactly the ServiceAccount's permissions. Present non-matching and forged tokens and confirm they are refused.

**Acceptance Scenarios**:

1. **Given** a federation for subject `repo:vantor/claims-api:ref:refs/heads/main` and ServiceAccount `deployer`, **When** a job on `main` calls the API with a token carrying the federation's audience, **Then** it is authenticated as `system:serviceaccount:claims-api:deployer` with that ServiceAccount's UID and groups.
2. **Given** the same federation, **When** a job on another branch or repository calls the API, **Then** it gets `401`.
3. **Given** a valid token was accepted moments ago, **When** someone sends a token with the same issuer, subject and audience but an invalid signature, **Then** it gets `401`.
4. **Given** a namespace admin with no cluster-wide rights, **When** they create the federation, **Then** it takes effect without a control-plane restart or an operator's involvement.
5. **Given** a user with only `edit` or `view` in the namespace, **When** they try to create, change or delete a federation, **Then** the request is forbidden, but they can read it.
6. **Given** a federation for a shared issuer with no subjects, or with a subject pattern that does not pin an organisation, **When** it is submitted, **Then** it is rejected with a message that says what to add.

---

### User Story 2 - End access quickly (Priority: P1)

A namespace admin or incident responder cuts off a pipeline by deleting the federation or the ServiceAccount.

**Why this priority**: A trust that cannot be withdrawn promptly is no better than the leaked kubeconfig it replaces.

**Independent Test**: Authenticate continuously with an unexpired federated token, remove one thing at a time, and measure how long the token keeps working.

**Acceptance Scenarios**:

1. **Given** a federated token in active use, **When** the federation is deleted, or changed so the token no longer matches, **Then** the token stops working within 60 seconds on every API server.
2. **Given** a federated token in active use, **When** the ServiceAccount is deleted, **Then** the token stops working within 60 seconds and the federation reports `ServiceAccountFound=False`.
3. **Given** the ServiceAccount was deleted, **When** a GitOps tool recreates it, **Then** federated tokens work again without editing the federation and carry the new ServiceAccount's UID.
4. **Given** a token accepted earlier, **When** it passes its expiry time (plus 60 seconds of clock skew), **Then** it is refused, however recently it was accepted.

---

### User Story 3 - Find out why an issuer does not work (Priority: P2)

A developer's workflow gets `401`. They run `kubectl describe workloadidentityfederation` and see whether the API server could reach the issuer, what kind of answer it got, whether the ServiceAccount exists, and which subjects have authenticated recently.

**Why this priority**: The top debugging request. Without it every misconfiguration becomes a platform ticket again.

**Independent Test**: Point federations at issuers that fail in different ways and confirm that a user with only `view` can tell the failures apart from the status.

**Acceptance Scenarios**:

1. **Given** a discovery URL behind a login page, **When** the developer describes the federation, **Then** `IssuerReady` is `False` and the message gives the URL fetched, the HTTP status, the content type, and that JSON was expected.
2. **Given** an issuer whose certificate is not trusted, **When** the developer describes the federation, **Then** the message names the TLS problem.
3. **Given** any failed fetch, **When** the status is read, **Then** it contains no part of the response body or headers.
4. **Given** successful logins, **When** the developer describes the federation, **Then** they see up to 20 recent subjects with last-seen times.

---

### User Story 4 - Central CI team deploys into product namespaces (Priority: P2)

The Stellwerk Delivery Platform team, with `admin` only in `ci-system`, manages federations there that authenticate as the `deployer` ServiceAccount in product teams' namespaces. A product team onboards by creating its `deployer` ServiceAccount, annotated to accept federations from `ci-system`, and its RoleBinding.

**Why this priority**: Two design partners depend on it, but it builds on Story 1 and needs the consent rule to be safe.

**Independent Test**: As a user with `admin` only in `ci-system`, create a federation that references a ServiceAccount in another namespace. Confirm it works only while that ServiceAccount carries the opt-in.

**Acceptance Scenarios**:

1. **Given** `shop/deployer` opts in to federations from `ci-system`, **When** a matching token arrives for a `ci-system` federation that references it, **Then** the caller is authenticated as `system:serviceaccount:shop:deployer`.
2. **Given** a ServiceAccount in another namespace, including `kube-system`, with no opt-in, **When** a federation references it, **Then** no token authenticates through that federation.
3. **Given** a working cross-namespace federation, **When** the product team removes the opt-in, **Then** access ends within 60 seconds.
4. **Given** a federation whose target is missing or has not opted in, **When** the CI team reads its status, **Then** both cases give the same reason and message, so status does not reveal which ServiceAccounts exist elsewhere.
5. **Given** two product teams with one federation each in `ci-system` and overlapping subjects, **When** a job requests a token for one federation's audience, **Then** it authenticates as that federation's ServiceAccount and never the other's.

---

### User Story 5 - Deploy from a build cluster (Priority: P2)

A Vantor build-cluster owner trusts the build cluster's ServiceAccount issuer so a Job there can deploy into the runtime cluster.

**Why this priority**: Replaces a cron job that copies tokens. It needs operator approval of an internal address, which Story 1 does not.

**Independent Test**: Run an issuer on a private address and confirm the federation works only after the operator allows that host.

**Acceptance Scenarios**:

1. **Given** the operator has allowed the build cluster's issuer host, **When** a Job presents a token issued for the federation's audience and a listed subject, **Then** it is authenticated as the referenced ServiceAccount.
2. **Given** an issuer on a private address that the operator has not allowed, **When** a federation names it, **Then** no request reaches that address and `IssuerReady` is `False`, saying the operator must allow the host.
3. **Given** a public issuer that redirects to, or names a key URL on, an address that is not allowed, **When** it is fetched, **Then** the fetch stops before connecting.
4. **Given** an issuer dedicated to the team, **When** the owner lists the subject `*`, **Then** every subject from that issuer is accepted.
5. **Given** a federation that names the cluster's own ServiceAccount issuer, **When** it is submitted, **Then** it is rejected.

---

### User Story 6 - Reuse existing group RoleBindings (Priority: P3)

A Brightline team maps the groups in its internal issuer's token to Kubernetes groups, so existing RoleBindings for `oidc:` groups apply to pipeline runs.

**Why this priority**: Valuable to one partner, and the only story that can add privileges beyond the ServiceAccount.

**Independent Test**: Permit one group for one namespace, then map permitted, unpermitted and `system:` groups and inspect the resulting identity.

**Acceptance Scenarios**:

1. **Given** the operator permits namespace `web` to assert groups starting with `oidc:web-`, **When** a token maps to `oidc:web-deployers`, **Then** the caller has that group and its RoleBindings apply.
2. **Given** the same permission, **When** the mapping also yields `oidc:platform-admins`, **Then** that group is left out and the federation's status says a group was dropped.
3. **Given** any operator setting, **When** a mapping yields `system:masters` or any other `system:` group, **Then** that group is never added.

---

### User Story 7 - Same workflow step on every cluster (Priority: P3)

Stellwerk copies one workflow step into repositories that deploy to any of 140 clusters. Only the server address changes, as it already must.

**Why this priority**: Convenience at scale. Stories 1 to 6 work without it.

**Independent Test**: Use one step against two clusters, changing only the server, then replay the first cluster's token against the second.

**Acceptance Scenarios**:

1. **Given** two clusters with a federation of the same name and namespace, **When** the same step runs against each with only the server changed, **Then** both deployments succeed.
2. **Given** a token obtained for cluster A, **When** it is sent to cluster B, which has an identical federation using the default audience, **Then** cluster B refuses it.
3. **Given** `kubectl create workloadidentityfederation github-main --issuer=github --service-account=deployer --subject=...`, **When** it runs, **Then** it creates the same object as the equivalent manifest.

### Edge Cases

- **Same token matches several federations.** Possible only with custom audiences. The oldest passing federation wins; ties are broken by namespace, then name. Because another namespace could claim the same custom audience, documentation recommends the default audience.
- **Same subject, different token.** Claims such as environment or groups can differ between tokens with the same issuer, subject and audience. Each token is judged on its own claims.
- **Same issuer URL, different discovery URL or CA.** Each federation trusts only keys fetched with its own settings. Tokens valid under one are not valid under the other.
- **Issuer is down.** Previously fetched keys keep working while the status reports the failure. If keys were never fetched, tokens are refused.
- **Flood of tokens with unknown key IDs.** Refetching is rate-limited per issuer, and already known keys keep working.
- **Operator lowers the per-namespace limit.** Existing federations keep working; new ones are refused until the count drops.
- **Token without an ID (`jti`).** Accepted, and the credential ID is omitted.
- **ServiceAccount recreated without its opt-in.** Cross-namespace access stays off until the opt-in is restored.
- **Feature turned off, or downgrade.** Federated tokens stop working; stored objects are ignored.

## Requirements *(mandatory)*

### Functional Requirements

#### Resource and validation

- **FR-001**: The system MUST offer a namespaced resource `WorkloadIdentityFederation` (short name `wif`) in `authentication.k8s.io/v1alpha1`, served only when the `WorkloadIdentityFederation` feature gate is on. The gate is alpha and off by default.
- **FR-002**: `spec.issuer` MUST take a required `https` `url`, and an optional `discoveryURL` and PEM `certificateAuthority` with the same meaning as in `AuthenticationConfiguration`. Many federations MAY use the same issuer URL.
- **FR-003**: A federation MUST NOT name any of the cluster's own ServiceAccount issuers. If its issuer is also configured by the operator, it MUST NOT accept an audience that the operator's authenticator accepts for that issuer. Both rules MUST also hold at authentication time, since operator configuration can change later.
- **FR-004**: `spec.subjects` MUST contain at least one entry. An entry is an exact value or a prefix ending in `*`; `*` is not allowed elsewhere. `*` alone accepts every subject from the issuer.
- **FR-005**: For shared issuers, every subject MUST pin a complete organisation or top-level group, including the delimiter that follows it (`repo:vantor/*` is valid; `*`, `repo:*` and `repo:vantor*` are not). The system MUST treat at least GitHub Actions and gitlab.com as shared, and operators MUST be able to add others.
- **FR-006**: `spec.serviceAccountRef` MUST take a required `name`, validated as any ServiceAccount name is, and an optional `namespace` that defaults to the federation's own. A federation references exactly one ServiceAccount.
- **FR-007**: `spec.claimMappings` MUST support `groups` and `extra`, and `spec.claimValidationRules` MUST be supported, with the same fields, expressions and validation as `AuthenticationConfiguration`. Username and UID MUST NOT be configurable. Reserved Kubernetes `extra` keys MUST be rejected.
- **FR-008**: Expressions written by namespace users MUST have bounded evaluation cost. Exceeding the bound refuses the token for that federation only.
- **FR-009**: The system MUST limit federations per namespace (default 50, set by the operator with `--workload-identity-federation-max-per-namespace`). A refused request MUST state the limit.

#### Audience

- **FR-010**: When `spec.audiences` is empty, the federation MUST accept exactly one default audience that identifies both the cluster and the federation: the operator-configured cluster audience followed by the federation's namespace and name. The effective audience MUST be shown in status.
- **FR-011**: The cluster audience MUST be an operator setting, documented as the cluster's external server URL so that clients can derive the default audience from the server address and the federation's name. While it is unset, federations without explicit audiences MUST be rejected with a message naming the setting.
- **FR-012**: Teams MAY set their own audiences instead. A federation MUST NOT claim another federation's default audience, or the cluster-independent value `kubernetes.io/workload-identity`.

#### Authentication

- **FR-013**: Federation MUST be tried only after every operator-configured token authenticator, including token webhooks, has declined the token. It MUST NOT change the outcome for a token one of them accepts.
- **FR-014**: Every token MUST pass all of these checks before any identity is returned: signature against keys fetched with that federation's own issuer settings; expiry present, and `exp`/`nbf`/`iat` valid with 60 seconds of skew; exact issuer match; audience; subject; and claim validation rules.
- **FR-015**: No identity, cached or otherwise, may be returned on the basis of unverified claims. A cached result MUST be used only for the exact token that produced it, or after the presented token's own signature and time checks pass; in either case, anything derived from claims MUST come from that token's claims.
- **FR-016**: A cached result MUST NOT outlive the token, the configured maximum (`--workload-identity-federation-cache-ttl`, default 15 minutes) or the revocation limit in FR-020.
- **FR-017**: The system MUST evaluate federations with a matching issuer and audience in order of creation time, then namespace, then name, and use the first that passes every check. A failure in one MUST NOT prevent evaluation of the others.
- **FR-018**: Tokens that fail MUST be cheap to refuse: signature verification runs at most once per distinct issuer settings, and expressions run only after signature, time, audience and subject checks pass.
- **FR-019**: The resulting identity MUST match a bound token for the ServiceAccount: username, current UID, and groups `system:serviceaccounts`, `system:serviceaccounts:<namespace>` and `system:authenticated`. It adds permitted mapped groups and extra, `authentication.k8s.io/federation` = `<namespace>/<name>`, and, when the token has an ID, `authentication.kubernetes.io/credential-id` = `JTI=<jti>` of the token presented.
- **FR-020**: Access MUST end within 60 seconds, on every API server, after any of: federation deleted or changed; ServiceAccount deleted; cross-namespace opt-in removed; operator permission withdrawn.
- **FR-021**: A token MUST be refused whenever the referenced ServiceAccount does not exist. There is no grace period. A recreated ServiceAccount of the same name MUST work without editing the federation.
- **FR-022**: Federated tokens MUST be accepted by `TokenReview` with the same identity as direct requests, and only for the API server's own audiences. A review for other audiences MUST NOT succeed.

#### Protection between tenants

- **FR-023**: A federation MUST NOT authenticate as a ServiceAccount in another namespace unless that ServiceAccount carries an annotation naming the federation's namespace, or that specific federation. Wildcards MUST NOT be accepted. The opt-in MUST be checked at authentication time, not only on create.
- **FR-024**: Mapped groups MUST be added only if the operator has permitted that group name or prefix for the federation's namespace. By default none are permitted. Groups starting with `system:` MUST never be added, whatever the operator permits. Unpermitted groups are left out, authentication continues, and the status reports that groups were dropped.
- **FR-025**: An `extra` key that an operator-configured authenticator also sets MUST be left out unless the operator permits it for the federation's namespace, with the same reporting as FR-024.
- **FR-026**: The built-in `admin` role MUST gain create, update, patch and delete on federations; `admin`, `edit` and `view` MUST gain get, list and watch. None of them may write federation status, and status sent in an ordinary create or update MUST be ignored.

#### Issuer fetching

- **FR-027**: The system MUST fetch the discovery document and signing keys on create and update, every 10 minutes, and on an unknown key ID subject to a rate limit. Federations with identical issuer settings MUST share keys and fetches.
- **FR-028**: By default, fetches MUST connect only to public addresses. Private, cluster-internal and Service DNS hosts MUST require the operator to allow the host. Loopback, link-local and cloud metadata addresses MUST always be refused.
- **FR-029**: FR-028 MUST apply to the discovery URL, the key URL and every redirect, and to the address actually connected to, so that a DNS change cannot bypass it. Redirects MUST be limited in number and stay on `https`.
- **FR-030**: Fetches MUST have a time limit and a response size limit. They MUST send no cluster credentials.
- **FR-031**: Allowed hosts ending in `.svc` or `.svc.cluster.local` MUST be reached over the cluster network path, and all others over the API server's own.

#### Status and tooling

- **FR-032**: Status MUST include conditions `IssuerReady` and `ServiceAccountFound`. A failed `IssuerReady` MUST state the URL fetched (without query string or credentials), and either the HTTP status, content type and what was expected instead, or the category of connection or TLS error.
- **FR-033**: Status, events and API errors MUST NOT contain response bodies or headers from a fetch.
- **FR-034**: For a cross-namespace reference, "not found" and "not opted in" MUST be indistinguishable in status. The message MUST explain how to fix either.
- **FR-035**: Status MUST list the 20 most recent distinct subjects that authenticated, with last-seen times. Recording MUST NOT delay authentication and MUST write at most once per minute per federation per API server.
- **FR-036**: `kubectl describe wif` MUST show spec, conditions, effective audience and recent subjects. `kubectl auth whoami` MUST show the federation.
- **FR-037**: `kubectl create workloadidentityfederation NAME` MUST accept `--issuer`, `--service-account`, `--subject` and `--audience`, and expand `github` and `gitlab` to their public issuer URLs.

#### Audit and metrics

- **FR-038**: Audit events for federated requests MUST show the ServiceAccount, the federation, and the external issuer and subject.
- **FR-039**: The system MUST expose authentication results, issuer fetch results and durations, and cache size under the metric names in the PRD. Labels MUST NOT carry issuer, subject or other caller-controlled values.

### Key Entities

- **WorkloadIdentityFederation**: Trust from one issuer's subjects to one ServiceAccount. Holds issuer settings, audiences, subjects, ServiceAccount reference, claim mappings and validation rules. Status holds conditions, effective audience and recent subjects.
- **ServiceAccount**: Existing object that a federated caller becomes. May opt in to federations from other namespaces.
- **Operator federation settings**: Cluster-wide, set by the cluster operator. Cluster audience, per-namespace limit, cache maximum, allowed internal issuer hosts, permitted groups and extra keys per namespace, and additional shared issuers.
- **Issuer state**: Signing keys and last fetch result, shared by federations with identical issuer settings.
- **Recent subject**: An external subject and when it last authenticated through a federation.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A namespace admin can go from no configuration to a successful pipeline deployment from a public CI service in under 5 minutes, with no operator action on a cluster where the feature is set up.
- **SC-002**: A pipeline can deploy with no Kubernetes credential stored in the CI system.
- **SC-003**: After any revocation listed in FR-020, 100% of federated requests are refused within 60 seconds.
- **SC-004**: At 1,000 federated requests per second per API server, with a fresh token on most requests, authentication adds no more than 2 ms at the 99th percentile.
- **SC-005**: In tests covering forged signatures, expired tokens, cross-cluster replay, cross-namespace references without opt-in and unpermitted groups, no attempt gains access or privilege.
- **SC-006**: Using status alone, a user with `view` correctly identifies the cause in every one of these cases: login page instead of JSON, wrong discovery URL, untrusted certificate, unreachable host, host not allowed, missing ServiceAccount.
- **SC-007**: From the audit log alone, a reviewer can tell which external subject made any federated request.
- **SC-008**: One workflow step works against any prepared cluster with only the server address changed.
- **SC-009**: With the feature off, authentication behaviour is unchanged.

## Assumptions

### Changes from the PRD

These need sign-off from the PRD's owners. Each is a decision taken here because no one was available to ask.

| # | PRD | This spec | Why |
|---|-----|-----------|-----|
| 1 | §7.3: cache looked up by unverified `(iss, sub, aud)` before the signature check | Verify first; never return a cached identity for an unverified token (FR-014 to FR-016) | Those claims are guessable. Anyone could forge an unsigned token and become the ServiceAccount for 15 minutes. It would also reuse one token's groups, expiry and credential ID for another. |
| 2 | FR5, story 2: any federation may reference any namespace, with no other grant | The target ServiceAccount must opt in (FR-023) | Otherwise an admin of any one namespace could become any ServiceAccount, including those in `kube-system`. Product teams already create the ServiceAccount, so onboarding gains one annotation, not a step. |
| 3 | §11: 24-hour grace after the ServiceAccount is deleted | No grace (FR-021) | Contradicts G3 and G4: deleting the ServiceAccount would not revoke access. Recreation restores access by itself, so a sync costs a brief failure that pipelines can retry. |
| 4 | FR3: default audience shared by all clusters | Default audience is per cluster and federation (FR-010 to FR-012) | A token sent to one cluster could be replayed by that cluster against the others. The shared value also lets another namespace's older federation capture a team's pipeline. |
| 5 | FR4: empty subjects accept everyone | Subjects required; `*` is explicit and refused for shared issuers (FR-004, FR-005) | Omitting one field with the GitHub issuer would let any GitHub user deploy. |
| 6 | FR6: groups mapped freely | Only operator-permitted groups, never `system:` (FR-024, FR-025) | An expression can return any constant, so a namespace admin could map `system:masters` or another team's group. |
| 7 | FR11, §7.2: first 1 KiB of the response in status | Status code, content type and diagnosis only (FR-032, FR-033) | Lets a namespace user read internal services through the API server. |
| 8 | §7.2: any address, default redirects | Internal hosts need operator approval; redirects are checked (FR-028, FR-029) | The API server sits on a privileged network. Even without the body, status and errors would allow probing it. Redirects still work for GitLab and Azure. |
| 9 | Story 2: one federation per GitHub org for all product teams | One federation per target ServiceAccount (FR-006) | The PRD's own data model has a single reference. With 100+ teams the operator must raise the default limit of 50. |
| 10 | §8: ServiceAccount name is a DNS label | Same rule as ServiceAccount names (FR-006) | Existing ServiceAccount names may contain dots. |

### Consequences to confirm

- **Operator involvement.** Public CI issuers need no per-team ticket once the cluster audience is set. Internal issuers need one approval per host, and group mapping needs one per namespace. This narrows G1 for stories 3 to 6.
- **Workflow step.** The `federated-kubeconfig` action needs the federation's namespace and name as well as the server address, so the PRD's example gains one input. The added input is identical across clusters.
- **Latency.** The PRD's 1.1 ms figure combines signature checks and claim mapping. We assume the 2 ms target is reachable while verifying every new token, by reusing compiled expressions and shared keys. Planning must confirm this with a benchmark; if it fails, the target moves, not FR-014.

### PRD open questions

- `--repo` and `--branch` shortcuts for `kubectl create wif`: not in alpha. `--subject` is enough.
- Recent subjects stay in status, with the write limit in FR-035. Revisit for beta.
- No `spec.paused`. Deleting the federation meets the 60-second limit.
- The name stays `WorkloadIdentityFederation`.

### Scope and dependencies

- Out of scope: replacing `AuthenticationConfiguration.jwt[]`, human SSO, token exchange, any UI, and building the `federated-kubeconfig` action, which lives in another repository. This feature defines the audience format the action relies on.
- An annotation is an adequate opt-in because anyone who can edit a ServiceAccount through the built-in roles can already issue tokens for it.
- The opt-in trusts the named namespace's admins to choose issuers and subjects. A product team that wants less exposure names a specific federation.
- The namespace users who may create federations are not trusted with cluster-wide privileges; the cluster operator is.
- Existing OIDC verification and expression support in the API server will be reused where they meet these requirements.
