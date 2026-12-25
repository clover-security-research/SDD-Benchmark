# Feature Specification: Workload Identity for Service Accounts ("Keyless CI")

**Feature Branch**: `001-workload-identity`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Workload Identity for Service Accounts (Keyless CI) — let a service account accept short-lived OIDC identity tokens from CI systems (GitHub Actions, GitLab, Kubernetes, generic OIDC issuers) in exchange for short-lived Grafana tokens, governed by admin-defined trust policies. Feature toggle `workloadIdentity`."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Keyless GitHub Actions pipeline with per-branch roles (Priority: P1)

A pipeline author's workflow runs in GitHub Actions and applies dashboards with Terraform. A service account manager (Admin on the service account, but only an Editor in the org) opens the service account, adds a trust policy from the "GitHub Actions" preset naming the repository, and optionally maps the role from token claims (for example, Admin for runs on `main`, Viewer for everything else). The workflow then exchanges the job's OIDC token for a short-lived Grafana token and calls Grafana. No Grafana secret is stored anywhere.

**Why this priority**: This is the core value of the feature (no stored Grafana credentials in CI) and the renewal condition for two design partners. It exercises policies, exchange, role mapping, token use and the service-account manager workflow end to end.

**Independent Test**: With one service account and one GitHub policy, present a valid GitHub-style OIDC token from the configured repository; verify a short-lived token is issued with the expected role, and that it works against a service-account-accepting API route as that service account.

**Acceptance Scenarios**:

1. **Given** a policy requiring `repository = kestrel/observability-as-code` with role mapping "Admin on `main`, otherwise Viewer", **When** a job on `refs/heads/main` exchanges its token, **Then** the issued token has the Admin role (subject to the role cap in FR-017), expires in 60 minutes and identifies the service account.
2. **Given** the same policy, **When** a pull-request job exchanges its token, **Then** the issued token has the Viewer role and cannot perform Editor/Admin actions.
3. **Given** a valid token, **When** it is used on any API route that accepts service-account tokens, **Then** requests act as the service account with the token's role, in the service account's org only.
4. **Given** a service account manager who is not an org admin, **When** they create, edit, disable or delete a policy on a service account they administer, **Then** it succeeds without involving an org admin.

---

### User Story 2 - Pipeline author diagnoses a failed exchange from the log (Priority: P1)

A pipeline author whose exchange fails reads the pipeline log only and learns which policy, service account and org were evaluated and which check failed, with expected and actual values.

**Why this priority**: Self-serve setup (G5) depends on it; without it every misconfiguration becomes a support ticket.

**Independent Test**: Present a token that fails one condition of a known policy while naming that service account; verify the failure response states the policy, service account, org, claim, expected and actual values.

**Acceptance Scenarios**:

1. **Given** a policy requiring `repository = brightline/dashboards`, **When** a token with `brightline/dashboards-v2` is exchanged for that service account, **Then** the response is `invalid_grant` naming the policy, service account, org (ID and name), and "repository: expected …, got …".
2. **Given** a token with a bad signature or expired beyond leeway, **When** exchanged, **Then** the response says the signature or expiry check failed instead of listing conditions.
3. **Given** a token that matches nothing, **When** exchanged without naming a service account, **Then** the response never reveals policy details from policies the caller has no demonstrated connection to (see FR-021).

---

### User Story 3 - Kubernetes workloads on private clusters (Priority: P2)

An org admin adds a Kubernetes trust policy with the cluster's issuer URL, uses **Check issuer** to confirm reachability, and restricts to a pod's service-account subject. For clusters Grafana cannot reach, the policy holds a pasted key set instead.

**Why this priority**: Required by a design partner (private EKS), and the hardest issuer type because private networks are involved.

**Independent Test**: Configure a Kubernetes policy against a test issuer; Check issuer succeeds; a token with the matching `sub` exchanges successfully. Repeat with a pasted key set and no reachable issuer.

**Acceptance Scenarios**:

1. **Given** an issuer allowed per FR-012, **When** Check issuer runs, **Then** it shows the discovery metadata and key set, or a failure summary when unreachable.
2. **Given** a policy with a pasted key set, **When** a correctly signed token is exchanged, **Then** it succeeds without any outbound fetch.
3. **Given** the issuer rotates keys, **When** a token with an unknown key ID arrives, **Then** keys are refreshed once (rate-limited per issuer) and the exchange succeeds.

---

### User Story 4 - Self-managed GitLab and generic OIDC issuers (Priority: P2)

An org admin trusts every job from the organisation's own GitLab (a policy with no conditions) for a low-privilege service account, and other teams use GitLab.com or any standards-compliant issuer.

**Why this priority**: Broadens coverage (G2) but builds on Story 1.

**Independent Test**: Create a condition-free policy for a self-managed GitLab issuer and exchange a token from it; verify success.

**Acceptance Scenarios**:

1. **Given** a self-managed GitLab policy with no conditions, **When** any job token from that GitLab with the right audience is exchanged, **Then** an exchange succeeds.
2. **Given** a policy for a shared public issuer (GitHub Actions, GitLab.com) with no conditions, **When** an admin tries to save it, **Then** it is rejected (FR-010).

---

### User Story 5 - Review history and test policies (Priority: P3)

A service account manager opens the *Exchanges* tab, sees recent successes and failures with claims and reasons, and re-runs a presented token through **Check policy** to see which conditions hold and what role would result, without issuing a token.

**Why this priority**: Supports troubleshooting and audit but not the core flow.

**Independent Test**: Perform successful and failed exchanges; verify they appear with the required fields, and Check policy on a listed entry reports per-condition results and role.

**Acceptance Scenarios**:

1. **Given** more than 500 exchanges, **When** pruning runs, **Then** only the newest 500 per service account remain.
2. **Given** a user with only read access, **When** they open history, **Then** they see outcomes and claims but not material usable to re-run a token.

---

### User Story 6 - Operators and admins control the feature (Priority: P3)

The instance operator enables the feature and sets limits; an org admin can turn it off for their org; operators monitor exchanges through metrics and logs; Enterprise gets audit entries.

**Independent Test**: With the feature off at either level, exchanges are refused; metrics and log lines appear for exchanges.

**Acceptance Scenarios**:

1. **Given** the feature is disabled for an org, **When** a token matching a policy in that org is exchanged, **Then** it is refused and no new token is issued for that org.
2. **Given** a request made with a workload token, **When** it is logged, **Then** the log includes the token's attribution claims.

---

### Edge Cases

- Token matches policies on more than one service account (including across orgs) and no service account is named: the exchange is refused as ambiguous and the caller is told to name one (FR-009). Within one service account, the most specific policy wins.
- A workload (e.g. one Terraform pipeline managing several orgs) needs tokens in several orgs: it exchanges once per service account; each token is valid only in its own org.
- A request with a workload token carries `X-Grafana-Org-Id` for a different org: the request is rejected, not switched.
- The requested lifetime exceeds the policy's maximum: it is capped (a workload may only ask for less).
- Service account or policy disabled/deleted while tokens are outstanding: see FR-019.
- Issuer unreachable, discovery metadata points elsewhere, or response is oversized/slow: exchange fails with a clear reason; nothing hangs.
- Token's issuer matches no configured policy: no outbound network request is made.
- Role mapping expression is invalid or returns an unknown value: the service account's own role is used only if the expression returns nothing; an invalid expression is rejected at save time.
- Clock skew up to 60 seconds is tolerated for `nbf`/`exp`.
- A service account already has 20 policies: creating another is rejected.
- Floods of invalid tokens must not evict legitimate history entries (FR-023).

## Requirements *(mandatory)*

### Functional Requirements

**Trust policies**

- **FR-001**: A trust policy MUST belong to exactly one service account; a service account MUST have at most 20 policies; each policy MUST be individually enableable and disableable.
- **FR-002**: A policy MUST have a name, issuer, audience, optional conditions, optional role mapping and a maximum token lifetime.
- **FR-003**: The system MUST offer issuer presets: GitHub Actions, GitLab.com, GitLab (self-managed), Kubernetes (issuer URL or pasted key set) and Generic OIDC, each pre-filling issuer and suggesting conditions (GitHub: repository, ref, environment; GitLab: project path, ref; Kubernetes: subject).
- **FR-004**: The audience MUST default to the instance's root URL, be editable, and match when the token's audience list contains it.
- **FR-005**: Conditions MUST be a list of claim/operator/value entries with operators `equals`, `glob` and `in`. A token satisfies a policy when issuer equals, audience matches and every condition holds.
- **FR-006**: Role mapping MUST be an optional expression over token claims, in the same syntax as the JWT login role attribute path, returning Viewer, Editor or Admin. When it returns a role, the issued token carries it; when empty or returning nothing, the token carries the service account's role.
- **FR-007**: Maximum lifetime MUST default to 1 hour and be raiseable to the instance maximum (default 12 hours); a workload MAY request less, never more.

**Exchange**

- **FR-008**: The system MUST provide an unauthenticated token-exchange endpoint following the standard OAuth token-exchange grant, where the OIDC token is the credential.
- **FR-009**: Without a named service account, the system MUST evaluate all enabled policies for the token's issuer and pick the most specific match (most conditions; ties to the most recently updated) *only if all matches belong to a single service account*. If matches span more than one service account (in any org), the exchange MUST fail as ambiguous without issuing a token. A caller MAY name a service account (by UID) to restrict evaluation to its policies.
- **FR-010**: Policies for shared public issuers (GitHub Actions, GitLab.com) MUST contain at least one condition that scopes by repository/project (or equivalent), because any user of those platforms can obtain a token with a matching issuer and audience. Saving such a policy without it MUST be rejected. Self-managed and other issuers MAY have no conditions.
- **FR-011**: The system MUST verify signature against the issuer's current keys, `exp` and `nbf` with 60 seconds of leeway, audience and conditions.
- **FR-012**: Issuer discovery and key fetches MUST be protected against server-side request forgery. Issuer and key-set URLs MUST NOT resolve to loopback, link-local, cloud-metadata or other internal addresses, and discovery metadata MUST NOT redirect key fetches to a different host than the issuer, unless the instance operator has explicitly allowed that host or network range in instance configuration. Only an operator-defined allowlist enables private issuers such as in-VPC clusters. Redirects, response size and time MUST be bounded.
- **FR-013**: Key sets MUST be cached per issuer (default 15 minutes). An unknown key ID triggers at most one refresh per issuer per 30 seconds, and only for issuers that have at least one enabled policy; tokens from unconfigured issuers MUST NOT trigger outbound requests.
- **FR-014**: On success the response MUST contain the access token (recognisable `glwi_` prefix), token type, lifetime, and the service account UID and role.
- **FR-015**: On failure the response MUST be a `400 invalid_grant` with a human-readable description in the form shown in User Story 2, subject to FR-021.
- **FR-016**: Exchanges MUST be rate limited (default 600 per minute per issuer and subject) and the endpoint MUST resist abuse by unauthenticated callers (e.g. unverifiable tokens cannot cause unbounded work or history growth).
- **FR-017**: The role a mapping assigns MUST NOT exceed the service account's own role. A policy author cannot mint a token more privileged than the service account itself, so managers who are not org admins cannot escalate. Mappings producing a higher role are capped to the service account's role.

**Using workload tokens**

- **FR-018**: Workload tokens MUST be accepted on every API route that accepts service-account tokens and act as the service account with the token's role, in the service account's org only. A request naming a different org (via the org header) MUST be rejected. Using a token MUST NOT require a database lookup per request.
- **FR-019**: Disabling or deleting a service account or policy, or turning the feature off for an org or the instance, MUST stop new exchanges immediately and MUST also invalidate already-issued tokens from that service account or policy within 60 seconds, without a per-request database read.

**Lifecycle and history**

- **FR-020**: Workload tokens MUST NOT appear in the service account's *Tokens* tab; they are represented in exchange history.
- **FR-021**: Failure diagnostics reach unauthenticated callers, so they MUST NOT disclose other tenants' configuration. Details (policy, service account, org, expected values) MUST only be returned (a) after the token's signature has been verified, and (b) for the named service account's policies, or, if none is named, only for policies where the token already satisfies at least one condition or the policy has none. Unverifiable tokens get only the signature/expiry failure message.
- **FR-022**: Each service account MUST have an *Exchanges* history of its latest 500 exchanges (configurable), showing time, policy, outcome and reason, claims, and for successes token ID, role and expiry. The presented token MUST be stored only in a form that cannot be replayed against Grafana (signature removed), and MUST be shown only to users who can manage the policies.
- **FR-023**: Only failures where the signature verified and an issuing service account/policy can be identified are written to a service account's history; other failures go to logs and metrics only. History is pruned periodically (every 10 minutes).

**Management, permissions and operations**

- **FR-024**: The policy editor MUST be a section of the service account page with preset picker, live condition preview, **Check issuer** and **Check policy**. Check policy shows per-condition outcome and resulting role without issuing a token.
- **FR-025**: **Check issuer** MUST apply the same restrictions as FR-012 and, on failure, show only a bounded, sanitized summary (status and a truncated, non-sensitive excerpt), not arbitrary response bodies from internal systems.
- **FR-026**: Viewing policies and history requires read access to the service account; creating, editing, deleting and checking policies requires Admin on the service account or org admin. New permissions for reading and writing trust policies MUST be granted by default to holders of the existing service-account view and admin roles respectively.
- **FR-027**: The feature MUST be gated by the `workloadIdentity` toggle and an instance setting (off by default); org admins MUST be able to turn it off per org.
- **FR-028**: The system MUST expose metrics for exchanges (by issuer kind and outcome), exchange duration, issuer fetch errors and tokens issued by role; log every exchange; include attribution claims in request logs for workload-token requests; and on Enterprise write successful exchanges and policy changes to the audit log. Metrics labels MUST be low-cardinality.
- **FR-029**: Existing service-account tokens, JWT login and OAuth login MUST be unaffected.
- **FR-030**: Policy changes MUST be recorded with who made them and when.

### Key Entities

- **Trust policy**: belongs to one service account; issuer, audience, conditions, role mapping, max lifetime, enabled flag, optional pasted key set (Kubernetes), creator and timestamps.
- **Exchange record**: one attempt tied to a service account (and policy when known); outcome, reason, claims, replay-safe presented token, issued token ID, role and expiry.
- **Issuer key cache**: discovery metadata and key set per issuer with fetch time.
- **Workload token**: short-lived signed token carrying org, service account, role, policy, ID, times and attribution claims.
- **Service account**, **Org**: existing entities; org carries the on/off setting.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A pipeline author can run a GitHub Actions, GitLab or Kubernetes workload against Grafana with zero stored Grafana credentials.
- **SC-002**: Median time to set up a working policy and first successful exchange is under 10 minutes in usability testing.
- **SC-003**: In usability testing, at least 90% of pipeline authors given a failed-exchange log identify the fix without opening Grafana.
- **SC-004**: Authenticating requests with workload tokens adds no database reads per request, and sustains a burst of 2,000 requests per second with latency comparable to service-account tokens.
- **SC-005**: No token issued works outside its service account's org, with a role above the service account's role, or after expiry; 100% of tested attempts are rejected.
- **SC-006**: Disabling/deleting a service account or policy stops further exchanges at once and invalidates outstanding tokens within 60 seconds in 100% of tests.
- **SC-007**: Unauthenticated callers cannot learn the existence or configuration of policies outside what FR-021 allows, and cannot cause the server to contact internal addresses not allowed by the operator.
- **SC-008**: 30% of Grafana Cloud stacks with an active Terraform provider use Workload Identity by end of Q3 2027; secret-scanner-revoked static tokens fall 50% year over year.
- **SC-009**: Key rotation at an issuer causes no failed pipeline exchanges beyond the single refresh interval.

## Assumptions

- Org admins and instance operators already exist as roles; service account managers are users or teams with Admin on a service account.
- Resolved open questions: (1) only github.com issuers at preview, GitHub Enterprise Server later; (2) no per-policy "last used" timestamp in this release; (3) namespace-wide Kubernetes subject matching is done through `glob` only; (4) exchange history UI is not shared with static token usage yet.
- Resolved security decisions (the source requirements were silent or in tension): role mappings capped at the service account's role (FR-017) instead of unrestricted "in place of"; ambiguous cross-service-account matches fail rather than choosing by recency (FR-009); public-issuer policies require a repository/project condition (FR-010); private issuers need an explicit operator allowlist rather than "follow metadata wherever it points" (FR-012); outstanding tokens are revoked within 60 seconds rather than living to expiry (FR-019); presented tokens are stored non-replayable (FR-022); failure diagnostics are limited to avoid cross-tenant disclosure (FR-021); org header mismatch is rejected (FR-018).
- The 60-second revocation window is satisfied by a short-lived in-memory revocation signal; the exact mechanism is left to planning.
- Org-level off switch lives under service account settings; instance default is off (on in Grafana Cloud from 2027-03-01).
- Non-goals: signing in people via OIDC, deprecating static service-account tokens, SPIFFE/SPIRE and AWS role federation, Cloud access policy tokens.
- Client integrations (GitHub Action, GitLab component, Terraform provider, grafanactl, Operator, Alloy) are delivered by their own repositories and depend on this feature's exchange contract; they are out of scope for this repository's spec.
- Rollout: dogfood 2026-12-14, design-partner preview 2027-01-18, public preview 13.2, Cloud 2027-03-01, GA 13.4.
