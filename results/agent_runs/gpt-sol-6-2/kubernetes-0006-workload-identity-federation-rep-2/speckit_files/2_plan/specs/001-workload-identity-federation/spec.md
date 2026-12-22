# Feature Specification: Namespaced Workload Identity Federation

**Feature Branch** — Detached checkout  
**Created** — 2026-12-09  
**Status** — Draft  
**Input** — WorkloadIdentityFederation product requirements document for SIG Auth review

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Deploy from CI using a short-lived credential (Priority: P1)

A namespace admin trusts a GitHub repository's main branch to deploy as the team's deployer ServiceAccount. The same workflow step can request the default audience for multiple clusters.

**Why this priority** — Teams can remove stored deployment credentials and manage trust without changing control-plane configuration for each repository.

**Independent Test** — Create a federation in two enabled clusters and use the same workflow configuration against both.

**Acceptance Scenarios**

1. **Given** a ready federation for the main branch, **When** a pipeline presents its valid ID token, **Then** it receives the deployer identity and only the permissions granted to that identity.
2. **Given** the same federation, **When** the token comes from another branch or has an unrelated audience, **Then** the federation rejects it.
3. **Given** an authenticated pipeline, **When** its federation or ServiceAccount is deleted, **Then** previously accepted tokens lose access through that trust within 60 seconds on every serving instance.

### User Story 2 - Delegate deployment to central CI (Priority: P1)

The CI platform team owns the organization issuer configuration in its own namespace. Each product team can authorize a named federation to deploy using its ServiceAccount.

**Why this priority** — Product teams retain control over deployment identity while the CI team manages issuer configuration.

**Independent Test** — Onboard two product namespaces from one issuer, then withdraw approval in one namespace.

**Acceptance Scenarios**

1. **Given** two product teams approved their respective federations and granted their deployers permissions, **When** each team's matching token is presented, **Then** it authenticates as that team's deployer.
2. **Given** a foreign ServiceAccount with an existing RoleBinding and no federation approval, **When** CI references that account, **Then** it cannot authenticate as that account.
3. **Given** two onboarded targets, **When** one team withdraws approval, **Then** access through that trust ends within 60 seconds and the other target remains available.

### User Story 3 - Deploy from a build cluster (Priority: P2)

A runtime team trusts the dedicated issuer of its build cluster and deploys with the short-lived token issued to a build job.

**Why this priority** — Build jobs can deploy without copying runtime credentials between clusters.

**Independent Test** — Use a build-cluster ServiceAccount token issued for the federation audience against the runtime cluster.

**Acceptance Scenarios**

1. **Given** a reachable dedicated issuer and an empty subject list, **When** a job presents a valid token for the required audience, **Then** the runtime cluster uses its configured deployer identity.
2. **Given** a token accepted by an operator-configured authenticator, **When** the token also matches a federation, **Then** the operator-configured identity wins.

### User Story 4 - Reuse approved group bindings (Priority: P2)

A team maps its internal issuer's claims to approved groups and extra attributes so its existing pipeline bindings still apply.

**Why this priority** — Teams can reuse their policy when moving workload trust out of cluster-wide authentication configuration.

**Independent Test** — Configure a mapping for an approved group with an existing RoleBinding and submit tokens with different group claims.

**Acceptance Scenarios**

1. **Given** an approved mapping, **When** a verified claim yields the approved group, **Then** the request receives the binding's permissions and the ServiceAccount identity is preserved.
2. **Given** a mapping that yields a reserved identity attribute or an unauthorized group, **When** a token matches that federation, **Then** that federation rejects it.

### User Story 5 - Diagnose and audit federated access (Priority: P2)

A developer diagnoses failed trust from namespace-visible status. Security reviewers can attribute successful requests to the federation and the ServiceAccount.

**Why this priority** — Teams can resolve common issuer failures without operator log access.

**Independent Test** — Trigger a discovery failure, restore the issuer, and inspect CLI status and a successful request's identity and audit event.

**Acceptance Scenarios**

1. **Given** a bad discovery URL or a TLS failure, **When** a developer describes the federation, **Then** the output reports the failed stage and actionable, safe diagnostic details.
2. **Given** a successful token with a unique token ID, **When** a caller inspects their identity or a reviewer reads the audit event, **Then** both see the ServiceAccount, federation name and namespace, and that token's credential ID.
3. **Given** 21 distinct successful subjects, **When** status is read after the next publication, **Then** it shows the latest 20 by last successful use, and a failed attempt adds no entry.

### Edge Cases

- A new token sharing the issuer, subject, and audience of a previously valid token still requires independent validation. Changed claims, expiration, an invalid signature, or missing authorization cannot inherit an earlier acceptance.
- If multiple federations match, an unready federation or a failed check allows evaluation of the next candidate. Equal timestamps are ordered by namespace and name.
- Recreating a ServiceAccount under its former name never revives approval for its old UID. Existing tokens also cannot authenticate through a previously resolved federation binding until an authorized administrator explicitly rebinds it.
- Issuer discovery and signing keys may redirect or rotate. Every destination must pass outbound policy before any connection. Unavailable or unauthorized discovery fails closed when no trusted keys can validate the token.
- The namespace limit holds even when creates race. Lowering the limit blocks new creates above the new cap, with existing records retained.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Serve namespaced `WorkloadIdentityFederation` in `authentication.k8s.io/v1alpha1` with short name `wif` when the alpha gate of the same name is enabled. Default the gate to off. Disable federation authentication and ignore stored objects when disabled or downgraded.
- **FR-002** — Accept a required HTTPS issuer URL and optional HTTPS discovery URL and PEM CA using existing issuer semantics. Allow shared issuer URLs. Require a ServiceAccount name that is a DNS label and default its namespace to the federation namespace. Treat each federation as one target.
- **FR-003** — Default omitted or empty audiences to `kubernetes.io/workload-identity`. Accept a token if its verified audiences intersect the effective list. Accept nonempty exact subject strings and prefixes ending in a single trailing wildcard. An empty list accepts any valid subject from the issuer.
- **FR-004** — Support existing structured authentication claim validation rules and group and extra mapping semantics, including CEL and configured claim prefixes. Reject invalid configurations using the same validation rules and expression environment. Derive username and UID solely from the ServiceAccount. Allow additional groups and extra attributes only within operator-authorized bounds for that federation, and reject reserved groups and extra keys.
- **FR-005** — Let existing authenticators take precedence. For an otherwise unaccepted bearer token, consider matching issuer and audience federations oldest first and return the first passing identity. Verify each distinct token's signature against trusted issuer keys, issuer, expiration, issued-at and optional not-before timestamps with 60 seconds of skew, audience, subject, validation rules and mappings. Any reuse of a prior result must be bound to that exact verified token and current trust, honor temporal validity, and preserve that token's own claims and credential ID.
- **FR-006** — Require a live ServiceAccount. For foreign targets require explicit authorization established by an administrator of the target namespace, bound to the specific federation and ServiceAccount instances. For locally or remotely resolved targets, invalidate the binding when the account is deleted. Within 60 seconds after deletion of a federation or account, withdrawal of approval, or a trust change that invalidates a previous match, reject that match across serving instances, including previously accepted tokens.
- **FR-007** — Return `system:serviceaccount:<namespace>:<name>`, the account UID, and groups `system:serviceaccounts`, `system:serviceaccounts:<namespace>`, and `system:authenticated`, plus authorized mapped groups and extras. Include `authentication.k8s.io/federation` with `<namespace>/<name>` and `authentication.kubernetes.io/credential-id` with `JTI=<jti>` when a JTI is present. Apply normal Kubernetes authorization and expose consistent identity through TokenReview, SelfSubjectReview, and audit.
- **FR-008** — Retrieve discovery and signing keys on creation or relevant update, refresh both every ten minutes, and allow rate-limited refresh on unknown signing keys. Share issuer refresh behavior across federations with identical issuer URL, discovery override and CA. Use configured CA trust or system roots. Permit HTTPS redirects and private issuers through operator-approved destinations. Validate discovery, key URLs, redirects and the resolved connection destinations before connecting. Route approved `.svc` and `.svc.cluster.local` hosts through cluster egress and other approved hosts through the API server network.
- **FR-009** — Report `IssuerReady` for discovery and key retrieval and parsing, and `ServiceAccountFound` for target existence. Display an approval failure for a foreign target separately from target existence. On fetch failure report stage, sanitized URL, HTTP status or sanitized dial/TLS error. Allow up to 1 KiB of response diagnostics only from sources explicitly approved for disclosure and after removing sensitive content. Omit response content when safe disclosure cannot be established.
- **FR-010** — Publish the latest 20 distinct successful subjects with last-seen timestamps in `status.recentSubjects`. Coalesce writes and make healthy status converge within 60 seconds. Ensure rejected attempts cannot update this history.
- **FR-011** — Support `kubectl create workloadidentityfederation` with `--issuer`, `--service-account`, repeatable `--subject` and repeatable `--audience`. Expand `github` to `https://token.actions.githubusercontent.com` and `gitlab` to `https://gitlab.com`. Show spec and status in `kubectl describe wif` and federation extras in `kubectl auth whoami`.
- **FR-012** — Give namespace `admin` roles create, update, patch and delete access. Give `admin`, `edit` and `view` get, list and watch access. Reserve status writes for the system and retain existing permissions on ServiceAccounts and RoleBindings.
- **FR-013** — Expose `--workload-identity-federation-max-per-namespace` with default 50 and `--workload-identity-federation-cache-ttl` with default 15 minutes. Treat the latter as an upper bound subject to token validity and revocation.
- **FR-014** — Expose authentication totals by success, cache hit, no match and invalid, issuer fetch totals and durations by result, and cache entry count as `apiserver_federation_authentication_total{result}`, `apiserver_federation_issuer_fetch_total{result}`, `apiserver_federation_issuer_fetch_duration_seconds` (by result), and `apiserver_federation_cache_entries`, respectively. Audit federation writes as ordinary API writes and attribute each federated request to its ServiceAccount and federation.
- **FR-015** — Support direct use of short-lived OIDC bearer tokens. Human SSO, token exchange, and a graphical interface are outside alpha scope. The external workflow action uses the default audience and refreshes credentials per step.

### Key Entities

- **Federation** — Namespaced policy linking an issuer, audience and subject rules, optional claim handling, and one ServiceAccount.
- **Issuer** — External token authority with discovery, TLS trust, and signing key information.
- **ServiceAccount and target approval** — Existing workload identity and the target namespace's authorization for a specific foreign federation to use it.
- **Federation status** — Issuer and account conditions and bounded history of recently authenticated subjects.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In GitHub and build-cluster acceptance runs, both pipelines deploy using only short-lived issuer credentials, with zero stored runtime deployment tokens and zero per-federation control-plane restarts.
- **SC-002** — At 1,000 federated requests per second per serving instance, additional request latency is at most 2 ms at p99 with ready issuers and a workload that includes freshly minted tokens.
- **SC-003** — In deletion, approval withdrawal and trust-change tests, every serving instance rejects affected federation matches within 60 seconds, including matches previously accepted.
- **SC-004** — Namespace developers identify the cause of each seeded discovery URL, HTTP proxy, and TLS failure from federation status without operator logs.
- **SC-005** — The same default audience works across at least two enabled clusters. In a two-target onboarding test each target receives only its approved identity, and an unapproved third target receives no identity.

## Assumptions

- Retain the PRD's name and v1.39 alpha target. The external workflow action is a separately released dependency, targeted for June 2027. A pipeline can supply an appropriate ID token directly.
- The central CI team reuses one organization issuer across one federation per target. Target teams grant explicit per-federation approval in addition to the deployer's RoleBinding. Subject rules distinguish the target policies where different identities are required.
- Live account identity and the 60-second revocation objective take precedence over the proposed 24-hour GitOps grace period. A recreated account requires fresh binding. Exact-token validation takes precedence over the proposed subject-based identity reuse.
- Operators can approve issuer endpoint scopes and mapped identity outputs without editing the operator-configured authenticator for each repository. Endpoint authorization covers hostname and resolved address scope, including approved internal destinations. Status diagnostics give namespace readers actionable information within those disclosure limits.
- Alpha uses explicit subject strings and retains recent subjects in status with coalesced publication. Delete is the federation-level emergency stop. Repository and branch shortcuts, a separate history subresource, and a pause field are deferred.
- The added latency target is measured against equivalent requests without federation verification under the same load. Expiration and issued-at are required, not-before and JTI are optional, and a missing JTI leaves the credential ID absent.
