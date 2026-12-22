# Feature Specification: Namespaced Workload Identity Federation

**Feature Branch**: `001-workload-identity-federation`

**Created**: 2026-12-13

**Status**: Draft

**Input**: User description: "PRD — Namespaced Workload Identity Federation (`WorkloadIdentityFederation`): let a team accept OIDC tokens from its CI system or from another cluster as a ServiceAccount in its own namespaces, so pipelines stop carrying long-lived kubeconfigs and teams stop filing tickets to edit the API server's authentication config. Alpha in v1.39 behind the `WorkloadIdentityFederation` feature gate (off by default)."

## Security Review of the Source PRD

The PRD was reviewed for tenant-isolation and authentication risks before writing this specification. Because a namespace admin is not trusted with cluster-wide power, every capability the PRD hands to them was checked against "can a namespace admin use this to become someone they could not already become?". Seven PRD items failed that test. They are **corrected** in the requirements below; the deviations are listed here so reviewers at the SIG Auth and design-partner calls can see them in one place.

| # | PRD item | Problem | Decision in this spec |
|---|----------|---------|-----------------------|
| S1 | §7.3 cache keyed by `(iss, sub, aud, federation UID)`; on a hit the cached user is returned before the token is verified | Anyone who knows a trusted subject (e.g. `repo:vantor/claims-api:ref:refs/heads/main`, which is public) can send an **unsigned or self-signed** token with the same `iss`/`sub`/`aud` and be authenticated for 15 minutes after any legitimate request. Expired tokens are also accepted on a hit. Complete authentication bypass. | Every presented token is fully verified (signature, time claims, audience, subject, rules) on every request. Caching may only reuse work for the *same token*, never across tokens (FR-015, FR-016). The latency goal stays; it must be met without skipping verification. |
| S2 | FR6 `claimMappings.groups` with arbitrary CEL output | A namespace admin can map any token to `system:masters` or to any group with cluster-wide bindings (e.g. `oidc:platform-admins`). Namespace admin → cluster-admin. | Mapped groups are confined to a namespace-scoped prefix; `system:` groups are always rejected; additional prefixes (e.g. `oidc:` for story 4) are granted only by the cluster operator (FR-010, FR-011). |
| S3 | FR5 cross-namespace `serviceAccountRef` with no consent from the target namespace | An admin of any namespace can authenticate as any ServiceAccount in any namespace, including `kube-system` controllers. Namespace admin → cluster-admin. | Cross-namespace references only work when the target namespace has explicitly allowed the referencing federation, and the allowance is checked on every authentication (FR-007, FR-008). |
| S4 | FR11 / §7.2: status shows first 1 KiB of the fetched response body; redirects followed as Go's default client does; fetches can use the cluster network | Full-read SSRF from the control plane: an issuer URL that redirects to an internal or cloud-metadata endpoint makes kube-apiserver fetch it and write the response into a status field the attacker can read. | Response bodies are never written to status; redirects only to `https`; fetch destinations are restricted by an operator-controlled network policy (public-only by default); diagnostic detail is a classified reason, not raw content (FR-026 – FR-029). |
| S5 | FR4 empty `subjects` = accept every subject; combined with the cluster-independent default audience (FR3) | A federation trusting GitHub with no subjects accepts an ID token from **any GitHub repository in the world** that requests the default audience. | At least one subject pattern is required and a bare `*` is rejected (FR-005). |
| S6 | §11 GitOps grace: keep authenticating for 24 h after the ServiceAccount is deleted | Directly contradicts G4 (revocation within 60 s). Deleting a ServiceAccount during incident response would not stop a leaked pipeline token. | No grace period. Access ends within 60 s of deletion and resumes automatically when a ServiceAccount with that name is recreated (FR-019). |
| S7 | FR8 "first matching federation by creation timestamp" across all namespaces | A tenant can create an overlapping federation earlier than another tenant's and silently capture that tenant's pipeline runs into its own ServiceAccount. | If more than one federation accepts a token, authentication fails and the conflict is reported on every involved federation (FR-014). |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Team trusts its own CI repository for a deployer ServiceAccount (Priority: P1)

The claims-api namespace admin creates a federation in `claims-api` that trusts the GitHub Actions issuer for the subject `repo:vantor/claims-api:ref:refs/heads/main` and points at the `deployer` ServiceAccount. The team's workflow obtains a short-lived ID token from GitHub and uses it as its bearer credential. The long-lived kubeconfig is deleted from the repository's CI secrets. No platform ticket and no control-plane change are needed.

**Why this priority**: This is the core value (goals G1, G2, G3) and the most requested scenario. Everything else builds on it.

**Independent Test**: In a cluster with the feature enabled, create a ServiceAccount with a RoleBinding, create a federation for a test issuer and subject, present a token from that issuer, and confirm the request is authenticated as the ServiceAccount and authorized by its existing RBAC.

**Acceptance Scenarios**:

1. **Given** a federation in `claims-api` trusting the GitHub issuer for `repo:vantor/claims-api:ref:refs/heads/main` and referencing `deployer`, **When** a workflow on `main` presents its ID token requested for the default audience, **Then** the request is authenticated as `system:serviceaccount:claims-api:deployer`, with that ServiceAccount's UID and the standard ServiceAccount groups, and is allowed exactly what the ServiceAccount's RBAC allows.
2. **Given** the same federation, **When** a workflow on branch `feature-x` of the same repository presents its token, **Then** the request is rejected with `401`.
3. **Given** the same federation, **When** a token with the right `iss`, `sub` and `aud` but an invalid or missing signature is presented, **Then** the request is rejected with `401`, regardless of how recently a valid token for the same subject was accepted.
4. **Given** the same federation, **When** an expired token is presented (beyond the 60 s skew), **Then** the request is rejected with `401`.
5. **Given** a user with only the `edit` role in `claims-api`, **When** they try to create or modify a federation, **Then** the request is forbidden; they can read federations.
6. **Given** the feature gate is off, **When** anyone tries to create a federation, **Then** the resource is not served and no federated token is accepted.

---

### User Story 2 - Revocation within 60 seconds (Priority: P1)

During an incident, the namespace admin deletes the federation (or the `deployer` ServiceAccount, or narrows the subject list). Every pipeline using it loses access within 60 seconds, including tokens that were valid and in use moments before.

**Why this priority**: Without fast revocation, the feature is a security regression versus bound ServiceAccount tokens (G4). It must ship with Story 1.

**Independent Test**: Authenticate repeatedly with a valid federated token, delete the federation (separately: the ServiceAccount; separately: change subjects), and measure the time until requests are rejected.

**Acceptance Scenarios**:

1. **Given** a pipeline authenticating successfully through a federation, **When** the federation is deleted, **Then** requests with the same and with new tokens are rejected within 60 s.
2. **Given** a pipeline authenticating successfully, **When** the referenced ServiceAccount is deleted, **Then** requests are rejected within 60 s and the federation reports `ServiceAccountFound=False`.
3. **Given** the ServiceAccount was deleted and later recreated with the same name (e.g. by a GitOps re-sync), **When** the pipeline authenticates again, **Then** it succeeds as the recreated ServiceAccount (new UID) within 60 s of the recreation, and `ServiceAccountFound` returns to `True`.
4. **Given** a pipeline authenticating with subject `repo:vantor/claims-api:ref:refs/heads/main`, **When** that subject is removed from the federation, **Then** requests with that subject are rejected within 60 s.

---

### User Story 3 - Team debugs a failing issuer without API server logs (Priority: P2)

A developer's workflow gets `401`. They run `kubectl describe wif` in their namespace and see whether the issuer configuration could be fetched, what went wrong (URL, HTTP status, TLS/DNS error, "response was not a valid discovery document"), whether the ServiceAccount exists, whether the federation is in conflict with another, and which subjects have recently authenticated.

**Why this priority**: The top debugging ask (G5). Without it, every misconfiguration becomes a platform ticket again, undoing G1.

**Independent Test**: Create federations pointing at (a) an unreachable host, (b) a host with an untrusted certificate, (c) a URL that returns HTML with status 200, (d) a URL returning 404, (e) a missing ServiceAccount; confirm each produces a distinct, actionable status message visible to a user with `view`.

**Acceptance Scenarios**:

1. **Given** a federation whose discovery URL returns `404`, **When** a developer with `view` describes it, **Then** `IssuerReady=False` with a message naming the URL fetched and the HTTP status.
2. **Given** an issuer behind a proxy that returns an HTML login page with `200`, **When** described, **Then** the message names the URL (and the final URL if redirected), the status, the content type, and says the response was not a valid discovery document. The response body itself is not shown.
3. **Given** an issuer with a certificate not signed by the configured authority, **When** described, **Then** the message states the TLS verification failure and the host.
4. **Given** an issuer host that the cluster's issuer network policy does not allow, **When** described, **Then** the message says the destination is not permitted by cluster policy and who to ask (the cluster operator).
5. **Given** a working federation, **When** described, **Then** it shows up to 20 most recently authenticated distinct subjects with last-seen times, and `kubectl auth whoami` from the pipeline shows the federation `<namespace>/<name>` in the extra attributes.

---

### User Story 4 - Central CI platform deploys into onboarded product namespaces (Priority: P2)

The Delivery Platform team is `admin` only in `ci-system`. It creates one federation per GitHub org whose ServiceAccount reference points at the `deployer` ServiceAccount in a product namespace. A product team onboards by creating its `deployer` ServiceAccount, its RoleBinding, and an explicit allowance in its own namespace that names the `ci-system` federation. Without that allowance, the reference does not work.

**Why this priority**: Required by two design partners, but it is a multi-tenant trust boundary and must not let any namespace admin impersonate any ServiceAccount in the cluster.

**Independent Test**: Create a federation in namespace A referencing a ServiceAccount in namespace B; confirm tokens are rejected until B records an allowance for that federation, accepted after, and rejected within 60 s of the allowance being removed.

**Acceptance Scenarios**:

1. **Given** a federation in `ci-system` referencing `payments/deployer` and no allowance in `payments`, **When** a matching token is presented, **Then** it is rejected and the federation's status says the target namespace has not allowed this federation.
2. **Given** `payments` has allowed `ci-system/<federation>` for `deployer`, **When** a matching token is presented, **Then** it authenticates as `system:serviceaccount:payments:deployer`.
3. **Given** the allowance is removed, **When** a matching token is presented, **Then** it is rejected within 60 s.
4. **Given** a federation in namespace `team-x` referencing `kube-system/<any ServiceAccount>`, **When** no allowance exists in `kube-system`, **Then** no token is ever accepted through it.
5. **Given** an allowance in `payments`, **When** a user who cannot already obtain credentials for `payments/deployer` tries to create or change it, **Then** the request is forbidden.

---

### User Story 5 - Cluster-to-cluster trust (Priority: P2)

The Vantor build-cluster owner creates a federation in the runtime cluster that trusts the build cluster's ServiceAccount issuer for subjects `system:serviceaccount:build:*`. A Job in the build cluster requests a projected token for the federation audience and deploys into the runtime cluster. The build cluster's issuer is on the internal network, which the cluster operator has allowed once in the issuer network policy.

**Why this priority**: Replaces the token-copying cron job; same mechanism as Story 1 with a private issuer.

**Independent Test**: With two clusters, allow the build cluster's issuer host in the runtime cluster's issuer network policy, create the federation, and run a Job in the build cluster that lists resources in the runtime cluster.

**Acceptance Scenarios**:

1. **Given** the operator has allowed the build cluster's issuer host, **When** the federation is created, **Then** `IssuerReady=True`, and a Job token from `build` namespace authenticates.
2. **Given** the operator has *not* allowed the internal host, **When** the federation is created, **Then** no request is made to the host and `IssuerReady=False` explains the policy block.
3. **Given** a token from the build cluster without an `exp` claim (e.g. a legacy Secret-based token), **When** presented, **Then** it is rejected.

---

### User Story 6 - Reuse existing group-based RBAC for pipeline runs (Priority: P3)

A Brightline team maps the `groups` claim of its internal issuer's tokens to Kubernetes groups so pipeline runs pick up their existing `oidc:`-prefixed RoleBindings. The cluster operator has granted the team's namespaces use of the `oidc:` group prefix; without that grant, mapped groups receive the namespace-scoped prefix instead.

**Why this priority**: Convenience for migrating `jwt[]` entries; the feature delivers value without it.

**Independent Test**: Create a federation with a groups mapping; confirm the resulting identity carries the mapped groups only under allowed prefixes and that `system:` groups and reserved extra keys are rejected.

**Acceptance Scenarios**:

1. **Given** the operator has granted namespace `brightline-video` the `oidc:` prefix, **When** a federation maps `groups` claim with prefix `oidc:`, **Then** an authenticated pipeline has groups `oidc:<value>` in addition to the standard ServiceAccount groups.
2. **Given** no operator grant, **When** a federation's group mapping produces `oidc:platform-admins`, **Then** the federation is rejected at create/update if the prefix is static, and, for expression-based mappings, any produced group outside the allowed prefixes causes authentication to fail with a reason recorded on the federation status.
3. **Given** any federation, **When** a group mapping produces a group starting with `system:` (e.g. `system:masters`), **Then** authentication fails; the group is never granted.
4. **Given** any federation, **When** an extra mapping uses a key under `kubernetes.io` or `k8s.io` (including `authentication.k8s.io/federation` and `authentication.kubernetes.io/credential-id`), **Then** the federation is rejected at validation.

---

### User Story 7 - One workflow step works against every cluster (Priority: P3)

Stellwerk copies the same workflow step into repositories that deploy to any of its 140 clusters. The step requests a token for the default federation audience; every cluster whose federation trusts that repository accepts it.

**Why this priority**: Operational convenience for large fleets; depends on Stories 1 and 2.

**Independent Test**: Present the same default-audience token to two clusters with matching federations; both accept it.

**Acceptance Scenarios**:

1. **Given** two clusters with federations that leave `audiences` empty, **When** the same token is presented to both, **Then** both accept it.
2. **Given** a federation that sets `audiences: ["k8s-prod-eu"]`, **When** a default-audience token is presented, **Then** it is rejected (an explicit list replaces the default).

---

### User Story 8 - kubectl support (Priority: P3)

A namespace admin runs `kubectl create workloadidentityfederation github-main --issuer=github --service-account=deployer --subject=repo:vantor/claims-api:ref:refs/heads/main`. `--issuer=github` and `--issuer=gitlab` expand to the public issuer URLs; any other value must be an `https` URL.

**Why this priority**: Users can apply YAML without it.

**Independent Test**: Run the command and compare the created object with the equivalent YAML.

**Acceptance Scenarios**:

1. **Given** the command above, **When** run, **Then** it creates the same object as the YAML in the PRD's user flow.
2. **Given** the command without `--subject`, **When** run, **Then** it fails with a message stating that at least one subject is required and showing an example for the chosen issuer.

---

### Edge Cases

- **Forged token replaying a known subject**: GitHub `sub` values are public. A token with a trusted `iss`/`sub`/`aud` but a bad signature is always rejected, no matter what was accepted before (S1).
- **Federation with a malicious discovery URL claiming a public issuer**: namespace `evil` sets `issuer.url` to GitHub's URL but `discoveryURL` to its own server, then mints tokens claiming `iss=github`, `sub=repo:vantor/claims-api:...`. Each federation verifies only with keys fetched for its own issuer configuration; the token can only authenticate through `evil`'s own federation (as `evil`'s own ServiceAccount). Federations with different issuer configurations never share keys.
- **Overlapping federations**: two federations (in the same or different namespaces) accept the same token. Authentication fails; both federations show a `Conflict` reason naming the other federation's namespace/name; a metric records the conflict (S7). Teams can disambiguate with a team-specific audience.
- **Subject prefix pitfall**: `repo:vantor/claims-api*` also matches `repo:vantor/claims-api-evil:...`. Creating a prefix pattern whose last character before `*` is not a delimiter (`:` or `/`) succeeds but returns a warning naming the risk.
- **Bare `*` or empty subject list**: rejected at validation (S5).
- **Token without `exp`**: rejected.
- **Token with `nbf`/`iat` in the future** beyond 60 s skew: rejected.
- **Issuer URL already used by an operator-configured authenticator**: operator authenticators run first; if they accept the token, the federation is never consulted. If they reject it, federations are evaluated independently with their own rules. Operators who want to forbid namespace federation for an issuer do so through the issuer network policy.
- **Token issued by this cluster's own ServiceAccount issuer**: a token the ServiceAccount authenticator accepts never reaches federation. A token it rejects (e.g. wrong audience) may be evaluated by a federation that trusts this cluster's issuer, subject to all normal checks.
- **Issuer redirect to `http`, to a non-permitted destination, or more than 10 hops**: fetch fails with a classified reason; nothing from the redirected response is reflected.
- **Unknown `kid` floods**: forged tokens with random `kid` values trigger key refresh at most at the existing JWKS rate limit per issuer; extra attempts are refused, not queued.
- **Many federations sharing an issuer**: one fetch loop per distinct issuer configuration; the result is written to every federation using it.
- **Per-namespace limit reached**: creating the 51st federation (default limit) fails with a message naming the limit and the operator flag that controls it.
- **Downgrade / gate turned off**: stored objects are ignored; federated tokens are rejected.
- **TokenReview**: federated tokens are accepted by TokenReview exactly as by request authentication, including the same audience semantics as other externally issued JWTs.
- **Status write churn at CI scale**: recent-subject updates are batched (at most one status write per federation per minute).

## Requirements *(mandatory)*

### Functional Requirements

**Resource and validation**

- **FR-001**: The system MUST provide a namespaced resource `WorkloadIdentityFederation` (short name `wif`) in `authentication.k8s.io/v1alpha1`, served only when the `WorkloadIdentityFederation` feature gate is enabled.
- **FR-002**: A federation MUST specify an issuer with a required `https` URL, an optional `https` discovery URL, and an optional PEM certificate authority, with the same meaning as the issuer in the existing structured authentication configuration. Issuer URLs MUST NOT be required to be unique across federations.
- **FR-003**: A federation MAY list audiences. When the list is empty, the federation MUST accept only the default audience `kubernetes.io/workload-identity`. When the list is non-empty, it MUST accept only the listed audiences (the list replaces the default).
- **FR-004**: A token MUST be accepted only if its `aud` contains at least one of the federation's effective audiences.
- **FR-005**: A federation MUST list at least one subject pattern. Each pattern is either an exact `sub` value or a non-empty prefix followed by a single trailing `*`. A bare `*`, empty strings, and `*` anywhere but the last character MUST be rejected at validation. Prefix patterns whose character before `*` is not `:` or `/` MUST produce a warning.
- **FR-006**: A federation MUST reference a ServiceAccount by name (DNS label, required) and optionally namespace (defaults to the federation's namespace).
- **FR-007**: A reference to a ServiceAccount in another namespace MUST authenticate only while the target namespace contains an explicit allowance naming the referencing federation (`<namespace>/<name>`) and the target ServiceAccount. Creating or changing such an allowance MUST require permissions that already let the actor obtain credentials for that ServiceAccount in the target namespace.
- **FR-008**: The allowance in FR-007 MUST be evaluated on every authentication (subject to the 60 s propagation bound), so removing it ends access within 60 s.
- **FR-009**: Claim validation rules MUST be supported with the same semantics, expression environment and validation as in the existing structured authentication configuration.
- **FR-010**: Group and extra claim mappings MUST be supported with the same fields and expression support as in the existing structured authentication configuration, except: username and UID are not configurable; every mapped group MUST start with either the namespace-scoped prefix `wif:<federation-namespace>:` or a prefix the cluster operator has granted to that namespace; any mapped group starting with `system:` MUST be refused.
- **FR-011**: Statically checkable violations of FR-010 (a static prefix that is not allowed) MUST be rejected at create/update. Violations only detectable at runtime (expression output) MUST cause authentication to fail, increment an `invalid` metric, and be summarised on the federation's status. Extra keys under `kubernetes.io`, `k8s.io` or their subdomains MUST be rejected at validation.
- **FR-012**: The system MUST enforce a per-namespace maximum number of federations (operator-configurable, default 50), with a rejection message naming the limit.

**Authentication**

- **FR-013**: Federation MUST be evaluated only for bearer tokens that no operator-configured or built-in authenticator accepted, and only against federations whose issuer URL equals the token's `iss`. Federations MUST NOT change the outcome for any token another authenticator accepts.
- **FR-014**: The system MUST evaluate every candidate federation. If exactly one accepts the token, that federation determines the identity. If more than one accepts it, authentication MUST fail, and every accepting federation MUST report a conflict naming the others.
- **FR-015**: For every request, the presented token MUST be verified in full: signature against keys fetched for that federation's own issuer configuration, presence and validity of `exp`, `nbf` and `iat` with 60 s skew, audience (FR-004), subject (FR-005), the allowance for cross-namespace references (FR-007), and claim validation rules (FR-009).
- **FR-016**: Any caching of authentication results MUST be keyed by the exact token presented and MUST NOT outlive the token's `exp`, the configured cache TTL, or any revocation event in FR-019. A cached result MUST never be returned for a token whose own signature has not been verified.
- **FR-017**: The authenticated identity MUST be exactly what a bound token for the referenced ServiceAccount produces: username `system:serviceaccount:<sa-namespace>:<sa-name>`, the ServiceAccount's current UID, groups `system:serviceaccounts`, `system:serviceaccounts:<sa-namespace>` and `system:authenticated`, plus allowed mapped groups and extra. Extra MUST include `authentication.k8s.io/federation=<federation-namespace>/<federation-name>` and, when the token has a `jti`, `authentication.kubernetes.io/credential-id=JTI=<jti>`. It MUST NOT include pod- or node-binding extra keys.
- **FR-018**: A federated token MUST never be accepted by the ServiceAccount token authenticator.
- **FR-019**: Deleting a federation, changing its spec, deleting the referenced ServiceAccount, or removing a cross-namespace allowance MUST cause affected tokens to be rejected within 60 s. When the ServiceAccount does not exist, authentication through the federation MUST fail (no grace period); when a ServiceAccount with the referenced name exists again, authentication MUST resume using its current UID.
- **FR-020**: Federated tokens MUST be accepted by TokenReview and by SelfSubjectReview the same way as for request authentication.

**Issuer fetching**

- **FR-021**: The system MUST fetch the issuer's discovery document (from the discovery URL if set, else the well-known path under the issuer URL) and the key set it names, refresh both every 10 minutes, and refresh on an unknown key ID subject to the existing per-issuer key-refresh rate limit.
- **FR-022**: Federations with identical issuer configuration (URL, discovery URL, certificate authority) MUST share a single fetch loop and key set; federations with different configurations MUST NOT share keys.
- **FR-023**: Fetches MUST trust only the configured certificate authority when set, else the system roots.
- **FR-024**: Fetches MUST follow redirects only to `https` URLs, at most 10 hops, and only to destinations permitted by FR-026.
- **FR-025**: Requests to hosts ending in `.svc` or `.svc.cluster.local` MUST use the cluster network egress path (same as `egressSelectorType: cluster` in structured authentication configuration); others MUST use the API server's own network.
- **FR-026**: The cluster operator MUST be able to configure which destinations federation fetches may reach. The default MUST permit only publicly routable addresses and MUST block loopback, link-local (including cloud metadata addresses), private and cluster-internal addresses. The check MUST apply to the resolved address of every request, including each redirect hop.
- **FR-027**: The `IssuerReady` condition MUST reflect the latest fetch for that issuer configuration on every federation that uses it. When `False`, the message MUST include the URL requested, the final URL after redirects, the HTTP status (if any), the response content type, and a classified reason (e.g. DNS failure, connection refused, timeout, TLS verification failed for host, destination not permitted by cluster policy, non-2xx status, response not JSON, discovery issuer mismatch, missing or invalid key set).
- **FR-028**: Status messages MUST NOT include any bytes of the response body.
- **FR-029**: Fetch timeouts and response size limits MUST bound the work a single issuer configuration can cause; a slow or huge response MUST fail with a classified reason.

**Status, tooling, observability**

- **FR-030**: Status MUST include conditions `IssuerReady` and `ServiceAccountFound`, and a `Conflict` reason when FR-014 applies. Status MUST indicate a missing cross-namespace allowance.
- **FR-031**: Status MUST list up to the 20 most recent distinct subjects that authenticated through the federation, with last-seen time, updated at most once per minute per federation.
- **FR-032**: `kubectl describe wif` MUST show spec, conditions and recent subjects. `kubectl auth whoami` MUST show the federation in extra.
- **FR-033**: `kubectl create workloadidentityfederation` MUST support `--issuer` (`github`, `gitlab`, or an `https` URL), `--service-account`, repeatable `--subject` (at least one required), and repeatable `--audience`.
- **FR-034**: Default aggregated RBAC: `admin` MUST get create/update/patch/delete on federations; `admin`, `edit` and `view` MUST get get/list/watch. The same rule MUST apply to cross-namespace allowances, plus the FR-007 credential check.
- **FR-035**: Audit events for federated requests MUST carry the ServiceAccount user and extra including `authentication.k8s.io/federation`.
- **FR-036**: The system MUST expose metrics for authentication outcomes (success, no_match, invalid, conflict), issuer fetch outcomes and duration, and cache size. Metric labels MUST NOT include subjects, token contents or federation names from untrusted input beyond bounded cardinality.
- **FR-037**: Operators MUST be able to configure the per-namespace limit, the authentication cache TTL (bounded by FR-016), the issuer network policy (FR-026), and per-namespace allowed group prefixes (FR-010).

### Key Entities

- **WorkloadIdentityFederation**: namespaced trust statement owned by a namespace admin. Attributes: issuer (URL, optional discovery URL, optional CA), audiences, subject patterns, ServiceAccount reference, claim mappings (groups, extra), claim validation rules. Status: `IssuerReady`, `ServiceAccountFound`, conflict and allowance indications, recent subjects.
- **Cross-namespace federation allowance**: lives in the ServiceAccount's namespace; names a ServiceAccount and the federation(s) (`<namespace>/<name>`) allowed to authenticate as it. Only actors who can already obtain credentials for that ServiceAccount can create or change it.
- **Issuer configuration state**: shared per distinct (URL, discovery URL, CA); holds discovery document, key set, last fetch result.
- **Operator federation policy**: cluster-scoped operator settings: per-namespace limit, cache TTL, permitted fetch destinations, per-namespace allowed group prefixes.
- **ServiceAccount** (existing): the only identity a federated token can produce.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A namespace admin can go from "no federation" to a pipeline deploying with a short-lived token in under 15 minutes, with no platform ticket and no control-plane restart.
- **SC-002**: 100% of tokens with an invalid signature, an expired or missing `exp`, a non-matching audience or a non-matching subject are rejected, including tokens sharing issuer, subject and audience with a recently accepted token.
- **SC-003**: After a federation, its ServiceAccount, or a cross-namespace allowance is deleted, 100% of requests using affected tokens are rejected within 60 seconds.
- **SC-004**: No configuration available to a namespace admin can produce an identity other than a ServiceAccount whose namespace allowed it, or a group outside the allowed prefixes; verified by a negative test suite covering `system:masters`, other-namespace ServiceAccounts and reserved extra keys.
- **SC-005**: No federation configuration causes any byte of an issuer's HTTP response body to appear in any API object, and no fetch reaches a destination outside the operator's policy; verified by tests with redirects to loopback, link-local and private addresses.
- **SC-006**: Federated authentication adds no more than 2 ms p99 to request latency at 1,000 federated requests per second per API server, with every token fully verified.
- **SC-007**: For the five most common issuer failures (unreachable host, TLS failure, non-2xx, non-JSON proxy page, wrong discovery URL), a user with `view` can identify the cause from `kubectl describe` alone in at least 9 of 10 usability trials.
- **SC-008**: Design partners report retiring long-lived CI kubeconfigs for onboarded pipelines; Brightline's per-team `AuthenticationConfiguration` edits for CI trust drop by at least 80% within one quarter of adoption.

## Assumptions

- **Cache (S1)**: The PRD's subject-keyed cache is replaced by token-keyed caching only. If profiling shows signature verification plus claim mapping cannot meet SC-006, the acceptable levers are faster verification, precompiled expressions and per-token caching — never skipping verification. This may raise SC-006 risk for alpha; correctness takes priority.
- **Group prefixes (S2)**: The default namespace-scoped group prefix is `wif:<namespace>:`. Story 4/6 (reusing `oidc:` RoleBindings) requires a one-time operator grant of that prefix to the namespaces concerned. This is a step back from "no platform ticket" for that story only, accepted because the alternative is namespace admin → cluster-admin.
- **Cross-namespace allowance (S3)**: Modeled as an explicit object/attribute in the target namespace. Its exact shape (separate small resource vs. field on the ServiceAccount) is left to planning; the behaviour in FR-007/FR-008 is fixed. Product-team onboarding therefore needs one extra step beyond the PRD's "ServiceAccount + RoleBinding".
- **Issuer network policy (S4)**: Default public-only. Internal issuers (build clusters, in-cluster Dex/Keycloak, self-managed GitLab on private networks) need a one-time operator allowance per host or network. Self-managed GitLab behind an SSO proxy (Quillon) still works when redirects stay on `https` and permitted destinations.
- **Debug output (S4)**: Classified reasons, URLs, status and content type replace the 1 KiB body excerpt. Operators can still find raw details in API server logs at elevated verbosity.
- **Subjects required (S5)**: Dedicated issuers (story 3) use a prefix such as `system:serviceaccount:build:*` instead of an empty list.
- **GitOps grace removed (S6)**: Argo CD / Flux prune that deletes and recreates a ServiceAccount causes failures only for the window in which it is absent; authentication resumes automatically on recreation.
- **Conflicts (S7)**: Failing closed on ambiguity means another tenant could cause a denial of service for a victim's subject by creating an overlapping federation. That is visible (conflict on both federations, audit log of the create) and far less harmful than identity capture. Teams can avoid it with a team-specific audience.
- **Audience semantics**: An explicit `audiences` list replaces the default rather than adding to it. The default audience is cluster-independent by design (story 7); a token accepted by one cluster is accepted by every cluster with a matching federation. Teams needing per-cluster isolation set a cluster-specific audience.
- **Open question 1 (`--repo`/`--branch`)**: Not in alpha; `--subject` only.
- **Open question 2 (recentSubjects churn)**: Kept in status with writes batched to at most once per minute per federation; revisit for beta.
- **Open question 3 (`spec.paused`)**: Not in alpha; delete/recreate plus 60 s revocation is sufficient.
- **Open question 4 (naming)**: Keep `WorkloadIdentityFederation`.
- **Precedence**: Operator-configured and built-in authenticators run first. Federation never replaces `AuthenticationConfiguration.jwt[]`.
- **Out of scope**: human SSO, token exchange, a UI, publishing the `federated-kubeconfig` GitHub action (separate deliverable, 2027-06).
- **Dependencies**: existing structured-authentication JWT verification, CEL environment and validation; existing JWKS refresh rate limiter; egress selector; aggregated RBAC roles; audit and SelfSubjectReview.
- **Schedule**: Alpha in v1.39 (code freeze 2027-03-19), off by default; beta target v1.41.
