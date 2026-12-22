# Feature Specification: Workload Identity for Service Accounts ("Keyless CI")

**Feature Branch**: `001-workload-identity-federation`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Workload Identity for Service Accounts ("Keyless CI") — let a service account accept short-lived OIDC identity tokens issued to CI jobs (GitHub Actions, GitLab) and Kubernetes pods, governed by per-service-account trust policies, exchanged for short-lived Grafana tokens so no Grafana secret is stored in pipelines. Feature toggle `workloadIdentity`; public preview 13.2, GA 13.4."

## Overview

Today every automation that talks to Grafana (Terraform in CI, Kubernetes operators, release pipelines) uses a long-lived service-account token stored as a CI or Kubernetes secret. These tokens leak and are rarely rotated. Workload Identity lets a **service account** declare **trust policies** describing which external workloads may act as it. A workload presents the signed identity token its platform already gives it (GitHub Actions / GitLab CI job token, Kubernetes projected service-account token, or any standards-compliant OIDC issuer) and receives a short-lived Grafana **workload token** in exchange. Nothing is stored in the pipeline.

### Personas

- **Workload** — a CI job or pod holding an identity token from its platform; has no Grafana session.
- **Pipeline author** — writes the workflow/Helm chart; usually not a Grafana admin; reads the pipeline log, not the Grafana UI.
- **Service account manager** — anyone holding Admin on a specific service account (often an Editor-level team that owns the pipeline).
- **Org admin** — creates service accounts, can manage every trust policy in the org, can turn Workload Identity off for the org.
- **Instance operator** — runs the Grafana server and owns server configuration.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - GitHub Actions job deploys dashboards without a stored secret (Priority: P1)

Lena (Editor in the org, Admin on the `ci-dashboards` service account) opens the service account, adds a trust policy using the **GitHub Actions** preset, and enters the repository `kestrel/observability-as-code`. The issuer and audience are filled in for her and repository/ref/environment conditions are suggested. She deletes the stored Grafana token from the repository's secrets and adds the Grafana workload identity step to the workflow. On the next run, the job exchanges its GitHub identity token for a Grafana workload token and Terraform applies dashboards with it. The job log shows which service account, role and lifetime were obtained.

**Why this priority**: This is the core value proposition (G1) and the single most common automation path; it exercises policy creation, the exchange, and use of the workload token on the API end to end. Without it, nothing else matters.

**Independent Test**: Enable the feature, create one service account with one GitHub Actions trust policy, present a validly signed token for the matching repository to the exchange, and call an existing API route (e.g. create a dashboard) with the returned token. Delivers keyless CI for GitHub on its own.

**Acceptance Scenarios**:

1. **Given** a service account with an enabled GitHub Actions policy conditioned on `repository = kestrel/observability-as-code` and the default audience, **When** a job from that repository presents a valid identity token whose audience includes the Grafana URL, **Then** the exchange succeeds and returns a bearer workload token, its lifetime (default 60 minutes), the service account identifier, and the granted role.
2. **Given** a workload token obtained in scenario 1, **When** the job calls any API route that accepts service-account tokens, **Then** the request is authorized exactly as if made by that service account with the token's role, in that service account's org only.
3. **Given** the same policy, **When** a job from a different repository presents a valid token, **Then** the exchange is refused with `invalid_grant`.
4. **Given** a service-account manager who is an Editor (not an org admin) and holds Admin on the service account, **When** they create, edit, enable/disable or delete a trust policy on that service account, **Then** the action succeeds without any org admin involvement; **and When** they try the same on a service account they do not administer, **Then** it is refused.
5. **Given** a workload token, **When** its lifetime has elapsed, **Then** API requests made with it are rejected as unauthenticated.

---

### User Story 2 - One service account, different roles for PR and main-branch runs (Priority: P1)

Kestrel wants pull-request runs to `terraform plan` with read-only access and runs on `main` to `apply`. Instead of two service accounts, Lena sets the policy's role mapping to `ref == 'refs/heads/main' && 'Admin' || 'Viewer'` on a service account whose own role is Admin.

**Why this priority**: Least-privilege for untrusted PR code is a security requirement for the design partners; without it they must create and maintain two service accounts per repository.

**Independent Test**: With one policy carrying a role mapping, exchange a PR-run token and a main-branch token and verify the roles granted and enforced on the API.

**Acceptance Scenarios**:

1. **Given** the role mapping above and a service account whose role is Admin, **When** a pull-request run exchanges its token, **Then** the workload token carries `Viewer` and write calls are denied.
2. **Given** the same, **When** a run on `refs/heads/main` exchanges its token, **Then** the workload token carries `Admin`.
3. **Given** a service account whose role is Editor and a mapping that returns `Admin`, **When** a token is exchanged, **Then** the exchange is refused with reason "mapped role exceeds service account role" (and the editor warned about this when the policy was saved, FR-017) — a role mapping can never grant more than the service account's own role.
4. **Given** a policy with no role mapping, or a mapping that returns nothing, **When** a token is exchanged, **Then** the workload token carries the service account's own role.
5. **Given** a mapping that returns a value other than `Viewer`, `Editor` or `Admin` (e.g. `GrafanaAdmin`, `None`, a typo), **When** a token is exchanged, **Then** the exchange is refused with a reason stating the mapping returned an invalid role.

---

### User Story 3 - Pipeline author diagnoses a failed exchange from the job log (Priority: P2)

Priya at Brightline copies Kestrel's workflow into a new repository. Her job fails. From the job log alone she learns the exchange failed because no trust policy accepted her repository, sees which value her token presented, and gets a reference she can hand to the service account manager. The manager opens the service account's *Exchanges* tab, finds the failed attempt by its reference, sees which condition failed with the expected and actual values, fixes the policy, and Priya re-runs successfully.

**Why this priority**: Self-service troubleshooting (G5) is what makes adoption scale beyond admins; failed exchanges were a large share of the support tickets that motivated this feature. It is valuable but builds on Story 1.

**Independent Test**: Present tokens that fail for each reason category (bad signature, expired, wrong audience, unmatched condition, invalid role mapping, ambiguous match, service account disabled) and verify the pipeline-facing message and the manager-facing history entry for each.

**Acceptance Scenarios**:

1. **Given** a token whose `repository` claim matches no policy, **When** the exchange is attempted, **Then** the response is `400 invalid_grant` with a description that states the failure category ("no trust policy matched"), lists the token's own relevant claim values (issuer, audience, subject and the claims used by policy conditions), and includes an exchange reference ID; it does **not** reveal policy names, service account names, org IDs/names, or expected condition values to the unauthenticated caller.
2. **Given** a token with an invalid signature or that is expired/not yet valid, **When** the exchange is attempted, **Then** the description says so specifically (signature invalid / expired / not yet valid / unknown signing key / issuer not trusted by this instance).
3. **Given** a failed exchange that could be attributed to a service account's policies, **When** a user with read access to that service account opens its *Exchanges* tab, **Then** they see the attempt with time, outcome, reference ID, each candidate policy and, for every failed check, the expected and the actual value (the §4.4 PRD format).
4. **Given** a manager pasting a token (or choosing an entry from the exchange history) into **Check policy**, **When** they run it, **Then** they see, per condition, whether it holds, the audience result, and the role the mapping returns — without a token being issued and without the check being recorded as an exchange.

---

### User Story 4 - Kubernetes operator in a private cluster (Priority: P2)

Halvorsen runs the Grafana Operator in a private EKS cluster whose issuer is only reachable inside their network, where their self-managed Grafana also runs. Magnus (org admin) adds a **Kubernetes** trust policy to the `grafana-operator` service account with the cluster issuer URL, presses **Check issuer** to confirm Grafana can reach it, and adds the condition `sub = system:serviceaccount:grafana:grafana-operator`. The operator mounts a projected token with audience `https://grafana.halvorsen.internal/` and switches to workload identity. For a cluster Grafana cannot reach at all, the policy can hold a pasted key set instead of an issuer URL.

**Why this priority**: Kubernetes is the second-largest automation population (G2) and has distinct issuer-reachability needs; it depends on Story 1's exchange.

**Independent Test**: Configure a Kubernetes policy against a reachable test issuer and, separately, one with a pasted key set; verify Check issuer output and successful exchanges for a matching pod token.

**Acceptance Scenarios**:

1. **Given** an issuer URL reachable from Grafana and permitted by the instance's outbound rules, **When** the manager presses **Check issuer**, **Then** they see whether discovery succeeded, the key-set location, the number and IDs of keys found, and the signing algorithms.
2. **Given** an issuer that fails (DNS error, connection refused, non-2xx, invalid document), **When** Check issuer runs, **Then** the manager sees the failure category and HTTP status code, but not the raw response body or response headers.
3. **Given** a Kubernetes policy with a pasted key set, **When** a pod token signed by one of those keys is exchanged, **Then** it succeeds without Grafana contacting the issuer.
4. **Given** the issuer rotates its signing key, **When** a token signed with the new key is exchanged, **Then** Grafana refreshes the issuer's keys and the exchange succeeds without operator action.

---

### User Story 5 - Trusting every pipeline on a private, single-tenant issuer (Priority: P3)

Halvorsen's self-managed GitLab hosts only their own pipelines. Magnus adds a **GitLab (self-managed)** policy to the `annotations-bot` service account with no conditions, so any job from that GitLab may post annotations.

**Why this priority**: Convenience for single-tenant issuers; narrower audience than the stories above.

**Independent Test**: Create a condition-less policy for a self-managed issuer, exchange tokens from two different projects, and verify both succeed; attempt to save a condition-less policy for a shared issuer and verify it is refused.

**Acceptance Scenarios**:

1. **Given** a GitLab (self-managed), Kubernetes or Generic OIDC policy with no conditions, **When** any validly signed token from that issuer with a matching audience is exchanged, **Then** it succeeds.
2. **Given** the GitHub Actions or GitLab.com preset (issuers shared by every customer in the world), **When** a manager saves a policy without a condition that pins it to their own owner/namespace (see FR-007), **Then** saving is refused with an explanation.
3. **Given** a condition-less policy, **When** it is saved, **Then** the editor shows a clear warning that every workload from that issuer will be accepted.

---

### User Story 6 - Lifecycle control and org-level kill switch (Priority: P2)

A security team needs to cut off a pipeline quickly: they disable the trust policy, disable or delete the service account, or (org admin) turn Workload Identity off for the whole org.

**Why this priority**: Incident response is a precondition for security sign-off at the design partners; tokens that remain usable for hours after a cut-off would undermine the "short-lived" promise.

**Independent Test**: Obtain a workload token, perform each cut-off action, and verify that new exchanges fail immediately and the already-issued token stops working within the propagation bound.

**Acceptance Scenarios**:

1. **Given** an enabled policy, **When** it is disabled or deleted, **Then** new exchanges against it fail immediately.
2. **Given** a service account that is disabled or deleted, or whose org has Workload Identity turned off, **When** a workload tries to exchange, **Then** the exchange fails immediately.
3. **Given** already-issued workload tokens, **When** any of the actions in scenarios 1–2 happens, or the service account's role is lowered below the token's role, **Then** those tokens stop being accepted on the API within 60 seconds on every Grafana instance serving the org.
4. **Given** the instance-level setting is off or the feature toggle is disabled, **When** any exchange or workload-token request arrives, **Then** it is refused and the trust-policy UI and endpoints are not available.

---

### User Story 7 - One pipeline managing several orgs (Priority: P3)

Northwind Freight runs one Terraform pipeline that manages 12 orgs. Each org has its own service account with a trust policy for the same repository. The pipeline exchanges once per org by naming the service account, and existing scripts that send an org header continue to work.

**Why this priority**: Multi-org instances must keep org isolation (G4); serving them well is secondary to the single-org path.

**Independent Test**: Two orgs, each with a service account trusting the same repository; exchange naming each service account and verify each token works only in its own org.

**Acceptance Scenarios**:

1. **Given** policies in two orgs that both match a token, **When** the workload exchanges without naming a service account, **Then** the exchange is refused as ambiguous and the description tells the caller to pass the service account identifier.
2. **Given** the same, **When** the workload names a service account, **Then** only that service account's policies are evaluated.
3. **Given** a workload token for org A, **When** a request carries an org header selecting org B, **Then** the request is rejected; an org header equal to the token's own org is accepted.

### Edge Cases

- **Token with multiple audiences**: matches when any `aud` entry equals the policy's audience exactly (after normalizing a trailing slash on URL audiences).
- **Missing claim referenced by a condition**: the condition fails; the history shows "claim absent".
- **Non-string claims** (numbers, booleans, arrays) under `equals`/`glob`/`in`: compared on their canonical string form; arrays never satisfy `equals`/`glob` and are reported as type mismatch.
- **Glob edge cases**: `*` does not cross `/`; `**` does; matching is case-sensitive; an empty pattern never matches.
- **Clock skew**: `exp`/`nbf`/`iat` checked with 60 seconds of leeway; tokens with no `exp` are refused.
- **Unsigned or weakly signed tokens**: `alg: none` and symmetric (HMAC) algorithms are refused; only asymmetric algorithms advertised by the issuer are accepted.
- **Token's issuer has no enabled policy on the instance**: refused without Grafana contacting that issuer (prevents using the endpoint to make Grafana fetch attacker-chosen URLs).
- **Unknown key ID**: triggers at most one key refresh per issuer per 30 seconds; if still unknown, refused as "unknown signing key".
- **Issuer unreachable while cached keys are still valid**: cached keys keep being used; when the cache has expired and refresh fails, exchanges fail with "issuer keys unavailable" and the fetch error is counted.
- **Discovery document points keys to a different host**: followed, but subject to the same outbound restrictions as the issuer URL itself.
- **Requested lifetime** greater than the policy's maximum: clamped to the maximum (not an error); zero, negative or non-numeric: refused.
- **Same identity token exchanged repeatedly**: allowed while it is valid (CI retries), subject to the rate limit.
- **Rate limit exceeded** (600/min per issuer + subject, applied only after signature verification): `429`-style refusal with a retry hint; unverified requests are separately limited per client address so forged tokens cannot exhaust a real subject's budget.
- **21st policy on a service account**: creation refused with a clear message.
- **Two policies on different service accounts in the same org both match** (no service account named): refused as ambiguous, same as across orgs.
- **Two policies on the same service account match**: the most specific (most conditions; ties → most recently updated) is used.
- **Service account deleted while history exists**: its history and policies are deleted with it.
- **Role mapping expression invalid** (syntax error): policy cannot be saved; if an expression fails at runtime it is a failure reason, never a silent fallback to a higher role.
- **Very large or malformed identity token** (over 16 KB, not a compact JWS): refused before any processing.
- **Workload token presented to a Grafana instance that has a different signing key** (e.g. another instance): rejected.

## Requirements *(mandatory)*

### Functional Requirements

**Enablement**

- **FR-001**: The capability MUST be off unless both the `workloadIdentity` feature toggle and the instance setting are enabled; when off, the exchange, trust-policy management, history and workload-token authentication MUST all be unavailable.
- **FR-002**: Org admins MUST be able to turn Workload Identity off (and back on) for their org; when off, the org's policies are not evaluated and its outstanding workload tokens are rejected (FR-030).
- **FR-003**: Instance operators MUST be able to configure: the maximum workload token lifetime (default 12h), issuer key cache duration (default 15m), exchange rate limit (default 600/min per issuer+subject), history size per service account (default 500), and the outbound rules for issuer fetching (FR-022).

**Trust policies**

- **FR-004**: A trust policy MUST belong to exactly one service account in one org. A service account MUST support up to 20 policies. Each policy MUST be individually enable-/disable-able.
- **FR-005**: A policy MUST have: name (unique per service account), issuer kind (GitHub Actions, GitLab.com, GitLab self-managed, Kubernetes, Generic OIDC), issuer URL (or, for Kubernetes only, a pasted key set), audience, conditions, optional role mapping, and maximum lifetime.
- **FR-006**: Presets MUST pre-fill the issuer (`https://token.actions.githubusercontent.com` for GitHub Actions, `https://gitlab.com` for GitLab.com) and suggest conditions (GitHub: `repository`, `ref`, `environment`; GitLab: `project_path`, `ref`; Kubernetes: `sub`; Generic: none). The editor MUST show a live, human-readable preview of what the conditions accept.
- **FR-007**: For issuers shared across all customers (GitHub Actions, GitLab.com), a policy MUST include at least one condition that pins it to the customer's own scope — an `equals` or `in` condition (or a `glob` with a literal, non-wildcard owner/namespace prefix) on `repository`, `repository_owner`, `repository_owner_id`, `repository_id` (GitHub) or `project_path`, `namespace_path`, `namespace_id`, `project_id` (GitLab). Policies for other issuer kinds MAY have no conditions (accept every token from that issuer), with a visible warning.
- **FR-008**: The audience MUST default to the instance's public root URL and be editable; it MUST NOT be empty. A token matches when any of its `aud` values equals the policy's audience.
- **FR-009**: Conditions MUST be a list of `{claim, operator, value}` with operators `equals`, `glob` and `in`. A token satisfies a policy when its issuer equals the policy's issuer exactly, its audience matches, and every condition holds.
- **FR-010**: The issuer URL MUST use HTTPS (except loopback/in-cluster addresses explicitly permitted by the operator, FR-022) and MUST be stored and compared in normalized form.
- **FR-011**: Maximum lifetime MUST default to 1 hour and MAY be raised up to the instance maximum; a workload MAY request a shorter lifetime.

**Role mapping**

- **FR-012**: Role mapping MUST be an optional expression over the token's claims in the same syntax as the existing JWT sign-in `role_attribute_path`, returning `Viewer`, `Editor` or `Admin`.
- **FR-013**: When the mapping returns a valid role, the issued token MUST carry that role; when empty or returning nothing, the token MUST carry the service account's own role.
- **FR-014**: When the mapping returns any other value, or fails to evaluate, the exchange MUST fail with a reason; it MUST NOT fall back to the service account's role.
- **FR-015**: The role carried by a workload token MUST never exceed the service account's own role at the time of exchange. A mapping result higher than the service account's role MUST fail the exchange with reason "mapped role exceeds service account role".
- **FR-016**: The role carried by a workload token MUST also be bounded on every request by the service account's current role (see FR-030) so that lowering a service account's role takes effect for outstanding tokens.
- **FR-017**: When saving a policy, the editor MUST warn if any literal role in the mapping exceeds the service account's current role.

**Exchange**

- **FR-018**: Workloads MUST be able to exchange an identity token for a workload token via a standards-based token exchange request (RFC 8693, subject token type ID token) that requires no Grafana authentication; the identity token is the only credential.
- **FR-019**: The exchange MUST verify, in order: the token is well-formed and within size limits; its issuer has at least one enabled policy on the instance (otherwise refuse without contacting the issuer); its signature against the issuer's current keys (asymmetric algorithms only); `exp`/`nbf` with 60 seconds leeway (`exp` required); then audience and conditions for each candidate policy.
- **FR-020**: Without a named service account, Grafana MUST evaluate every enabled policy on the instance with the token's issuer. If matching policies belong to exactly one service account, the most specific (most conditions; ties → most recently updated) is used. If matching policies belong to more than one service account (in the same or different orgs), the exchange MUST fail as ambiguous and instruct the caller to name the service account. A workload MAY name a service account to restrict evaluation to that service account's policies.
- **FR-021**: On success the response MUST contain the workload token (bearer, distinctive `glwi_` prefix recognizable by secret scanners), token type, lifetime in seconds, the service account identifier, and the granted role.
- **FR-022**: Fetching issuer discovery documents and key sets MUST go through the instance's standard outbound HTTP client and MUST honor an operator-controlled allow/deny policy for destinations. By default, link-local and cloud metadata addresses MUST be blocked; private-network and in-cluster destinations (e.g. `kubernetes.default.svc`) MUST be allowed only when the operator has permitted them. The same rules apply to every redirect and to the key-set location advertised by discovery. Responses MUST be size-limited and time-limited.
- **FR-023**: Issuer keys MUST be cached per issuer (default 15 minutes) and shared across exchanges; on an unknown key ID the keys MUST be refreshed at most once per 30 seconds per issuer.
- **FR-024**: Exchanges MUST be rate-limited per issuer+subject (default 600/minute) after signature verification, and unauthenticated/invalid attempts MUST be separately rate-limited per client address.

**Failure reporting**

- **FR-025**: On failure the response MUST be `400 invalid_grant` (or a rate-limit refusal) with an `error_description` that is useful to the pipeline author yet safe to give to any unauthenticated caller. It MUST include: the failure category (malformed token, issuer not trusted, unknown signing key, signature invalid, expired, not yet valid, issuer keys unavailable, audience mismatch, no matching policy, ambiguous match, invalid role mapping result, mapped role exceeds service account role, service account disabled, Workload Identity disabled for the org); the token's own issuer, audience and subject and the values of the claims that the candidate policies' conditions examined; and an exchange reference ID. It MUST NOT include policy names, service account names or IDs, org IDs or names, expected condition values, or any information that differs depending on whether other orgs' policies exist, beyond the category.
- **FR-026**: The detailed per-policy diagnosis (policy name, service account, org, each failed check with expected and actual value) MUST be available to users with read access on the service account through the exchange history and **Check policy**, findable by the exchange reference ID.

**Using workload tokens**

- **FR-027**: Workload tokens MUST be accepted as bearer credentials on every API route that accepts service-account tokens and MUST act as the service account with the token's role, for RBAC, auditing and usage statistics, identically to a service-account token.
- **FR-028**: A workload token MUST be valid only in its service account's org. An org-selection header naming the same org MUST be accepted; one naming any other org MUST cause the request to be rejected.
- **FR-029**: Authenticating a request with a workload token MUST NOT add per-request database reads compared to today's service-account tokens (G6); signature, expiry and identity MUST be established from the token itself plus in-memory state.
- **FR-030**: Outstanding workload tokens MUST stop being accepted within 60 seconds after: their policy is disabled or deleted; their service account is disabled or deleted; the service account's role is lowered below the token's role; or Workload Identity is turned off for the org or the instance. This MUST be achieved without per-request database reads (e.g. via shared, periodically refreshed or change-notified in-memory state), and MUST work across multiple Grafana replicas.
- **FR-031**: Requests made with a workload token MUST carry the token's attribution data (policy, issuer, subject, repository/project, ref, run/pipeline ID) in request logs and, where available, audit logs.
- **FR-032**: Workload tokens MUST NOT be listed on the service account's *Tokens* tab; they appear in the exchange history instead.

**Policy management, checks and history**

- **FR-033**: Users with read access on a service account MUST be able to list its policies and view its exchange history. Users with Admin on the service account, and org admins, MUST be able to create, edit, enable/disable, delete and check its policies. These capabilities MUST be granted automatically through the existing service-account view and admin permission sets, with no extra setup.
- **FR-034**: **Check issuer** MUST fetch discovery and keys exactly as an exchange would (same outbound rules, FR-022) and show: success/failure category, HTTP status, discovered key-set location, key IDs and algorithms. It MUST NOT return raw response bodies or headers from the fetched destination, and MUST be rate-limited per user.
- **FR-035**: **Check policy** MUST evaluate a pasted token, or claims selected from a history entry, against a policy and show per-check results and the mapped role, without issuing a token or consuming the exchange rate limit. Signature verification results MUST be shown but a failed signature MUST NOT prevent showing condition results.
- **FR-036**: The exchange history MUST record, for every exchange attributable to a service account's policies (successful and failed): time, reference ID, policy (if any), outcome, failure category and detailed reasons, the token's claims, and for successes the issued token ID, role and expiry. It MUST keep the newest 500 (configurable) entries per service account.
- **FR-037**: The history MUST NOT store the presented identity token (a still-valid bearer credential that could be replayed to the exchange) nor the issued workload token. Only the decoded header and claims are stored; Check policy works from stored claims.
- **FR-038**: Neither identity tokens nor workload tokens MUST ever be written to server logs, metrics labels or error responses.
- **FR-039**: Policy create/update/delete/enable/disable and successful exchanges MUST be recorded in the audit log where audit logging is available, and in server logs under a dedicated logger.
- **FR-040**: Operational metrics MUST report exchanges by issuer kind and outcome, exchange duration, issuer fetch errors by issuer kind, and tokens issued by role, with bounded label cardinality (no issuer URLs, subjects or org IDs as labels).

**Clients**

- **FR-041**: The exchange contract MUST be stable and documented so that the GitHub Action, GitLab CI component, Terraform provider, CLI, Grafana Operator and Alloy can implement it; the GitHub Action and Terraform provider support ship with the public preview (their code lives outside this repository).

### Key Entities

- **Trust policy**: belongs to one service account and org. Attributes: identifier, name, enabled flag, issuer kind, issuer URL, optional pasted key set (Kubernetes), audience, conditions, optional role mapping, maximum lifetime, created by, created/updated times.
- **Condition**: `{claim, operator (equals|glob|in), value}`; part of a trust policy.
- **Issuer key cache**: per issuer: discovery metadata, key set, fetch time; shared across policies and orgs that reference the same issuer.
- **Exchange record**: per attempt attributable to a service account: reference ID, org, service account, policy (optional), outcome, failure category and detailed reasons, token header and claims (never the raw token), issued token ID, role and expiry (on success), time.
- **Workload token**: short-lived, signed by the instance, not stored; carries org, service account, role, policy, token ID, issue and expiry times, and attribution claims copied from the identity token.
- **Org Workload Identity setting**: per-org on/off switch controlled by org admins.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A pipeline on GitHub Actions, GitLab.com, self-managed GitLab or Kubernetes can perform all of its Grafana API calls with zero Grafana credentials stored in the pipeline, repository or cluster secrets.
- **SC-002**: In usability testing, a service account manager who is not an org admin sets up a working policy and pipeline in a median of under 10 minutes.
- **SC-003**: In usability testing, at least 80% of pipeline authors given a failed exchange identify the cause (or the information to hand to their manager) from the job log alone, without opening Grafana.
- **SC-004**: Authenticated API traffic using workload tokens at 2,000 requests/second performs no more database reads than the same traffic using service-account tokens.
- **SC-005**: 95% of successful exchanges complete in under 500 ms when issuer keys are cached.
- **SC-006**: After any cut-off action (policy/service account disabled or deleted, org/instance switch off, role lowered), 100% of affected outstanding workload tokens are rejected within 60 seconds.
- **SC-007**: Security review finds no path by which: an unauthenticated caller learns another org's policy names, service accounts, orgs or expected values; a workload obtains a role above its service account's role; a token is usable outside its org; a GitHub/GitLab.com policy accepts tokens from other customers; or the exchange/Check issuer causes Grafana to fetch a destination the operator has not permitted.
- **SC-008**: Business: 30% of Grafana Cloud stacks with an active Terraform provider use Workload Identity by end of Q3 2027; leaked `glsa_` tokens revoked by secret scanning drop 50% year over year.

## Assumptions

Decisions taken where the PRD was silent, ambiguous, or conflicted with its own goals (no stakeholder was available to answer; these replace clarification questions):

- **Unauthenticated error detail (PRD §8.2 vs. G4/security)**: The PRD asks the public exchange endpoint to list every policy for the issuer with service account, org ID/name and expected values. Because any GitHub or GitLab.com user can mint a token for any audience, this would let anyone enumerate every org's policies, service accounts and repository names on a multi-tenant instance (e.g. Grafana Cloud). Decision: the public response gives the failure category, the token's own claim values and a reference ID (FR-025); the full expected-vs-actual diagnosis is shown to authorized users in the Exchanges tab and Check policy (FR-026). This still lets the pipeline author see *why* (e.g. "no trust policy matched; repository = brightline/dashboards-v2") as in §4.4, minus other tenants' data.
- **Role mapping cannot escalate (FR-6 in PRD)**: The PRD says the mapped role replaces the service account's role. Since an Editor can be Admin on a service account, an uncapped mapping would let them mint org-Admin tokens. Decision: the mapped role is capped at the service account's own role; a higher result fails the exchange (FR-015). Kestrel's §4.1 flow works with an Admin-role service account.
- **Shared issuers require scoping conditions (PRD FR-5)**: "No conditions accepts every token from its issuer" is safe for single-tenant issuers (§4.3) but for GitHub Actions / GitLab.com would let any repository in the world act as the service account. Decision: FR-007. Managers are encouraged (but not forced) to use immutable ID claims (`repository_owner_id`, `repository_id`, `namespace_id`) since names can be re-registered after deletion.
- **Instance-wide matching across orgs (PRD FR-9)**: "Ties go to the most recently updated policy" would let an admin in another org create a broader-or-equal policy for the same issuer and silently capture another org's pipelines (receiving their writes). Decision: matches spanning multiple service accounts are rejected as ambiguous; the caller must name the service account (FR-020). Most-specific selection applies only among one service account's policies.
- **History does not store the presented token (PRD FR-16)**: Identity tokens remain valid for minutes to hours (Kubernetes projected tokens often longer) and could be replayed to the exchange by anyone with read access to the service account. Decision: store decoded header and claims only (FR-037); Check policy re-runs conditions from stored claims (signature status is taken from the original record).
- **Check issuer does not echo response bodies (PRD §6.5)**: Returning the raw body/status of arbitrary URLs to non-admin service-account managers turns the feature into a server-side request forgery tool against internal networks and cloud metadata. Decision: show status and parsed result only, apply operator-controlled outbound rules to issuer, redirect and key-set URLs, block link-local/metadata by default, and require operator opt-in for private destinations (FR-022, FR-034). Halvorsen's private-EKS flow works once their operator allows that network.
- **Revocation of outstanding tokens (PRD FR-14 vs. §6.4)**: The PRD only stops *new* exchanges, while the no-database authentication path would leave tokens of up to 12h valid after a service account or policy is disabled. Decision: a 60-second propagation bound using in-memory state without per-request database reads (FR-030), which preserves G6.
- **Org header (PRD §7)**: Accepted only when it names the token's own org; any other org is rejected (FR-028), preserving G4.
- **Rate limiting** is applied per issuer+subject only after signature verification, plus a per-client-address limit for unverified attempts, so forged tokens cannot exhaust a legitimate pipeline's budget.
- **Issuer fetching** only happens for issuers that have at least one enabled policy on the instance.
- **Open question 1 (GitHub Enterprise Server)**: Not a separate preset at preview; GHES issuers are supported via the Generic OIDC preset (scoping-condition rule FR-007 does not apply automatically, but the editor warns).
- **Open question 2 ("last used" per policy)**: Out of scope for preview; the Exchanges tab covers the need.
- **Open question 3 (namespace-wide `sub` shortcut)**: Not a separate form control; namespace-wide trust is expressed with `glob` (`system:serviceaccount:<ns>:*`), which the preview text explains.
- **Open question 4 (reuse history for `glsa_` tokens)**: Out of scope.
- **History retention**: pruned to the newest N per service account by a background job; history is deleted with the service account. Exchanges that match no service account's policies (and no named service account) are not stored in any history and appear only in server logs and metrics.
- **Non-goals (unchanged from PRD)**: signing people in with OIDC tokens; deprecating `glsa_` tokens; SPIFFE/SPIRE and AWS IAM-role federation; Grafana Cloud access-policy (`glc_`) federation.
- **Dependencies**: existing service accounts and their permission model, the existing JWT verification and role-expression capabilities used by JWT sign-in, the instance signing-key service, the authentication client chain, and the standard outbound HTTP client. Client integrations (GitHub Action, GitLab component, Terraform provider, CLI, Operator, Alloy) are delivered outside this repository.
- **Rollout**: off by default on self-managed; on in Grafana Cloud from 2027-03-01; public preview 13.2 (2027-02-10), GA 13.4 (2027-05-12).
