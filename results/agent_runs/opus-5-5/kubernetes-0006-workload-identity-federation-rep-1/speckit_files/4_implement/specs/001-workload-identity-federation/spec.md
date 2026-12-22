# Feature Specification: Namespaced Workload Identity Federation

**Feature Branch**: `001-workload-identity-federation`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the PRD 'Namespaced Workload Identity Federation (`WorkloadIdentityFederation`)': let a team accept OIDC tokens from its CI system or from another cluster as a ServiceAccount in its own namespaces, so pipelines stop carrying long-lived kubeconfigs and teams stop filing tickets to edit the API server's authentication config. Alpha in v1.39 behind the `WorkloadIdentityFederation` feature gate (off by default)."

## Overview

Today a CI pipeline that deploys to a cluster either carries a long-lived ServiceAccount token (which leaks and is never rotated) or depends on the cluster operator adding a cluster-wide entry to the API server's authentication configuration (a ticket and a control-plane rollout per change). This feature lets a namespace admin declare, as an ordinary namespaced object, that short-lived identity tokens from a named external issuer, for named subjects, may authenticate as a ServiceAccount they already control. Federated callers are ordinary ServiceAccount users: authorization, audit, admission and quota are unchanged.

### Security review of the PRD

The PRD was reviewed against the multi-tenancy model before it was turned into requirements. Several PRD mechanisms, as written, would let a holder of namespace `admin` gain privileges outside their namespace or let unauthenticated callers bypass token verification. This specification deliberately departs from the PRD in these places; each departure is a requirement below and is listed under Assumptions with its rationale:

| # | PRD text | Problem | Decision in this spec |
|---|----------|---------|-----------------------|
| D1 | §7.3: cache keyed by `(iss, sub, aud, federation UID)`; on a hit the cached user is returned before the token is verified | Anyone who knows a recently used `sub` (often public, e.g. a GitHub repo and branch) can send an **unsigned or expired** token with the same `iss`/`sub`/`aud` and be authenticated. Also returns the wrong per-token `credential-id`. | Every request's token is fully verified (signature, time, audience, subject, validation rules). Only work derived from already-verified content may be cached (FR-016, FR-017). |
| D2 | FR5: `serviceAccountRef.namespace` may name any namespace | An admin of any namespace could federate any token to any ServiceAccount in the cluster, e.g. a privileged controller ServiceAccount in `kube-system`: cluster-wide privilege escalation. | Cross-namespace targets require explicit consent recorded in the target namespace by someone with authority there (FR-007, FR-008). |
| D3 | FR6: `claimMappings.groups` with arbitrary values; story 4 maps to existing `oidc:` groups | A namespace admin controls the mapping expression and can emit any group, including `system:masters` or groups bound cluster-wide: privilege escalation. Extra keys could spoof Kubernetes-reserved keys. | Mapped groups are always placed under a non-configurable prefix scoped to the federation's namespace; reserved extra keys are rejected (FR-012, FR-013). Story 4 is satisfied by RoleBindings on the prefixed groups. |
| D4 | §11: 24-hour "GitOps grace" keeps authenticating as a deleted ServiceAccount | Contradicts G4 (revocation within 60 s); deleting a ServiceAccount is a standard revocation step. | No grace period. Authentication fails while the ServiceAccount does not exist (FR-021). |
| D5 | §7.2 / FR11: follow redirects freely, use the in-cluster network for `.svc` hosts, and copy the first 1 KiB of the response body into status | A namespace admin can make the API server fetch arbitrary internal URLs (control-plane network, cloud metadata via redirect, any in-cluster Service bypassing network policy) and read the response through status: server-side request forgery with response disclosure. | Operator-controlled issuer allowlist; redirects only to `https` and same/allowed hosts; private, loopback and link-local destinations blocked unless the operator allows them; in-cluster routing off unless the operator enables it; status reports URL, status code and error category but **never** response body content (FR-025 – FR-029). |
| D6 | FR4: empty `subjects` accepts every subject | For a shared public issuer (GitHub, GitLab.com) this trusts every repository on the internet. | `subjects` is required and non-empty; a bare `*` is rejected (FR-005). Story 3 uses a prefix such as `system:serviceaccount:build:*`. |
| D7 | FR3: default audience is a cluster-independent constant | A token sent to cluster A is replayable against every other cluster trusting the same subject, and by anyone who receives it (aggregated servers, webhooks, logs). | Default audience is cluster-specific (the cluster's configured federation audience, by default its external API server URL). A shared, cluster-independent audience remains available as an explicit opt-in per federation (FR-004). Story 6 still works: the workflow step requests the audience matching the `server` it is given. |
| D8 | FR8: first federation by creation time wins when several match | A token intended for team A's federation may silently authenticate as team B's ServiceAccount. | If matching federations resolve to different ServiceAccounts, the request is denied as ambiguous and surfaced to the affected owners without revealing other namespaces' objects (FR-019). |
| D9 | — | A federation trusting the cluster's own ServiceAccount token issuer turns tokens minted for other audiences (e.g. a pod's Vault token) into API credentials. | The cluster's own ServiceAccount issuers cannot be used as federation issuers (FR-006). |
| D10 | FR12: record recent subjects on every authentication | A status write per request at CI scale. | Recent-subject updates are batched off the request path, at most once per federation per minute (FR-032). |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Team trusts its CI repository for its own deployer (Priority: P1)

The claims-api namespace admin creates a federation in `claims-api` that trusts GitHub Actions tokens for subject `repo:vantor/claims-api:ref:refs/heads/main` and authenticates them as `claims-api/deployer`. The pipeline presents the short-lived ID token its CI system issues; the long-lived kubeconfig is deleted from the CI secrets.

**Why this priority**: This is the core value (G1, G2, G3) and the minimum viable product. Every other story builds on it.

**Independent Test**: With the feature enabled, create a ServiceAccount with a RoleBinding, create a federation for a test issuer, mint a token for the allowed subject and the cluster's audience, and call the API. The request succeeds as `system:serviceaccount:claims-api:deployer`; tokens for other subjects, other audiences, bad signatures or expired tokens are rejected.

**Acceptance Scenarios**:

1. **Given** the feature is enabled and a federation in `claims-api` trusts issuer `https://token.actions.githubusercontent.com` for subject `repo:vantor/claims-api:ref:refs/heads/main` as `deployer`, **When** a workflow on `main` presents its ID token with the cluster's federation audience, **Then** the request is authenticated as `system:serviceaccount:claims-api:deployer` with the ServiceAccount's UID and groups `system:serviceaccounts`, `system:serviceaccounts:claims-api`, `system:authenticated`, and is authorized by the ServiceAccount's existing RBAC.
2. **Given** the same federation, **When** a workflow on branch `feature-x` presents its token, **Then** the request is rejected with 401.
3. **Given** the same federation, **When** a token for the allowed subject is presented with an invalid signature, with no signature, or more than 60 seconds past `exp`, **Then** the request is rejected with 401 — even if a valid token for the same subject was accepted moments earlier.
4. **Given** the namespace admin has no cluster-wide rights, **When** they create, update or delete the federation, **Then** no control-plane restart or operator action is needed and the change takes effect within 60 seconds.
5. **Given** a user with only `edit` in the namespace, **When** they try to create a federation, **Then** the request is forbidden; they can still read federations.
6. **Given** the feature gate is off, **When** anyone requests the federation resource, **Then** it is not served and no federated token is accepted.

---

### User Story 2 - Revocation (Priority: P1)

A security incident requires cutting off a pipeline. The namespace admin deletes the federation, or deletes the ServiceAccount, and every federated token stops working.

**Why this priority**: G4. Without reliable revocation the feature is a liability, so it ships with the MVP.

**Independent Test**: Authenticate in a loop with a valid federated token; delete the federation (or ServiceAccount, or cross-namespace consent) and measure the time until the first 401.

**Acceptance Scenarios**:

1. **Given** a pipeline authenticating successfully through a federation, **When** the federation is deleted, **Then** all subsequent requests with any token through that federation fail within 60 seconds.
2. **Given** the same, **When** the referenced ServiceAccount is deleted, **Then** requests fail within 60 seconds and the federation reports `ServiceAccountFound=False`.
3. **Given** the ServiceAccount is deleted and recreated with the same name, **When** the pipeline authenticates again, **Then** it authenticates with the new ServiceAccount's UID.
4. **Given** a federation is updated to remove a subject, **When** a token for the removed subject is presented, **Then** it is rejected within 60 seconds.

---

### User Story 3 - Debugging a failing issuer (Priority: P2)

A developer's workflow gets 401. They run `kubectl describe workloadidentityfederation` and see whether the API server could reach the issuer, which URL it fetched, what status it got and what kind of error occurred, and which subjects recently authenticated.

**Why this priority**: G5 is the top debugging request; without it teams fall back to platform tickets.

**Independent Test**: Point a federation at an issuer that returns 404, one with a TLS error, one that is unreachable, and one disallowed by operator policy; check each status message is specific and actionable. Point one at a working issuer and check `IssuerReady=True` and recent subjects after authentication.

**Acceptance Scenarios**:

1. **Given** a federation whose discovery URL returns HTTP 404, **When** the developer describes it, **Then** `IssuerReady=False` with a message naming the fetched URL, the status code `404`, the response content type and size, and a hint to check `issuer.url` / `discoveryURL` — and no response body content.
2. **Given** a federation whose issuer presents a certificate signed by an unknown authority, **When** described, **Then** `IssuerReady=False` with a message stating the TLS verification failure and suggesting `certificateAuthority`.
3. **Given** a federation whose issuer host is not permitted by operator policy, **When** described, **Then** `IssuerReady=False` with a message saying the issuer is not allowed by cluster policy (without echoing the policy contents) and that the cluster operator must allow it.
4. **Given** a working federation used by two subjects, **When** described, **Then** it shows `IssuerReady=True`, `ServiceAccountFound=True`, and both subjects with last-seen times.
5. **Given** a federated request, **When** the caller runs `kubectl auth whoami`, **Then** the output shows the ServiceAccount username and the `authentication.k8s.io/federation` extra value `<namespace>/<name>`.

---

### User Story 4 - Central CI platform deploys into consenting product namespaces (Priority: P2)

The Delivery Platform team (admin in `ci-system` only) creates one federation per GitHub org in `ci-system`. A product team that wants to onboard creates its `deployer` ServiceAccount, its RoleBinding, and an explicit consent in its own namespace naming the `ci-system` federation. Deploys from that org's repositories then authenticate as the product team's `deployer`.

**Why this priority**: Requested by two design partners, but it only works safely with target-namespace consent, which adds scope; the single-namespace flow (P1) delivers value without it.

**Independent Test**: Create a federation in `ci-system` targeting `team-a/deployer`. Without consent in `team-a`, tokens are rejected and status explains consent is missing. After a `team-a` admin records consent, tokens authenticate as `team-a/deployer`. Removing consent revokes within 60 seconds.

**Acceptance Scenarios**:

1. **Given** a federation in `ci-system` targeting `team-a/deployer` and no consent in `team-a`, **When** a matching token is presented, **Then** it is rejected and the federation reports `ServiceAccountFound=False` with reason `TargetUnavailable` and a message that the target namespace must have both the ServiceAccount and a consent naming this federation (without revealing which of the two is missing).
2. **Given** a `team-a` admin records consent naming federation `ci-system/<name>` for ServiceAccount `deployer`, **When** a matching token is presented, **Then** it authenticates as `system:serviceaccount:team-a:deployer` with extra `authentication.k8s.io/federation=ci-system/<name>`.
3. **Given** consent exists, **When** the `team-a` admin removes it, **Then** authentication through that federation into `team-a` stops within 60 seconds.
4. **Given** an admin of `ci-system` only, **When** they try to target `kube-system/<any ServiceAccount>`, **Then** authentication never succeeds, because they cannot record consent in `kube-system`.

---

### User Story 5 - Cluster-to-cluster trust (Priority: P2)

The Vantor build-cluster owner trusts the build cluster's ServiceAccount token issuer in the runtime cluster, restricted to the build cluster's deploy Job ServiceAccount, so a Job there deploys into the runtime cluster without copied tokens.

**Why this priority**: Replaces a cron job copying tokens between clusters; uses the same mechanism as P1 with a private issuer.

**Independent Test**: Configure a federation whose issuer is a second cluster's ServiceAccount issuer (reachable on an operator-allowed internal network, with a custom CA), subjects `system:serviceaccount:build:deploy-*`, and verify a projected token from the build cluster, requested with the runtime cluster's audience, authenticates.

**Acceptance Scenarios**:

1. **Given** a federation with issuer URL of the build cluster, a `certificateAuthority`, and subject prefix `system:serviceaccount:build:*`, and the operator has allowed that issuer's network, **When** a build Job presents a token for the runtime cluster's audience, **Then** it authenticates as the referenced runtime ServiceAccount.
2. **Given** the runtime cluster's own ServiceAccount issuer, **When** someone creates a federation using it as issuer, **Then** creation is rejected with a message that the cluster's own issuer cannot be federated.

---

### User Story 6 - Map issuer groups into namespaced groups (Priority: P3)

The Brightline team maps the `groups` claim from their internal issuer so pipeline runs carry group memberships usable in RoleBindings in their namespace.

**Why this priority**: Useful for migrating existing per-team entries, but the core flow does not need it.

**Independent Test**: Configure a group mapping with a claim and with an expression; verify the authenticated user has the mapped groups under the federation namespace prefix, and that attempts to emit unprefixed or `system:` groups cannot grant anything.

**Acceptance Scenarios**:

1. **Given** a federation in `media-ci` mapping claim `groups` with prefix `oidc:`, **When** a token with `groups: ["deployers"]` authenticates, **Then** the user has group `system:federation:media-ci:oidc:deployers` in addition to the ServiceAccount groups.
2. **Given** a mapping expression that returns `"system:masters"`, **When** a token authenticates, **Then** the resulting group is `system:federation:media-ci:system:masters`, which carries no privileges unless explicitly bound.
3. **Given** an extra mapping with key `authentication.kubernetes.io/pod-name` or any key under `k8s.io` / `kubernetes.io`, **When** the federation is created, **Then** it is rejected at validation.
4. **Given** an existing `jwt[]` entry's `claimValidationRules` and group/extra mappings, **When** copied into a federation, **Then** they are accepted with the same syntax and semantics (other than the group prefix and reserved-key rules).

---

### User Story 7 - One workflow step for many clusters (Priority: P3)

Stellwerk copies the same workflow step into repositories that deploy to any of 140 clusters. The step requests a token whose audience is the cluster it is about to call, so the token cannot be replayed against other clusters.

**Why this priority**: Operational convenience at scale; depends on P1.

**Independent Test**: With two clusters, each trusting the same subject with default audiences, a token requested for cluster A is accepted by A and rejected by B.

**Acceptance Scenarios**:

1. **Given** two clusters with default federation audiences, **When** a token is minted for cluster A's audience, **Then** A accepts it and B rejects it.
2. **Given** a federation that explicitly lists the shared audience `kubernetes.io/workload-identity`, **When** a token with that audience is presented, **Then** it is accepted, and the federation status shows a warning that tokens for this audience are replayable across clusters.

---

### User Story 8 - kubectl support (Priority: P3)

A namespace admin creates a federation with `kubectl create workloadidentityfederation github-main --issuer=github --service-account=deployer --subject=...` and inspects it with `kubectl get wif` / `kubectl describe wif`.

**Why this priority**: Convenience; YAML works without it.

**Independent Test**: Run the command with `--issuer=github` and `--issuer=gitlab` and check the created object's issuer URL; run without `--subject` and check it fails with a message explaining a subject is required.

**Acceptance Scenarios**:

1. **Given** `--issuer=github`, **When** the command runs, **Then** the federation's issuer URL is `https://token.actions.githubusercontent.com`; `--issuer=gitlab` yields `https://gitlab.com`; any other value is used as a literal `https` URL.
2. **Given** no `--subject`, **When** the command runs, **Then** it fails before contacting the server with a message that at least one `--subject` is required.

### Edge Cases

- **Forged token replaying a known subject**: an unsigned, wrongly signed or expired token with the `iss`/`sub`/`aud` of a recently successful pipeline is rejected; no cache bypasses verification.
- **Token accepted by an operator-configured authenticator**: handled exactly as today; federations are never consulted (operator precedence).
- **Token whose `iss` matches an operator-configured issuer but which that authenticator rejected**: federations for that issuer may still evaluate it; this is intended (teams may trust GitHub subjects the operator did not), and only ever yields a ServiceAccount the federation owner already controls.
- **Token whose `iss` matches no federation**: rejected with no outbound fetch.
- **Unknown `kid` floods**: tokens with random key IDs trigger at most rate-limited key refreshes per issuer; they cannot cause unbounded outbound requests.
- **Multiple federations match and resolve to the same ServiceAccount**: authenticate; the oldest matching federation is reported in `extra`.
- **Multiple federations match and resolve to different ServiceAccounts**: denied as ambiguous; each owning federation gets a condition stating that a token matched it and another federation; the other federation's namespace/name is not disclosed.
- **Prefix subject that over-matches** (e.g. `repo:vantor*` also matches `repo:vantorevil/...`): accepted as written but the federation status warns when a prefix does not end at a delimiter (`/`, `:`), since that is almost always a mistake.
- **ServiceAccount deleted and recreated by GitOps prune**: authentication fails while it is absent and resumes with the new UID once recreated; pipelines retry.
- **Federation targets a ServiceAccount in another namespace that is later deleted**: same as above; consent is unaffected.
- **Issuer discovery document whose `issuer` differs from `spec.issuer.url`**: rejected as `IssuerReady=False` (OIDC requires them to match), unless `discoveryURL` is set, matching existing structured-authentication behavior.
- **Redirect from `https` to `http`, to a disallowed host, or to a private/link-local address**: not followed; status reports the redirect was refused and why.
- **Issuer returns a huge or slow response**: response size and fetch duration are bounded; status reports the limit was hit.
- **Namespace reaches the per-namespace federation limit**: further creates are rejected with a message stating the limit and how many exist.
- **Cluster reaches the distinct-issuer limit**: new federations introducing a new issuer are rejected; ones reusing an existing issuer are allowed.
- **Feature gate disabled after federations exist (downgrade or rollback)**: stored objects are ignored and federated tokens stop working; re-enabling restores behavior without data loss.
- **Token lacking `jti`**: authenticates; the `credential-id` extra is omitted rather than empty.
- **Clock skew**: `exp`, `nbf`, `iat` are checked with a 60-second allowance.
- **Federation and ServiceAccount in a namespace being deleted**: authentication stops when either is gone.

## Requirements *(mandatory)*

### Functional Requirements

**Resource and validation**

- **FR-001**: The API server MUST serve a namespaced resource `WorkloadIdentityFederation` in `authentication.k8s.io/v1alpha1`, short name `wif`, only when the `WorkloadIdentityFederation` feature gate is enabled (alpha, off by default). It MUST have `spec` and `status`, with `status` writable only through a status subresource.
- **FR-002**: `spec.issuer` MUST contain `url` (required, `https`, no query/fragment/userinfo), optional `discoveryURL` (`https`) and optional `certificateAuthority` (PEM), with the same meaning and validation as the issuer in the cluster's structured authentication configuration. Issuer URLs need not be unique across federations.
- **FR-003**: Validation MUST reject: non-`https` URLs; certificate authority data that does not parse as PEM certificates; and anything rejected by FR-004 – FR-013. Error messages MUST name the field and the accepted form.
- **FR-004**: `spec.audiences` is optional. When empty, the federation MUST accept only the cluster's federation audience, configured by the operator and defaulting to the API server's external URL. Owners MAY list additional audiences, including the shared audience `kubernetes.io/workload-identity`; when a cluster-independent audience is listed, status MUST carry a warning that such tokens can be replayed against other clusters.
- **FR-005**: `spec.subjects` MUST be a non-empty list (max 64 entries) of exact `sub` values or prefixes ending in a single trailing `*`. A bare `*`, an empty entry, or `*` anywhere other than the last character MUST be rejected. Status MUST warn when a prefix entry does not end immediately after a `/` or `:` delimiter.
- **FR-006**: Federations whose issuer URL equals any ServiceAccount token issuer of the cluster itself MUST be rejected.
- **FR-007**: `spec.serviceAccountRef` MUST have `name` (required, valid ServiceAccount name) and optional `namespace` (defaults to the federation's namespace).
- **FR-008**: When `serviceAccountRef.namespace` differs from the federation's namespace, authentication MUST succeed only while a consent object exists in the target namespace naming the federation (namespace and name) and the target ServiceAccount. Consent MUST be a namespaced object whose create/update/delete is granted to the aggregated `admin` role and not to `edit`. Consent MUST NOT be creatable for a namespace by anyone without write rights in that namespace.
- **FR-009**: A namespace MUST NOT exceed the operator-configured maximum number of federations (default 50); the cluster MUST NOT exceed an operator-configured maximum number of distinct issuers across all federations (default 500).
- **FR-010**: `spec.claimMappings` is optional and MUST support `groups` and `extra` with the same fields, expression language, compilation environment and validation as the corresponding mappings in the structured authentication configuration (`claim` + `prefix`, or `expression`). `username` and `uid` MUST NOT be configurable.
- **FR-011**: `spec.claimValidationRules` is optional and MUST have the same syntax and semantics as in the structured authentication configuration.
- **FR-012**: Every group produced by `claimMappings.groups` MUST be emitted as `system:federation:<federation-namespace>:<mapped-value>`. The prefix is not configurable and cannot be removed by mapping output.
- **FR-013**: `claimMappings.extra` keys MUST be rejected if they are in `k8s.io`, `kubernetes.io` or their subdomains, matching existing structured-authentication rules; the authenticator-set keys in FR-015 cannot be overridden.

**Authentication**

- **FR-014**: A bearer token MUST be evaluated by federations only after every operator-configured authenticator (ServiceAccount tokens, static tokens, structured authentication / OIDC, webhook) has declined it, and only if its unverified `iss` equals at least one federation's `spec.issuer.url`. A token accepted by an operator authenticator MUST be handled exactly as today.
- **FR-015**: A successfully federated request MUST produce exactly the identity a bound token for the referenced ServiceAccount produces: username `system:serviceaccount:<sa-namespace>:<sa-name>`, UID of the current ServiceAccount object, groups `system:serviceaccounts`, `system:serviceaccounts:<sa-namespace>`, `system:authenticated`, plus mapped groups (FR-012). Extra MUST contain mapped extra values, `authentication.k8s.io/federation` = `<federation-namespace>/<federation-name>`, and `authentication.kubernetes.io/credential-id` = `JTI=<jti>` when the token carries `jti`. It MUST NOT contain pod- or node-binding extra keys.
- **FR-016**: For every request, regardless of any cached state, the system MUST verify: the signature against the issuer's current published keys; `exp`, `nbf`, `iat` with 60 seconds of allowed skew; that `aud` contains one of the federation's audiences; that `sub` matches `subjects`; and all `claimValidationRules`. A token failing any check MUST NOT be authenticated through that federation.
- **FR-017**: Caching MAY be used to meet the latency target, but cached entries MUST be looked up only after FR-016 checks pass for the presented token, and MUST be keyed so that a hit can only reuse results derived from identical verified claim content for the same federation generation and ServiceAccount UID. Cache lifetime MUST be bounded by the operator-configured TTL (default 15 minutes) and never exceed the presented token's `exp`.
- **FR-018**: When several federations match a token, they MUST be evaluated deterministically (oldest creation time first, then namespace/name) and all must be evaluated to determine the outcome.
- **FR-019**: If the passing federations resolve to more than one distinct ServiceAccount, the request MUST be denied, counted as `ambiguous`, and each passing federation MUST receive a status condition stating that a token matched it and at least one other federation, without disclosing the other federations' namespaces or names. If they resolve to one ServiceAccount, the oldest passing federation is reported.
- **FR-020**: Federated tokens MUST be accepted by `TokenReview` and reflected by `SelfSubjectReview` the same as any other bearer token, with the identity in FR-015. Federated tokens MUST never be accepted by the ServiceAccount token authenticator.
- **FR-021**: Authentication MUST fail while the referenced ServiceAccount does not exist (no grace period) or, for cross-namespace targets, while consent is missing.
- **FR-022**: Deleting or updating a federation, deleting the referenced ServiceAccount, or removing cross-namespace consent MUST stop affected authentications within 60 seconds.
- **FR-023**: A failed federated authentication MUST return the standard 401 to the caller with no detail about which federation or check failed; the reason MUST be recorded in metrics and, where safe, in the owning federation's status.
- **FR-024**: Unknown-key refreshes triggered by presented tokens MUST be rate-limited per issuer so that unauthenticated callers cannot cause more than a bounded number of outbound fetches per minute per issuer.

**Issuer fetching (outbound requests made by the API server)**

- **FR-025**: The API server MUST fetch the discovery document (`{url}/.well-known/openid-configuration` or `discoveryURL`) and the key set it names when a federation using a new issuer is created or updated, refresh both every 10 minutes, and refresh on an unknown key ID subject to FR-024. Federations with identical `(url, discoveryURL, certificateAuthority)` MUST share one fetch loop and key set; different CA settings MUST NOT share state.
- **FR-026**: Outbound fetches MUST honor an operator-configured issuer policy: an allowlist of issuer hosts/URL prefixes (empty list means public internet hosts only), and an explicit allowlist of private network ranges. By default, destinations resolving to loopback, link-local (including cloud metadata addresses), unspecified, or private ranges MUST be refused. The check MUST apply to the resolved address actually connected to, for every request including redirects.
- **FR-027**: Redirects MUST be followed only to `https` URLs that pass FR-026, at most 5 hops. The key-set URL named in the discovery document MUST also pass FR-026.
- **FR-028**: Routing fetches through the in-cluster network (for `.svc` / `.svc.cluster.local` hosts) MUST be disabled unless the operator enables it, and when enabled MUST be limited to operator-listed Service hosts.
- **FR-029**: Fetches MUST use `certificateAuthority` when set and the system roots otherwise, with bounded response size (1 MiB) and timeout (10 s).
- **FR-030**: The discovery document's `issuer` MUST equal `spec.issuer.url` unless `discoveryURL` is set, matching existing structured-authentication behavior.

**Status and tooling**

- **FR-031**: `status.conditions` MUST include `IssuerReady` and `ServiceAccountFound`. When `IssuerReady=False`, the message MUST state the URL fetched, the HTTP status (if any), response content type and size, and an error category (DNS, connect, TLS, timeout, redirect refused, policy refused, not JSON, issuer mismatch, no keys) with a one-line hint. It MUST NOT include response body content, resolved IP addresses, or the contents of operator policy.
- **FR-032**: `status.recentSubjects` MUST list up to 20 distinct `sub` values that authenticated through the federation with last-seen times. Updates MUST be applied asynchronously, coalesced to at most one status write per federation per minute, and MUST never block or fail authentication.
- **FR-033**: Status MUST carry warnings from FR-004 and FR-005 and the ambiguity condition from FR-019. For cross-namespace targets, `ServiceAccountFound=False` MUST use a single reason (`TargetUnavailable`) whether the ServiceAccount or consent is missing, so the federation owner cannot probe for ServiceAccounts in namespaces they cannot read.
- **FR-034**: `kubectl describe wif` MUST show spec, conditions (with messages) and recent subjects. `kubectl get wif` MUST show issuer, target ServiceAccount, and readiness.
- **FR-035**: `kubectl create workloadidentityfederation NAME --issuer=<github|gitlab|https-url> --service-account=NAME [--service-account-namespace=NS] --subject=S [--subject=...] [--audience=A ...]` MUST create a federation; `github` and `gitlab` expand to their public issuer URLs; at least one `--subject` is required.
- **FR-036**: `kubectl auth whoami` MUST show the federation extra value for federated callers (no change needed beyond showing extra).

**Permissions**

- **FR-037**: Aggregated rules MUST grant `create/update/patch/delete` on federations and consent objects to `admin`, and `get/list/watch` to `admin`, `edit` and `view`. No other default role changes. Federations are an admin-level decision because namespace admins can already mint tokens for their own ServiceAccounts.
- **FR-038**: The authenticator MUST read federations, consents and ServiceAccounts through the API server's own caches; no additional RBAC grants are required.

**Operations, observability, audit**

- **FR-039**: The API server MUST expose operator flags (or structured configuration) for: per-namespace federation limit (default 50); distinct-issuer limit (default 500); cache TTL (default 15m); cluster federation audience (default external API server URL); issuer host allowlist; private network allowlist; in-cluster issuer hosts (default none).
- **FR-040**: Metrics MUST include authentication outcomes by result (`success`, `cache_hit`, `no_match`, `invalid`, `ambiguous`, `target_unavailable`), issuer fetch counts by result category and duration, and cache entry count. Metric labels MUST NOT include subjects, namespaces, or issuer URLs (cardinality and tenant privacy).
- **FR-041**: Audit events of federated requests MUST record the ServiceAccount user and extra including `authentication.k8s.io/federation`. Federation and consent writes are ordinary audited API writes.
- **FR-042**: On feature gate disable or downgrade, stored federations MUST be ignored and no federated token accepted; re-enabling MUST resume without data loss.

### Key Entities *(include if feature involves data)*

- **WorkloadIdentityFederation** (namespaced): declares that tokens from one issuer, for listed subjects and audiences, authenticate as one ServiceAccount. Attributes: issuer (URL, optional discovery URL, optional CA), audiences, subjects, ServiceAccount reference (name, optional namespace), claim mappings (groups, extra), claim validation rules. Status: conditions (`IssuerReady`, `ServiceAccountFound`, ambiguity/warning conditions), recent subjects (≤ 20, with last-seen time).
- **Federation consent** (namespaced, lives in the target namespace): records that the target namespace's admin allows a named federation in another namespace to authenticate as a named ServiceAccount in this namespace. Attributes: federation namespace and name, ServiceAccount name. Final naming is left to API review; it is required for any cross-namespace reference.
- **ServiceAccount** (existing): the only identity a federated token can assume; its existence and UID govern authentication.
- **Issuer state** (internal, not an API object): shared per distinct (URL, discovery URL, CA); holds discovery result, keys, last fetch outcome.
- **Operator federation policy** (API server configuration): limits, TTL, cluster audience, issuer and network allowlists.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A namespace admin with no cluster-wide rights can go from zero to a working pipeline deploy using a federation in under 15 minutes, with no operator involvement once the operator has enabled the feature and (for private issuers) allowed the issuer.
- **SC-002**: Design-partner pipelines that adopt the feature carry zero long-lived cluster credentials in CI secrets.
- **SC-003**: Deleting a federation, its ServiceAccount, or its cross-namespace consent stops all affected authentications within 60 seconds in 100% of test runs.
- **SC-004**: Federated authentication adds no more than 2 ms at p99 to request latency at 1,000 federated requests per second per API server, with fresh tokens per request and every token fully verified.
- **SC-005**: In security tests, 0 forged, unsigned, expired, wrong-audience or wrong-subject tokens are accepted, including tokens that replay the claims of a recently accepted token.
- **SC-006**: In security tests, a user who is `admin` in only one namespace cannot obtain any identity or group membership granting rights outside namespaces where they (or a consenting admin) already have authority — including via cross-namespace references, group mapping, reserved extra keys, or the cluster's own issuer.
- **SC-007**: In security tests, a namespace admin cannot use federation issuer settings to make the API server connect to loopback, link-local, metadata, private or in-cluster destinations not allowed by the operator, nor read any response content from any destination through status.
- **SC-008**: For the four common issuer failures (wrong URL, TLS/CA error, unreachable host, policy refusal), a developer can identify the cause from `kubectl describe` alone in at least 90% of usability-test trials.
- **SC-009**: Operator-managed authentication configuration edits for CI trust at partner clusters drop by at least 80% within one quarter of adoption.

## Assumptions

- **Security departures from the PRD (D1–D10)** are deliberate and supersede the PRD text where they conflict; they need SIG Auth / API review sign-off. Rationale per item is in the "Security review of the PRD" table.
- **D1 – Performance without verification bypass**: Signature verification of a typical RS256/ES256 token costs tens of microseconds; the PRD's ~1.1 ms figure is dominated by expression evaluation and claim mapping, which can be cached keyed on verified claim content. If SC-004 cannot be met with full verification, the latency target is relaxed, not the verification requirement.
- **D2 – Consent object**: Chosen over a ServiceAccount annotation because a dedicated namespaced object can be granted to `admin` only and reviewed/audited independently; `edit` users can modify ServiceAccounts. Exact type name is left to API review.
- **D3 – Group prefix**: `system:federation:<namespace>:` was chosen because `system:` is reserved for Kubernetes and the namespace segment prevents one namespace's mappings from matching another's RoleBindings. Story 4 is met by rebinding to prefixed groups in the team's namespaces; reuse of existing cluster-wide `oidc:` group bindings is intentionally not supported, since that is exactly the escalation path.
- **D4 – No GitOps grace**: Argo CD / Flux recreate ServiceAccounts within seconds; pipelines retry on 401. A safer alternative (excluding the ServiceAccount from pruning) is documented guidance.
- **D5 – Status without body**: Teams lose the body excerpt the PRD requested; content type, size, status code and error category cover the listed failure modes (proxies, captive portals, wrong discovery URL) without turning status into a read channel.
- **D6 – Subjects required**: For a dedicated issuer, a prefix covering the issuer's subject namespace (e.g. `system:serviceaccount:build:*`) achieves the PRD intent explicitly.
- **D7 – Cluster-specific default audience**: The `federated-kubeconfig` action already receives the `server` value and can request that as the audience; the shared constant stays available as an explicit, warned opt-in.
- **Open question resolutions**: (1) `kubectl create wif` does not build `sub` strings from `--repo`/`--branch` in alpha; `--subject` is explicit and required. (2) `recentSubjects` stays in status with coalesced writes (FR-032); revisit for beta with scale data. (3) No `spec.paused` field in alpha; delete/recreate is the incident response, and revocation is fast. (4) The name `WorkloadIdentityFederation` is kept; renaming is an API-review decision before beta.
- **GitLab expansion**: `--issuer=gitlab` expands to `https://gitlab.com`; self-managed GitLab uses an explicit URL.
- **Precedence**: Federations are evaluated last in the authenticator chain and cannot affect tokens accepted earlier; tokens rejected by an operator authenticator with the same issuer may still be accepted by a federation (they can only yield the federation owner's own or a consenting namespace's ServiceAccount).
- **Scope exclusions**: Human SSO, token exchange for Kubernetes-issued tokens, a UI, and replacing the structured authentication configuration are out of scope. Publishing the `federated-kubeconfig` GitHub action is a separate deliverable outside this repository.
- **Dependencies**: Existing structured-authentication issuer/claim-mapping/validation types and expression environment; the existing OIDC verifier and its key-fetch rate limiter; API server informers for ServiceAccounts; egress selector configuration (only when the operator enables in-cluster issuers).
- **Release**: Alpha in v1.39 (code freeze 2027-03-19), feature gate off by default; beta targeted for v1.41 subject to scale data and SIG Auth review of the departures above.
