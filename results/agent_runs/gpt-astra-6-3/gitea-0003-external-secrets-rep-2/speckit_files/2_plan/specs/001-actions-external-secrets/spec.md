# Feature Specification: External Secrets and Rotation for Actions

**Feature Branch**: Detached checkout (no branch created)
**Created**: 2026-12-25
**Status**: Draft
**Input**: External Secret Backends & Rotation for Actions, PRD v0.5, targeting Gitea 1.29

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a secret manager (Priority: P1)

Sofia connects her organization's secret manager once and grants the billing repository access to the production database password.

**Why this priority**: Owners need control over what each deployment can read before teams can use external secrets.

**Independent Test**: Create a connection as an owner, review its reachability and grants, then attempt the same changes as a maintainer.

**Acceptance Scenarios**:

1. **Given** the feature is disabled, **When** a team runs an existing workflow, **Then** stored secrets work unchanged and no external calls occur.
2. **Given** an enabled instance, **When** Sofia saves a permitted endpoint and grant, **Then** she sees the connection, scope and latest health result without seeing stored credentials.
3. **Given** a non-owner, **When** they attempt to change a grant through either management channel, **Then** access is denied and the grant remains unchanged.

### User Story 2 - Run a reusable workflow safely (Priority: P1)

Ravi selects a service through a workflow input. Only the authorized job receives that service's requested field.

**Why this priority**: Teams can remove duplicate secrets only if dynamic selection preserves access boundaries.

**Independent Test**: Run the same workflow against allowed and ungranted services and compare job results with backend records.

**Acceptance Scenarios**:

1. **Given** a trusted billing deployment, **When** its service input selects billing, **Then** the job receives the password at startup, logs mask it and the backend identifies billing and production.
2. **Given** the same connection, **When** another repository, environment or field lacks a grant, **Then** no read is attempted for that target and no job step starts.
3. **Given** Eli's fork contribution, **When** its run is approved or retried, **Then** neither resolution nor direct tool access obtains credentials, even through a reusable workflow.

### User Story 3 - Honor rotation and end access (Priority: P1)

Dana rotates a password or revokes access without editing workflows or waiting for cached copies to expire.

**Why this priority**: Stale credentials defeat centralized control.

**Independent Test**: Rotate and then revoke during a reuse window. Repeat requests and cancel a leased job.

**Acceptance Scenarios**:

1. **Given** a previously resolved reference, **When** the backend changes the current value, **Then** the next delivery supplies only the replacement. After revocation it fails.
2. **Given** a running leased job, **When** renewal is denied, **Then** access ends and the job stops. Cancellation also ends renewal and triggers release.
3. **Given** two concurrent jobs requesting the same field, **When** one ends, **Then** its lease ends independently and the other job retains only its own authority.

### User Story 4 - Use a backend-aware tool (Priority: P2)

Ravi runs a tool that needs temporary direct access. Mina reviews what access was issued.

**Why this priority**: Direct access supports tools that cannot consume a supplied value.

**Independent Test**: Compare tool access with passthrough disabled and enabled, then review the job summary and audit history.

**Acceptance Scenarios**:

1. **Given** an ordinary read grant, **When** a tool requests passthrough without owner opt-in, **Then** issuance fails.
2. **Given** explicit permission, **When** a tool receives temporary access, **Then** only the requested granted field is readable, access ends with the job and Mina can trace issuance without seeing the token.

### Edge Cases

- A missing input, ambiguous path, encoded separator or parent segment must fail before a read. A neighboring service with a similar name gains no access.
- If one of several references fails, withhold all results, release acquired leases and identify the failed reference safely.
- A queued job whose repository changed owners must lose its old grants. A job without a verified environment cannot satisfy an environment restriction.
- If a previously healthy destination becomes prohibited or redirects to a prohibited address, block contact even during health checks and renewal.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: External secrets MUST default to off under `[actions] EXTERNAL_SECRETS = false`. While off, reject external requests without backend contact, suppress health checks and preserve ordinary Actions secrets.
- **FR-002**: Only organization owners MUST be able to list, create, inspect, update, test and remove connections and manage grants through Org → Actions → Secret backends and equivalent organization management automation. Enforce organization boundaries in both channels.
- **FR-003**: Each connection MUST have an organization-unique name, provider, secure endpoint and compatible authentication method. Support HashiCorp Vault with AppRole and AWS Secrets Manager with an IAM role. Encrypt stored authentication material with Gitea's SECRET_KEY and allow replacement without readback.
- **FR-004**: Reject malformed, insecure or forbidden endpoints on save. Apply instance outbound policy to every destination at contact time, including resolved addresses, redirects, authentication and lease operations. Never forward credentials to another origin. Periodically check status without reading secrets and show last check time and reachability separately from authorization.
- **FR-005**: Default to no access. Owners MUST grant exact backend paths and keys to all current organization repositories or selected repositories, optionally restricted to verified deployment environments. Require all conditions of a single grant together. Connection eligibility alone grants no reads.
- **FR-006**: Workflows MUST be able to name a connection, path and key using `secrets.ext`. For example, `secrets.ext('vault-prod', 'secret/data/${{ inputs.service }}', 'password')` selects a service password. Expand supported job context and inputs once at actual job start. Treat substitutions as literal single path segments. Reject unresolved, empty, ambiguous or traversal forms. Authorize the exact final resource the backend will interpret before reading it.
- **FR-007**: Determine trust, organization, repository and environment from verified run provenance on every attempt. Deny unknown or untrusted origins, including fork PR code, before any job-related backend authentication, read, reuse or token issuance. Approval, reruns and called workflows MUST preserve these restrictions.
- **FR-008**: Connection credentials MUST establish access under a backend-verifiable identity bound to the acting repository and environment. Backend policy MUST independently permit the read and backend audit MUST distinguish those scopes. Refuse unsupported identity bindings or denied access without falling back to shared authority.
- **FR-009**: Inject only requested fields as masked secrets into the requesting job attempt before its first step. Never send connection credentials to runners. Never persist resolved values or temporary credentials in Gitea, including queued work, history and diagnostics. Mask them in job logs and exclude them from summaries, errors and audit records.
- **FR-010**: Missing resources, denied access, unavailable backends and uncertain freshness MUST fail resolution without stale or local fallback. Give a safe failure reason without revealing whether an unauthorized resource exists.
- **FR-011**: Allow temporary reuse for at most 60 seconds by default within one job attempt, connection, repository, environment, path, key and version. Never share results or leases across attempts. Recheck current grants, backend authorization, version and validity before every delivery. Skip backend contact only when immediate invalidation is guaranteed. Otherwise verify directly or fetch anew.
- **FR-012**: Follow the latest valid version. Rotation, revocation, grant removal or connection changes MUST override remaining reuse time and leases immediately. Discard affected results, end invalid access and obtain fresh authorization before further delivery. Re-resolve on the next request after expiry.
- **FR-013**: Request a job-specific lease where offered, renew before expiry only while authorized and running, and release on success, failure, cancellation or runner loss. Stop affected jobs on lost authority or failed renewal. Record failed releases and retry until released or expired.
- **FR-014**: Passthrough MUST require connection owner opt-in and an explicit trusted job request. Issue only short-lived, job-bound access limited to requested granted paths and keys under the same identity, network, masking, rotation and termination rules. Deny issuance if the provider or execution environment cannot enforce these limits.
- **FR-015**: Record owner changes and successful and failed access decisions with time, actor, organization, repository, environment, job attempt where applicable, connection, safe reference identifier, outcome, reuse decision and lease or passthrough lifecycle. Restrict audit details to authorized owners. Job summaries MUST list resolved references for existing job viewers without exposing sensitive expanded inputs or credential material.
- **FR-016**: Operators MUST be able to measure adopting organizations, resolution counts, reuse ratio, lease usage and elapsed time from reported rotation to first fresh delivery without recording values.

### Key Entities *(include if feature involves data)*

- **Connection** associates one organization and provider with protected authentication material, health and passthrough settings.
- **Grant** links a connection and exact resource to allowed repositories and environments.
- **Reference** identifies a requested field and its effective version for one job attempt.
- **Lease** represents temporary authority with a scope, owner job, expiry and release state.
- **Audit event** links a configuration or access decision to its actor, scope, time and outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On each launch provider, an owner and maintainer can complete a deployment and repeat it after rotation with zero manual secret copies or workflow edits.
- **SC-002**: Across 100 concurrent job attempts spanning two repositories and two environments, zero results or leases cross attempts and every successful read is attributable to its repository and environment.
- **SC-003**: In every rotation and revocation trial, including requests within 60 seconds, the first subsequent request receives the current authorized value or fails safely. Zero invalidated values are delivered.
- **SC-004**: Review of all acceptance runs finds zero unauthorized reads, fork credentials, prohibited destination contacts or exposed test secrets in retained records and logs.
- **SC-005**: Reviewers can account for every tested grant change, denial, temporary access issuance and termination without inspecting secret values. No completed job retains usable delegated access.
- **SC-006**: At least four of five pilot maintainers can identify the failed reference and distinguish a policy denial from an unreachable backend using job feedback alone.

## Assumptions

- The 1.29 pilot pairs Vault with AWS Secrets Manager for cloud coverage. Additional providers including Azure Key Vault and GCP Secret Manager, wider KMS integration, richer audit and explicit per-reference version selection are deferred to 1.30 or later. Reject pin requests in 1.29. Future pins select only a still-authorized valid version.
- Isolation, immediate invalidation and backend authorization take precedence over the draft's shared cache, shared read identity and automatic passthrough. The 60-second default bounds reuse even when the provider guarantees prompt invalidation.
- Providers and trusted runners must support the controls required for each enabled capability. Rotation governs subsequent deliveries. Previously disclosed static values cannot be recalled from a running process. The backend operator must invalidate old credentials at the consuming service.
- Scope is organization-owned Actions workflows. Gitea does not manage upstream secret creation or rotation, replace its local store or extend external access to other consumers.
