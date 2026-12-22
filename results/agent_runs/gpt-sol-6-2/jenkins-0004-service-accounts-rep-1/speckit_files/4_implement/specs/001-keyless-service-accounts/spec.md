# Feature Specification: Service Accounts & Keyless Pipeline Access

**Feature Branch**: Detached checkout  
**Created**: 2026-12-09  
**Status**: Draft  
**Input**: Approved product requirements v1.3

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create and operate a scoped bot (Priority: P1)

A folder owner creates a deployer, grants it access to local jobs and an authorized shared deployment folder, and issues a named static token.

**Why this priority**: Teams can provision least-privilege automation without a realm account or administrative ticket.

**Independent Test**: Create the account and use its token from the remote API and CLI without configuring an identity provider.

**Acceptance Scenarios**

1. **Given** a folder owner with Read, Build and Cancel rights in their folder, **When** they create a deployer with those permissions, **Then** its folder-qualified identity can perform those actions within the grant and cannot configure jobs.
2. **Given** a visible shared folder, **When** the owner adds a grant, **Then** saving succeeds only if the owner holds each requested permission there, and the resulting access stays within the selected folder tree.
3. **Given** an active static token, **When** an owner revokes it or disables the account, **Then** the next authentication with it fails across supported entry points.

### User Story 2 - Exchange a pipeline identity (Priority: P1)

An administrator registers issuers and a folder owner sets one repository and branch rule for mirrored GitHub and GitLab pipelines. A second rule gives pull requests access only to validation jobs.

**Why this priority**: Pipelines can use their own identities, with independent limits for untrusted changes.

**Independent Test**: Exchange signed identities for two registered mirrors and attempt deployment and validation with both branch and pull-request identities.

**Acceptance Scenarios**

1. **Given** a valid main-branch identity from either registered mirror, **When** it is exchanged, **Then** the first applicable rule grants access and the resulting build identifies the originating run.
2. **Given** a pull request targeting main, **When** it exchanges an identity, **Then** only an explicit pull-request rule can match and the resulting token can trigger only the configured validation jobs.
3. **Given** two valid exchanges for the same account with different effective scopes or run identities, **When** both pipelines call Jenkins, **Then** each receives only its own authorized access and its builds carry its own attribution.
4. **Given** a long release with a 12-hour token, **When** the controller restarts at hour three, **Then** the token still works at hour seven if its account, rule and provider remain authorized.

### User Story 3 - Diagnose and audit pipeline access (Priority: P2)

A folder member investigates a failed exchange and tests an identity against current rules. A folder owner edits the rules and the member can verify the result.

**Why this priority**: Teams can resolve failures without administrative intervention.

**Independent Test**: Generate a branch mismatch and investigate it using an Item/Read-only member.

**Acceptance Scenarios**

1. **Given** a failed exchange against a known account, **When** a member opens the attempt, **Then** they see the received claim values relevant to matching and a reason for each rejected rule.
2. **Given** a fresh ID token supplied to the tester, **When** the member tests it, **Then** they see verification and matching results without issuance or configuration changes.
3. **Given** an administrator importing a bot user, **When** they choose a destination folder and confirm the proposed grants, **Then** a service account is created and the existing bot continues to work with its current configuration.

### Edge Cases

- Reject duplicate account names in a folder and identifiers that collide with an existing human identity. An inaccessible folder must not appear in the picker or accept a direct grant from an unauthorized editor.
- Reject invalid signatures, unregistered issuers, expired or premature tokens and incorrect audiences before rule evaluation. A temporarily unreachable issuer cannot make an unverified token acceptable.
- Treat missing claims as nonmatches for conditions on those claims. A rule with an omitted Event or an Event wildcard alone cannot admit pull requests.
- Re-evaluate live restrictions on subsequent requests after a disable, deletion, scope reduction or trust change. Recreating a deleted account or rule must not revive old credentials.
- Concurrent exchanges from equivalent identities must not mint competing current tokens. Exchanges from different runs or with different effective access must preserve each caller's attribution and limits.
- An attempt targeting an unknown account has no account history. Rejected exchanges expose sensitive diagnostics only to authorized readers of the relevant folder or administrators.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Folder owners with Item/Configure and Jenkins administrators MUST create, edit, disable, re-enable and delete folder-owned service accounts. IDs use the folder full name and a unique local name, such as `team-payments/deployer`. Accounts are represented as Jenkins identities independent of the security realm and cannot use passwords or interactive sessions.
- **FR-002** — Each account MUST have ordered folder grants, beginning with its owning folder. The folder picker MUST show visible folders, including shared folders. Saving MUST validate each requested permission in its target folder and list missing permissions on failure.
- **FR-003** — Scope permissions MUST include Item/Read, Discover, Build, Cancel, Workspace, Configure, Create and Delete, Run/Update, Delete, Replay and Artifacts, and Credentials/View where available. Grants apply to their folder and descendants, including implied permissions. Service accounts receive Overall/Read for controller access and MUST be denied other global permissions and any item permission outside their grants. Human authorization grants MUST confer no extra privileges on them.
- **FR-004** — Owners MUST issue and revoke named static tokens with an expiry of at most 90 days. Jenkins MUST reveal the value once, retain only a non-recoverable verifier, and track per-token usage. Static tokens use the account's live scope and support HTTP Basic with the account ID and Bearer authentication.
- **FR-005** — Administrators MUST manage provider display name, unique issuer URL and mapping type under Manage Jenkins » Security » Workload identity providers. Presets MUST cover GitHub Actions and GitLab.com, and custom issuers MUST support GitHub Enterprise Server and self-hosted GitLab. Provider metadata and signing keys MUST load on save, refresh hourly through the controller proxy, and refresh once when a presented signing key is unknown.
- **FR-006** — Owners MUST configure named, ordered, provider-independent trust rules with a required Repository condition and optional Branch, Environment, Event and Workflow conditions. Conditions accept exact values or globs. Every populated condition must match. The editor MUST show repository representations for each registered provider.
- **FR-007** — GitHub MUST map Repository from `repository`, Branch from `base_ref` or the branch name from `ref`, Event from `event_name`, and Workflow from the path in `workflow_ref`. GitLab MUST map Repository from `project_path`, Branch from `ref` for branch refs, Event from `pipeline_source` with `merge_request_event` mapped to `pull_request`, and Workflow from the path in `ci_config_ref_uri`. Both MUST map Environment from `environment`. Pull-request identities MUST qualify only for rules explicitly selecting `pull_request`.
- **FR-008** — Each rule MUST allow an optional scope limit within the account grants and default to full account scope when omitted. Lifetime MUST default to one hour subject to the controller cap, with a minimum of 15 minutes. Administrators MUST be able to set the cap from 15 minutes to 24 hours, with a shipped default of 12 hours.
- **FR-009** — Pipelines MUST be able to submit an account ID and a provider-issued ID token to `POST /service-accounts/exchange` as JSON fields `account` and `id_token` without a Jenkins session, crumb or static Jenkins secret. Jenkins MUST verify issuer, signature, expiry, any not-before restriction and audience equal to the controller root URL before matching. Enabled accounts MUST select the first eligible matching rule and return JSON fields `token`, `expires_at`, `account`, and `rule`. A valid exchange with no matching rule MUST return HTTP 403 with `no matching rule`.
- **FR-010** — Repeat exchanges with a still-valid ID token MUST work. A current credential MUST be reused with at least ten minutes remaining only when account, rule, effective permissions, configured lifetime and recorded pipeline identity are equivalent. When reuse is unavailable, Jenkins MUST issue a fresh credential. Issuing a fresh credential does not itself terminate authorized earlier credentials.
- **FR-011** — Jenkins MUST accept static and exchanged credentials on existing API-token paths, including remote API, build triggers and CLI over HTTP and WebSocket. Exchanged credentials MUST support Bearer authentication. Checking credentials on requests MUST avoid per-call configuration file reads and writes. Unexpired exchanged credentials MUST remain usable across restarts subject to current authorization.
- **FR-012** — Jenkins MUST reject tokens for disabled or deleted accounts and exchanged credentials from removed or materially changed rules or removed providers on the next request. Scope reductions MUST apply on the next request. An existing exchanged token MUST never gain permissions after issuance. Builds MUST follow the controller's existing build-authorization configuration.
- **FR-013** — Build causes and service-account actions MUST identify the account and, for exchanges, provider, repository, branch, workflow and run ID when supplied. Each successful token authentication MUST emit the existing security authentication notification. Jenkins MUST report counts of exchange results by provider, active service accounts and authentications by token type.
- **FR-014** — Each known account MUST retain its latest 200 exchange attempts, including timestamp, verification result, provider when identified, matched rule or per-rule mismatch reasons, normalized claims and safe raw claim diagnostics. History MUST omit reusable credentials. The tester MUST verify a caller-supplied ID token against the current provider and matching rules and show the result without minting a token.
- **FR-015** — Folder Item/Read MUST allow viewing accounts, scopes, rules, exchange history and the tester. Only folder owners and administrators MUST be allowed to change account or token configuration. The folder tab MUST show last used. Owners MUST be able to review static token usage and current exchanged token expiry without exposing credential values.
- **FR-016** — Administrators MUST see all accounts under Manage Jenkins » Service Accounts and import an existing bot user by choosing a folder and reviewing proposed grants from the user's permissions there. Import MUST leave the source user and credentials intact. Configuration as Code MUST support providers under `unclassified.workloadIdentityProviders` and accounts under `serviceAccounts` per folder.
- **FR-017** — Jenkins MUST log failed exchanges at FINE with reasons and record account, rule and static token changes in account history and at INFO with actor, action and time. Logs MUST omit credential values. The feature MUST ship enabled with no registered providers until configured by an administrator.

### Key Entities *(include if feature involves data)*

- **Service account** — Folder-owned identity with status, ordered scope, rules, creation metadata and usage.
- **Folder grant** — Target folder and allowed item or run permissions.
- **Identity provider** — Administrator-managed issuer, claim mapping and verification information.
- **Trust rule** — Named ordered conditions, optional scope limit and token lifetime.
- **Static token** — Named revocable account credential with expiry and usage data.
- **Exchanged credential** — Expiring credential bound to an account, rule, issuance scope and pipeline identity.
- **Exchange attempt and change history** — Diagnostic results and attributable administrative changes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — A folder owner can create an account, grant access and trigger a permitted job without administrator involvement once the folder is configured. All attempted out-of-scope actions in the acceptance cases are denied.
- **SC-002** — With provider keys already loaded, the 95th percentile exchange completes in under 150 ms and 256 eligible exchanges for one account succeed within one minute.
- **SC-003** — A pipeline given a 12-hour token can complete a seven-hour release after a controller restart at hour three, without another exchange.
- **SC-004** — All acceptance checks for revoked credentials, disabled accounts, deleted trust rules and removed scope deny the affected access on the next request.
- **SC-005** — A folder member can identify the failed condition in a sample exchange and confirm the corrected rule from the tester without administrative assistance. Every successful test build displays its account and available pipeline attribution.

## Assumptions

- The v1 interface uses “service account” and displays last used. Bitbucket Pipelines, usage sparklines and optional source-user disabling after import are outside v1. Human sign-in and authorization, outbound OIDC issuance and build run-time authorization are outside this feature.
- To uphold least privilege for shared folders, validation checks permissions at each grant target. Visibility alone qualifies a folder for selection.
- Read-only diagnostics preserve self-service debugging with safe claim values and fresh caller-supplied tokens. The PRD's copy-and-replay flow is replaced because the original signed assertion can be exchanged while valid.
- Credential reuse is limited to equivalent issuance contexts. This takes precedence over unconditional reuse of one credential per account so a pull-request pipeline cannot receive a deployment token or another run's attribution.
- Re-enabling an account restores access through unexpired, unrevoked static tokens. Exchanged credentials issued before disabling require a fresh exchange. Material rule edits require re-exchange.
- Deployment depends on a configured controller root URL, reachable issuer metadata and signing keys, compatible folder support and provider-side ID token issuance. Optional permission and Configuration as Code support depend on the corresponding installed integrations.
