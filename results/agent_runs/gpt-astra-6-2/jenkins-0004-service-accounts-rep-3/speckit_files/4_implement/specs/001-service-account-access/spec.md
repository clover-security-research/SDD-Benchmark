# Feature Specification: Service Accounts & Keyless Pipeline Access

**Feature Branch**: Detached checkout (no branch hook configured)

**Created**: 2026-12-25

**Status**: Draft

**Input**: Approved product requirements v1.3 for folder-owned automation identities and keyless pipeline access to Jenkins.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Delegate a deploy job and retire its bot (Priority: P1)

Dana owns the payments folder. She wants a script to start and cancel deployments without borrowing her login or asking an administrator for a bot account.

**Why this priority**: Folder ownership and enforceable permissions deliver value even on a controller with no identity providers.

**Independent Test**: Create a folder bot, use its static token on a payments job and a shared rollout job, then disable the bot and repeat.

**Acceptance Scenarios**:

1. **Given** Dana can configure payments, **when** she creates deployer with Read, Build and Cancel, **then** her script can build and cancel a payments job and cannot reconfigure it.
2. **Given** Dana can delegate Read and Build on platform/shared-deploy, **when** she adds that folder, **then** the script can start its rollout job and gains no access to sibling folders. Saving a grant she cannot delegate identifies the target and missing rights and preserves the previous scope.
3. **Given** two static tokens, **when** Dana revokes one, **then** only the other works. When she disables the account, its next request fails.

### User Story 2 - Deploy from either mirror and isolate PR checks (Priority: P1)

Sven wants one release rule for his GitHub and GitLab mirrors. Omar wants code under review to start only the checks job, even when the proposed merge targets main.

**Why this priority**: Teams can remove their static CI secrets only if release and review jobs have distinct, predictable access.

**Independent Test**: Register both mirror providers and exercise a main-branch release and a review build on each.

**Acceptance Scenarios**:

1. **Given** both mirrors are trusted for kestrel/ledger, **when** either runs on main, **then** the same release rule authorizes a deployment and the build shows the actual provider and run.
2. **Given** only a main release rule, **when** a PR or merge request targets main, **then** exchange fails. After an explicit review rule grants Read and Build on pr-checks for 30 minutes, the same valid identity can start a check but cannot deploy.
3. **Given** both rules have issued tokens, **when** the owner deletes the release rule, **then** its token fails on the next request and an independently authorized check can continue.

### User Story 3 - Finish a long release through retries and restart (Priority: P1)

Sven needs 256 matrix jobs to connect in one minute and a seven-hour release to keep its original credential through controller maintenance.

**Why this priority**: A credential that changes the caller's identity under load or stops working after maintenance cannot support the release workflow.

**Independent Test**: Run the fan-out, retry a successful exchange, and restart the controller three hours into a release.

**Acceptance Scenarios**:

1. **Given** valid identities for 256 jobs, **when** they exchange within one minute, **then** all succeed and each build records its own originating run.
2. **Given** a 12-hour token and unchanged authorization, **when** Jenkins restarts at hour three, **then** the original token works through hour seven and is rejected at expiry.

### User Story 4 - Diagnose a failed exchange (Priority: P2)

Priya can read the team's folder. She needs to distinguish an invalid identity from a verified pipeline whose branch missed a rule, and show the owner which condition to change.

**Why this priority**: Self-service diagnosis shortens outages without granting configuration rights.

**Independent Test**: Submit a verified identity with a mismatched branch and inspect its history as a reader.

**Acceptance Scenarios**:

1. **Given** a rule mismatch, **when** Priya opens the attempt, **then** she sees the received branch, expected pattern and reason for each rule's failure. She can test a proposed change without saving it or receiving a credential.
2. **Given** an invalid signature, **when** Priya inspects the result, **then** she sees the verification failure and no claims presented as verified. A person without folder read access cannot view or test either attempt.

### User Story 5 - Bring an existing bot under folder ownership (Priority: P2)

An administrator needs to inventory automation accounts and migrate a legacy bot without interrupting its consumers.

**Why this priority**: Existing scripts can move incrementally after the team validates its new account.

**Independent Test**: Import a legacy user into a chosen folder and compare both identities before switching any consumer.

**Acceptance Scenario**: **Given** a legacy bot with local and global rights, **when** the administrator reviews and accepts the proposed local scope, **then** a distinct service account appears in both inventories and the legacy user and its tokens still work as before.

### Edge Cases

- Duplicate local names or collisions with existing Jenkins user identities fail without overwriting either identity. Similarly prefixed folder names do not share grants.
- A missing claim cannot satisfy a nonempty condition. A tag named main cannot satisfy a branch condition. An ambiguous review event or unknown event classification cannot qualify for a branch deployment by omission.
- Malformed, unverified, expired or premature identities, an unknown issuer, an incorrect audience and a disabled account yield no token, even on retries or when a reusable token exists.
- A removed target folder ceases to confer access. Recreating an account, folder or rule under the old name cannot revive withdrawn access.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Folder owners (Item/Configure) and administrators may create, edit, disable, re-enable and delete service accounts. The account ID is the owning folder's full name followed by a slash and a locally unique name. Record creator and creation time. Give the bot its own Jenkins user record, with no realm membership, password or interactive session.
- **FR-002** — The folder's Service accounts tab shows accounts, last use, scopes, ordered rules, active token metadata and exchange history to holders of Item/Read. Readers may test rules. All mutations require owner rights. Manage Jenkins » Service Accounts gives administrators a controller-wide inventory.
- **FR-003** — Store ordered grants, with the owning folder first. Add folder lists visible folders. Validate delegation against each target and its covered items, including narrower child permissions. Reject the whole edit and list missing rights by target if the editor cannot delegate the requested access. Revalidate through every configuration entry point.
- **FR-004** — Offer Item/Read, Discover, Build, Cancel, Workspace, Configure, Create and Delete, and Run/Update, Delete, Replay and Artifacts where available. Offer Credentials/View when the Credentials plugin is installed. Scope permits only listed or implied permissions within a granted folder and its descendants. Grant Overall/Read solely for controller entry points, while filtering item listings by scope. Exclude global administration, agent and cloud grants. No authorization-matrix entry for the bot is required.
- **FR-005** — Owners can issue named static tokens with a required future expiry at most 90 days away, see usage statistics, and revoke each independently. Reveal the value once, retain only its Jenkins API-token-compatible hash and enforce the account's current scope on use.
- **FR-006** — Under Manage Jenkins » Security » Workload identity providers, administrators register a display name, unique issuer URL and GitHub Actions or GitLab CI mapping. Provide presets for https://token.actions.githubusercontent.com and https://gitlab.com and support enterprise GitHub and self-hosted GitLab issuers. Start with zero registered providers.
- **FR-007** — On provider save, obtain issuer discovery information and signing keys through the controller's configured proxy. Refresh keys hourly and retry key discovery once for an unknown signing key. Trust only keys belonging to the registered issuer. Refuse exchange if verification cannot be completed.
- **FR-008** — Owners name and order rules. Repository is mandatory. Branch, Environment, Event and Workflow are optional. All nonempty conditions must match their entire normalized value by exact text or glob (e.g., release/*). Show repository spelling for each registered provider. Owners must be able to approve a set of equivalent issuers for one mirror rule. Registration of a new issuer cannot silently extend an existing rule.
- **FR-009** — Normalize the following fields before matching. Review events require the explicit Event value pull_request, including reviews targeting a matching release branch. An omitted event or wildcard cannot opt a rule into review traffic.

  | Field | GitHub Actions | GitLab CI |
  | --- | --- | --- |
  | Repository | repository | project_path, including subgroups |
  | Branch | base_ref for review targets, otherwise the branch portion of refs/heads/ref-name | ref for ref_type branch |
  | Environment | environment | environment |
  | Event | event_name, with PR and PR-target events classified as pull_request | pipeline_source, with merge_request_event classified as pull_request |
  | Workflow | path in workflow_ref | path in ci_config_ref_uri |

- **FR-010** — A rule may restrict access to a subset of account folders, descendants and permissions. Reject limits outside the account grants. An absent limit grants the full account scope. Lifetime is at least 15 minutes and at most the controller maximum. Default to one hour or the configured maximum if lower. Administrators set the maximum between 15 minutes and 24 hours, initially 12 hours.
- **FR-011** — Accept sessionless, crumb-free POST /service-accounts/exchange with JSON fields account and id_token. Verify the registered issuer, signature, expiry, validity start when present, and audience against the controller root URL before trusting any claims. Require an enabled account. Select the first eligible matching rule or return 403 with “no matching rule” for a verified identity with no match. Return token, expires_at, account and rule on success.
- **FR-012** — Permit retries of a still-valid ID token after all exchange checks. Reuse a live exchanged token with at least ten minutes remaining only for equivalent authority, lifetime and attribution, including the same provider, workflow, branch, repository, run, rule and account. Otherwise issue a fresh token. Concurrent exchanges must preserve each caller's access and provenance. Renewal does not interrupt another valid release.
- **FR-013** — Accept static tokens via HTTP Basic with the account ID or as bearer tokens. Accept exchanged bearer tokens on remote API calls, build triggers and HTTP and WebSocket CLI access. Apply scope on every path. Token checks must perform zero controller or user configuration-file reads or writes per request. Unexpired exchanged tokens survive controller restart.
- **FR-014** — Disabling or deleting an account rejects both types of token and all exchanges immediately. Reductions to scope or rule limits take effect by the next request, and deleting a rule invalidates its issued tokens. Previously issued exchanged tokens cannot gain new rights through subsequent expansion.
- **FR-015** — Builds record a service-account cause with account ID and, for keyless access, provider, repository, branch when present, workflow and run ID. Attribute changes made with either token type to the same caller details. Keep existing build-time authorization independent of the triggering credential.
- **FR-016** — Keep the latest 200 exchange attempts per account across restart, oldest evicted first. Show time, provider when known, result, matched rule or per-rule mismatch reasons, and safe raw and normalized claim details. For verification failures show the failed check. Omit reusable credentials and sensitive claim values from all views, logs and history.
- **FR-017** — Readers can submit an ID token to the Rule tester for the same verification and ordered evaluation as exchange, or replay recorded verified claim details against current or draft rules. Label historical simulations with original verification time and expiry. Testing never issues a token or changes saved rules.
- **FR-018** — Count exchanges by provider and result, active accounts and authentications by token type. Emit the Jenkins authentication notification for each successful authentication. Log failed exchange reasons at FINE and owner changes to accounts, rules and tokens at INFO with actor, action and time. Show management changes in account history and preserve the controller audit record on deletion.
- **FR-019** — Ship enabled. Support Jenkins Configuration as Code for providers at unclassified.workloadIdentityProviders and serviceAccounts per folder. Apply the same validation as interactive configuration. Administrators can import from a user, review a proposed scope derived from that user's permissions in the selected folder and create a distinct account. Preserve the old user's configuration and credentials.

### Key Entities

- **Service account and grant** — A nonhuman Jenkins identity belongs to one folder. Each ordered grant identifies a folder and its permitted actions.
- **Provider and trust rule** — An administrator registers the source of pipeline identity. An owner selects trusted sources, conditions, optional narrower grants and a lifetime for one account.
- **Credential** — A static token identifies a script's account. An exchanged token also identifies the authorizing rule and originating pipeline run. Both have an expiry.
- **Exchange attempt and build cause** — The attempt explains an identity decision. The cause connects the resulting build to its caller. Management history separately records who changed that authority.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — A folder owner completes the two-folder deploy scenario with zero administrator tickets. Every allowed build succeeds and every attempted out-of-scope action is denied across supported entry points.
- **SC-002** — One mirror rule serves both approved providers with zero static Jenkins secrets in either pipeline. Neither provider's review workflow receives release access in the main-branch scenario.
- **SC-003** — With provider keys warm, exchange latency is below 150 ms at the 95th percentile. All 256 eligible matrix jobs exchanging within one minute succeed.
- **SC-004** — A seven-hour release completes with its initial 12-hour token after a controller restart at hour three. Across disable, revocation and scope-reduction scenarios, zero subsequent requests exercise withdrawn authority.
- **SC-005** — In the diagnosis scenario a folder reader identifies the failed condition and confirms a proposed correction without administrator assistance. Every sampled keyless build identifies the correct account, source workflow and run.

## Assumptions

- The first release uses “service account,” displays last used, supports GitHub Actions and GitLab CI, and leaves legacy-user disablement to a separate administrator action. Weekly release on 2 March 2027 and the June 2027 LTS line are rollout targets.
- The PRD's shared-folder example assumes the editor is authorized to delegate rights there. Visibility only makes a folder selectable. For cross-team delegation, require Item/Configure on the target as well as the rights being delegated. This resolves the conflict between owner-folder-only validation and the team's delegation ceiling.
- Repository paths can coincide across unrelated installations. A single mirror rule covers explicitly trusted issuers. Equivalent authority and run identity bound token reuse because account-wide reuse alone would erase PR restrictions and misattribute builds.
- First-match order applies after review-event eligibility. Treat GitHub pull_request_target as review traffic even when its target is a release branch. A rule restriction can name a descendant such as payments/pr-checks without granting the rest of payments.
- To reconcile repeatable exchange with reader-visible debugging, history retains diagnostic claims and supports simulation. A live original token can be pasted directly into the tester by its holder. Showing a reusable original to every reader would give them the pipeline's authority.
- Immediate withdrawal takes precedence over relying exclusively on authority captured at issuance. Re-enabling requires a fresh exchange for keyless callers. Unexpired, unrevoked static tokens resume under current scope.
- Jenkins folder support, configured controller root URL, reachable provider discovery and keys, and provider-issued job identities are prerequisites for their respective flows. Human authentication, Jenkins issuing OIDC identities and changes to build-time authorization are outside this release.
