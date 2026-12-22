# Feature Specification: Workload Identity for Service Accounts ("Keyless CI")

**Feature Branch**: `001-workload-identity-keyless-ci`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Workload Identity for Service Accounts ("Keyless CI"), rev 4, 2026-12-04. Service accounts accept short-lived OIDC identity tokens issued by CI systems (GitHub Actions, GitLab), Kubernetes and other OIDC issuers. These tokens are exchanged, under admin-defined trust policies, for short-lived Grafana workload tokens, so that no long-lived Grafana credential has to be stored in pipelines."

## Overview

Customers automate Grafana from CI pipelines and Kubernetes workloads using long-lived service-account tokens stored as pipeline secrets. These tokens leak often: secret scanning revoked 4,870 of them in the last year, and they generate a large share of support tickets. Every major CI platform and Kubernetes already gives each workload a short-lived, signed identity token. With Workload Identity, a service account can accept those tokens. Under a **trust policy**, the workload exchanges its own identity token for a short-lived Grafana **workload token**, so the pipeline stores no Grafana credential.

Because the exchange endpoint is unauthenticated, and because several supported issuers are shared by millions of unrelated tenants (github.com, gitlab.com), this feature adds a new way into every org on the instance. The specification below keeps the PRD's goals (G1–G6). It tightens several PRD behaviours that would otherwise let outsiders or lower-privileged users gain access. Those deviations are listed in **Security Decisions (deviations from PRD)** so planners and reviewers can see them clearly.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - CI job calls Grafana without a stored secret (Priority: P1)

A service account manager (for example, Lena: an Editor who holds Admin on the `ci-dashboards` service account) adds a GitHub Actions trust policy to the service account and restricts it to the repository `kestrel/observability-as-code`. The pipeline author removes the stored Grafana token from the repository secrets. The workflow now exchanges the job's own identity token for a Grafana workload token and uses it to apply dashboards.

**Why this priority**: This is the core value of the feature (G1). Without it nothing else matters, and the design partners have made it a renewal condition.

**Independent Test**: Create a service account with one trust policy for a test issuer. Present a valid identity token that matches the policy. Receive a workload token. Use it to call an API that accepts service-account tokens, and confirm that the call succeeds as that service account. A token from a non-matching repository must be rejected.

**Acceptance Scenarios**:

1. **Given** a service account with an enabled GitHub Actions policy that requires `repository = kestrel/observability-as-code`, **When** a job in that repository presents its identity token with the Grafana audience, **Then** the exchange succeeds. The response contains a workload token (prefix `glwi_`), its type (Bearer), its lifetime in seconds, the service account's identifier and the granted role.
2. **Given** that workload token, **When** the job calls any API that accepts service-account tokens, **Then** the request is processed as the service account, in the service account's org, with the granted role.
3. **Given** the same policy, **When** a job in another repository (on github.com) presents its token, **Then** the exchange is rejected and no token is issued.
4. **Given** no policy settings for lifetime, **When** a token is issued, **Then** it expires 1 hour after issue.
5. **Given** an issued workload token, **When** its expiry passes, **Then** API calls with it are rejected.

---

### User Story 2 - Pipeline author understands a failed exchange from the pipeline log (Priority: P1)

Priya copies a working workflow into a new repository. The exchange fails. The failure message in her pipeline log tells her which check failed and what value the token had, so she knows what to ask the service account manager to change. She does not need access to the Grafana UI.

**Why this priority**: Self-service troubleshooting (G5) decides whether the feature is adopted or turns into support tickets. It ships together with the exchange.

**Independent Test**: Exchange a token that names a service account but fails one condition. Check that the error response states the failing check with the expected and the actual value. Exchange a token that names no service account and matches nothing. Check that the error is generic and reveals nothing about other tenants.

**Acceptance Scenarios**:

1. **Given** a policy "deploy-main" on service account `ci-dashboards` (org 3 "Platform") that requires `repository = brightline/dashboards`, **When** a token from `brightline/dashboards-v2` is exchanged with `service_account` set to that service account's UID, **Then** the response is `400 invalid_grant`. The description names the policy, the service account and the org, and contains `repository: expected "brightline/dashboards", got "brightline/dashboards-v2"`.
2. **Given** a token whose signature cannot be verified, or which has expired, **When** it is exchanged, **Then** the description says the signature or expiry check failed and does not evaluate policies.
3. **Given** a token that matches no policy, **When** it is exchanged without `service_account`, **Then** the description states that no trust policy matched and tells the author to pass `service_account` for details. It does not list policies, service accounts, orgs or expected values (see SD-2).

---

### User Story 3 - Service account manager configures trust policies self-serve (Priority: P1)

Anyone who holds Admin on a service account (directly or through a team), and every org admin, can create, edit, enable, disable and delete that service account's trust policies. They don't need to file a ticket with an org admin. They pick a preset (GitHub Actions, GitLab.com, GitLab self-managed, Kubernetes, Generic OIDC). The form fills in the issuer and the audience and suggests conditions.

**Why this priority**: Without a way to create policies, nothing can be exchanged. Self-service is goal G5.

**Independent Test**: As an Editor who holds Admin on one service account, create, edit, disable and delete a policy on it. Confirm that the same user cannot manage policies on a service account where they lack Admin, and that a Viewer of the service account can only list policies.

**Acceptance Scenarios**:

1. **Given** a user with Admin on a service account, **When** they choose the GitHub Actions preset and enter a repository, **Then** the issuer is set to `https://token.actions.githubusercontent.com`, the audience defaults to the instance's public URL, and the suggested conditions include `repository`, `ref` and `environment`.
2. **Given** a service account that already has 20 policies, **When** someone tries to add a 21st, **Then** the request is rejected with a clear message.
3. **Given** a user with only read access to the service account, **When** they view it, **Then** they can see its policies but cannot create, edit, delete or check them.
4. **Given** a policy is disabled or deleted, **When** a matching token is presented, **Then** no new workload token is issued for that policy, starting immediately.
5. **Given** a GitHub Actions or GitLab.com policy, **When** the manager tries to save it without a condition that pins the repository, project or owner (namespace), **Then** the save is rejected with an explanation (see SD-1).
6. **Given** a user with Admin on a service account whose own org role is Editor, **When** they set a role mapping that can return a role higher than the service account's role, **Then** the save is rejected (see SD-3).

---

### User Story 4 - One service account serves read-only and deploy jobs via role mapping (Priority: P2)

Kestrel wants pull-request runs to plan with read-only access and runs on `main` to apply. Lena sets the policy's role mapping to `ref == 'refs/heads/main' && 'Admin' || 'Viewer'`. A pull-request run gets a Viewer token and a `main` run gets an Admin token. This works because the `ci-dashboards` service account itself has the Admin role.

**Why this priority**: The main design partner asked for it, and it avoids needing two service accounts per repository. Basic exchange (US1) works without it.

**Independent Test**: Set a role mapping on a policy whose service account has role Admin. Exchange tokens with different `ref` values. Confirm that the issued role follows the expression, never exceeds the service account's role, and falls back to the service account's role when the expression returns nothing.

**Acceptance Scenarios**:

1. **Given** a service account with role Admin and the mapping above, **When** a token with `ref = refs/pull/7/merge` is exchanged, **Then** the issued token carries Viewer.
2. **Given** the same, **When** a token with `ref = refs/heads/main` is exchanged, **Then** the issued token carries Admin.
3. **Given** an empty mapping, or a mapping that returns nothing or an unknown value, **When** a token is exchanged, **Then** the issued token carries the service account's own role.
4. **Given** a service account with role Viewer whose mapping (set by an org admin before the service account's role was lowered) evaluates to Admin, **When** a token is exchanged, **Then** the issued role is capped at Viewer.

---

### User Story 5 - Kubernetes workload on a private cluster (Priority: P2)

Magnus (org admin) adds a Kubernetes policy to the `grafana-operator` service account. He enters the cluster's issuer URL and uses **Check issuer** to confirm that Grafana can reach the issuer's discovery document and keys. He adds `sub = system:serviceaccount:grafana:grafana-operator`. If Grafana cannot reach the cluster at all, he can paste the cluster's public key set into the policy instead.

**Why this priority**: The second design partner needs it, and goal G2 requires Kubernetes support. GitHub and GitLab work without it.

**Independent Test**: Create a Kubernetes policy with a pasted key set. Exchange a token signed by the matching private key with the right `sub` and confirm that it succeeds. Confirm that a token with another `sub` fails.

**Acceptance Scenarios**:

1. **Given** a reachable issuer URL, **When** the manager presses Check issuer, **Then** the system shows whether discovery and key retrieval succeeded, and which keys (key IDs and algorithms) were found.
2. **Given** an issuer URL that is unreachable or returns an error, **When** Check issuer runs, **Then** the system shows the failing step, the HTTP status (if any) and a classified reason (DNS failure, connection refused, timeout, TLS error, non-JSON response, missing `jwks_uri`, blocked destination). It does not show the raw response body (see SD-5).
3. **Given** a Kubernetes policy with a pasted key set, **When** a token signed with one of those keys is exchanged, **Then** it is verified against the pasted keys without any network fetch.
4. **Given** the issuer rotates its signing key, **When** a token with a new key ID arrives, **Then** the system refreshes that issuer's keys (at most once per 30 seconds per issuer) and the exchange succeeds without operator action.

---

### User Story 6 - Self-managed GitLab trusted for all its pipelines (Priority: P3)

Halvorsen trusts every pipeline on its private GitLab. Magnus adds a "GitLab (self-managed)" policy to `annotations-bot` with no conditions, so any job from that GitLab can post annotations.

**Why this priority**: This is a convenience for single-tenant issuers. The same result is possible with a wildcard condition.

**Independent Test**: Create a self-managed GitLab policy with no conditions and exchange tokens from two different projects on that issuer. Both must succeed.

**Acceptance Scenarios**:

1. **Given** a GitLab (self-managed) or Kubernetes or Generic OIDC policy with no conditions, **When** saved, **Then** it is accepted with a visible warning that every token from that issuer will be trusted.
2. **Given** that policy, **When** any job on that GitLab exchanges a token with the right audience, **Then** the exchange succeeds.
3. **Given** a policy whose issuer is a known shared multi-tenant issuer (github.com Actions or gitlab.com), even when it was entered through the Generic OIDC or self-managed preset, **When** it is saved with no pinning condition, **Then** it is rejected (SD-1).

---

### User Story 7 - Exchange history and policy debugging (Priority: P3)

A service account manager opens the service account's **Exchanges** tab. It shows recent successful and failed exchanges with the time, the policy, the outcome, the reason, the presented token's claims and, for successes, the issued token's ID, role and expiry. They use **Check policy** with a freshly pasted identity token to see which conditions hold and which role the mapping would return, without issuing a token.

**Why this priority**: This supports operations and audit. Core flows work without it.

**Independent Test**: Make several successful and failed exchanges against one service account and confirm that they appear in its history with the specified fields. Run Check policy with a pasted token and confirm that it shows the result of each condition and does not issue a token or add a success entry.

**Acceptance Scenarios**:

1. **Given** exchanges made against a service account's policies, **When** a user with read access opens Exchanges, **Then** they see up to the most recent 500 entries, newest first, with the fields listed above.
2. **Given** an exchange history entry, **When** it is viewed, **Then** it shows the token's claims but never the raw presented identity token or any usable credential (SD-6).
3. **Given** a pasted token, **When** Check policy runs, **Then** each condition shows pass or fail with the expected and the actual value, and the resulting role is shown. No token is issued.

---

### User Story 8 - Revoking access stops issued tokens quickly (Priority: P2)

A service account is compromised or retired. An org admin disables or deletes it, disables or deletes a trust policy, or turns Workload Identity off for the org. New exchanges stop immediately. Workload tokens that were already issued stop working within a short, bounded time, not at the end of their up-to-12-hour lifetime.

**Why this priority**: Incident response is the reason short-lived credentials exist. A revocation gap of up to 12 hours would contradict the feature's security purpose (SD-4).

**Independent Test**: Issue a workload token, disable the service account, and confirm that the token is rejected within the revocation bound. Repeat for policy deletion, policy disable and the org-level switch.

**Acceptance Scenarios**:

1. **Given** an issued workload token, **When** its service account is disabled or deleted, **Then** new exchanges fail immediately and the token stops working within 60 seconds.
2. **Given** an issued workload token, **When** the policy that issued it is disabled or deleted, **Then** the token stops working within 60 seconds.
3. **Given** an org admin turns Workload Identity off for the org, **When** any workload token for that org is used or any exchange is attempted for policies in that org, **Then** it is rejected within 60 seconds. Existing service-account tokens (`glsa_`) are unaffected.
4. **Given** the service account's role is lowered, **When** a previously issued token with a higher role is used, **Then** the effective role is the lower of the token's role and the service account's current role within 60 seconds.

---

### User Story 9 - One pipeline manages several orgs (Priority: P3)

Northwind Freight runs one Terraform pipeline that manages 12 orgs. It has one service account (with a trust policy) per org. It exchanges its identity token once per org, passing that org's `service_account`, and uses each workload token only against its own org.

**Why this priority**: This is a design-partner need. It is built from the P1 pieces.

**Independent Test**: Create two orgs, each with a service account whose policy matches the same pipeline. Exchange with each `service_account` and confirm that each token works only in its own org.

**Acceptance Scenarios**:

1. **Given** matching policies on service accounts in two orgs, **When** the pipeline exchanges without `service_account`, **Then** the exchange is rejected as ambiguous, and the message tells the author to pass `service_account` (SD-7).
2. **Given** a workload token for org A, **When** a request carries an org header naming org B, **Then** the request is rejected (or served only in org A, never in org B). The token never grants access outside its service account's org (G4).

---

### Edge Cases

- **Shared issuer with no pinning condition**: rejected at save time for GitHub Actions and gitlab.com issuers (SD-1).
- **Token with an unknown issuer**: rejected with a generic message, with **no outbound network request**. Discovery and keys are only fetched for issuers that at least one enabled policy on the instance names.
- **Issuer discovery or `jwks_uri` pointing at internal or link-local addresses** (for example cloud metadata endpoints): fetches follow the instance's outbound-request restrictions (SD-5). Fetches are limited in size and time, and redirects are re-checked against the same restrictions.
- **Unknown `kid` flood**: forced key refreshes are limited to one per 30 seconds per issuer, so attackers cannot use the system to hammer the issuer or amplify traffic.
- **Clock skew**: `exp` and `nbf` are accepted with 60 seconds of leeway. Tokens without `exp` are rejected.
- **Unsupported or `none` signing algorithm**: rejected. Only asymmetric algorithms published by the issuer are accepted.
- **Audience as string or list**: the token matches when its `aud` equals the policy's audience or contains it.
- **Requested lifetime** greater than the policy's maximum: capped at the policy's maximum. Zero or negative values are rejected. Below the maximum, the requested value is honoured.
- **Policy maximum lifetime** above the instance limit (default 12h): rejected at save time.
- **Multiple matching policies on the same service account**: the most specific one wins (most conditions; on a tie, the most recently updated).
- **Matching policies on different service accounts**: the exchange is rejected as ambiguous unless `service_account` is given (SD-7).
- **`service_account` names a disabled, deleted or unknown service account, or one in an org where Workload Identity is turned off**: a generic failure. The response does not confirm whether the service account exists unless one of its policies' issuers equals the token's issuer.
- **Claim missing** from the token for a condition: the condition fails, and the actual value is reported as "(missing)".
- **Non-string claim values** (lists, numbers, booleans): `equals` and `glob` compare the string form of the value. `in` matches when the claim value, or any element of a list claim, is in the set.
- **Rate limit exceeded** (default 600 per minute per issuer+subject): the response is `429` and the history records the failure. A per-client-address limit also protects the endpoint from unauthenticated floods.
- **Feature toggle or instance setting off**: the exchange endpoint and the policy APIs respond as not found, and workload tokens are rejected.
- **Instance signing key rotated**: workload tokens signed with the previous key stay valid until expiry, as long as that key is still published by the instance.
- **Raw workload token or identity token sent somewhere else**: identity tokens are never stored or logged. Workload tokens carry a prefix that secret scanners can detect.
- **History size**: entries beyond the newest 500 per service account are pruned periodically, so the table can briefly exceed 500 entries between prune runs.

## Requirements *(mandatory)*

### Functional Requirements

**Trust policies**

- **FR-001**: The system MUST let a trust policy belong to exactly one service account, and MUST limit each service account to 20 policies.
- **FR-002**: Each policy MUST have a name, an issuer, an audience, a list of conditions (possibly empty), an optional role mapping, a maximum lifetime and an enabled flag. Policies MUST be individually enabled and disabled.
- **FR-003**: The system MUST offer the following presets: GitHub Actions (issuer `https://token.actions.githubusercontent.com`; suggested conditions `repository`, `ref`, `environment`), GitLab.com (issuer `https://gitlab.com`; `project_path`, `ref`), GitLab self-managed (the GitLab URL; `project_path`, `ref`), Kubernetes (the cluster's issuer URL or a pasted public key set; `sub`) and Generic OIDC (any HTTPS issuer URL).
- **FR-004**: The audience MUST default to the instance's public root URL and MUST be editable. A token MUST match only when its audience equals or contains the policy's audience.
- **FR-005**: Conditions MUST be a list of claim / operator / value entries with operators `equals`, `glob` and `in`. A token MUST satisfy a policy only when the issuer is equal, the audience matches and **every** condition holds.
- **FR-006**: A policy with no conditions MUST be allowed only for issuers that are not known shared multi-tenant issuers. For GitHub Actions (`https://token.actions.githubusercontent.com`) and GitLab.com (`https://gitlab.com`), a policy MUST include at least one `equals` or `in` condition (or a `glob` that has a fixed owner or namespace prefix) on a claim that identifies the owner, repository or project (GitHub: `repository`, `repository_id`, `repository_owner`, `repository_owner_id`, `sub`; GitLab: `project_path`, `project_id`, `namespace_path`, `namespace_id`, `sub`). The check MUST be based on the issuer value itself, not on the preset chosen. Saving a condition-less policy for any other issuer MUST show a warning. (SD-1)
- **FR-007**: The role mapping MUST be an optional expression over the token's claims, in the same syntax and semantics as the existing JWT sign-in role attribute path. When it returns `Viewer`, `Editor` or `Admin`, that role MUST be used. When it is empty or returns nothing or any other value, the service account's own role MUST be used.
- **FR-008**: The role carried by an issued token MUST NOT exceed the service account's own role at issue time. A higher mapped result MUST be capped to the service account's role. (SD-3)
- **FR-009**: Saving a policy whose role mapping can return a role higher than the service account's role MUST be rejected. If the service account's role is lowered later, FR-008 caps the result at exchange time.
- **FR-010**: The maximum lifetime MUST default to 1 hour and MUST NOT exceed the instance-wide maximum (default 12 hours). A workload MAY request a shorter lifetime, and the issued lifetime MUST be the smaller of the requested value and the policy maximum.
- **FR-011**: Users with read access to a service account MUST be able to list its policies. Users with Admin on that service account, and org admins, MUST be able to create, update, enable, disable, delete and check its policies. Permission to manage policies MUST be part of the existing service-account "View" and "Admin" permission sets, so that no extra setup is needed.
- **FR-012**: Policy changes MUST NOT allow a user to grant a workload more access than that user could already grant by creating a service-account token for the same service account.

**Exchange**

- **FR-013**: The system MUST provide an unauthenticated token-exchange endpoint that follows the OAuth 2.0 Token Exchange standard (RFC 8693). It MUST accept the grant type, the subject token, the subject token type (ID token or JWT), an optional `service_account` UID and an optional requested lifetime.
- **FR-014**: Before any network fetch or signature check, the system MUST read the token's issuer without verifying it. It MUST then select the candidate enabled policies whose issuer equals it exactly, restricted to the named service account when `service_account` is given. Policies in orgs where Workload Identity is turned off, and policies on disabled service accounts, MUST be excluded. If there are no candidates, the exchange MUST fail without any outbound request.
- **FR-015**: The system MUST verify the token's signature against the issuer's current published keys (or the policy's pasted key set), MUST require `exp`, and MUST check `exp` and `nbf` with 60 seconds of leeway. It MUST reject the `none` algorithm and symmetric algorithms.
- **FR-016**: Among the candidates that match, the system MUST choose the most specific policy (most conditions; on a tie, the most recently updated). If the matching policies belong to **more than one service account** and the request has no `service_account`, the exchange MUST fail as ambiguous. (SD-7)
- **FR-017**: On success, the response MUST contain the workload token (prefix `glwi_`), the token type `Bearer`, its lifetime in seconds, the service account's UID and the granted role.
- **FR-018**: On failure, the response MUST be `400` with error `invalid_grant`, and the error description MUST follow these disclosure rules (SD-2):
  - Signature, format or expiry failures: state which check failed, and nothing else.
  - When `service_account` is given and the token passes signature and expiry checks: for each of that service account's enabled policies **whose issuer equals the token's issuer**, list the policy name, the service account name, the org ID and name, and each failed check with the expected and the actual value (as in User Story 2).
  - When `service_account` is not given: say that no policy matched, give the token's issuer, audience and `sub` as seen by Grafana, and suggest passing `service_account`. Do not reveal any policy, service account, org or expected value.
- **FR-019**: The system MUST rate-limit exchanges per issuer + subject (default 600 per minute) and per client address, and MUST return `429` when a limit is exceeded.
- **FR-020**: The system MUST cache each issuer's discovery data and keys (default 15 minutes). When a token has a key ID that is not in the cache, it MUST refresh that issuer at most once per 30 seconds.
- **FR-021**: Discovery and key fetches MUST be limited to HTTPS (with an operator setting to allow plain HTTP for in-cluster issuers). They MUST follow the instance's outbound-request restrictions, including any configured allow or deny lists of hosts and blocking of link-local and cloud-metadata addresses. They MUST apply size and time limits, and MUST re-check every redirect and every `jwks_uri` against the same rules. (SD-5)

**Using workload tokens**

- **FR-022**: Workload tokens MUST be accepted, as a Bearer credential, on every API route that accepts service-account tokens. They MUST act as the service account, in its org, with the role the token carries, limited by FR-025.
- **FR-023**: A workload token MUST work only in the org of its service account. A request that names another org (for example through the org-selection header) MUST NOT be served in that other org. (G4)
- **FR-024**: Checking a workload token on a request MUST NOT need a per-request database read (G6). Cached state, refreshed in the background, may be consulted.
- **FR-025**: Already issued workload tokens MUST stop working within 60 seconds after any of the following: the service account is disabled or deleted; the issuing policy is disabled or deleted; Workload Identity is turned off for the org or the instance. The effective role MUST be the lower of the token's role and the service account's current role, with the same freshness bound. (SD-4)
- **FR-026**: Requests made with a workload token MUST carry the token's attribution data (for example repository, ref, run ID, project path, pipeline ID, subject, policy and token ID) in the request log.

**Lifecycle, history and settings**

- **FR-027**: Workload tokens MUST NOT appear in the service account's Tokens list.
- **FR-028**: The system MUST record each exchange attempt that reaches a known service account's policies (successful and failed) in that service account's history. Each entry MUST include the time, the policy, the outcome, the reason, the token's claims and, for successes, the issued token ID, role and expiry. The history MUST be visible to users with read access to the service account, and MUST be pruned to the newest 500 entries (configurable) per service account.
- **FR-029**: The system MUST NOT store, log or display the raw presented identity token. (SD-6)
- **FR-030**: Check policy MUST evaluate a pasted identity token against a stored policy, including signature verification. It MUST show the pass or fail result of each condition with the expected and the actual value, and the resulting role (after the cap). It MUST NOT issue a token or record a successful exchange.
- **FR-031**: Check issuer MUST fetch the issuer's discovery data and keys under the same rules as the exchange (FR-021). It MUST show the keys found (key IDs and algorithms) or the failing step with the HTTP status and a classified error. It MUST NOT return raw response bodies from the fetched host.
- **FR-032**: Org admins MUST be able to turn Workload Identity off for their org. Instance operators MUST be able to enable or disable the feature and set the maximum lifetime, cache duration, rate limit and history size in configuration. The feature MUST be off by default and gated behind the `workloadIdentity` feature toggle.
- **FR-033**: The system MUST expose operational metrics for exchanges (count by issuer kind and outcome, and duration), for issuer fetch errors (by issuer kind) and for issued tokens (by role). Label values MUST be bounded (no issuer URLs, subjects or orgs as labels).
- **FR-034**: Every exchange MUST be written to the server log under a dedicated logger. In editions with an audit log, successful exchanges and policy changes MUST also go to the audit log.

### Security Decisions (deviations from PRD)

The PRD was approved, but implementing these points literally would create exploitable weaknesses. Each decision below keeps the PRD's goal and changes the mechanism. Reviewers should confirm these during `/speckit-clarify` or planning.

- **SD-1 — No condition-less policies on shared issuers.** PRD FR-5 allows a policy with no conditions to accept every token from its issuer. For GitHub Actions and gitlab.com, that means **any repository or project of any user on those platforms** could act as the service account. The PRD's own example (§4.3) is a private self-managed GitLab, so this is kept for single-tenant issuers (self-managed GitLab, Kubernetes, Generic OIDC) with a warning. It is rejected for shared issuers (FR-006).
- **SD-2 — The unauthenticated error response does not list other tenants' policies.** PRD §8.2 lists, for *every* enabled policy on the instance with the token's issuer, the policy name, service account name, org ID and name, and the expected values. Anyone can get a GitHub Actions token for a free repository, so anyone could list every org on the instance that uses GitHub Actions, along with their service accounts and repositories. The detailed form in §4.4 is kept when the caller names a `service_account`: that is the pipeline author's normal setup, and the action and Terraform provider pass it. The request must also carry a validly signed token from the same issuer. Without `service_account`, the error is generic (FR-018). Even with `service_account`, the details reveal only the configuration of that one service account to someone who already knows its UID. This is accepted as the cost of goal G5.
- **SD-3 — Role mapping cannot escalate above the service account's role.** PRD FR-6 lets the mapping replace the service account's role. A user who holds Admin on a service account (often an Editor, as in §3) could then set a mapping that returns `Admin` and give their pipeline org-admin rights, which is more than they could grant with a `glsa_` token. The mapped role is capped at the service account's role (FR-008, FR-009). The §4.1 flow still works because `ci-dashboards` has the Admin role.
- **SD-4 — A bounded revocation delay instead of "no revocation".** PRD §6.4 makes token validation depend only on the token's own claims, so disabling or deleting a service account or policy only stops *new* exchanges (FR-14). Leaked tokens would stay valid for up to 12 hours. Requirement FR-025 sets a revocation bound of 60 seconds or less. FR-024 still forbids a per-request database read, so G6 holds: the check uses an in-memory, periodically refreshed view of disabled or deleted service accounts, policies, org switches and current service-account roles.
- **SD-5 — Issuer fetches are protected against SSRF, and Check issuer does not echo response bodies.** PRD §6.2/§6.5 fetches any issuer URL with the standard outbound client, "follows discovery metadata wherever it points", and returns the raw response body to the user. Since Editors who hold Admin on a service account can enter any issuer URL, this would let them read internal endpoints (such as cloud metadata credentials or internal admin APIs) through Grafana. Fetches follow the instance's outbound-request restrictions. Operators can allow private hosts (needed for the Halvorsen private-cluster flow) through configuration. Check issuer reports statuses and classified errors only (FR-021, FR-031). The exchange endpoint fetches only issuers that are already named by an enabled policy (FR-014), so unauthenticated callers cannot trigger arbitrary fetches.
- **SD-6 — Presented identity tokens are not stored in history.** PRD FR-16 stores the presented token so that it can be replayed in Check policy. Kubernetes projected tokens and some OIDC tokens remain valid for hours. Anyone with *read* access to the service account could then copy a token from history and exchange it themselves, possibly gaining a higher mapped role than their own access allows. History keeps claims only. Check policy takes a freshly pasted token (FR-029, FR-030).
- **SD-7 — Matches across service accounts are ambiguous, not "most specific wins".** PRD FR-9 picks the most specific policy across the whole instance. A service account manager in another org could create a more specific policy that matches a victim's pipeline. The victim's exchange would then silently return a token for the attacker's org, and the pipeline would send its dashboards, alert rules and any embedded secrets there. When matches span more than one service account, the exchange fails unless the caller passes `service_account` (FR-016). Most-specific selection still applies among one service account's own policies.

### Key Entities

- **Trust policy**: Describes which external workloads may act as a given service account. Attributes: identifier, org, service account, name, enabled flag, issuer, issuer kind (GitHub, GitLab.com, GitLab self-managed, Kubernetes, generic OIDC), audience, conditions, optional role mapping, maximum lifetime, optional pasted public key set, creator, created and updated timestamps.
- **Condition**: One test on a token claim: claim name, operator (`equals`, `glob`, `in`), value or values.
- **Issuer key cache**: Per issuer: the last fetched discovery data, the public key set and the fetch time. It is shared across orgs and holds public data only.
- **Exchange record**: One entry in a service account's history: time, org, service account, policy (if one matched), outcome, reason, claims from the presented token and, for successes, the issued token ID, role and expiry. It never contains the raw presented token.
- **Workload token**: A short-lived signed credential issued by Grafana. It identifies the org, the service account, the role, the issuing policy, a unique token ID, the issue and expiry times, and attribution data from the presented token. It is not persisted as a record.
- **Org Workload Identity setting**: A per-org on/off switch, managed by org admins.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A pipeline on each supported platform (GitHub Actions, GitLab.com, self-managed GitLab, Kubernetes, generic OIDC issuer) can call Grafana APIs with no Grafana credential stored in the pipeline, its secrets or its cluster.
- **SC-002**: In usability testing, the median time from opening a service account to a pipeline's first successful exchange is under 10 minutes.
- **SC-003**: In 90% of test scenarios with a misconfigured repository, branch or audience, a pipeline author who names a service account identifies the cause from the pipeline log alone, without Grafana UI access.
- **SC-004**: An API request made with a workload token costs no more backend storage reads than the same request made with an existing service-account token, including at a burst of 2,000 requests per second.
- **SC-005**: After a service account or policy is disabled or deleted, or the org switch is turned off, 100% of previously issued workload tokens are rejected within 60 seconds.
- **SC-006**: An unauthenticated caller with a valid token from a shared issuer, and no matching policy, learns nothing about other orgs' policies, service accounts or org names from any response.
- **SC-007**: No issued workload token ever carries a role higher than its service account's role at issue time.
- **SC-008**: Issuer key rotation causes zero failed exchanges, apart from tokens presented within 30 seconds after a previous forced refresh for the same issuer.
- **SC-009** (business): By end of Q3 2027, 30% of Grafana Cloud stacks that have an active Terraform provider use Workload Identity. Service-account tokens revoked by secret scanning go down 50% year over year.

## Assumptions

- **Scope**: Human sign-in with OIDC, removal of `glsa_` tokens, SPIFFE/SPIRE, AWS IAM-role federation and Grafana Cloud access-policy federation are out of scope (PRD non-goals). The GitHub Action, GitLab CI component, Terraform provider, CLI, Operator and Alloy integrations live outside this repository. This spec covers only the server side and the service-account UI they rely on.
- **Open question 1 (GitHub Enterprise Server)**: Only github.com Actions gets a preset at preview. GitHub Enterprise Server issuers can be configured through Generic OIDC (and are single-tenant, so condition-less policies are allowed with a warning).
- **Open question 2 ("last used")**: The policy list shows a "last used" time per policy, taken from the most recent successful exchange in history. This is cheap and helps cleanup.
- **Open question 3 (namespace shortcut)**: There is no special shortcut for Kubernetes namespaces. The Kubernetes preset offers `glob` with an example `system:serviceaccount:<namespace>:*`.
- **Open question 4 (reuse history UI for `glsa_`)**: The history UI is kept separate for now. Reuse is not a requirement of this feature.
- The detailed failure output (§4.4) assumes that the pipeline integrations pass `service_account` by default. Without it, authors get a generic message telling them to add it.
- Role ordering is Viewer < Editor < Admin. A service account with role "None" can only issue tokens with role None (the mapping cannot raise it).
- "Org admin turns Workload Identity off" disables both exchanges and the use of existing workload tokens in that org, within the revocation bound.
- The instance's existing outbound-request restrictions (and a dedicated allowlist setting where needed) are the operator's tool for allowing private Kubernetes or GitLab issuers. Operators of private clusters (for example Halvorsen) are expected to configure them. A pasted key set always works without any network access.
- Allowing plain-HTTP issuers (for example in-cluster `http://` endpoints) is off by default and is turned on by the operator.
- The workload token is signed with the instance's existing signing keys, so tokens survive restarts and work across instances that share those keys.
- History retention defaults to 500 entries per service account and is pruned every 10 minutes.
- Milestones: internal dogfood 2026-12-14, design-partner preview 2027-01-18, public preview in 13.2 (2027-02-10), Grafana Cloud default-on from 2027-03-01, GA in 13.4 (2027-05-12).
