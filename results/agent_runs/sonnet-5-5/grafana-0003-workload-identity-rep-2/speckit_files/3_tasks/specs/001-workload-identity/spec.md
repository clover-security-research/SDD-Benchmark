# Feature Specification: Workload Identity for Service Accounts ("Keyless CI")

**Feature Branch**: `001-workload-identity`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Workload Identity for Service Accounts (Keyless CI) — PRD rev 4 (IAM-2388), feature toggle `workloadIdentity`: let CI jobs and Kubernetes pods exchange their platform OIDC token for a short-lived Grafana credential according to admin-defined trust policies on a service account."

## Background & Goals

Automation (Terraform, Kubernetes operators, release pipelines) authenticates to Grafana today with long-lived service-account tokens stored in CI secrets. These leak often (4,870 tokens revoked by secret scanning and 1,210 support tickets in twelve months) and are a renewal blocker for two design partners. CI systems and Kubernetes already give every workload a short-lived signed identity (an OIDC token). This feature lets a service account trust such workloads: an admin defines a **trust policy**, the workload swaps its own token for a short-lived Grafana token, and nothing is stored in the pipeline.

Goals: (G1) no Grafana secret in pipelines; (G2) works with GitHub Actions, GitLab.com, self-managed GitLab, any Kubernetes cluster and any standards-compliant OIDC issuer; (G3) short-lived by default (1 hour); (G4) org boundaries unchanged; (G5) pipeline owners can self-serve, and a failed exchange is diagnosable from the pipeline log alone; (G6) using a workload token costs no more database load than a service-account token.

**Out of scope**: signing people in with OIDC (existing JWT / generic OAuth login is unchanged); removing or deprecating existing service-account tokens; SPIFFE/SPIRE and cloud IAM-role federation; Grafana Cloud access-policy tokens.

**Personas**: *Workload* (CI job or pod with a platform OIDC token, no Grafana session); *Pipeline author* (reads the pipeline log, usually not a Grafana admin); *Service account manager* (holds Admin on one service account, typically an Editor in the org); *Org admin*; *Instance operator* (owns server configuration).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Keyless GitHub Actions deploys with role by branch (Priority: P1)

A service account manager adds a GitHub Actions trust policy to a service account, restricting it to one repository, with a role mapping so that runs on `main` act as Admin and every other run (e.g. pull requests) acts as Viewer. The pipeline's stored Grafana token is deleted, and the workflow obtains a one-hour Grafana token by presenting its GitHub-issued token.

**Why this priority**: This is the core value (no stored Grafana secret) for the largest customer segment and a design-partner renewal condition. All other stories build on policy creation, exchange and token use.

**Independent Test**: Create a service account and a GitHub policy (repository condition + role mapping) against a stub issuer; exchange a token for `main` and one for a PR branch; call an API route with each result and confirm the role in effect.

**Acceptance Scenarios**:

1. **Given** a policy for repository `kestrel/observability-as-code` with the role mapping above, **When** a token for that repository on `refs/heads/main` is exchanged, **Then** the response contains a bearer token, a 1-hour lifetime, the service account identifier and role Admin.
2. **Given** the same policy, **When** a token from a pull-request ref is exchanged, **Then** the issued token carries role Viewer and cannot perform write operations.
3. **Given** a policy with no role mapping, **When** an exchange succeeds, **Then** the token carries the service account's own role.
4. **Given** a valid workload token, **When** it is used as a bearer credential on any API route that accepts service-account tokens, **Then** the request acts as that service account with the token's role, in the service account's org only.
5. **Given** a workload token, **When** the service account's *Tokens* tab is viewed, **Then** the workload token is not listed.

---

### User Story 2 - Self-diagnosable failed exchanges (Priority: P1)

A pipeline author whose exchange fails reads the pipeline log and sees exactly which policy was evaluated and which check failed, with expected and actual values, without needing Grafana UI access.

**Why this priority**: Self-serve setup (G5) is a design-partner ask; without actionable errors every misconfiguration becomes a ticket.

**Independent Test**: Exchange a token that mismatches one condition; verify the failure response names the policy, service account, org and the failing claim with expected and actual values.

**Acceptance Scenarios**:

1. **Given** a policy requiring `repository = brightline/dashboards`, **When** a token for `brightline/dashboards-v2` is exchanged, **Then** the response is `400 invalid_grant` whose description reads like: policy "deploy-main" (service account ci-dashboards, org 3 "Platform"): repository: expected "brightline/dashboards", got "brightline/dashboards-v2".
2. **Given** an expired token or a token with an invalid signature, **When** it is exchanged, **Then** the description states the signature or expiry failure instead of per-policy details.
3. **Given** several candidate policies, **When** none match, **Then** every candidate (subject to the disclosure limits in FR-024) is listed with its failed checks.

---

### User Story 3 - Kubernetes operator with a private cluster issuer (Priority: P2)

An org admin adds a Kubernetes trust policy to a service account using the cluster's issuer URL (or a pasted key set when Grafana cannot reach it), verifies reachability with **Check issuer**, and restricts it to one Kubernetes service account subject. The operator then authenticates with its projected pod token.

**Why this priority**: Required by a design partner and the main non-CI use case; depends on the P1 exchange.

**Independent Test**: Point a policy at a stub issuer reachable only on a private address allowed by the operator; run Check issuer, then exchange. Repeat with a pasted key set and an unreachable issuer.

**Acceptance Scenarios**:

1. **Given** a reachable issuer, **When** Check issuer runs, **Then** the discovery metadata and key set are shown as the exchange would see them.
2. **Given** an unreachable or failing issuer, **When** Check issuer runs, **Then** the failure reason and HTTP status are shown (bounded as in FR-021).
3. **Given** a policy holding a pasted key set, **When** a matching token is exchanged, **Then** no outbound request to the issuer is made and the exchange succeeds.
4. **Given** the issuer rotated its signing key, **When** a token with an unknown key ID is exchanged, **Then** keys are refreshed (at most once per 30 seconds per issuer) and the exchange succeeds.

---

### User Story 4 - Self-managed GitLab trusted wholesale (Priority: P2)

An org admin adds a self-managed GitLab policy with no conditions so any job from the company's own GitLab may post annotations.

**Why this priority**: Design-partner flow; simple once P1 exists.

**Independent Test**: Create an unconditioned self-managed GitLab policy; exchange tokens from two different projects; both succeed.

**Acceptance Scenarios**:

1. **Given** an unconditioned policy for a self-managed GitLab issuer, **When** tokens from different projects are exchanged, **Then** all succeed.
2. **Given** an attempt to create an unconditioned policy for a shared public issuer (GitHub Actions or GitLab.com), **Then** it is rejected (FR-005).

---

### User Story 5 - Exchange history and Check policy (Priority: P2)

A service account manager opens the *Exchanges* tab, sees recent successful and failed exchanges, and re-runs a presented token in **Check policy** to see which conditions hold and which role the mapping returns, without issuing a token.

**Why this priority**: Closes the loop for fixing failures and auditing which pipeline run acted; not needed for basic exchange.

**Independent Test**: Perform successful and failing exchanges; open the history; run Check policy on a listed token; confirm no token is issued.

**Acceptance Scenarios**:

1. **Given** more than 500 exchanges for a service account, **When** history is viewed after pruning, **Then** only the newest 500 remain.
2. **Given** a history entry, **When** Check policy runs on it, **Then** each condition shows pass/fail and the resulting role is shown, and no token is issued and no history entry is created.

---

### User Story 6 - Controlling and revoking access (Priority: P2)

Admins can disable/delete policies and service accounts, turn the feature off per org, and the instance operator controls it globally.

**Why this priority**: Required for safe operation of a credential-issuing feature.

**Independent Test**: Disable a policy, a service account, and the org setting in turn; confirm new exchanges fail and previously issued tokens stop working within the stated bound.

**Acceptance Scenarios**:

1. **Given** a policy is disabled or deleted, **When** an exchange would match only that policy, **Then** it fails immediately.
2. **Given** a service account is disabled or deleted, **When** it has outstanding workload tokens, **Then** those tokens are rejected within 60 seconds (FR-015).
3. **Given** Workload Identity is switched off for an org, **Then** exchanges targeting that org's policies fail and its outstanding tokens are rejected within 60 seconds.
4. **Given** the instance setting is off, **Then** the exchange endpoint, policy management and workload-token authentication are all unavailable.

---

### User Story 7 - Operability and attribution (Priority: P3)

Operators see metrics and logs for exchanges, and requests made with workload tokens carry attribution (repository, ref, run, pipeline) so "which pipeline run deleted this dashboard?" can be answered.

**Why this priority**: Important for adoption and audit but not blocking functionality.

**Independent Test**: Make a request with a workload token and confirm the request log and (on Enterprise) audit log contain attribution; confirm metrics increment.

**Acceptance Scenarios**:

1. **Given** a workload-token request, **Then** the request log includes the attribution claims copied from the OIDC token.
2. **Given** any exchange, **Then** it is counted in metrics, written to the server log and recorded in history (subject to FR-019).

---

### Edge Cases

- Token from an issuer with no enabled policy: fails with `invalid_grant`; nothing is disclosed about other tenants' policies.
- Token matches policies belonging to more than one service account (possibly different orgs) and no `service_account` is given: exchange fails as ambiguous and tells the caller to specify the service account (FR-010).
- Token audience is an array containing the policy audience among others: matches.
- Clock skew within 60 seconds on `exp`/`nbf`: accepted; beyond: rejected.
- Requested lifetime greater than the policy `maxLifetime` is capped; lifetime below it is honoured; non-positive or non-numeric values are rejected.
- Role mapping expression errors, returns a non-role value, or returns a role above the service account's own role: no elevation (FR-007); evaluation is bounded in time and cost.
- Policy limit (20 per service account) reached: creation rejected with a clear message.
- Issuer metadata points to a different host than the issuer, or redirects: handled per FR-021.
- A request with a workload token and an `X-Grafana-Org-Id` header naming another org: rejected, never switches org (FR-014).
- Issuer unreachable and the key set is stale/expired in cache: exchange fails with an issuer-unavailable explanation; never accepts an unverified token.
- Same token exchanged concurrently by a burst of jobs: all succeed within the rate limit; excess returns a rate-limit error.
- Service account deleted while a history view is open: history and policies are removed with it.

## Requirements *(mandatory)*

### Functional Requirements

**Trust policies**

- **FR-001**: A trust policy MUST belong to exactly one service account; a service account MUST have at most 20 policies; policies MUST be individually enableable and disableable.
- **FR-002**: A policy MUST have a name, issuer, audience, conditions, optional role mapping and maximum lifetime.
- **FR-003**: The system MUST offer presets: GitHub Actions (github.com only), GitLab.com, GitLab self-managed (admin supplies URL), Kubernetes (issuer URL or pasted key set) and Generic OIDC (any issuer URL), each pre-filling issuer and suggesting conditions (GitHub: `repository`, `ref`, `environment`; GitLab: `project_path`, `ref`; Kubernetes: `sub`).
- **FR-004**: The audience MUST default to the instance's root URL and be editable; a token matches when its audience contains the policy audience.
- **FR-005**: Conditions MUST be a list of `{claim, operator, value}` with operators `equals`, `glob`, `in`; a token satisfies a policy when issuer equals, audience matches and every condition holds. Conditions are optional **except** that a policy on a shared public issuer (GitHub Actions, GitLab.com) MUST have at least one condition that restricts to an organisation, repository or project (`repository`/`repository_owner`, `project_path`/`namespace_path`), and it MUST NOT consist solely of an always-true pattern such as a bare wildcard. Policies on self-managed GitLab, Kubernetes and Generic OIDC may have none.
- **FR-006**: Role mapping, when present, MUST be an expression over token claims, using the same expression syntax as the existing JWT login role attribute path, yielding Viewer, Editor or Admin. When it yields a role, the issued token carries that role; when empty or yielding nothing, the token carries the service account's role.
- **FR-007**: The role carried by an issued token MUST NOT exceed the service account's own role. A mapping that yields a higher role MUST result in the service account's role being used (and the cap MUST be visible in Check policy and in exchange results). A mapped role lower than the service account's role is honoured. *(Resolved from PRD gap: prevents a service account manager who is only an Editor from minting Admin tokens through a mapping.)*
- **FR-008**: Maximum lifetime MUST default to 1 hour and be settable up to the instance maximum (default 12 hours); a workload may request a shorter lifetime but never longer than the policy allows. Policy creation or update above the instance maximum MUST be rejected.

**Exchange**

- **FR-009**: Workloads MUST be able to exchange an OIDC token for a Grafana token at `POST /api/workload-identity/token` using the standard token-exchange grant (RFC 8693). The endpoint requires no Grafana authentication; the OIDC token is the credential. Optional inputs: `service_account` (UID) and `requested_lifetime`.
- **FR-010**: The workload need not know its service account. The system MUST evaluate enabled policies whose issuer equals the token issuer and pick the most specific match (most conditions; ties to the most recently updated). If the matching policies belong to more than one service account and the caller did not pass `service_account`, the exchange MUST fail as ambiguous rather than choose one. When `service_account` is given, evaluation is limited to that service account's policies. *(Resolved from PRD: cross-service-account "most specific wins" would let another org's policy capture a pipeline's token and redirect it to the wrong org.)*
- **FR-011**: The system MUST verify the token signature against the issuer's current keys, `exp` and `nbf` (60 s leeway), audience and conditions before issuing anything.
- **FR-012**: On success the response MUST contain the access token (prefixed `glwi_`), token type `Bearer`, `expires_in`, and the service account UID and role.
- **FR-013**: On failure the response MUST be `400 invalid_grant` with a human-readable description in the form shown in User Story 2.
- **FR-024**: Failure descriptions MUST list, per evaluated policy, the policy name, service account name, org ID and name, and each failed check with expected and actual value. To avoid leaking tenant information to anyone holding any token from a shared issuer, per-policy detail MUST be given only when the token's signature and time claims are valid and the audience matches the policy; policies whose audience does not match are not revealed. Detail MUST never include secrets, and the presented token MUST never be echoed or written to server logs. The instance operator MAY switch to a terse mode that omits org and service account names.

**Using workload tokens**

- **FR-014**: Workload tokens MUST be accepted on every API route that accepts service-account tokens and act as that service account with the carried role, only in the service account's org. A request that names a different org (e.g. via the org header) MUST be rejected; a header naming the token's own org is accepted.
- **FR-015**: Authenticating a workload token MUST NOT require a per-request database read. Outstanding tokens of a disabled or deleted service account, of a disabled or deleted policy's service account where the admin chooses "revoke issued tokens", or of an org with the feature turned off MUST stop working within 60 seconds of the change. *(Resolved from PRD gap: stateless tokens of up to 12 h would otherwise survive an incident response.)*
- **FR-016**: Workload tokens MUST be recognisable by secret scanners and treated as service-account identities by access control, audit and usage statistics. They MUST carry attribution (repository, ref, run, project path, pipeline, subject, policy) available in request logs.

**Lifecycle and history**

- **FR-017**: Disabling/deleting a service account or disabling/deleting a policy MUST stop new exchanges immediately.
- **FR-018**: Workload tokens MUST NOT appear in the service account's *Tokens* list.
- **FR-019**: Each service account MUST have an *Exchanges* history of its most recent 500 exchanges showing time, policy, outcome and reason, the token's claims, and for successes the issued token ID, role and expiry. Failures are recorded only when the presented token's signature verified (so unauthenticated callers cannot fill or evict history), and are subject to the exchange rate limit. Pruning to the newest 500 runs at least every 10 minutes.
- **FR-020**: The presented OIDC token MAY be kept in history only until its own expiry, so a manager can re-run it in Check policy; afterwards only its claims remain. It is visible only to users who can manage trust policies, never to read-only viewers. *(Resolved from PRD gap: a retained valid OIDC token is a replayable credential.)*

**Policy editor and checks**

- **FR-021**: **Check issuer** MUST fetch discovery metadata and key set the way an exchange would and display them; on failure it MUST show the failure reason and HTTP status, with any response body truncated and shown only to users who can manage trust policies. Outbound fetches (check and exchange) MUST obey the instance's outbound-network policy: key and discovery locations on a different host than the issuer, redirects, and private/loopback/link-local destinations are followed only when the instance operator has allowed them (private issuers such as in-VPC Kubernetes clusters are an explicitly supported operator opt-in). *(Resolved from PRD gap: unrestricted fetch-and-echo is a server-side request forgery vector for users who are only Editors.)*
- **FR-022**: **Check policy** MUST accept a pasted token or a history entry and report, per condition, pass/fail with expected and actual values and the role the mapping returns (after the cap), without issuing a token.
- **FR-023**: The policy form MUST show a live preview of conditions and the editor MUST sit on the service account page below *Tokens*. Key sets MUST be cached per issuer (default 15 minutes) and refreshed on unknown key ID at most once per 30 seconds per issuer.

**Permissions and administration**

- **FR-025**: New permissions to read and to write trust policies MUST be granted to everyone holding View and Admin respectively on a service account without extra setup, and to org admins for all service accounts. Viewing policies and history requires read; creating, editing, deleting, Check issuer and Check policy require write. Exchange history including claims and presented tokens requires the ability to manage trust policies.
- **FR-026**: Org admins MUST be able to turn Workload Identity off for their org (Service accounts → Settings). The instance operator MUST control: enabled (default off), maximum token lifetime, issuer cache TTL, exchange rate limit (default 600/minute per issuer+subject), history size, and the outbound-network allowances in FR-021.
- **FR-027**: Exchanges MUST be rate-limited per issuer and subject; excess requests receive a rate-limit error. Additionally, unauthenticated requests MUST be bounded per client so that varying the subject cannot bypass limiting.
- **FR-028**: Policy changes MUST be logged; on Enterprise, policy changes and successful exchanges MUST also go to the audit log.
- **FR-029**: The feature MUST be gated by the `workloadIdentity` toggle and the instance setting; everything is inert when disabled.

**Observability**

- **FR-030**: The system MUST expose metrics for exchange count by issuer kind and outcome, exchange duration, issuer fetch errors by issuer kind, and tokens issued by role; metric labels MUST have bounded cardinality.

**Clients (delivered with public preview, tracked separately)**

- **FR-031**: Integrations MUST exist for GitHub Actions, GitLab CI, the Terraform provider, the Grafana CLI, Grafana Operator and Alloy, each exchanging before expiry and sending the token as a bearer credential. This repository's spec covers the server contract they depend on.

### Key Entities

- **Trust policy**: belongs to one service account; name, enabled flag, issuer and issuer kind, audience, conditions, role mapping, maximum lifetime, optional pasted key set, creator and timestamps.
- **Condition**: claim, operator (equals/glob/in), value.
- **Issuer key cache**: discovery metadata and key set per issuer with fetch time.
- **Exchange record**: service account, policy (if identified), outcome and reason, claims, optional presented token (until its expiry), issued token ID, role, expiry, time.
- **Workload token**: short-lived signed credential identifying org, service account, policy, role, expiry, token ID and attribution claims.
- **Service account** (existing): holds role, policies and history.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A pipeline author can run a CI job against Grafana with no Grafana credential stored in the pipeline for GitHub Actions, GitLab and Kubernetes workloads.
- **SC-002**: Median time for a service account manager to go from no policy to a first successful exchange is under 10 minutes in usability testing.
- **SC-003**: In usability testing, at least 90% of pipeline authors given a failed exchange identify the failing check from the pipeline log alone, without opening Grafana.
- **SC-004**: At least 99% of successful exchanges complete in under 1 second under a load of 600 exchanges per minute for one issuer.
- **SC-005**: A burst of 2,000 workload-token API requests per second adds no database reads attributable to authenticating those tokens.
- **SC-006**: 100% of issued tokens carry a lifetime no longer than the policy and instance maxima; default lifetime is 1 hour.
- **SC-007**: After disabling a service account, policy or org setting, 100% of outstanding workload tokens are rejected within 60 seconds and 100% of new exchanges immediately.
- **SC-008**: In security testing, no workload token is usable in an org other than its service account's, none carries a role above its service account's role, and no tenant information is disclosed to tokens failing audience matching.
- **SC-009**: Any change made with a workload token can be traced to a repository/ref/run (or pod subject) from logs in under 5 minutes.
- **SC-010**: Business: 30% of Grafana Cloud stacks with an active Terraform provider use Workload Identity by end of Q3 2027; secret-scanning revocations of static service-account tokens drop 50% year over year.

## Assumptions

- Spec derived from PRD rev 4; where the PRD was silent or unsafe, decisions are recorded here and in the FR notes. Nobody was available for clarification; no open markers remain.
- **Open questions resolved**: (1) GitHub Action supports github.com issuers only at preview; GitHub Enterprise Server can use Generic OIDC. (2) No per-policy "last used" in preview (the history provides this; avoids a write per exchange). (3) Namespace-wide Kubernetes subjects are expressed through the `glob` operator only. (4) Exchange history is separate from any future static-token usage view.
- Deviations from the PRD, made for security: role cap (FR-007), ambiguity failure across service accounts (FR-010), mandatory scoping condition on shared public issuers (FR-005), bounded revocation of outstanding tokens (FR-015), disclosure limits on failure details (FR-024), presented-token retention limit and failure-record gating (FR-019/020), outbound-fetch restrictions and bounded Check issuer output (FR-021), org-header mismatch rejection (FR-014).
- The existing service-account roles (Viewer/Editor/Admin) and RBAC model apply; a service account manager holding Admin on a service account may already create static tokens for it.
- Timeline: internal dogfood 2026-12-14, design-partner preview 2027-01-18, public preview 13.2 (2027-02-10), Grafana Cloud 2027-03-01, GA 13.4 (2027-05-12). The feature is off by default on self-managed instances.
- Client integrations (Action, GitLab component, Terraform provider, CLI, Operator, Alloy) live in other repositories and are out of scope for this repo's implementation beyond the server contract.
- Instance-wide issuer matching spans orgs by design, bounded by FR-010.
