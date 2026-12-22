# Feature Specification — Service Accounts & Keyless Pipeline Access

**Feature Branch** — None (detached checkout)  
**Created** — 2026-12-09  
**Status** — Draft  
**Input** — Approved PRD v1.3, Service Accounts & Keyless Pipeline Access

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Delegate automation access (Priority: P1)

A folder owner creates a deployer account and gives a script a named, expiring credential for its deployment jobs and an authorized shared folder.

**Why this priority** — Teams can provision routine automation without an administrator ticket.

**Independent Test** — Use a static token to build jobs in the owning folder and shared folder, then try an ungranted operation and revoke the token.

**Acceptance Scenarios**

1. **Given** an owner with the requested permissions in both folders, **when** they save the account and create a token, **then** the token can build jobs in both grants and cannot reconfigure them without Item/Configure.
2. **Given** the owner can see the shared folder but lacks Item/Build there, **when** they try to save that grant, **then** Jenkins rejects it and names the missing permission and folder.
3. **Given** an active account, **when** its owner disables it, **then** subsequent authentication and exchange attempts fail. Revoking a single static token leaves other valid tokens usable.

### User Story 2 - Exchange pipeline identity (Priority: P1)

A release engineer uses one repository rule for GitHub Actions and GitLab CI mirrors, with a narrower rule for pull and merge requests.

**Why this priority** — Pipelines can deploy without a long-lived Jenkins secret.

**Independent Test** — Exchange valid identities from both providers for the same repository, then attempt exchange for a pull request targeting the release branch.

**Acceptance Scenarios**

1. **Given** an enabled account and registered providers, **when** either mirror presents a verified identity for the configured repository and main branch, **then** the same rule matches and Jenkins returns that run's scoped credential.
2. **Given** a main-branch rule and no explicit pull-request rule, **when** a pull request targets main, **then** exchange returns 403 with “no matching rule.” Adding a pull-request rule limited to the check folder permits the checks and leaves deployment denied.
3. **Given** a 12-hour rule and a seven-hour release, **when** Jenkins restarts at hour three, **then** the pipeline can continue with its original credential.
4. **Given** a token already issued, **when** the owner removes a scope permission or deletes its trust rule, **then** subsequent requests cannot use the removed authority.

### User Story 3 - Diagnose exchanges and trace builds (Priority: P2)

A folder member uses exchange history and the rule tester to diagnose a failed exchange and traces a successful build to its originating run.

**Why this priority** — Teams can resolve configuration mistakes without administrator intervention.

**Independent Test** — Submit a verified identity with a branch mismatch, then use a matching identity to trigger a build.

**Acceptance Scenarios**

1. **Given** folder Item/Read, **when** a member opens the failed attempt, **then** they see verified diagnostic claims and each rule's mismatch reason. They can test an identity supplied by their pipeline without obtaining a Jenkins credential through the tester.
2. **Given** a successful build trigger, **when** a member views the build cause, **then** they see the account and originating provider, repository, branch, workflow and run ID when available.

### User Story 4 - Adopt service accounts on an existing controller (Priority: P3)

An administrator configures trusted providers and migrates a legacy bot into folder ownership.

**Why this priority** — Existing integrations can migrate on their own schedule.

**Independent Test** — Configure a provider, import a bot, and review the proposed permissions before saving.

**Acceptance Scenarios**

1. **Given** an existing bot user, **when** an administrator imports it into a chosen folder, **then** the proposal reflects the bot's permissions in that folder and the original user continues to work.
2. **Given** a fresh controller, **when** an administrator enables a provider preset or supplies a supported enterprise issuer, **then** eligible pipelines can exchange identity after issuer metadata and signing keys are verified.

### Edge Cases

- Duplicate names within one folder are rejected. The same short name can be used in different folders. Account creation and import reject collisions with existing user identities.
- Unknown issuer, bad signature, expired or premature identity, and wrong audience fail before rule evaluation. Missing claims fail any condition that requires them.
- Rules are evaluated in display order. An event glob alone cannot opt a pull request into a rule.
- Overlapping grants combine only permissions applicable to the requested item. A missing target folder contributes no authority. Renames or moves that change a grant's target require owner review before it confers authority again.
- Repeated exchange of a still-valid identity may succeed. Each attempt independently verifies identity and current eligibility. Concurrent exchanges preserve the permissions and attribution of each run.
- A disabled or deleted account denies further use of its credentials. Recreating an account with the same name does not restore old credentials.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Folder owners with Item/Configure and Jenkins administrators can create, edit, disable, re-enable and delete folder-owned accounts. The account ID is the full folder name plus the unique short account name. Accounts have no passwords, interactive sessions or security-realm membership.
- **FR-002** — An account has ordered folder grants beginning with its owning folder. Owners can select other visible folders, and saving requires every requested permission on the specific folder receiving that grant. Failed saves identify each missing folder and permission.
- **FR-003** — Grants support Item/Read, Item/Discover, Item/Build, Item/Cancel, Item/Workspace, Item/Configure, Item/Create, Item/Delete, Run/Update, Run/Delete, Run/Replay, Run/Artifacts and Credentials/View when the Credentials plugin is available.
- **FR-004** — Token authorization applies the effective grants and their implied permissions only within their folders and descendants. Service accounts have Overall/Read for remote access. Other global permissions are unavailable. Human authorization and existing build-time authorization continue to apply to their respective flows.
- **FR-005** — Owners can create and revoke named static tokens with expiries up to 90 days. Jenkins reveals each token once, stores a one-way verifier and reports per-token usage. Static tokens follow the account's current scope.
- **FR-006** — Remote API calls, build triggers and CLI over HTTP and WebSocket accept service-account credentials on existing token-capable paths. Static credentials support HTTP Basic using the account ID and bearer authentication. Exchanged credentials support bearer authentication.
- **FR-007** — Administrators can register providers by display name, issuer URL and provider type under Workload identity providers. GitHub Actions and GitLab.com presets are available, with support for GitHub Enterprise Server and self-hosted GitLab. A fresh controller has no provider registered.
- **FR-008** — Jenkins retrieves issuer metadata and signing keys at save, refreshes keys hourly through the configured HTTP proxy and attempts one refresh for an unfamiliar signing key. Exchange and testing verify the configured issuer, signature, expiration, not-before when present, and the controller root URL audience.
- **FR-009** — Rules require a repository condition and optionally match branch, environment, event and workflow. Each condition accepts an exact value or glob. Rules apply across registered providers and the editor previews provider-specific repository naming.
- **FR-010** — GitHub uses the repository claim, target branch when available or the branch ref, environment, event name and workflow reference path. GitLab uses project path, branch ref for branch pipelines, environment, pipeline source and CI configuration path. GitLab merge-request events normalize to pull requests. PR-classified events require an explicit pull-request event condition.
- **FR-011** — An exchange accepts an account ID and provider identity without a user session. The first eligible rule whose conditions all match determines issuance. An eligible account with no match returns 403 with “no matching rule.” A successful response contains the Jenkins token, expiry, account ID and matched rule.
- **FR-012** — Rules may narrow the account grants by folder and permission. Rule lifetime defaults to one hour and can range from 15 minutes to the controller maximum. Administrators can set that maximum between 15 minutes and 24 hours, with a shipped default of 12 hours.
- **FR-013** — Repeat exchanges of a valid identity may reuse a credential with at least ten minutes remaining only when the originating identity, matched rule, effective grants and lifetime policy are equivalent. Exchanges across distinct runs, identities or authority receive distinct credentials. Issued credentials survive restart for their remaining validity subject to current authorization.
- **FR-014** — Subsequent token use reflects account disablement and deletion, scope reductions, and trust-rule removal or changes that invalidate issuance. Scope expansion cannot broaden an already issued exchanged token. Routine authentication performs no account configuration file reads or writes.
- **FR-015** — Builds identify the service account and, for exchanges, the originating provider, repository, branch, workflow and run ID where provided. Successful service-account authentications notify existing security listeners. Failed exchanges log reasons at FINE, and management changes record actor, action and time in account history and at INFO.
- **FR-016** — Each account shows the last 200 exchange attempts addressed to it, including time, provider, outcome, matched rule or per-rule failure reasons when evaluated, and verified diagnostic claim values. History and logs exclude reusable credentials and redact secret-bearing diagnostic content. Failures before verification show the validation stage and reason.
- **FR-017** — Folder members with Item/Read can view the accounts, scope, rules and exchange history and run the rule tester. The tester applies the same identity verification and rule evaluation as exchange, reports the outcome, and issues no credential. Management actions require folder owner or administrator rights.
- **FR-018** — Administrators can see all accounts in Manage Jenkins, see current token activity without credential values and import an existing bot into a chosen folder with a proposed scope based on its existing permissions there. Import leaves the original user intact.
- **FR-019** — Jenkins exposes exchange counts by provider and result, active account counts and authentication counts by static or exchanged type. Configuration as Code supports workload identity providers and folder service accounts.

### Key Entities *(include if feature involves data)*

- **Service account** — Folder-owned automation identity with an ID, enabled state, creation metadata and ordered scope.
- **Folder grant** — Target folder and allowed item permissions.
- **Workload identity provider** — Trusted issuer and claim mapping for a CI platform.
- **Trust rule** — Ordered match conditions, optional scope limit and credential lifetime.
- **Credential** — Static or exchanged authorization with an expiry and, for exchanged credentials, a rule and originating pipeline identity.
- **Exchange attempt** — Diagnostic record of verification, matching and outcome.
- **Build cause** — Attribution linking a triggered build to the account and, when applicable, a pipeline run.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — A folder owner completes account creation and the first scoped build in a self-service walkthrough with zero administrator interventions.
- **SC-002** — All 256 eligible matrix jobs exchange successfully within one minute, with p95 exchange latency below 150 ms with warm provider keys.
- **SC-003** — One seven-hour release completes using an initial 12-hour credential after a controller restart at hour three, with zero exchanges required after restart.
- **SC-004** — All authorization checks in the acceptance scenarios deny operations outside the effective grants, including cross-folder overdelegation, PR access to deployment and requests after disablement or rule removal.
- **SC-005** — A folder member identifies the mismatch in a failed exchange and validates a corrected rule with zero administrator interventions. A successful build can be traced to the account and originating run.
- **SC-006** — A controller handling 4,000 automation requests in one minute continues to enforce scopes and credential expiry across supported entry points.

## Assumptions

- The folder tab shows last-used information in the first release. The product label is “service account.” Initial providers are GitHub Actions and GitLab CI. Import does not offer to disable the old user.
- Target-folder authority governs delegation, resolving the owning-folder-only validation described in the PRD. Immediate revocation and accurate run attribution govern token reuse, so a single account-wide shared token is unsuitable. A verified identity must be provided afresh to the tester because exchange history retains diagnostic data without the original credential.
- Re-enablement restores unexpired, unrevoked static credentials. Previously issued exchanged credentials invalidated by disablement require a fresh exchange. A lowered controller lifetime cap applies to subsequent issuance and reuse.
- Folder support is required. Credentials/View depends on the Credentials plugin, declarative configuration depends on Configuration as Code, and keyless exchange requires an administrator-configured controller root URL and connectivity to the registered issuer.
- The first weekly ships with service accounts enabled and providers unconfigured. Release targets are the March 2027 weekly and June 2027 LTS baseline. Issuing OIDC identities from Jenkins is outside this feature.
