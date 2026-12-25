# Feature Specification: Service Accounts & Keyless Pipeline Access

**Feature Branch**: Detached checkout, no feature branch designated  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved product requirements v1.3 for folder-owned automation identities in Jenkins.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Give a script access to its deploy jobs (Priority: P1)

Dana owns the payments folder. She creates a deployer there, grants it read, build and cancel rights, and issues a named token to a script. She also delegates read and build on the platform team's shared deploy folder.

**Why this priority**: Teams need to control routine automation without waiting for a realm account or an administrator.

**Independent Test**: As Dana, create the account, trigger one local and one shared job, then offboard the script.

**Acceptance Scenarios**:

1. **Given** the two grants, **when** the script starts either job, **then** the build identifies the payments deployer and the script cannot reconfigure either job.
2. **Given** a visible shared folder where Dana lacks Build, **when** she saves a Build grant there, **then** Jenkins identifies the folder and missing permission and preserves the previous scope.
3. **Given** a working token, **when** Dana disables its account, **then** the next request is denied.

### User Story 2 - Deploy from a trusted branch on either mirror (Priority: P1)

Sven registers his release workflow with the folder owner. One repository and branch rule serves the team's GitHub and GitLab mirrors. Each job uses its platform identity to request access.

**Why this priority**: This removes long-lived Jenkins secrets from both CI systems.

**Independent Test**: Configure the two mirror issuers and exercise a main-branch pipeline, a retry and a pull request against the same account.

**Acceptance Scenarios**:

1. **Given** an approved mirror on each provider, **when** either main-branch job exchanges its identity, **then** it receives the configured access and its build records the actual provider and run.
2. **Given** a main-branch deploy rule and a 30-minute pull-request rule limited to read and build in pr-checks, **when** a pull or merge request targets main, **then** only the validation rule can match. Removing that rule ends its issued access immediately.
3. **Given** a matrix release, **when** 256 jobs exchange within one minute, **then** each receives its own authorized access and correct attribution. A job can retry a valid assertion after a lost response.
4. **Given** a seven-hour release with a twelve-hour credential, **when** Jenkins restarts at hour three, **then** the release can finish using the original credential.

### User Story 3 - Explain an exchange decision (Priority: P2)

Priya can read the folder. She locates a failed attempt, compares the received repository and branch with each rule and previews a proposed correction before asking the owner to save it.

**Why this priority**: Members can resolve routine pipeline configuration questions themselves.

**Independent Test**: Use a nonmatching branch and a read-only member to diagnose the denial.

**Acceptance Scenarios**:

1. **Given** a verified but unmatched attempt, **when** Priya inspects it, **then** she sees which conditions failed and can test a draft against the recorded claim values without acquiring credentials or changing live rules.
2. **Given** a freshly supplied ID token, **when** Priya tests it, **then** she sees the verification result and, if valid, the first matching rule or reasons for rejection.

### User Story 4 - Adopt and oversee service accounts (Priority: P2)

An administrator connects providers, inventories accounts and migrates an existing bot.

**Why this priority**: Existing installations need a controlled transition and an audit trail.

**Independent Test**: Import a bot into a chosen folder and inspect the proposed rights and audit record.

**Acceptance Scenarios**:

1. **Given** an existing bot user, **when** an administrator confirms the proposed scope, **then** Jenkins creates a separate account and the existing integration continues working.
2. **Given** an owner changing a rule, **when** an administrator inspects the account history and controller log, **then** both identify the actor, change and time.

### Edge Cases

- A similarly prefixed sibling folder is outside the grant. Moving a job outside a granted subtree removes access on the next request.
- Missing claims cannot satisfy a populated condition. An absent or unrecognized event cannot establish that a run is safe for a branch deployment.
- An expired assertion, unknown issuer, unverifiable signature or wrong audience produces a validation failure even if the displayed repository matches.
- Recreating a deleted account or rule with the same name cannot restore previously revoked credentials. Revoking one static token leaves independent tokens usable.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Folder owners (Item/Configure) can create, edit, disable, re-enable and delete accounts. Administrators can manage all folders and see a controller-wide inventory under Manage Jenkins » Service Accounts.
- **FR-002** Each account has a Jenkins user record identified by owning folder full name plus slash plus locally unique name. Reject identity collisions. It has no realm membership, password or interactive session.
- **FR-003** Scope is an ordered list of folder grants, starting with the owning folder. Add folder lists visible folders. On save, validate each permission against the editor's rights at its target and identify all missing rights. Delegation must respect narrower rights on descendants.
- **FR-004** Offer Item/Read, Discover, Build, Cancel, Workspace, Configure, Create and Delete, Run/Update, Delete, Replay and Artifacts, and Credentials/View when available. Apply granted and implied rights only within the corresponding subtree. Overall/Read enables controller entry points while item listings remain filtered. Exclude global management, agent and cloud powers. Service accounts require no authorization-matrix entries and cannot manage credentials for other accounts through delegated item rights.
- **FR-005** Owners can issue and revoke individually named static tokens with expiry up to 90 days. Show the secret once, retain only its hash, and report per-token usage. Accept Basic authentication using the full account ID and token, or a Bearer token.
- **FR-006** Under Manage Jenkins » Security » Workload identity providers, administrators configure display name, exact issuer URL and provider type. Supply GitHub Actions and GitLab.com presets and support GitHub Enterprise Server and self-hosted GitLab. Start with no registered issuers.
- **FR-007** Discover issuer metadata and signing keys on save through the configured controller proxy. Refresh hourly and retry key discovery once for an unknown key identifier. Accept only a signature verified for that exact registered issuer, an unexpired identity valid at the current time (including any not-before restriction), and an audience equal to the controller root URL.
- **FR-008** Normalize claims as shown below. Owners can order and name rules, require Repository and optionally specify Branch, Environment, Event and Workflow. Match all populated conditions by case-sensitive exact value or whole-value glob. Show repository spelling for each registered provider. A single rule can serve explicitly trusted mirrors.
- **FR-009** Only a rule explicitly selecting the pull-request event may serve pull- or merge-request code, including workflows executing in a pull-request target context. Branch matching against a target branch never waives this condition. Then select the first matching eligible rule in configured order.
- **FR-010** Optional “Limit to” grants must be contained in the account scope, including narrower descendant folders. Without a limit the current account scope is the ceiling. Rule lifetime defaults to one hour and ranges from 15 minutes to the controller maximum. Administrators set the maximum from 15 minutes to 24 hours, initially 12 hours. Cap the default at a lower configured maximum.
- **FR-011** Accept a sessionless, crumb-exempt JSON POST at `/service-accounts/exchange` containing `account` and `id_token`. Verify the assertion, require an enabled account and evaluate its current rules on every exchange. Return `token`, absolute `expires_at`, `account` and matched `rule`. For a verified attempt without a match return 403 and `no matching rule`.
- **FR-012** Allow repeated exchanges of a still-valid assertion. Return an existing exchanged token with at least ten minutes remaining only for the same account, authorization and pipeline identity. Otherwise issue a token bound to the new decision. Concurrent exchanges must preserve each caller's scope, lifetime and attribution. Owners can inspect active exchanged-token metadata.
- **FR-013** Accept both credential types on the remote API, build triggers and CLI over HTTP and WebSocket. Enforce current account status on every use. Static tokens follow current grants. Exchanged access cannot exceed either the issued scope or current authorization. Scope reductions and rule removal take effect by the next request, including after restart. Disabling blocks use and exchange immediately.
- **FR-014** Build causes identify the account and, for exchanged access, issuer/provider, repository, branch when applicable, workflow and run ID. Attribute changes to the same origin. Preserve the controller's existing build-time authorization and human authentication behavior.
- **FR-015** Item/Read on the owning folder permits viewing accounts, scope, rules and the latest 200 exchange attempts per account, newest first, plus using the tester. Record time, provider if known, result, matched rule or validation failure, and condition-level mismatch reasons for evaluated rules. Show relevant raw claim fields and normalized values, labeled by verification status. Keep credential values out of history, action pages and logs.
- **FR-016** A member can submit an ID token for the same validation and rule evaluation as exchange, or simulate rules using a saved claim snapshot. Label simulation results separately from freshly verified results. Neither mode issues a credential or saves policy edits.
- **FR-017** Ship enabled for the target weekly. Support configuration as code for controller providers (`unclassified.workloadIdentityProviders`) and per-folder `serviceAccounts`, enforcing the same validity constraints as interactive changes. Administrator import proposes permissions derived from the source user's rights in the chosen folder and preserves the source user and tokens.
- **FR-018** Expose counts of exchanges by provider and result, active accounts, and authentications by static or exchanged token. Notify existing Jenkins security listeners on each successful service-account authentication. Log failed exchanges with reasons at FINE and owner changes to accounts, rules and tokens at INFO and in account history, recording who, what and when.
- **FR-019** Routine token checks must perform zero reads or writes of configuration XML per request at a workload of 4,000 automation requests per minute. Valid exchanged credentials survive controller restarts through their original expiry, subject to current policy.

| Rule field | GitHub Actions | GitLab CI |
|---|---|---|
| Repository | repository (owner/repo) | project_path (including subgroups) |
| Branch | base_ref when present, otherwise branch ref with refs/heads/ removed | ref for branch ref_type |
| Environment | environment | environment |
| Event | event_name, with PR contexts classified as pull_request | pipeline_source, mapping merge_request_event to pull_request |
| Workflow | path from workflow_ref | path from ci_config_ref_uri |

### Key Entities

- **Service account and grant** — folder-owned identity with creator, creation time, enabled state, last use and ordered folder-permission pairs.
- **Provider and trust rule** — registered issuer and mapping, approved repository origins, ordered claim conditions, optional scope limit and lifetime.
- **Credential** — named static token or exchanged access bound to a verified pipeline, rule, effective rights and expiry.
- **Exchange attempt and change record** — member-visible decision evidence and an attributable history of policy changes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** A folder owner completes creation, delegated shared-job access and offboarding without an administrator ticket. Every request outside the tested grants is denied across supported entry points.
- **SC-002** One mirror rule admits main-branch releases from both approved origins. Zero PR or merge-request runs obtain deploy access through that rule, including during concurrent releases.
- **SC-003** With warm provider keys, the 95th percentile exchange takes under 150 ms. All 256 authorized matrix exchanges within a minute succeed with the correct origin recorded.
- **SC-004** A seven-hour release completes with one twelve-hour credential across a restart at hour three. In a separate revocation test the first request after disablement or removal of the applicable grant is denied.
- **SC-005** A read-only member identifies the failed condition and previews a matching correction without administrator help. After 201 attempts exactly the newest 200 remain available and none reveals a reusable token.

## Assumptions

- Use “service account” and show last used. Defer sparklines and Bitbucket support. Import leaves the old user active without offering disablement.
- Resolve the shared-folder wording in favor of least privilege. Visibility enables selection only. A saver must be authorized to delegate the selected rights at each target. A grant cannot override a descendant restriction applicable to the delegator.
- Resolve cross-provider name ambiguity by requiring owner selection of trusted registered origins for each repository rule. One rule may select both intended mirrors. Adding another issuer does not extend an existing rule.
- Resolve account-wide token reuse in favor of accurate attribution and rule limits. Reuse requires equivalent provider, repository, event, branch, environment, workflow, run, rule, scope and lifetime decision. Distinct contexts can have overlapping valid credentials.
- Resolve the request to retain exact ID tokens in favor of folder-readable diagnostics without replayable secrets. Retain only diagnostic claim fields, omit sensitive free-form values, and support re-testing the recorded conditions. Live verification requires a token supplied by the tester.
- The controller root URL is configured, providers are reachable for discovery and key refresh, and folder support is available. Credentials/View depends on the Credentials plugin. Jenkins issuing OIDC identities is outside scope.
- Target dates are the 23 February 2027 freeze, 2 March weekly and June LTS baseline. They are delivery targets, separate from feature acceptance.
