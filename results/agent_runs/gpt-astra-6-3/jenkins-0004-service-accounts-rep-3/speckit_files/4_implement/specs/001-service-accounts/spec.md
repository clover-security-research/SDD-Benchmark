# Feature Specification: Service Accounts & Keyless Pipeline Access

**Feature Branch**: Detached checkout (no branch hook configured)  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved PRD v1.3, Service Accounts & Keyless Pipeline Access

Teams need to authorize scripts and pipelines without creating human logins, sharing broad credentials or losing track of which run started a build.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Delegate and withdraw script access (Priority: P1)

Dana creates `team-payments/deployer`, grants read, build and cancel locally, and adds read and build in a shared deployment folder.

**Why this priority**: Teams need independent control over both routine automation and emergency shutdown.

**Independent Test**: Use a folder owner, a reader and two folders with different permissions to create and retire a bot without administrator assistance.

**Acceptance Scenarios**:

1. **Given** Dana can delegate the requested rights, **When** she saves and creates a named static token, **Then** she sees its value once and can start the shared rollout but cannot cancel it or reconfigure either job.
2. **Given** Dana can see another folder but cannot build there, **When** she adds build there, **Then** Jenkins identifies the missing right and folder and preserves the prior scope.
3. **Given** two valid tokens, **When** Dana revokes one, **Then** only the other works. **When** she disables the account, **Then** both fail immediately and new exchanges fail.
4. **Given** a reader, **When** they inspect the folder, **Then** they can review scope and activity but cannot change grants or issue credentials.

### User Story 2 - Exchange pipeline identity safely (Priority: P1)

Sven uses one main-branch rule for mirrored repositories. Omar permits pull requests to build only validation jobs.

**Why this priority**: Removing stored CI secrets must preserve separation between validation and deployment.

**Independent Test**: Register both providers and exercise push, pull request and merge request runs against the same account.

**Acceptance Scenarios**:

1. **Given** trusted mirrors of `kestrel/ledger`, **When** either main push exchanges its identity, **Then** the same rule permits deployment and each build identifies its actual provider and run.
2. **Given** a broad main rule first, **When** a request targeting main exchanges, **Then** it fails without an explicit request rule. With a 30-minute validation rule it can read and build only under `team-payments/pr-checks`, even immediately after a deployment exchange.
3. **Given** a 12-hour release credential, **When** Jenkins restarts at hour three, **Then** the release can still finish at hour seven. Removing its rule instead denies the next use.
4. **Given** 256 eligible matrix jobs, **When** they exchange within one minute and retry valid identities, **Then** all succeed without extending a reused credential's expiry or mixing runs.

### User Story 3 - Diagnose and attribute activity (Priority: P2)

Priya investigates a denial and previews a corrected rule before asking an owner to save it.

**Why this priority**: Members can resolve configuration mistakes without administrator access.

**Independent Test**: Submit a wrong-branch identity and compare the denial, preview and subsequent successful build.

**Acceptance Scenarios**:

1. **Given** a denied exchange, **When** Priya opens history, **Then** she sees the time, relevant claims and each mismatch and can preview a correction without saving or receiving a credential.
2. **Given** a successful exchange, **When** the pipeline starts a build and changes an item, **Then** both activities identify the account and originating run.
3. **Given** 201 attempts, **When** a reader opens history, **Then** only the newest 200 remain and someone without folder read cannot inspect them.

### User Story 4 - Adopt and govern accounts (Priority: P3)

Administrators configure trusted issuers, inventory bots and migrate legacy users.

**Why this priority**: Central oversight and repeatable setup support wider rollout.

**Independent Test**: Start with default settings, import a bot and compare manual and declarative setup.

**Acceptance Scenarios**:

1. **Given** a fresh controller, **When** an administrator opens provider settings, **Then** no issuer is trusted and the maximum is 12 hours.
2. **Given** a legacy bot with global and folder rights, **When** an administrator confirms import, **Then** only eligible folder rights are proposed, the new account appears in the inventory and the original login and tokens remain unchanged.
3. **Given** equivalent declarative and manual settings, **When** applied separately, **Then** they yield the same access decisions and reject the same invalid limits.

### Edge Cases

- Duplicate names within a folder, ambiguous identity collisions and names containing path separators fail without overwriting existing users. Different folders may reuse a short name.
- A missing or moved folder suspends affected grants until reviewed. Deleting and recreating a path or account never revives old credentials.
- Missing event information cannot qualify as a regular push. Tags cannot satisfy branch conditions. A missing claim fails any populated condition for it.
- At exactly ten minutes remaining an otherwise eligible credential can be reused. Below that threshold replace it. Expired credentials always fail.
- If issuer verification cannot be completed, deny exchange and distinguish verification failure from a rule mismatch in diagnostics.

## Requirements *(mandatory)*

### Functional Requirements

#### Ownership and scope

- **FR-001** Enable Service accounts by default. Allow Item/Configure holders on the owning folder and Overall/Administer holders to create, edit, disable, re-enable and delete accounts and manage rules and static credentials. Administrators can list every account under Manage Jenkins » Service Accounts.
- **FR-002** Give each account a Jenkins user identity named by folder full path plus slash and local name. Record creator and creation time. Exclude it from realm membership, passwords, interactive sign-in and UI sessions. Prevent ordinary user management from bypassing account controls.
- **FR-003** Show folder readers the Service accounts tab, account details, last use, scopes, ordered rules, active credential metadata, history and tester. Deny other nonadministrators access. Bot permissions cannot manage accounts or obtain diagnostic credentials.
- **FR-004** Keep the owning folder first in an ordered grant list. Add folder lists visible folders. Validate every requested permission in its target folder on save and respect narrower descendant restrictions on delegation. Reject the entire change with all missing permissions by folder.
- **FR-005** Offer only available Item/Read, Discover, Build, Cancel, Workspace, Configure, Create, Delete, Run/Update, Delete, Replay, Artifacts and Credentials/View with the Credentials plugin. Reject unsupported grants through every configuration route.
- **FR-006** Allow only listed or implied rights in each granted folder and its descendants. Combine overlapping grants by union, respecting folder boundaries. Require no bot matrix entries and inherit no extra rights from them. Allow Overall/Read solely for basic controller access. Exclude global management, agents and clouds.
- **FR-007** Enforce current restrictions on every operation, including ongoing CLI connections. Disable or delete blocks all use immediately. Scope reductions apply on next use. Rule deletion or loss of provider trust invalidates affected exchanges. Existing exchanges never gain rights from later expansion.

#### Scripts and pipelines

- **FR-008** Owners can name, issue and individually revoke static credentials with mandatory future expiry within 90 days. Reveal each value once, retain only a nonrecoverable verifier and track usage per credential. Apply current account scope.
- **FR-009** Accept static credentials by HTTP Basic with account ID or Bearer, exchanged credentials by Bearer, across remote API, build triggers and CLI over HTTP and WebSocket. Apply identical authorization decisions across channels. Invalid service credentials cannot fall back to another identity.
- **FR-010** Only administrators manage Workload identity providers under Manage Jenkins » Security. Require display name, unique issuer URL and provider type. Offer GitHub Actions (`https://token.actions.githubusercontent.com`) and GitLab.com (`https://gitlab.com`) presets plus GitHub Enterprise Server and self-hosted GitLab.
- **FR-011** Confirm issuer discovery and signing keys on save through the controller proxy, refresh keys hourly and retry refresh once for an unknown key. Trust only keys belonging to the exact registered issuer.
- **FR-012** Accept an account ID and platform OIDC ID token without a session, stored Jenkins secret or form crumb solely for exchange. Verify signature, expiration, not-before when present and audience equal to the configured controller root URL before trusting claims. Reject invalid input without issuing access.
- **FR-013** Normalize verified claims as follows. Show how repository names appear for each registered provider beside the rule's Repository field.

| Condition | GitHub Actions | GitLab CI |
|---|---|---|
| Repository | repository, including owner | project_path, including all groups |
| Branch | base_ref when supplied, otherwise branch ref stripped of refs/heads/ | ref only for branch ref_type |
| Environment | environment | environment |
| Event | event_name | pipeline_source, mapping merge_request_event to pull_request |
| Workflow | path in workflow_ref | path in ci_config_ref_uri |

- **FR-014** Evaluate named rules in owner-defined order across registered providers. Require Repository. Match every nonempty condition against the entire normalized value using exact text or glob patterns. First eligible match wins. Return 403 with `no matching rule` if none qualifies.
- **FR-015** Require an explicit literal pull_request event for pull or merge request runs, including target-context pull requests. Neither an omitted event nor a wildcard qualifies, even when the target branch matches.
- **FR-016** Default to full account scope. Optional Limit to may only narrow folders (including subfolders) and rights. Reject any excess. Set rule lifetimes from 15 minutes through the administrator maximum (15 minutes to 24 hours, initially 12 hours). Default to one hour capped by that maximum.
- **FR-017** Allow repeated exchanges of a still-valid identity after fresh verification and rule evaluation. Return credential, absolute expiry, account and matched rule. Reuse one current credential with at least ten minutes left only for equivalent account, issuer, subject, repository, branch, event, environment, workflow, run, rule, effective grants and lifetime. Concurrent equivalent requests share the same result. Preserve issued credentials across restarts until expiry or withdrawal.
- **FR-018** Keep ordinary credential checks free of controller, folder and user configuration file reads or writes. Support 4,000 automation calls per minute without per-call user configuration updates.

#### Diagnostics and adoption

- **FR-019** Retain the latest 200 attempts per identifiable account with time, provider, result, matched rule or each mismatch, and relevant original and normalized claim values. Explain failures before matching separately. Label unverified information. Exclude reusable secrets and unrelated sensitive claims from displays, records and logs.
- **FR-020** Let readers test a supplied ID token with full exchange verification and preview matching against saved or draft rules without issuing credentials or saving changes. Allow historical claim replay for comparison, clearly distinguishing it from live verification.
- **FR-021** Attribute builds and changes to account ID and, for exchanges, provider, repository, branch when applicable, workflow and run ID. Preserve existing build runtime authorization and human authentication and permissions.
- **FR-022** Count exchanges by provider and result, enabled accounts and authentications by token type. Emit a Jenkins authentication event on each success. Log failed exchange reasons at FINE and management changes at INFO with actor, action and time. Record these changes in account audit history separately from exchange attempts.
- **FR-023** Support Jenkins Configuration as Code for controller providers and per-folder accounts with equivalent validation. Under Manage Jenkins » Service Accounts » Import from user, let administrators choose a user and folder, review proposed eligible rights there and confirm creation without copying credentials or modifying the source.

### Key Entities *(include if feature involves data)*

- **Service account** — folder-owned automation identity with lifecycle state, creator, grants, credentials and rules.
- **Grant** — target folder and delegated permissions. A rule may narrow the resulting scope.
- **Provider and trust rule** — registered source of verified pipeline identity and an ordered account policy matching its claims.
- **Credential** — named static secret or temporary access tied to a rule and originating run, with expiry and usage information.
- **Activity record** — exchange decision, management change or attributed action linked to an account.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** In acceptance trials, folder owners complete creation, shared-folder delegation, rotation and shutdown with zero administrator tickets after provider setup.
- **SC-002** All authorized operations succeed and all out-of-scope operations fail across the supported channels. Zero request-validation runs receive deployment access from a main-only rule.
- **SC-003** With provider keys ready, exchange latency at the 95th percentile is below 150 ms. All 256 eligible exchanges for one account complete within one minute.
- **SC-004** A seven-hour release completes with one 12-hour credential despite a restart at hour three. Every tested withdrawal blocks the next affected operation.
- **SC-005** In a guided trial, folder readers correctly explain a branch mismatch and identify a matching correction without administrator help. Every sampled pipeline build and change can be traced to its originating run.

## Assumptions

- Use “Service account” and show last used (or Never). Defer sparklines and Bitbucket. Import offers no option to disable the old user. Jenkins does not issue platform identities.
- Folder support, a configured root URL and trusted provider connectivity are prerequisites for the corresponding flows. Administrators registering issuers treat equal repository paths as trusted mirrors across those issuers and must review namespace ownership before registration.
- To honor least privilege, target-folder checks replace the PRD's owner-folder-only check. Descendant grants exclude rights the delegating owner lacks there. Re-enabling requires fresh credentials. Rule edits invalidate earlier exchanges for that rule. Lowering the maximum caps subsequent issues and invalidates outstanding exchanges exceeding the new lifetime.
- To preserve attribution and rule limits, PRD FR-18's one-current-token policy applies per equivalent identity and authorization context within an account. Replacement alone leaves prior credentials usable until expiry or withdrawal.
- To keep folder read access from conferring pipeline access, PRD FR-23's exact token copy is replaced by a safe claim snapshot and replay. Only a separately supplied live identity can establish current validity.
- Rule names are unique per account. Matching is case-sensitive, with * matching zero or more characters and ? one character, including separators. Treat GitHub pull_request_target as pull_request for eligibility and matching.
