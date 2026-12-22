# Feature Specification: Workload Identity for Service Accounts ("Keyless CI")

**Feature Branch**: `001-workload-identity`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document 'Workload Identity for Service Accounts (\"Keyless CI\")' (rev 4, 2026-12-04, feature toggle `workloadIdentity`): let a service account accept short-lived OIDC tokens from GitHub Actions, GitLab CI, Kubernetes and other OIDC issuers through admin-defined trust policies, so that workloads exchange their own token for a short-lived Grafana token and no Grafana secret is stored in pipelines."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A CI job calls Grafana with no stored Grafana secret (Priority: P1)

A service account manager (for example Lena, an Editor at Kestrel Payments who holds Admin on the `ci-dashboards` service account) adds a trust policy to the service account using the **GitHub Actions** preset and pins it to the repository `kestrel/observability-as-code`. The pipeline author deletes the stored `GRAFANA_TOKEN` secret. On each run, the job presents the OIDC token its CI platform gave it, receives a short-lived Grafana token for `ci-dashboards`, and uses it to apply dashboards. Nothing Grafana-issued is stored in the repository or CI settings.

**Why this priority**: This is the core value of the feature (goals G1 and G3) and the renewal condition from two design partners. Without it, nothing else matters.

**Independent Test**: Create a service account and one GitHub Actions trust policy pinned to a repository. Exchange a valid OIDC token from that repository and call a Grafana API with the result. The call succeeds as the service account. A token from a different repository is refused.

**Acceptance Scenarios**:

1. **Given** a service account with an enabled GitHub Actions trust policy whose condition is `repository equals kestrel/observability-as-code`, **When** a job in that repository presents a valid, unexpired OIDC token whose audience contains the policy's audience, **Then** Grafana returns a bearer token starting with `glwi_`, its lifetime (1 hour by default), the service account's UID and the granted role.
2. **Given** the token from scenario 1, **When** the job calls any Grafana API that accepts service-account tokens, **Then** the request is performed as that service account, in that service account's org, with the granted role.
3. **Given** the same policy, **When** a job in `kestrel/other-repo` presents its OIDC token, **Then** the exchange is refused with `invalid_grant` and no Grafana token is issued.
4. **Given** an issued workload token, **When** its expiry time passes, **Then** every request made with it is rejected as unauthenticated.
5. **Given** an OIDC token with an invalid signature, a signature from an unknown key, no signature, or an `exp`/`nbf` outside the 60-second leeway, **When** it is presented for exchange, **Then** the exchange is refused and the error says that the signature or time check failed.

---

### User Story 2 - One service account serves read-only and deploy jobs (Priority: P1)

Kestrel wants pull-request runs to `terraform plan` read-only and runs on `main` to `apply`. Lena's service account has the Admin role. She sets the policy's role mapping to `ref == 'refs/heads/main' && 'Admin' || 'Viewer'`. Pull-request runs receive Viewer tokens and `main` runs receive Admin tokens.

**Why this priority**: The design partners asked for this explicitly ("one service account per repo with PR/main roles"). It is also the main way to apply least privilege to CI jobs.

**Independent Test**: With one policy and a role mapping, exchange a token whose `ref` is `refs/heads/main` and one whose `ref` is a pull-request ref. Check that the issued tokens carry Admin and Viewer respectively and that Grafana enforces those roles.

**Acceptance Scenarios**:

1. **Given** a policy with the role mapping above on a service account whose role is Admin, **When** a run on `refs/heads/main` exchanges its token, **Then** the issued token carries Admin.
2. **Given** the same policy, **When** a pull-request run exchanges its token, **Then** the issued token carries Viewer, and write requests made with it are denied.
3. **Given** a policy with no role mapping, or a mapping that returns nothing or a value other than `Viewer`, `Editor` or `Admin`, **When** a token is exchanged, **Then** the issued token carries the service account's own role.
4. **Given** a service account whose own role is Viewer and a policy whose mapping returns `Admin`, **When** a token is exchanged, **Then** the issued token carries Viewer. A mapping can only lower the role, never raise it (see FR-012).
5. **Given** a service account manager whose own org role is Editor, **When** they save a role mapping, **Then** it is accepted. Because of the cap in scenario 4, the manager cannot gain more access through the policy than the service account already has.

---

### User Story 3 - A pipeline author fixes a failed exchange from the pipeline log (Priority: P2)

Priya at Brightline copies Kestrel's workflow into a new repository and the exchange fails. She cannot open the Grafana UI. The pipeline log tells her why the exchange failed, in enough detail to ask her service account manager for the right change, without exposing other teams' or other orgs' configuration to anyone holding a token from the same CI platform.

**Why this priority**: Goal G5. Without useful errors, every setup mistake becomes a support ticket. It is P2 because exchanges work without it.

**Independent Test**: Name a service account in the exchange request and present a token that fails one condition. Check that the error names the failing claim and the token's actual value, and includes a reference the manager can find in the exchange history. Then present a token that names no service account and check that no policy names, service account names, org names or expected values from any org are disclosed.

**Acceptance Scenarios**:

1. **Given** a job whose token fails the `repository` condition of the only matching-issuer policy, **When** the exchange is refused, **Then** `error_description` states that no trust policy matched, lists each failing check by claim name with the token's actual value (for example `repository: got "brightline/dashboards-v2"`), and includes an exchange reference ID.
2. **Given** the failure in scenario 1 occurred for a request that named service account `ci-dashboards`, **When** the service account manager opens that service account's **Exchanges** tab, **Then** the failed exchange is listed with the reference ID, the policy, the full expected-versus-actual comparison for each check, and the token's claims.
3. **Given** any failed exchange, **When** the caller reads the error, **Then** it contains no policy names, service account names, org IDs, org names or expected condition values, whether or not the request named a service account.
4. **Given** a token whose signature or expiry check fails, **When** the exchange is refused, **Then** the error says so instead of listing condition checks.

---

### User Story 4 - Kubernetes workloads on private clusters (Priority: P2)

Magnus, an org admin at Halvorsen Energy, adds a **Kubernetes** trust policy to the `grafana-operator` service account using the issuer URL of a private EKS cluster. He presses **Check issuer** to confirm Grafana can reach it, and adds the condition `sub equals system:serviceaccount:grafana:grafana-operator`. The Grafana Operator then authenticates with its projected service-account token. For a cluster Grafana cannot reach at all, Magnus pastes the cluster's public key set into the policy instead.

**Why this priority**: This covers Kubernetes in goal G2 and the needs of a self-managed Enterprise design partner. It builds on the same exchange as Story 1.

**Independent Test**: Configure a Kubernetes policy once with a reachable issuer and once with a pasted key set. Exchange a projected token in each case and check that the exchange succeeds. Run **Check issuer** against a reachable issuer and against an unreachable one.

**Acceptance Scenarios**:

1. **Given** a Kubernetes policy whose issuer Grafana can reach, **When** an admin runs **Check issuer**, **Then** Grafana shows whether discovery and the key set could be fetched and parsed, which key IDs were found, and on failure the HTTP status code and a short classified reason (for example "connection refused", "TLS error", "not a valid discovery document").
2. **Given** **Check issuer** is run against any URL, **When** the response is shown, **Then** the raw response body from the remote server is never displayed.
3. **Given** a Kubernetes policy with a pasted key set, **When** a pod presents a projected token signed by one of those keys, **Then** the exchange succeeds without Grafana contacting the issuer.
4. **Given** the cluster rotates its signing key, **When** a pod presents a token signed with the new key, **Then** Grafana refreshes that issuer's keys and the exchange succeeds without operator action.

---

### User Story 5 - Trusting every pipeline of a private issuer (Priority: P3)

Halvorsen's self-managed GitLab only runs Halvorsen's own pipelines. Magnus adds a **GitLab (self-managed)** policy with no conditions to the `annotations-bot` service account, so any job on that GitLab can post annotations.

**Why this priority**: This makes setup simpler for private, single-tenant issuers. It is a convenience, not a new capability.

**Independent Test**: Create a policy without conditions for a self-managed GitLab issuer and check that any job from it can exchange. Try to save a policy without conditions for the GitHub Actions or GitLab.com presets and check that saving is refused.

**Acceptance Scenarios**:

1. **Given** a GitLab (self-managed), Kubernetes or Generic OIDC policy with no conditions, **When** it is saved, **Then** Grafana warns that every token from that issuer will be accepted and requires the manager to confirm before saving.
2. **Given** a GitHub Actions or GitLab.com policy, **When** a manager tries to save it without a condition that pins the repository/project owner (see FR-008), **Then** saving is refused with an explanation. These issuers are shared by every customer on the platform, so a policy without such a condition would let anyone's job act as the service account.

---

### User Story 6 - Managing, auditing and switching off trust (Priority: P2)

Service account managers list, create, edit, enable, disable and delete trust policies on the service account page, and review the **Exchanges** tab. They can test a policy against a pasted OIDC token, or against claims recorded in the exchange history, with **Check policy**. Org admins can switch Workload Identity off for their org. Disabling or deleting a policy or service account, or switching the feature off, cuts off access quickly, including for tokens that were already issued.

**Why this priority**: Being able to cut off access and see what happened is required to operate the feature safely. It is the answer to "our token was leaked, what did it touch?"

**Independent Test**: Issue a workload token. Then disable the policy, and in separate runs disable the service account, delete it, and switch the org off. Each time, check that new exchanges are refused at once and that the already-issued token stops working within the revocation bound.

**Acceptance Scenarios**:

1. **Given** an issued, unexpired workload token, **When** its policy is disabled or deleted, its service account is disabled or deleted, or Workload Identity is switched off for its org, **Then** new exchanges for it are refused immediately and requests made with the existing token are rejected within 60 seconds.
2. **Given** an issued token carrying Admin, **When** the service account's own role is lowered to Viewer, **Then** within 60 seconds requests made with the token are authorized as at most Viewer.
3. **Given** a user with view access to a service account, **When** they open its page, **Then** they see its trust policies and exchange history, but cannot change policies or run checks.
4. **Given** a user with Admin on a service account (who is not an org admin), **When** they create, edit, enable, disable, delete or check a policy on that service account, **Then** the action succeeds. The same actions on a service account where they don't hold Admin are denied.
5. **Given** a service account that already has 20 policies, **When** a manager tries to add another, **Then** the request is refused.
6. **Given** a manager opens a failed exchange in the history, **When** they choose to re-check it, **Then** **Check policy** evaluates the recorded claims against the policy's current conditions and role mapping and shows the result for each condition, without issuing a token. The original OIDC token is not available because it is never stored.
7. **Given** workload tokens were issued, **When** the manager opens the **Tokens** tab, **Then** workload tokens are not listed there. They appear only in the **Exchanges** tab.

---

### User Story 7 - One pipeline managing several orgs (Priority: P3)

Northwind Freight runs one Terraform pipeline that manages 12 orgs. Each org has its own service account with a trust policy for the pipeline's repository. For each org, the pipeline makes one exchange that names that org's service account, and uses each resulting token in its own org.

**Why this priority**: This is a design-partner need that the org-boundary rules must support. It is P3 because it is the multi-org version of Story 1.

**Independent Test**: Create trust policies for the same repository on service accounts in two orgs. Exchange twice, naming each service account, and check that each token works only in its own org. Exchange once without naming a service account and check that the request is refused as ambiguous.

**Acceptance Scenarios**:

1. **Given** matching policies on service accounts in org A and org B, **When** the workload exchanges and names org B's service account, **Then** the token is issued for org B's service account only.
2. **Given** the same setup, **When** the workload exchanges without naming a service account, **Then** the exchange is refused because the match is ambiguous, and the error tells the caller to name a service account. No token is issued for either org.
3. **Given** a workload token for org A, **When** a request made with it selects org B (for example with the `X-Grafana-Org-Id` header), **Then** the request is rejected. A header that selects org A is accepted.

---

### Edge Cases

- **Several policies on the same service account match**: the policy with the most conditions wins; if two have the same number, the most recently updated one wins. Its role mapping and lifetime are used.
- **Policies on different service accounts match and the request names none**: the exchange is refused as ambiguous (FR-018). A policy in another org can therefore never capture a pipeline that it was not meant for.
- **Requested lifetime longer than the policy allows, zero, negative or not a number**: a longer request is capped at the policy's `maxLifetime`; an invalid value is refused.
- **Policy `maxLifetime` above the instance's `max_workload_token_lifetime`**: saving is refused. If the instance limit is later lowered, issued lifetimes are capped at the new limit.
- **Token has several audiences**: it matches when any of its audiences equals the policy's audience exactly.
- **Condition refers to a claim the token lacks, or the claim is not a string**: the condition fails and the reason is recorded. Structured claims are only compared with `in` and `equals` against a string or a list of strings.
- **Issuer unreachable while a key set is cached**: the cached keys stay in use until their cache period ends. After that, exchanges fail with an "issuer keys unavailable" reason and the fetch-error metric is incremented.
- **Unknown `kid` flood**: forced key refreshes happen at most once every 30 seconds per issuer, whatever the number of requests.
- **Discovery document whose `issuer` differs from the configured issuer**: it is rejected, like any OIDC client would do.
- **Feature toggle or `[workload_identity] enabled` off**: the exchange endpoint and the policy management endpoints are unavailable, existing workload tokens are rejected, and stored policies are kept.
- **Exchange request with the `service_account` parameter naming a UID that does not exist, or one whose org has the feature switched off**: the request is refused with the same generic "no trust policy matched" result, so the caller cannot use it to check whether a service account exists.
- **Service account role changes between exchange and use**: the effective role is the lower of the token's role and the service account's current role (FR-025).
- **Grafana-signed tokens of other kinds** (for example ID tokens issued to plugins): they are never accepted as workload tokens, and workload tokens are never accepted where those tokens are expected.

## Requirements *(mandatory)*

### Functional Requirements

**Trust policies**

- **FR-001**: Each trust policy MUST belong to exactly one service account, in that service account's org. A service account MUST NOT have more than 20 policies. Each policy MUST be able to be enabled or disabled on its own.
- **FR-002**: A trust policy MUST have a name, an issuer kind, an issuer, an audience, a list of conditions (possibly empty, see FR-008), an optional role mapping, a maximum token lifetime and an enabled flag. Kubernetes policies MAY also hold a pasted key set.
- **FR-003**: The policy editor MUST offer these presets, which fill in the issuer and suggest conditions:

  | Preset | Issuer | Suggested conditions |
  |---|---|---|
  | GitHub Actions | `https://token.actions.githubusercontent.com` | `repository`, `ref`, `environment` |
  | GitLab.com | `https://gitlab.com` | `project_path`, `ref` |
  | GitLab (self-managed) | the GitLab URL entered by the manager | `project_path`, `ref` |
  | Kubernetes | the cluster's service-account issuer URL, or a pasted key set | `sub` |
  | Generic OIDC | any `https` issuer URL | none |

- **FR-004**: The audience MUST default to the instance's configured root URL and MUST be editable. A token MUST satisfy the audience check only when one of its `aud` values equals the policy's audience exactly.
- **FR-005**: Each condition MUST be a `{claim, operator, value}` triple. The operator MUST be `equals` (exact string match), `glob` (`*` matches any characters except `/`, `**` matches any characters) or `in` (equals one value from a list). A token MUST satisfy a policy only when its issuer equals the policy's issuer exactly, its audience matches, and every condition holds.
- **FR-006**: The role mapping MUST be an expression over the token's claims in the same syntax as the existing JWT sign-in `role_attribute_path` setting. When it returns `Viewer`, `Editor` or `Admin`, that result is the requested role. When it is empty, fails, or returns anything else, the requested role MUST be the service account's own role. A role mapping that cannot be parsed MUST be rejected when the policy is saved.
- **FR-007**: The policy's maximum lifetime MUST default to 1 hour. It MUST be settable up to the instance's `max_workload_token_lifetime` (default 12 hours) and no higher. A workload MAY request a shorter lifetime.
- **FR-008**: Policies for the GitHub Actions and GitLab.com issuers are shared by every customer of those platforms. They MUST include at least one condition that pins the owning account or project using `equals`, `in`, or a `glob` whose fixed prefix includes the full owner segment. For GitHub Actions the claims are `repository`, `repository_owner`, `repository_id` or `repository_owner_id`; for GitLab.com they are `project_path`, `namespace_path`, `project_id` or `namespace_id`. Saving MUST be refused otherwise. Policies without conditions MUST be allowed only for the GitLab (self-managed), Kubernetes and Generic OIDC kinds, and only after the manager confirms an explicit warning.
- **FR-009**: Generic OIDC and self-managed GitLab issuers MUST NOT be set to the GitHub Actions or GitLab.com issuer URLs. This stops the FR-008 rule from being bypassed by choosing a different preset.

**Issuer keys**

- **FR-010**: Grafana MUST verify each token's signature against the key set published by its issuer. Discovery MUST use `<issuer>/.well-known/openid-configuration`, and the document's `issuer` value MUST equal the configured issuer. For Kubernetes policies with a pasted key set, Grafana MUST use those keys only and MUST NOT contact the issuer. Only asymmetric signature algorithms advertised by the key set MUST be accepted; unsigned tokens and symmetric (shared-secret) algorithms MUST be rejected.
- **FR-011**: Key sets MUST be cached per issuer for `issuer_cache_ttl` (default 15 minutes). When a token presents an unknown key ID, Grafana MUST refresh that issuer's discovery and keys, at most once every 30 seconds per issuer, before giving up.
- **FR-011a**: Issuer and key-set fetches MUST use the instance's standard outbound HTTP settings (proxy, CA bundle), MUST use `https` (plain `http` only where the instance operator explicitly allows it), MUST NOT connect to link-local or cloud-metadata addresses (for example `169.254.0.0/16` and `fd00:ec2::254`), and MUST limit redirects, response size and time per request.

**Role ceiling**

- **FR-012**: The role carried by an issued token MUST be the lower of the role mapping's result and the service account's own role at exchange time. A trust policy MUST never grant more than the service account itself already holds. This keeps the existing rule that nobody can give a service account a role higher than their own, and stops an Editor who holds Admin on a service account from obtaining org Admin through a policy.

**Exchange**

- **FR-013**: Grafana MUST offer an exchange operation that follows OAuth 2.0 Token Exchange (RFC 8693). It MUST accept `grant_type=urn:ietf:params:oauth:grant-type:token-exchange`, `subject_token`, `subject_token_type=urn:ietf:params:oauth:token-type:id_token` (the JWT token type MUST also be accepted), and the optional `service_account` (UID) and `requested_lifetime` (seconds). The exchange MUST NOT require any Grafana credential: the OIDC token is the credential.
- **FR-014**: Grafana MUST check the token's signature (FR-010), and its `exp` and `nbf` with a 60-second leeway, before it evaluates any policy condition or role mapping, and before it records anything about the token's claims.
- **FR-015**: Without `service_account`, Grafana MUST consider every enabled policy on the instance whose issuer equals the token's `iss`, whose service account is enabled, and whose org has the feature switched on. With `service_account`, it MUST consider only that service account's enabled policies.
- **FR-016**: Among the matching policies of one service account, Grafana MUST choose the policy with the most conditions. If two have the same number, it MUST choose the most recently updated one.
- **FR-017**: On success, Grafana MUST return `access_token` (starting with `glwi_`), `token_type: Bearer`, `issued_token_type`, `expires_in` (seconds), the service account's UID and the granted role.
- **FR-018**: When the request names no service account and the matching policies belong to more than one service account, the exchange MUST be refused as ambiguous. The error MUST tell the caller to pass `service_account`. No token is issued.
- **FR-019**: On failure, Grafana MUST respond `400` with `error=invalid_grant` (or `invalid_request` for malformed input), and an `error_description` written for the pipeline author. It MUST contain:
  - the failure category ("signature/expiry check failed", "issuer keys unavailable", "no trust policy matched", "ambiguous match");
  - for "no trust policy matched", each failing check by claim name with the token's own actual value;
  - an exchange reference ID.

  It MUST NOT contain policy names, service account names, org IDs or names, the number of candidate policies, or expected condition values. The full comparison is available to authorized managers in the exchange history (FR-030).
- **FR-020**: Exchanges MUST be rate-limited to `exchange_rate_limit` per minute (default 600) per verified issuer and subject. Exchanges MUST also be limited per client network address, so that unverified tokens with made-up subjects cannot get around the first limit or force repeated key fetches. Rate-limited requests MUST receive `429`.

**Workload tokens**

- **FR-021**: Workload tokens MUST be signed by the instance and MUST be bound to one org, one service account, one policy, one role and one expiry. They MUST carry a unique token ID and the attribution claims copied from the OIDC token when present (`repository`, `ref`, `run_id`, `project_path`, `pipeline_id`, `sub`).
- **FR-022**: Workload tokens MUST be marked so that they cannot be accepted as any other Grafana-signed token, and other Grafana-signed tokens cannot be accepted as workload tokens. They MUST start with `glwi_` so that secret scanners recognize them.
- **FR-023**: A workload token MUST be accepted as `Authorization: Bearer glwi_…` on every API that accepts service-account tokens. The request MUST act as the token's service account with the effective role (FR-025). RBAC, auditing and usage statistics MUST treat it like any other service-account request.
- **FR-024**: A request made with a workload token MUST only be authorized in the token's org. A request that selects a different org (for example through `X-Grafana-Org-Id`) MUST be rejected. A request that selects the token's own org MUST be accepted.
- **FR-025**: Requests made with workload tokens MUST be rejected within 60 seconds after any of these: the token's policy is disabled or deleted, its service account is disabled or deleted, or Workload Identity is switched off for its org or the instance. The effective role MUST be the lower of the token's role and the service account's current role, applied within the same 60 seconds. This check MUST NOT need a database query per request (see SC-005).

**Management and permissions**

- **FR-026**: Users with view access to a service account MUST be able to list its trust policies and view its exchange history. Users with Admin on the service account, and org admins, MUST be able to create, edit, enable, disable, delete and check its policies, and to run **Check issuer**. No other user may do any of this.
- **FR-027**: The new view and manage permissions for trust policies MUST be included in the existing service-account view and admin permission sets. Holding Admin on a service account therefore grants trust-policy management with no extra setup.
- **FR-028**: **Check issuer** MUST fetch discovery and keys the same way an exchange does, with the same restrictions (FR-011a). It MUST report whether each step succeeded, the HTTP status, a classified error reason, the discovered issuer and key-set location, and the key IDs and algorithms found. It MUST NOT show raw response bodies or headers from the remote server. It MUST be rate-limited per user.
- **FR-029**: **Check policy** MUST evaluate a pasted OIDC token, or the claims of a recorded exchange, against one policy. It MUST show the result of the signature check (pasted tokens only), the audience check, each condition, and the role the mapping would grant after the role ceiling. It MUST NOT issue a token, and MUST NOT store the pasted token.
- **FR-030**: Each service account MUST have an **Exchanges** history showing up to `history_size` (default 500) of its most recent exchanges. Each entry MUST show the time, reference ID, policy, outcome, reason with expected-versus-actual values, and the verified token's claims. Successful entries MUST also show the issued token ID, role and expiry. The raw OIDC token MUST NOT be stored or displayed.
- **FR-031**: An exchange MUST be recorded in a service account's history only when it succeeded for that service account, or when it failed after signature verification and the request named that service account. Other failures (no service account named, or signature/expiry failures) MUST go only to the server log and metrics. This stops unauthenticated callers from filling up, or pushing old entries out of, another org's history, and stops one customer's pipeline claims from appearing in another org's history.
- **FR-032**: Workload tokens MUST NOT appear in the service account's **Tokens** list.
- **FR-033**: Org admins MUST be able to switch Workload Identity off and on for their org from the service accounts settings. While it is off, exchanges into that org fail and existing tokens for that org stop working (FR-025).

**Configuration, observability, rollout**

- **FR-034**: The feature MUST be behind the `workloadIdentity` feature toggle and the instance setting `[workload_identity] enabled` (default `false`). Instance operators MUST be able to set `max_workload_token_lifetime` (12h), `issuer_cache_ttl` (15m), `exchange_rate_limit` (600) and `history_size` (500).
- **FR-035**: Grafana MUST expose counts of exchanges by issuer kind and outcome, exchange duration, issuer fetch errors by issuer kind, and issued tokens by role. Metric labels MUST be limited to those fixed values, so that issuer URLs, subjects and repositories never become labels.
- **FR-036**: Every exchange MUST be written to the server log under the `workloadidentity` logger with its reference ID, outcome and reason. Subject tokens MUST never be written to the log. On Enterprise, successful exchanges and policy changes MUST also go to the audit log.
- **FR-037**: The request log for requests made with a workload token MUST include the token ID and its attribution claims, so that a single API action can be traced back to a pipeline run.

### Key Entities

- **Trust policy**: Describes which external workloads may act as one service account. Attributes: unique ID, org, service account, name, enabled, issuer kind (GitHub Actions, GitLab.com, GitLab self-managed, Kubernetes, Generic OIDC), issuer, audience, conditions, role mapping, maximum lifetime, optional pasted key set, created by, created and updated times.
- **Condition**: One check that a token's claim must pass. Attributes: claim name, operator (`equals`, `glob`, `in`), value or list of values.
- **Issuer key cache**: The discovery document and key set Grafana last fetched for an issuer, with the time they were fetched. It is shared by every policy with that issuer.
- **Exchange record**: One exchange attempt recorded against a service account. Attributes: reference ID, org, service account, policy (if any), outcome, reason with per-check expected and actual values, verified claims (never the raw token), and for successes the issued token ID, role and expiry; time. At most `history_size` records are kept per service account.
- **Workload token**: A short-lived bearer credential signed by the instance and starting with `glwi_`. It is bound to an org, service account, policy, role and expiry, and carries attribution claims. It is not stored server-side; it is visible only through the exchange record.
- **Org Workload Identity setting**: A per-org on/off switch, managed by org admins.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A service account manager who has never used the feature can set up a working GitHub Actions or GitLab pipeline with no stored Grafana credential in under 10 minutes (median in usability testing).
- **SC-002**: By the end of Q3 2027, 30% of Grafana Cloud stacks with an active Terraform provider use Workload Identity.
- **SC-003**: `glsa_` tokens revoked by secret scanning go down 50% year over year.
- **SC-004**: In testing, at least 90% of pipeline authors given a deliberately misconfigured pipeline can name the misconfigured setting from the pipeline log alone.
- **SC-005**: With 2,000 API requests per second made with workload tokens, database load and request latency are no higher than with the same load made with `glsa_` tokens.
- **SC-006**: 100% of tested revocation actions (disabling or deleting a policy or service account, switching the org or instance off, lowering the service account's role) take effect for already-issued tokens within 60 seconds, and for new exchanges immediately.
- **SC-007**: In security testing, none of these succeed: an OIDC token from a repository or project not pinned by a policy obtains a Grafana token; an issued token is used in another org; an issued token carries a role above the service account's role; an unauthenticated caller learns a policy, service account or org name.
- **SC-008**: When an issuer rotates its signing key, no exchange fails because of the rotation, beyond the 30-second refresh window.
- **SC-009**: Support tickets about leaked or rotated CI tokens go down, measured against the 1,210 tickets of the last twelve months, for stacks that use the feature.

## Assumptions

- **Role mapping can only lower the role (deviates from PRD FR-6)**: The PRD says the mapped role "replaces" the service account's role. Taken literally, an Editor who holds Admin on a Viewer service account could issue themselves org-Admin tokens. That would break the existing rule that a service account's role can't be set higher than the requester's own role. We cap the mapped role at the service account's role (FR-012). The Kestrel example (Admin service account, mapping to Admin or Viewer) works unchanged.
- **Shared public issuers need an owner-pinning condition (narrows PRD FR-5)**: Anyone can get a GitHub Actions or GitLab.com token with any audience, including a customer's Grafana URL. A policy without conditions on those issuers would let any repository in the world act as the service account. Policies without conditions remain available for private issuers, which is the case in PRD §4.3 (FR-008, FR-009).
- **Failure details are not disclosed to unauthenticated callers (narrows PRD §8.2 / FR-12)**: The PRD's error format lists policy names, service account names, org IDs and names, and expected values for every policy on the instance with that issuer. Anyone with a GitHub Actions token would then be able to map every org's configuration. Callers instead get the failing claim names with their own actual values plus a reference ID. Managers see the full comparison in the **Exchanges** tab. This still meets G5: the author can tell what is wrong ("repository was brightline/dashboards-v2") and give the manager a reference.
- **Ambiguous matches across service accounts are refused (narrows PRD FR-9)**: "Most specific match across the instance" would let a policy in another org, with more conditions, capture a pipeline and receive its writes in the wrong org. Choosing by specificity is kept within one service account. When matches span several service accounts, the caller must name one (this is also how Northwind's multi-org pipeline works).
- **Raw OIDC tokens are not stored (deviates from PRD FR-16 / data model)**: Presented tokens can still be valid bearer credentials, for Grafana and for other systems that trust the same issuer and audience (Kubernetes projected tokens can last an hour or more). Storing them would let anyone with view access to the service account replay them. The history stores verified claims, and **Check policy** can re-evaluate recorded claims.
- **Existing tokens are revoked within 60 seconds without per-request database reads (adds to PRD FR-14 / §6.4)**: The PRD only stops *new* exchanges, so an issued token could keep working for up to 12 hours after its service account was deleted or its org switched off. We assume revocation state and service account roles can be kept in a short-lived, shared in-memory form, so that G6 still holds.
- **`X-Grafana-Org-Id` is honoured only for the token's own org (clarifies PRD §7)**: Per G4, a header that selects another org is rejected rather than switching org.
- **Check issuer does not show remote response bodies (narrows PRD §6.5)**: Showing arbitrary bodies from URLs fetched by the server would let any service account manager read internal-network and cloud-metadata responses. Fetches also block link-local and metadata addresses (FR-011a). Reaching private Kubernetes issuers on internal DNS, as at Halvorsen, still works.
- **Failure history is limited to requests that name a service account and pass signature verification (FR-031)**: This keeps unauthenticated noise and other customers' claims out of an org's history.
- **Rate limiting** keys on verified issuer and subject, plus the client network address (FR-020), because the subject cannot be trusted before verification.
- **Open question 1 (GitHub Enterprise Server)**: Only github.com is a built-in preset at preview. GHES issuers can be configured with the Generic OIDC preset, with the same owner-pinning advice in the UI.
- **Open question 2 ("last used" per policy)**: Out of scope for this spec. The **Exchanges** tab already shows recent use.
- **Open question 3 (Kubernetes namespace shortcut)**: The form suggests `glob` with `system:serviceaccount:<ns>:*`. There is no separate shortcut field.
- **Open question 4 (reuse of history UI for `glsa_` tokens)**: Out of scope.
- **Out of scope** (from the PRD non-goals): signing people in with OIDC tokens, deprecating `glsa_` tokens, SPIFFE/SPIRE and AWS IAM-role federation, and Grafana Cloud `glc_` tokens. Client tooling (GitHub Action, GitLab component, Terraform provider, grafanactl, Operator, Alloy) lives in other repositories. Grafana only provides the exchange contract they use.
- **Dependencies**: This relies on the existing service account, RBAC managed-permission, authentication-client, instance signing-key, outbound HTTP client, and JWT role-expression facilities. The new `[workload_identity]` settings section is unrelated to the existing Azure `workload_identity_*` settings, which configure Grafana's outbound authentication to Azure.
- **Constitution**: `.specify/memory/constitution.md` is still the unfilled template, so the project principles come from `AGENTS.md`. These include tests for new functionality, the metric conventions in `contribute/backend/instrumentation.md`, separate frontend and backend PRs, and migrations under `pkg/services/sqlstore/migrations/`.
