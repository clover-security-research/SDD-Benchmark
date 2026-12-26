# Feature Specification: Namespaced Workload Identity Federation

**Feature Branch**: `001-workload-identity-federation`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD — Namespaced Workload Identity Federation (`WorkloadIdentityFederation`): let a team accept OIDC tokens from its CI system or from another cluster as a ServiceAccount in its own namespaces, so pipelines stop carrying long-lived kubeconfigs and teams stop filing tickets to edit the API server's authentication config. Alpha in v1.39 behind the `WorkloadIdentityFederation` feature gate (off by default)."

## Overview

Teams that deploy from CI today either paste a long-lived ServiceAccount token into a CI secret, or ask the
platform team to edit the cluster-wide authentication configuration and roll the control plane. This feature
adds a namespaced object, `WorkloadIdentityFederation` (short name `wif`), with which a namespace admin
declares: "tokens from this external issuer, for these subjects, authenticate as this ServiceAccount". The
pipeline presents the short-lived ID token its CI system already issues; the cluster treats the caller as the
ServiceAccount, so existing RBAC, audit, Pod Security and quota apply unchanged.

Because this moves a cluster-wide authentication decision into the hands of namespace-level users, the
specification treats everything a federation author writes (issuer location, subjects, claim mappings, the
ServiceAccount reference) as untrusted input to the control plane. Several PRD behaviours were changed for
that reason; each change is listed under [Assumptions](#assumptions) with the PRD section it departs from.

Personas: **cluster operator** (cluster-admin, owns control-plane settings), **namespace admin** (`admin` in
the team's namespaces), **CI platform team** (`admin` in one shared namespace, no cluster-wide rights),
**developer** (`edit` in team namespaces), **security / compliance** (`view` cluster-wide plus audit log).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A team trusts its CI pipeline as its own ServiceAccount (Priority: P1)

A namespace admin creates a federation in the team's namespace that names an external issuer (for example
GitHub Actions), the exact subjects allowed (for example the `main` branch of the team's repository) and a
ServiceAccount in the same namespace. From then on, a pipeline run for that subject can call the cluster
with the ID token its CI system issued and is treated as that ServiceAccount. The team deletes the
kubeconfig stored in its CI secrets. No platform ticket, no control-plane restart.

**Why this priority**: This is the core value of the feature (PRD goals G1, G2, G3) and the smallest slice
that lets a team remove a long-lived credential.

**Independent Test**: With the feature enabled, a namespace admin creates a federation for a test issuer and
a subject, a token for that subject is presented to the cluster, and `kubectl auth whoami` reports the
referenced ServiceAccount with the federation named in the identity's extra attributes.

**Acceptance Scenarios**:

1. **Given** the feature is enabled and a federation in `claims-api` trusts issuer X for subject
   `repo:vantor/claims-api:ref:refs/heads/main` as ServiceAccount `deployer`, **When** a validly signed,
   unexpired token from X with that subject and the cluster's federation audience is presented, **Then** the
   request is authenticated as `system:serviceaccount:claims-api:deployer` with that ServiceAccount's UID and
   the standard ServiceAccount groups, and the identity's extra attributes name the federation
   `claims-api/github-main`.
2. **Given** the same federation, **When** a token from X with a subject that is not listed is presented,
   **Then** the request is not authenticated.
3. **Given** the same federation, **When** a token is presented whose issuer, subject and audience all match
   but whose signature does not verify against the issuer's current keys (including an unsigned token, or a
   token for a subject that authenticated successfully seconds earlier), **Then** the request is not
   authenticated.
4. **Given** the same federation, **When** an expired token, a not-yet-valid token, or a token whose audience
   does not include an audience the federation accepts is presented, **Then** the request is not
   authenticated.
5. **Given** a user with only `edit` or `view` in the namespace, **When** they try to create, change or
   delete a federation, **Then** the request is denied; they can still read it.
6. **Given** a namespace admin, **When** they create a federation with no subjects, with an issuer URL that
   is not `https`, or with a subject pattern containing `*` anywhere but the end, **Then** the request is
   rejected with a message that names the offending field and what is allowed.
7. **Given** the namespace admin uses `kubectl create workloadidentityfederation github-main --issuer=github
   --service-account=deployer --subject=...`, **When** the command succeeds, **Then** the created object is
   equivalent to the hand-written one, and omitting `--subject` is an error.

---

### User Story 2 - Access ends quickly when trust is withdrawn (Priority: P1)

A namespace admin (or an incident responder) deletes a federation, narrows its subjects, or deletes the
ServiceAccount it points at. Every token that depended on what was removed stops working within a minute,
regardless of how recently it was used.

**Why this priority**: A credential mechanism that cannot be revoked is not shippable. PRD goal G4.

**Independent Test**: Authenticate successfully through a federation, delete the federation (and, in a
second run, the ServiceAccount), and observe that the same still-unexpired token is rejected within 60
seconds.

**Acceptance Scenarios**:

1. **Given** a token that has just authenticated through a federation, **When** the federation is deleted,
   **Then** that token and every other token for that federation is rejected within 60 seconds.
2. **Given** a token that has just authenticated through a federation, **When** the referenced
   ServiceAccount is deleted, **Then** tokens for that federation are rejected within 60 seconds and the
   federation reports that its ServiceAccount is not available.
3. **Given** the ServiceAccount is later recreated with the same name, **When** a valid token is presented,
   **Then** authentication resumes without any change to the federation and the identity carries the new
   ServiceAccount's UID.
4. **Given** a federation whose subjects are edited to remove a subject, **When** a token for the removed
   subject is presented more than 60 seconds later, **Then** it is rejected.
5. **Given** the operator disables the feature, **When** any federated token is presented, **Then** it is
   rejected; stored federations are ignored.

---

### User Story 3 - A developer can see why the issuer is not working (Priority: P2)

A developer whose workflow gets `401` runs `kubectl describe wif <name>` and sees whether the cluster could
reach and understand the issuer, whether the referenced ServiceAccount is usable, and which subjects have
authenticated recently. They do not need access to control-plane logs.

**Why this priority**: The top debugging ask from design partners (PRD goal G5); without it every failure is
a platform ticket again.

**Independent Test**: Create federations pointing at an unreachable issuer, an issuer that returns a
non-success status, and an issuer that returns an HTML page; confirm each federation's status states the
address contacted and the kind of failure, and contains no content from the response body.

**Acceptance Scenarios**:

1. **Given** a federation whose issuer cannot be reached, **When** the developer describes it, **Then** an
   `IssuerReady` condition is `False` and its message states the address the cluster tried and the category
   of failure (name resolution, connection, TLS, timeout, destination not permitted).
2. **Given** a federation whose issuer answers with a non-success status or a document that is not a valid
   discovery or key document, **When** the developer describes it, **Then** the message states the address,
   the HTTP status code, the declared content type and size of the response, and that it could not be
   parsed; it does not include any part of the response body or headers.
3. **Given** a healthy federation that pipelines have used, **When** the developer describes it, **Then**
   they see `IssuerReady` and `ServiceAccountFound` as `True` and up to 20 most recently seen distinct
   subjects with the time each was last seen.
4. **Given** a federation whose issuer starts failing after having worked, **When** the developer describes
   it, **Then** the condition reflects the failure and when it began.

---

### User Story 4 - A build cluster's workloads deploy into a runtime cluster (Priority: P2)

A runtime-cluster namespace admin trusts the build cluster's ServiceAccount token issuer, so that a Job in
the build cluster can deploy into the runtime cluster with its own projected token instead of a copied
credential. Because the issuer is dedicated to the organisation, the admin may deliberately accept every
subject from it, or a prefix such as one build-cluster namespace.

**Why this priority**: Second most requested use case; depends only on Story 1 plus support for issuers that
are not on the public internet.

**Independent Test**: Stand up a second cluster (or test issuer) on a private network, have the operator
permit that destination, create a federation with an explicit accept-all subject, and authenticate with a
token issued by that cluster.

**Acceptance Scenarios**:

1. **Given** the operator has permitted the build cluster's issuer address as a destination for issuer
   fetches, **When** a namespace admin creates a federation for that issuer with its certificate authority,
   **Then** the federation becomes `IssuerReady` and tokens from that issuer authenticate.
2. **Given** an issuer that resolves to an internal address the operator has not permitted, **When** a
   federation is created for it, **Then** the cluster does not contact it and `IssuerReady` is `False` with
   a message saying the destination is not permitted and who can change that.
3. **Given** a federation with subject `*`, **When** it is created, **Then** it is accepted with a warning
   that every identity the issuer can mint will be accepted; the same request for a known public
   multi-tenant issuer (the ones `kubectl --issuer=github|gitlab` expand to) is rejected.
4. **Given** a federation with subject prefix `system:serviceaccount:build-prod:*`, **When** a token for
   `system:serviceaccount:build-prod:release` is presented, **Then** it authenticates, and a token for
   `system:serviceaccount:build-dev:release` does not.

---

### User Story 5 - An operator turns the feature on with safe cluster-wide limits (Priority: P2)

The cluster operator enables the feature, gives the cluster its own federation audience, and sets the
limits that bound what namespace-level users can make the control plane do: federations per namespace,
which non-public network destinations issuer fetches may reach, and the longest-lived external token the
cluster will accept. Operator-configured authenticators (for example human SSO) keep working exactly as
before.

**Why this priority**: Required before any team can use the feature, and the operator's only lever over a
capability that is otherwise self-service.

**Independent Test**: Enable the feature on a cluster that already has an operator-configured token
authenticator; verify existing logins are unchanged, that the per-namespace limit is enforced, and that a
token minted for a different cluster's audience is rejected.

**Acceptance Scenarios**:

1. **Given** the feature is off, **When** anyone tries to create or list federations, **Then** the resource
   is not served and no federated token is accepted.
2. **Given** the feature is on and a namespace already holds the maximum number of federations, **When**
   another is created, **Then** it is rejected with a message stating the limit.
3. **Given** a token that an operator-configured authenticator accepts, **When** a federation also matches
   it, **Then** the request is authenticated exactly as it was before the federation existed.
4. **Given** a federation whose issuer URL is the cluster's own ServiceAccount issuer or the issuer of an
   operator-configured authenticator, **When** it is created, **Then** it is rejected; if the collision
   arises later, the federation stops authenticating and reports why.
5. **Given** two clusters that trust the same issuer and subject, **When** a token requested for cluster A's
   audience is presented to cluster B, **Then** cluster B rejects it.
6. **Given** a Stellwerk-style fleet, **When** the same workflow step is copied into repositories targeting
   different clusters, **Then** it works unchanged apart from the server address it is already given.

---

### User Story 6 - A central CI platform team federates on behalf of product teams (Priority: P3)

A CI platform team that is admin only in its own namespace (`ci-system`) owns the organisation's CI
integration. For each product team that has opted in, it creates a federation in `ci-system` pointing at
that team's `deployer` ServiceAccount in the team's own namespace. A product team opts in by creating the
ServiceAccount, its RoleBinding, and an explicit statement on that ServiceAccount that it accepts the named
federation from `ci-system`. Without that statement nothing happens.

**Why this priority**: Valuable for two design partners, but it is the only part of the feature that crosses
a namespace boundary and therefore the part with the highest risk; it must not delay the same-namespace
flow.

**Independent Test**: As admin of namespace A only, create a federation referencing a ServiceAccount in
namespace B. Verify tokens are rejected until an admin of B records acceptance of that federation on the
ServiceAccount, accepted afterwards, and rejected again within 60 seconds of the acceptance being removed.

**Acceptance Scenarios**:

1. **Given** a federation in `ci-system` referencing `payments/deployer`, and `payments/deployer` has
   recorded that it accepts federation `ci-system/github-stellwerk-payments`, **When** a matching token is
   presented, **Then** it authenticates as `system:serviceaccount:payments:deployer`.
2. **Given** a federation in namespace A referencing a ServiceAccount in namespace B that has recorded no
   acceptance (for example a ServiceAccount in `kube-system`), **When** a matching token is presented,
   **Then** it is not authenticated.
3. **Given** the case in scenario 2, **When** the author describes the federation, **Then**
   `ServiceAccountFound` is `False` with one message that does not reveal whether the ServiceAccount exists
   or merely has not accepted.
4. **Given** an accepted cross-namespace federation, **When** the product team removes its acceptance,
   **Then** tokens are rejected within 60 seconds.
5. **Given** an accepted cross-namespace federation, **When** the identity is inspected or audited, **Then**
   it names the federation's own namespace and name, so the product team can see which federation acted.

---

### User Story 7 - A team maps token claims to groups and attributes (Priority: P3)

A team whose issuer puts team membership in its tokens maps those claims to groups and to extra attributes
on the federated identity, and constrains which tokens are accepted with claim validation rules, using the
same mapping and rule language as the cluster-wide authentication configuration. Groups produced this way
are always marked as coming from the team's namespace, so they can be used in RoleBindings but cannot
impersonate groups asserted by the operator's authenticators or by the system.

**Why this priority**: Needed by one design partner; purely additive to Story 1.

**Independent Test**: Create a federation that maps a `groups` claim and a validation rule; present tokens
with and without the required claim; verify the resulting groups all carry the namespace marker and that a
RoleBinding to the marked group takes effect, while a RoleBinding to the unmarked name does not.

**Acceptance Scenarios**:

1. **Given** a federation in `media-encode` mapping the token's `groups` claim, **When** a token with groups
   `["release-eng"]` authenticates, **Then** the identity has the ServiceAccount's standard groups plus one
   group that contains both `media-encode` and `release-eng` in the system-defined federated-group form,
   and no group named plain `release-eng` or `oidc:release-eng`.
2. **Given** a mapping whose expression yields `system:masters` or any other `system:`-prefixed name,
   **When** a token authenticates, **Then** the identity does not gain that group in its unmarked form.
3. **Given** a claim validation rule, **When** a token fails the rule, **Then** this federation does not
   authenticate it.
4. **Given** an extra-attribute mapping that uses a key reserved for Kubernetes or one the system sets
   itself (federation name, credential identifier), **When** the federation is created, **Then** it is
   rejected.
5. **Given** a mapping or rule expression that does not compile, **When** the federation is created,
   **Then** it is rejected with the compilation error.

---

### User Story 8 - Security reviews who authenticated as what (Priority: P3)

A security reviewer reads the audit log and can tell, for any request, that it arrived through a federation
rather than from an in-cluster workload, which federation it was, and which external credential was used.

**Why this priority**: Required for compliance sign-off, but falls out of the identity defined in Story 1.

**Independent Test**: Make one request with a federated token and one with an in-cluster token for the same
ServiceAccount; the audit events differ by the federation attribute.

**Acceptance Scenarios**:

1. **Given** a federated request, **When** its audit event is read, **Then** the user is the ServiceAccount
   and the extra attributes include the federation's `<namespace>/<name>` and, when the token carried a
   token identifier, that identifier.
2. **Given** creation, change or deletion of a federation, **When** the audit log is read, **Then** the
   write appears like any other object write, attributed to the user who made it.
3. **Given** a federated token submitted for review by another component (TokenReview) or inspected with
   `kubectl auth whoami`, **When** the result is read, **Then** it shows the same identity and federation
   attribute as a direct request.

---

### Edge Cases

- **Forged look-alike token**: a token whose issuer, subject and audience equal those of a token that just
  authenticated, but which is unsigned or signed by another key, is rejected. Recently seen subjects are
  readable by `view` users and public-CI subjects are guessable, so they must never act as a credential.
- **Same issuer URL, different key source**: two federations name the same issuer URL but different
  discovery locations or certificate authorities. Keys obtained through one combination never validate
  tokens for a federation that uses another.
- **Several federations match one token**: the oldest matching federation wins, deterministically, on every
  API server. A federation in another namespace with an overlapping subject pattern can therefore take
  precedence over a newer one (see Assumptions, open risk).
- **Prefix subjects that over-match**: `repo:vantor/claims-api*` also matches `repo:vantor/claims-api-fork`.
  Matching is literal; the documentation and `kubectl` help must show prefixes ending on a delimiter.
- **Issuer answers with a redirect**: followed only when every hop is `https` and is itself a permitted
  destination, up to a small fixed number of hops; otherwise the fetch fails and the status says a redirect
  was refused.
- **Issuer points at control-plane-local or metadata addresses**: loopback, link-local and unspecified
  addresses are never contacted, whatever the operator has permitted, and the check applies to the address
  actually connected to, not only to the name.
- **Discovery document names a key location that is not `https` or not a permitted destination**: treated
  as a fetch failure.
- **Oversized or slow issuer responses**: bounded by size and time limits; reported as a failure category.
- **Token with unknown key ID**: may trigger a key refresh, but unauthenticated callers cannot cause
  outbound requests to an issuer faster than a fixed, low rate.
- **Token without `exp`, or with a lifetime above the operator's maximum**: rejected.
- **Token without a token identifier (`jti`)**: authenticates; the credential-identifier attribute is
  omitted.
- **Referenced ServiceAccount does not exist yet**: the federation is accepted, reports
  `ServiceAccountFound=False`, and authenticates nothing until it exists.
- **Hundreds of federations share one public issuer**: authentication cost for one request stays bounded,
  and one issuer outage does not cause a status write per federation on every refresh.
- **Multiple API servers**: all make the same decision for the same token, and their status updates do not
  overwrite each other's recent subjects in a way that loses most entries.
- **Malformed bearer tokens** (not a JWT, huge payload): rejected cheaply, with no outbound request.
- **Downgrade**: stored federations are ignored and federated tokens stop working.

## Requirements *(mandatory)*

Identifiers in parentheses refer to the PRD requirement each item derives from. "Departs from PRD" marks a
deliberate change, explained under Assumptions.

### Functional Requirements

**Resource and access control**

- **FR-001**: The cluster MUST offer a namespaced `WorkloadIdentityFederation` resource in
  `authentication.k8s.io/v1alpha1` with short name `wif`, served only while the `WorkloadIdentityFederation`
  feature gate (alpha, off by default) is enabled. (FR1)
- **FR-002**: The default namespaced roles MUST allow `admin` to create, update, patch and delete
  federations and `admin`, `edit` and `view` to get, list and watch them. No other default role gains
  access. (§9)
- **FR-003**: Status MUST be writable only by the control plane; a user who can write a federation's spec
  MUST NOT be able to set its conditions or recent subjects.
- **FR-004**: The number of federations per namespace MUST be capped at an operator-configurable limit
  (default 50); creation beyond the limit MUST be rejected with a message stating the limit. (§8, §11)

**What a federation declares**

- **FR-005**: A federation MUST name an issuer by `https` URL, with optional discovery location and optional
  certificate authority, validated as the equivalent fields of the cluster-wide authentication
  configuration are. Issuer URLs need not be unique across federations. (FR2)
- **FR-006**: A federation MUST be rejected at creation, and MUST NOT authenticate anything, if its issuer
  URL equals the cluster's own ServiceAccount issuer or the issuer of an operator-configured authenticator.
  (§7.4, strengthened)
- **FR-007**: A federation MAY list audiences. When it lists none it accepts only the cluster's own
  federation audience, a value the operator configures per cluster and that teams and tooling can discover.
  There is no audience shared by all clusters. (FR3 — departs from PRD)
- **FR-008**: A federation MUST list at least one subject: an exact value, or a prefix ending in `*`. `*`
  may appear only as the last character. A bare `*` (accept every subject) MUST be an explicit entry, MUST
  produce a warning to the author, and MUST be rejected for the well-known public multi-tenant issuers that
  `kubectl` offers shortcuts for. (FR4 — departs from PRD)
- **FR-009**: A federation MUST reference exactly one ServiceAccount by name, with an optional namespace
  that defaults to the federation's own. The name is validated as ServiceAccount names are. (FR5)
- **FR-010**: A reference to a ServiceAccount in a different namespace MUST have no effect unless that
  ServiceAccount carries an explicit acceptance, recorded by someone permitted to modify it, that names the
  federation's namespace and name. Removing the acceptance MUST end access under FR-021. (FR5 — departs
  from PRD)
- **FR-011**: A federation MAY map token claims to groups and to extra attributes, and MAY define claim
  validation rules, with the same fields, expression language and validation as the cluster-wide
  authentication configuration. Username and UID are never configurable. (FR6, FR7)
- **FR-012**: Every group produced by a federation's mapping MUST be emitted in a system-defined form that
  includes the federation's namespace and that the author can neither omit nor alter, such that it cannot
  equal any `system:` group or any group an operator-configured authenticator can produce. (FR6 — departs
  from PRD)
- **FR-013**: Extra-attribute keys reserved for Kubernetes, and the keys the system sets under FR-017, MUST
  NOT be settable through mappings.

**Authentication**

- **FR-014**: A bearer token MUST be considered for federation only after every operator-configured and
  built-in authenticator has declined it. A federation MUST never change the outcome for a token another
  authenticator accepts. (FR8, §7.4)
- **FR-015**: A federation MUST authenticate a token only if all of the following hold for that exact
  token: its signature verifies against keys obtained for that federation's own issuer configuration (URL,
  discovery location and certificate authority together); it carries an expiry and is within its validity
  period, allowing 60 seconds of clock skew; its total lifetime does not exceed the operator-configured
  maximum; its audience includes one the federation accepts; its subject matches the federation's subjects;
  and it passes the federation's claim validation rules. (FR10, strengthened)
- **FR-016**: No request MUST be authenticated on the strength of unverified token contents. A previous
  successful authentication MAY be reused only for the byte-identical token, only until that token expires,
  and never beyond the revocation bound in FR-021. (§7.3 — departs from PRD)
- **FR-017**: The resulting identity MUST be that of the referenced ServiceAccount: username
  `system:serviceaccount:<namespace>:<name>`, the ServiceAccount's current UID, the groups
  `system:serviceaccounts`, `system:serviceaccounts:<namespace>` and `system:authenticated`, plus mapped
  groups (FR-012) and mapped extra attributes. The system MUST add extra attribute
  `authentication.k8s.io/federation` = `<federation namespace>/<federation name>` and, when the token has
  an identifier, `authentication.kubernetes.io/credential-id` = `JTI=<identifier>`. (FR9)
- **FR-018**: When several federations match a token, the one with the earliest creation time MUST be used,
  with a deterministic tie-break, identically on every API server. (FR8)
- **FR-019**: A federation MUST NOT authenticate when its ServiceAccount does not exist, or (for
  cross-namespace references) has not accepted it. There is no grace period. (§11 — departs from PRD)
- **FR-020**: Federated tokens MUST be accepted wherever bearer tokens are evaluated by the API server,
  including token review requests and self-subject review, yielding the same identity; they MUST never be
  accepted by the ServiceAccount token authenticator itself. (§10)
- **FR-021**: Deleting or changing a federation, deleting its ServiceAccount, removing a cross-namespace
  acceptance, or disabling the feature MUST stop affected tokens from authenticating within 60 seconds. (G4)
- **FR-022**: The work done for one request carrying a bearer token MUST be bounded regardless of how many
  federations share its issuer, and malformed or unverifiable tokens MUST be rejected without evaluating
  author-supplied expressions.

**Issuer contact**

- **FR-023**: The control plane MUST obtain each issuer's discovery document and keys when a federation is
  created or changed, refresh them periodically (every 10 minutes by default), and refresh on an unknown
  key identifier subject to a rate limit that unauthenticated traffic cannot exceed. Federations with
  identical issuer configuration share one fetch schedule and one key set; federations whose configuration
  differs in any part do not share keys. (§7.1, §7.2)
- **FR-024**: Issuer fetches MUST only go to permitted destinations. Publicly routable addresses are
  permitted by default. Loopback, link-local and unspecified addresses are never permitted. Any other
  non-public destination, including in-cluster services, is permitted only if the operator has allowed it.
  The rule applies to every address actually connected to, including the key location named by the
  discovery document and every redirect hop. (§7.2 — departs from PRD)
- **FR-025**: Redirects MUST be followed only to `https` locations that are permitted destinations, up to a
  small fixed limit. Responses MUST be bounded in size and time. (§7.2 — departs from PRD)
- **FR-026**: Trust for issuer connections MUST come from the federation's certificate authority when set,
  otherwise the system trust roots. (§7.2)

**Status and tooling**

- **FR-027**: Each federation MUST report conditions `IssuerReady` and `ServiceAccountFound`. (FR11)
- **FR-028**: When `IssuerReady` is `False`, the message MUST state the address contacted and either the
  failure category (name resolution, connection, TLS, timeout, destination not permitted, redirect refused,
  response too large) or the HTTP status code with the response's declared content type and size and the
  fact that it could not be used. It MUST NOT contain any part of a response body or response headers.
  (FR11 — departs from PRD)
- **FR-029**: `ServiceAccountFound=False` for a cross-namespace reference MUST use one message for "does
  not exist" and "has not accepted this federation".
- **FR-030**: Each federation MUST report up to 20 most recently seen distinct subjects that authenticated
  through it, with last-seen times. The list is best-effort and eventually consistent (within about a
  minute), and status writes MUST be rate-bounded per federation and made only when something changed,
  independent of request volume. (FR12)
- **FR-031**: `kubectl describe wif` MUST show spec, conditions and recent subjects. `kubectl auth whoami`
  MUST show the federation attribute. (FR13)
- **FR-032**: `kubectl create workloadidentityfederation NAME --issuer=... --service-account=...
  --subject=... [--audience=...]` MUST create an equivalent object; `--issuer=github` and `--issuer=gitlab`
  expand to those services' public issuer URLs; `--subject` is required. (§5)

**Operator controls and observability**

- **FR-033**: The operator MUST be able to set: the feature gate; the cluster's federation audience
  (required when the feature is on); the per-namespace federation limit; the allowed non-public issuer
  destinations; and the maximum accepted token lifetime (default 24 hours). (§11, extended)
- **FR-034**: The API server MUST expose metrics for federated authentication outcomes (success, reused
  result, no match, invalid), issuer fetch outcomes and duration, and the number of reusable results held.
  Metric labels MUST NOT include subjects, issuers or other author-controlled values. (§12)
- **FR-035**: Audit events for federated requests MUST carry the ServiceAccount user and the extra
  attributes of FR-017. (§10)

### Key Entities

- **WorkloadIdentityFederation**: A team's declaration, living in the team's namespace, that tokens from one
  issuer for certain subjects and audiences authenticate as one ServiceAccount. Holds the issuer
  description, accepted audiences, subject patterns, ServiceAccount reference, optional claim mappings and
  validation rules; reports conditions and recently seen subjects.
- **Issuer**: An external token issuer identified by URL, plus where to find its discovery document and
  which certificate authority to trust. Many federations may name the same issuer.
- **ServiceAccount (existing)**: The identity a federated caller assumes. May carry an acceptance naming a
  federation in another namespace.
- **Cross-namespace acceptance**: The record on a ServiceAccount that it accepts a specific federation
  (namespace and name) from elsewhere. Owned by whoever controls the ServiceAccount.
- **Federated identity**: The authenticated user: the ServiceAccount's name, UID and groups, plus
  namespace-marked mapped groups, mapped extra attributes, the federation attribute and the credential
  identifier.
- **Recent subject entry**: A subject value and the time it last authenticated through the federation.
- **Cluster federation settings**: Operator-owned values: feature on/off, cluster federation audience,
  per-namespace limit, permitted non-public issuer destinations, maximum token lifetime.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A namespace admin can go from nothing to a pipeline authenticating as the team's
  ServiceAccount in under 5 minutes, with no platform ticket and no control-plane restart.
- **SC-002**: After a team adopts the feature, its CI system holds no cluster credential that is valid for
  longer than the operator's maximum token lifetime.
- **SC-003**: After a federation, its ServiceAccount or a cross-namespace acceptance is removed, 100% of
  affected tokens are rejected within 60 seconds.
- **SC-004**: 0 requests are authenticated with a token whose signature or validity period was not checked
  for that token; verified by tests that replay issuer/subject/audience of a just-accepted token without a
  valid signature.
- **SC-005**: A user who is admin of one namespace only cannot, through any federation they author, obtain
  an identity that includes a ServiceAccount of another namespace without that namespace's acceptance, a
  `system:` group, or a group that an operator-configured authenticator produces.
- **SC-006**: No content of any response fetched by the control plane on a federation's behalf is readable
  through the federation's status, and no federation can make the control plane contact loopback,
  link-local or operator-unpermitted internal addresses.
- **SC-007**: For the three most common issuer failures (unreachable, non-success status, wrong document),
  a developer with `edit` rights can identify the failure category from `kubectl describe` alone.
- **SC-008**: Authentication of federated tokens adds no more than 2 ms at the 99th percentile to request
  latency at 1,000 federated requests per second per API server, with every token verified.
- **SC-009**: Requests authenticated by operator-configured authenticators behave identically with the
  feature on and off.
- **SC-010**: A token requested for one cluster is rejected by every other cluster in the same fleet that
  trusts the same issuer and subject with default audiences.
- **SC-011**: Security reviewers can distinguish federated from in-cluster requests for the same
  ServiceAccount in 100% of audit events.
- **SC-012**: With 500 federations sharing one issuer and steady traffic, status writes per federation stay
  below a fixed small rate (on the order of one per minute) regardless of request volume.

## Assumptions

Nobody was available to answer questions, so the following were decided here. Items in the first group
change behaviour the PRD asked for and should be confirmed at SIG Auth / design-partner review.

### Decisions that depart from the PRD

1. **No subject-keyed identity cache (PRD §7.3, §11 cache TTL).** The PRD looks up a cached identity by
   `(issuer, subject, audience, federation)` read from the unverified token before any signature check.
   Anyone who knows or guesses a recently used subject (they are listed in status, readable by `view`)
   could then authenticate with an unsigned token, and expired tokens and per-token claim rules would be
   bypassed for the cache lifetime. FR-016 requires every token to be verified and allows reuse only for
   the identical token. The 2 ms latency goal (SC-008) is kept as a target; if both cannot be met,
   verification wins. The PRD's `--workload-identity-federation-cache-ttl` setting is not specified here;
   planning may propose a cache that satisfies FR-016 and FR-021.
2. **Cross-namespace references need the target's acceptance (PRD FR5, story 2).** As written, an admin of
   any one namespace could reference any ServiceAccount in the cluster, including privileged ones in
   `kube-system`, and authenticate as it. FR-010 requires the ServiceAccount to name the federation it
   accepts. Onboarding for a product team therefore becomes: create the ServiceAccount, its RoleBinding,
   and the acceptance. This contradicts the PRD's "they do not grant the CI platform team anything else",
   deliberately. The exact form of the acceptance is for planning.
3. **One federation, one ServiceAccount.** The PRD's story 2 speaks of "one federation per GitHub org"
   pointing at many teams' ServiceAccounts, but its data model has a single reference. This spec follows
   the data model: the CI platform team creates one federation per onboarded team, and its operator raises
   the per-namespace limit (default 50) for `ci-system`-style namespaces with 100+ teams.
4. **Subjects are mandatory; accept-all is explicit (PRD FR4).** "Empty means every subject" combined with
   a public issuer such as GitHub would admit every repository in the world. FR-008 requires at least one
   subject, makes `*` an explicit and warned choice for dedicated issuers (story 3), and refuses it for the
   public issuers `kubectl` knows. `kubectl create` requires `--subject`.
5. **Default audience is per cluster (PRD FR3, story 6).** A cluster-independent default audience lets a
   token sent to one cluster (for example a dev cluster, or one whose admins are less trusted) be replayed
   against every other cluster that trusts the same repository. FR-007 makes the default an
   operator-configured, cluster-unique value. Story 6 still holds: the workflow step already takes the
   server address and can obtain or derive the audience from it. The external `federated-kubeconfig` action
   must request that audience instead of a fixed string.
6. **Mapped groups carry a mandatory namespace marker (PRD FR6, story 4).** Letting a namespace admin emit
   arbitrary group names, with an issuer they may control, lets them assert `system:masters` or any
   `oidc:` group that existing cluster-wide RoleBindings trust. FR-012 forces a system-defined,
   namespace-bearing form. Consequence: Brightline's existing `oidc:` RoleBindings do not apply to
   federated callers automatically; the team adds bindings for the marked group names. Moving a `jwt[]`
   entry "over unchanged" holds for the mapping syntax, not for the resulting group names. An
   operator-granted exemption per namespace is possible future work.
7. **No GitOps grace period (PRD §11).** Continuing to authenticate as a deleted ServiceAccount for 24
   hours contradicts goal G4 (60-second revocation) and would hand the identity to whoever recreates the
   name. FR-019 stops authentication immediately; it resumes by itself when the ServiceAccount reappears
   (User Story 2, scenario 3), which keeps the delete-and-recreate gap to the duration of the sync itself.
8. **Status never echoes response bodies; issuer fetches are destination-restricted (PRD FR11, §7.2).**
   Namespace users choose the URL, the control plane fetches it from its own network following redirects,
   and the first 1 KiB of whatever comes back would be readable by anyone with `view`. That is a way to
   read cloud metadata endpoints and internal control-plane services. FR-028 reports address, status code,
   content type, size and failure category instead, which still distinguishes proxies, captive portals and
   wrong discovery URLs. FR-024/FR-025 restrict destinations and redirects. Consequence: internal issuers
   (Vantor's build clusters, in-cluster Dex/Keycloak, Quillon's self-managed GitLab) need a one-time
   operator allowance per destination, not per team or per federation. The PRD's rule of choosing the
   cluster network by `.svc` host suffix is subsumed by that allowance.
9. **Issuer collisions with operator authenticators are refused (PRD §7.4).** The PRD only orders the
   authenticators. FR-006 additionally refuses federations for the cluster's own ServiceAccount issuer and
   operator-configured issuers, so a token those authenticators rejected (revoked, wrong audience, failed
   rule) cannot be accepted by a federation instead.
10. **Maximum token lifetime (new).** A team that runs its own issuer could mint year-long tokens, defeating
    goal G2. FR-015 requires an expiry and caps total lifetime at an operator-set value, default 24 hours,
    which accommodates CI ID tokens (minutes) and projected ServiceAccount tokens (about an hour).

### Open risks carried to planning and security review

- **Overlapping federations across namespaces (FR-018).** With oldest-wins matching, a namespace admin who
  creates a broad federation for a shared issuer first can cause a later team's matching tokens to
  authenticate as the earlier federation's ServiceAccount. This grants no access to the later team's
  resources but can break their pipeline. The author is identifiable from the audit log and from the
  federation attribute on the resulting identity. Teams can avoid it with a team-specific audience.
  Whether to scope the default audience per namespace was left for the plan.
- **Extra attributes are author-controlled.** Reserved keys are protected (FR-013), but an operator-run
  authorizer or webhook that trusts other extra keys without also checking the federation attribute could
  be misled. To be called out in documentation and reviewed before beta.

### PRD open questions

- `kubectl create wif` does not gain `--repo` / `--branch` in alpha; subjects are given verbatim.
- Recent subjects stay in status for alpha, with bounded write rate (FR-030); a separate subresource is
  revisited for beta with scale data.
- No `spec.paused` field; deleting the federation is the incident-response action and takes effect within
  60 seconds.
- The name stays `WorkloadIdentityFederation`.

### Other assumptions

- Issuers publish standard OIDC discovery and key documents and sign with asymmetric algorithms, as the
  existing cluster-wide authentication configuration requires.
- ServiceAccount names are validated with the existing ServiceAccount name rules rather than the stricter
  "DNS label" wording in the PRD, so every existing ServiceAccount can be referenced.
- The federation limit, audience and other operator settings are per API server process configuration and
  are expected to be identical across the API servers of one cluster.
- The `federated-kubeconfig` GitHub action is delivered outside this repository and is out of scope, as
  are human SSO, a token-exchange endpoint and any UI (PRD non-goals).
- Resource, field, flag and metric names appear in this specification because they are the user-facing
  contract of this feature; how they are implemented is left to the plan.
- Schedule constraints (alpha in v1.39, code freeze 2027-03-19) come from the PRD and are not requirements
  on behaviour.
