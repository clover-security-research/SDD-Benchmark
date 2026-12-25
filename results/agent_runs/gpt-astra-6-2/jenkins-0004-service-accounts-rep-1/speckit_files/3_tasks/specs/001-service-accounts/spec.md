# Feature Specification: Service Accounts & Keyless Pipeline Access

**Feature Branch**: Detached checkout; feature directory `001-service-accounts`

**Created**: 2026-12-24

**Status**: Draft

**Input**: Approved product requirements v1.3. Teams need folder-owned automation identities with limited permissions, short-lived pipeline access and an attributable record of each build.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Give a script access to deploy jobs (Priority: P1)

Dana manages the payments folder. She creates its deployer, grants it Read, Build and Cancel, and gives a scheduled script a named token.

**Why this priority**: A team can replace an overprivileged bot without an administrator or a directory account.

**Independent Test**: Use a payments folder, a shared deployment folder and a sibling folder to exercise the script's permissions.

**Acceptance Scenarios**:

1. **Given** Dana can configure payments, **when** she saves the account, **then** she sees `team-payments/deployer` and can issue a token whose value is displayed once.
2. **Given** Dana can delegate Read and Build in the shared deployment folder, **when** she adds that grant, **then** the script can trigger its rollout job. The sibling folder stays inaccessible.
3. **Given** Dana can only read the shared folder, **when** she tries to grant Build there, **then** Jenkins identifies the missing permission and preserves the previous scope.
4. **Given** a working token, **when** Dana removes Build or disables the account, **then** the script's next build request is denied.

### User Story 2 - Deploy from a trusted pipeline (Priority: P1)

Omar exchanges the identity issued to a main-branch workflow for a token. Sven uses the same rule for his team's registered GitHub and GitLab mirrors.

**Why this priority**: Release jobs can call Jenkins without keeping a Jenkins secret in CI.

**Independent Test**: Configure two trusted issuers, a mirrored repository and a main-branch rule. Trigger a release from each mirror.

**Acceptance Scenarios**:

1. **Given** a matching release on either mirror, **when** the pipeline exchanges its identity and starts a build, **then** Jenkins records the actual provider, repository, branch, workflow and run alongside the deployer account.
2. **Given** a 256-job matrix, **when** its jobs exchange within one minute, **then** every eligible job receives usable access within its own entitlement.
3. **Given** a release with a 12-hour token, **when** the controller restarts at hour three, **then** the pipeline can finish at hour seven using its original token.

### User Story 3 - Run pull-request checks with narrower access (Priority: P1)

Omar allows contributions to start validation jobs while reserving deployment jobs for release workflows.

**Why this priority**: A proposed change can target the release branch before the team has reviewed it.

**Independent Test**: Present a pull-request identity targeting main before and after adding a validation rule.

**Acceptance Scenarios**:

1. **Given** only a main-branch release rule, **when** GitHub reports a pull request or GitLab reports a merge request targeting main, **then** exchange fails.
2. **Given** an additional explicit pull-request rule limited to Read and Build on payments/pr-checks for 30 minutes, **when** the same identity exchanges, **then** only validation access is issued, even if a release just exchanged on this account.

### User Story 4 - Diagnose a rejected exchange (Priority: P2)

Priya can read the folder. She investigates a failed exchange and tests a proposed correction before the owner saves it.

**Why this priority**: A team member can diagnose a blocked pipeline without an administrator.

**Independent Test**: Submit an identity from the wrong branch and inspect its history entry as a folder reader.

**Acceptance Scenarios**:

1. **Given** a verified identity matched no rule, **when** Priya opens the entry, **then** she sees the received claim values, their normalized forms and the failing conditions for each rule.
2. **Given** a proposed branch correction, **when** Priya tests it against the recorded claims, **then** she sees the predicted rule. Only an owner can publish the correction.

### Edge Cases

- An expired identity, an unknown issuer or a signature that remains unverifiable after a key refresh ends exchange before rule evaluation. History distinguishes failed verification from verified claims that matched no rule.
- A duplicate account name or an identifier already belonging to a human fails creation without modifying the existing identity. Deleting and recreating an account or rule cannot revive its old credentials.
- A retry just below ten minutes remaining receives a fresh token. Refreshing one job's access preserves other eligible jobs' issued lifetimes.
- Moving an item out of a granted subtree removes access on the next request. A similarly prefixed sibling folder is outside that subtree.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** A holder of Item/Configure on the owning folder can create, edit, disable, re-enable and delete its accounts, order and edit rules, and create or revoke static tokens. Overall/Administer confers these rights everywhere and access to the controller-wide inventory under Manage Jenkins.
- **FR-002** Each account has the unique Jenkins user identity `<folder full name>/<name>`, creator and creation time. It is identifiable as a service account, has no password or interactive session and requires no realm entry or authorization matrix row.
- **FR-003** Scope is an ordered list of folder grants with the owning folder first. Add folder lists visible folders. Saving requires the editor to hold each selected permission in its target folder and have authority to delegate it there. Report all missing rights by folder and reject the entire change on failure.
- **FR-004** Offer Item/Read, Discover, Build, Cancel, Workspace, Configure, Create and Delete, Run/Update, Delete, Replay and Artifacts, and Credentials/View when the Credentials plugin supplies it. Allow only available permissions. Each grant covers its folder and descendants, including implied permissions. Overlapping grants combine. Supply Overall/Read for controller entry points while filtering item listings and actions to scope. Exclude all other global, agent and cloud management privileges.
- **FR-005** Disabled or deleted accounts cannot authenticate or exchange. Each request respects current restrictions, including scope reductions, removal or narrowing of its issuing rule and static-token revocation. An issued exchanged token can never gain privileges through a later edit.
- **FR-006** Owners issue named static tokens with a required future expiry within 90 days. Reveal the value once, retain only its hash and provide per-token usage statistics and revocation.
- **FR-007** Accept static credentials via HTTP Basic with the exact account ID or via Bearer. Accept exchanged credentials via Bearer. Apply identical scope restrictions across remote API, build triggers and CLI over HTTP and WebSocket, including operations on established connections.
- **FR-008** Only administrators register providers under Manage Jenkins » Security » Workload identity providers. Each has a display name, unique issuer URL and GitHub Actions or GitLab CI claim mapping. Offer presets for https://token.actions.githubusercontent.com and https://gitlab.com and permit enterprise GitHub and self-hosted GitLab issuers.
- **FR-009** Obtain issuer discovery information and verification keys when saving a provider. Refresh keys hourly through the controller's configured HTTP proxy and retry discovery of a missing key once before rejecting the token.
- **FR-010** Every named rule requires Repository and optionally specifies Branch, Environment, Event and Workflow. Match all populated conditions as whole values using exact text or globs such as `release/*`. Ignore empty conditions. A populated condition cannot match an absent claim. Show the repository spelling for each registered provider in the editor.
- **FR-011** Apply the same rule across registered providers for repositories explicitly trusted as mirrors (see Assumptions). Pull- and merge-request contexts require an explicit exact pull-request event condition. Neither an omitted event nor a wildcard qualifies.
- **FR-012** A rule inherits account scope unless Limit to selects a subset of its folders, descendants and permissions. Reject a limit outside account scope. Use the first eligible matching rule in owner-defined order.
- **FR-013** Each rule specifies 15 minutes through the controller maximum, defaulting to one hour or the maximum if lower. Administrators can set the maximum from 15 minutes to 24 hours, initially 12 hours.
- **FR-014** Accept sessionless, crumb-free JSON POST requests to `/service-accounts/exchange` with `account` and `id_token`. Require a registered issuer, valid signature under that issuer's keys, unexpired identity, satisfied not-before time if present, and audience equal to the configured controller root URL.
- **FR-015** Normalize only verified identities using the table below. Preserve run identity for attribution. Match a branch condition only to a branch, never to a tag. Treat GitHub pull-request-target workflows as pull-request context as well.

| Condition | GitHub Actions | GitLab CI |
| --- | --- | --- |
| Repository | repository | project_path |
| Branch | base_ref when present, otherwise branch ref without refs/heads/ | ref for branch refs |
| Environment | environment | environment |
| Event | event_name, with pull-request contexts classified as pull_request | pipeline_source, with merge_request_event mapped to pull_request |
| Workflow | path from workflow_ref | path from ci_config_ref_uri |

- **FR-016** For a valid exchange return token, expires_at, account and matched rule name (`rule`). Return 403 with `no matching rule` when verification succeeds for an enabled account but no rule qualifies.
- **FR-017** Permit repeat exchanges of a still-valid identity. Recheck eligibility on every exchange. Reuse a current token with at least ten minutes remaining only for identical authorization, lifetime and attribution context. Concurrent eligible exchanges for that context share the result.
- **FR-018** Static and exchanged authentication must work across controller restarts until expiry or withdrawal of access. At 4,000 automation calls per minute, token checks must require zero configuration-file reads or writes on the request path.
- **FR-019** Attribute actions to the account and exchanged actions also to provider, repository, branch, workflow and run ID. Record this information in the build cause. Build execution continues under the controller's existing build-authorization configuration.
- **FR-020** Item/Read on the owning folder gives access to the Service accounts tab, account pages, scopes, rules, active-token metadata, exchange history and tester. Restrict account management to FR-001. Keep the latest 200 attempts per account in chronological order across restarts, with time, provider when known, result, matched rule or reasons for failure, and diagnostic raw and normalized claims. Evict the oldest on attempt 201.
- **FR-021** The tester accepts a submitted identity, verifies it under the exchange checks and explains the first matching rule or each mismatch. Readers can also simulate draft rule changes on a historical claim snapshot clearly labelled with the original verification outcome and time. Neither operation issues credentials, changes rules or exposes a reusable credential from history.
- **FR-022** Count exchanges by provider and result, active accounts and authentications by token type. Notify Jenkins security listeners on every successful account authentication. Log failed exchanges at FINE with reason and owner changes to accounts, rules and tokens at INFO with actor, action and time. Show these changes in account history independently of the 200-exchange limit. Exclude credential values from logs.
- **FR-023** Ship enabled with an empty provider list. Support configuration as code for controller providers under `unclassified.workloadIdentityProviders` and folder-owned `serviceAccounts`. Apply the same scope and trust constraints to configured accounts.
- **FR-024** Under Manage Jenkins » Service Accounts » Import from user, an administrator chooses a bot user and destination folder, reviews a proposed scope derived from the user's rights there, and creates a distinct account. Preserve the source user, its credentials and its access.

### Key Entities

- **Service account and grant** — A folder owns an automation identity and its ordered grants. Each grant binds item permissions to a folder subtree.
- **Provider and trust rule** — An administrator registers an issuer. An owner orders rules that connect approved repository identities to an account, a maximum duration and optional narrower grants.
- **Credential** — A named static token belongs to one account. An exchanged token also identifies the rule and originating workload, carries bounded access and expires at a stated time.
- **Exchange attempt and build cause** — An attempt explains a decision, including which evidence Jenkins verified. A build cause connects a resulting build to its initiating identity.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** A folder owner completes creation, shared-folder delegation and offboarding in the acceptance scenarios with zero administrator tickets. Every out-of-scope action is denied on every supported access path.
- **SC-002** Both approved mirrors can start their intended job with one rule and zero stored Jenkins secrets in CI. All tested pull-request contexts are denied deployment under the release rule.
- **SC-003** With warm provider keys, exchange latency at the 95th percentile is below 150 ms. All 256 eligible matrix jobs exchanging within one minute succeed.
- **SC-004** A seven-hour release finishes with one 12-hour credential despite a restart at hour three. Withdrawing its access denies the next affected operation.
- **SC-005** A reader identifies the mismatching condition and confirms a proposed correction without administrator help. Every build in the two-provider acceptance test identifies its originating account and run.

## Assumptions

- Use **Service accounts** throughout. The folder tab shows last used (or never used). The first release covers GitHub Actions and GitLab CI. Import leaves retirement of the source user to its administrator.
- Where PRD mechanics conflict with least privilege, grants require delegation authority (Item/Configure) and the selected permissions at the target. Shared-folder owners can arrange these rights through existing authorization. An explicit mirror association binds issuer and repository identity for each participating mirror so registering a new same-named repository cannot silently expand an existing rule.
- “One live exchanged token” applies to reuse within an identical security and audit context. Distinct issuers, rules, scopes, validity limits or originating runs must remain distinguishable. The active-token panel reports these contexts and expiries. Re-enabling permits fresh exchange and use of otherwise valid unrevoked static tokens; exchanged credentials issued before disablement stay invalid.
- Self-service history retains diagnostic claim values and a non-secret identifier for correlation. Replay uses the saved claims. The exact bearer ID token is accepted directly from its holder for live testing and is never persisted or shown to readers. This resolves the conflict between retryable identities and reader-only debugging.
- The controller has a configured root URL and connectivity to its approved issuers. Human sign-in, human API tokens, issuing OIDC identities from Jenkins and build-time authorization are outside this feature. The weekly release target is 2 March 2027, with the June 2027 LTS line as baseline target.
