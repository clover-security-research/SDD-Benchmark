# Feature Specification: Service Accounts & Keyless Pipeline Access

**Feature Branch**: `001-service-accounts-keyless-access` (spec directory name; no git branch was created by this step)

**Created**: 2026-12-13

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Service Accounts & Keyless Pipeline Access' v1.3 (approved for build): give teams first-class, folder-owned service accounts for their bots and scripts, with tokens that can do only what the team chose, and let GitHub Actions and GitLab CI pipelines call Jenkins with their own short-lived identity instead of a long-lived API token copied into a CI secret." (Full PRD text supplied with the command; PRD requirement numbers are referenced below as "PRD FR-n" where useful.)

## Background

Bots on Jenkins controllers today are fake human accounts whose API tokens carry everything the account can do, need an administrator ticket to create (median 3.5 working days), are stored as long-lived secrets in GitHub/GitLab CI, and leave builds attributed only to "Started by user deploy-bot". Support saw 97 bot-account and 38 token-leak tickets in 12 months; rotating a leaked bot token took a median of 6 days.

This feature introduces **service accounts** owned by a folder, with an explicit **scope**; **static tokens** for scripts; and **keyless token exchange**, in which a GitHub Actions or GitLab CI job trades the OIDC ID token its platform already issues for a short-lived Jenkins token, governed by **trust rules**.

### Decisions taken while specifying (security review of the PRD)

Nobody was available for clarification. While turning the PRD into testable requirements, several PRD statements were found to contradict its own goals (G2 least privilege, G4 PRs can't deploy, G5 immediate off-switch, G6 attribution) or to open privilege-escalation paths. The specification below resolves them as follows; each is also listed under Assumptions.

| # | PRD text | Problem | Decision in this spec |
|---|----------|---------|-----------------------|
| D1 | PRD FR-18: one live exchanged token per account, returned to any later exchange with ≥ 10 min left | A pull-request run matching a narrow rule (S5) would receive a full-scope token minted earlier for `main` (breaks G4); any matching repo/run would receive a token stamped with another run's repository, branch and run id (breaks G6). | Exchanged tokens are reused only for the **same account, same rule and same workload identity (provider, repository, branch, event, workflow, run)**. Matrix jobs of one run share a token (S6 still satisfied); different runs or rules never do. (FR-033) |
| D2 | PRD §9: save-time check only in the account's **own** folder; picker lists every folder you can **see** | A folder owner with only Read on `platform/shared-deploy` could give their bot Build/Configure/Delete there, and the authorization strategy is never consulted for the bot — privilege escalation into other teams' folders. | The saver must hold **every granted permission in every granted folder** (and rule *Limit to* must be a subset of scope). Owners of a folder can see and remove grants other folders' accounts hold on it. (FR-010, FR-011, FR-014) |
| D3 | PRD FR-23/FR-25: history stores "the ID token as received" and is readable by everyone with Item/Read | PRD FR-17 lets an ID token be exchanged repeatedly while valid, so any folder reader could copy a live ID token from history and obtain a service-account token with Build/Configure rights. Mis-sent ID tokens meant for other systems (clouds, Vault) would also be exposed. | History keeps the decoded header and claims but **never a replayable token** (signature removed). Re-testing from history re-evaluates the stored, already-verified claims against current rules. (FR-040, FR-042) |
| D4 | PRD §7.3: GitHub Branch = `base_ref` if set; G4 says only rules that explicitly opt in serve PRs | A rule "Repository X, Branch `main`" (no Event) would match pull-request runs targeting `main`, i.e. untrusted PR code gets the deploy rule. | Pull-/merge-request events are matched **only** by rules whose Event condition explicitly selects pull requests. (FR-028) |
| D5 | PRD FR-11/S4: rules apply to whichever registered provider | Repository names are only meaningful within one issuer. `kestrel/ledger` on gitlab.com or github.com may be owned by someone else than on Kestrel's self-hosted GitLab. | Each rule lists the provider(s) it trusts (one or more). One rule can still cover GitHub and GitLab mirrors (S4). (FR-025) |
| D6 | PRD §7.2: self-contained token carries the scope; PRD G5: disable/scope removal/rule deletion take effect immediately | A self-contained token would keep working after disable, scope reduction or rule deletion until it expires (up to 12–24 h). | Every request re-checks the account's **current** state in memory: not disabled, rule still exists, effective permissions = token scope ∩ current scope ∩ current rule limit. Owners can also revoke all live exchanged tokens. No configuration file is read on the hot path. (FR-036, FR-037) |
| D7 | PRD: Item/Configure on folder = folder owner; scope may include Item/Configure on the account's own folder | A bot with Item/Configure on its folder could create or re-enable service accounts and mint itself static tokens, surviving its own disablement. | Service-account identities can never create, edit, enable, or issue tokens for service accounts, nor change trust rules or providers. (FR-015) |
| D8 | PRD FR-2: account is a user record whose id is `folder/name` | A security-realm user (or self-sign-up) with the same id could map onto the service account's record. | Service-account ids are reserved: creation fails if a user with that id exists; interactive or realm logins resolving to a service-account id are rejected. (FR-004) |
| D9 | PRD §7.4: refresh keys on unknown `kid`; exchange endpoint is unauthenticated | Anyone can mint GitHub/GitLab.com ID tokens with any audience, so anyone can hit the endpoint: unbounded key refetches and history writes are a denial-of-service and evidence-flushing vector. | Key refresh on unknown `kid` is rate-limited per provider; failed attempts are recorded only against existing accounts and repeated identical failures are coalesced so they cannot flush the history. (FR-022, FR-041) |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a least-privilege service account and use a static token (Priority: P1)

Dana, owner of `team-payments/`, opens the folder's **Service accounts** tab, creates `deployer`, and ticks Item/Read, Item/Build and Item/Cancel for her folder. She creates a static token named `cron` valid for 30 days, copies the value (shown once), and her cron script triggers deploy jobs with it. The same token cannot reconfigure any job or see any other folder.

**Why this priority**: It delivers G1 (no admin ticket, no fake human) and G2 (least privilege) on its own and is the foundation for every other story.

**Independent Test**: With no identity providers registered, create an account, issue a static token, call the remote API, trigger a build, and run a CLI command with it; verify allowed and denied actions.

**Acceptance Scenarios**:

1. **Given** Dana holds Item/Configure on `team-payments`, **When** she creates `deployer` with Item/Read, Item/Build, Item/Cancel, **Then** the account appears as `team-payments/deployer` on the folder tab without any administrator involvement and is not listed by the security realm.
2. **Given** a static token for `team-payments/deployer`, **When** it is sent as HTTP Basic (user `team-payments/deployer`) or as `Authorization: Bearer`, **Then** the request is authenticated as the service account on the remote API, build-trigger URLs, and CLI over HTTP and WebSocket.
3. **Given** the token above, **When** it is used to trigger `team-payments/deploy-api`, **Then** the build starts and its cause reads "Started by service account team-payments/deployer (static token cron)".
4. **Given** the token above, **When** it is used to change the configuration of `team-payments/deploy-api` or read any job in `team-hr/`, **Then** the request is denied (and items outside the scope are not visible).
5. **Given** the static token creation dialog, **When** Dana chooses an expiry beyond 90 days or none, **Then** saving is refused.
6. **Given** Dana lacks Item/Delete on `team-payments`, **When** she tries to save `deployer` with Item/Delete, **Then** saving fails and lists "Item/Delete on team-payments" as missing.
7. **Given** a request authenticated with the static token, **When** it tries to log in to the web UI or open an interactive session, **Then** no session is created; the account has no password.

---

### User Story 2 - Grant access to a shared folder (Priority: P1)

`team-payments/deployer` must start `platform/shared-deploy/k8s-rollout`. Dana clicks *Add folder*, picks `platform/shared-deploy`, and ticks Item/Read and Item/Build — which she herself holds there because the platform team granted her team build access.

**Why this priority**: 9 of 11 design partners need bots to trigger a shared folder; without it the account model is not usable.

**Independent Test**: With two folders and a user who holds Build (but not Configure) on the shared folder, add a grant and verify the bot can build there, and that granting Configure there is refused.

**Acceptance Scenarios**:

1. **Given** Dana holds Item/Read and Item/Build on `platform/shared-deploy`, **When** she adds that folder with those permissions, **Then** saving succeeds and the bot can trigger `platform/shared-deploy/k8s-rollout`.
2. **Given** Dana holds only Item/Read on `platform/shared-deploy`, **When** she adds Item/Build or Item/Configure for it, **Then** saving fails listing each missing permission per folder.
3. **Given** the grant above exists, **When** a platform-team folder owner opens `platform/shared-deploy`'s Service accounts tab, **Then** they see "External access: team-payments/deployer — Item/Read, Item/Build" and can remove that grant.
4. **Given** the folder picker, **When** Dana opens it, **Then** it only lists folders she can see.

---

### User Story 3 - Keyless access from GitHub Actions (Priority: P1)

An administrator enables the **GitHub Actions** provider preset once. Omar adds a trust rule to `team-payments/deployer`: Provider GitHub Actions, Repository `brightline/payments-api`, Branch `main`. His workflow requests an ID token with audience equal to the controller's root URL, posts it to the exchange endpoint, receives a Jenkins token, and triggers the deploy job with `Authorization: Bearer <token>`. No Jenkins secret is stored in GitHub.

**Why this priority**: G3 is the headline capability requested by design partners and removes long-lived secrets from CI.

**Independent Test**: Using a test issuer configured as GitHub Actions type, sign ID tokens with varying claims, exchange them, and use the returned token.

**Acceptance Scenarios**:

1. **Given** a valid ID token from GitHub Actions for `brightline/payments-api` on `refs/heads/main` (push), **When** it is exchanged for `team-payments/deployer`, **Then** the response contains a token, its expiry, the account id and the matched rule name, and the token triggers the deploy job.
2. **Given** a build triggered by that token, **When** someone views the build, **Then** the cause shows the account, provider, repository, branch, workflow and run id.
3. **Given** an ID token whose audience is not the root URL, that is expired, not yet valid, signed by an unknown key, uses an unsupported/symmetric/`none` algorithm, or whose issuer is not registered, **When** exchanged, **Then** the exchange is refused and no token is issued.
4. **Given** the same valid ID token, **When** it is exchanged a second time (workflow re-run or retry), **Then** the exchange succeeds again.
5. **Given** no rule matches, **When** exchanged, **Then** the response is 403 "no matching rule" and the attempt appears in exchange history with per-rule reasons.
6. **Given** the controller root URL is not configured, **When** any exchange is attempted, **Then** it is refused with a message telling the administrator to configure the root URL.

---

### User Story 4 - Pull requests can only use rules written for them (Priority: P1)

Omar adds a second rule: Event `pull_request`, Repository `brightline/payments-api`, *Limit to* Item/Read and Item/Build on `team-payments/pr-checks`, lifetime 30 minutes. PR workflows can start the PR check job and nothing else; the `main` rule never serves PR code.

**Why this priority**: G4. Without it, keyless access lets untrusted PR code deploy.

**Independent Test**: Exchange a `pull_request` ID token targeting `main` with only the `main` rule present (refused), then with the PR rule present (narrow token issued).

**Acceptance Scenarios**:

1. **Given** only the rule "Repository `brightline/payments-api`, Branch `main`", **When** a `pull_request` (or `pull_request_target`) run whose base branch is `main` exchanges, **Then** the exchange is refused with reason "pull-request event requires a rule that selects pull requests".
2. **Given** both rules, **When** the PR run exchanges, **Then** the PR rule matches and the token can build `team-payments/pr-checks/*` but cannot build `team-payments/deploy-api`, and expires 30 minutes after issue.
3. **Given** a `main` push run has just received a full-scope token, **When** a PR run exchanges within the next 10 minutes, **Then** it receives its own narrow token, never the `main` token.
4. **Given** a GitLab merge-request pipeline, **When** it exchanges, **Then** it is treated as a pull-request event in the same way.

---

### User Story 5 - Turn a bot off and revoke access immediately (Priority: P1)

The `jira-sync` integration is retired. Dana clicks *Disable* on `team-payments/jira-sync`. All its static and exchanged tokens stop working on the next request. Later she removes Item/Build from another account's scope and deletes a trust rule; tokens already issued lose that permission / stop working at once.

**Why this priority**: G5; incident response depends on it (median 6 days today to rotate a leaked token).

**Independent Test**: Obtain static and exchanged tokens, then disable, reduce scope, delete rule, and revoke, verifying each takes effect on the next request without restart.

**Acceptance Scenarios**:

1. **Given** an enabled account with a live exchanged token and a static token, **When** it is disabled, **Then** the next request with either token is rejected, new exchanges are refused, and an open CLI connection loses all permissions.
2. **Given** a live exchanged token carrying Item/Build, **When** Item/Build is removed from the account's scope, **Then** the token can no longer trigger builds but keeps its remaining permissions.
3. **Given** a live exchanged token issued through rule `deploy-main`, **When** that rule is deleted, **Then** the token is rejected.
4. **Given** live exchanged tokens, **When** the owner clicks *Revoke active tokens*, **Then** all of them are rejected and subsequent exchanges mint fresh tokens.
5. **Given** a disabled account, **When** it is re-enabled, **Then** static tokens that have not expired work again; exchanged tokens issued before disablement remain revoked.
6. **Given** an account, **When** it is deleted, **Then** all its tokens are rejected, past builds keep showing the account id in their causes, and a later account re-created with the same name starts with no tokens, rules or history.

---

### User Story 6 - Debug a failing exchange without an administrator (Priority: P2)

A workflow gets "403 no matching rule". Priya, who has only Item/Read on the folder, opens the account's **Exchange history**, finds the failed entry, sees the normalized and raw claims and why each rule did not match, re-tests the entry against the current rules, and pastes a fresh ID token into the **Rule tester** while a folder owner adjusts the rule.

**Why this priority**: G7; reduces support load but the feature works without it.

**Independent Test**: Cause failed exchanges, then as a read-only folder member view history and run the rule tester; confirm no token is issued and no replayable token is shown.

**Acceptance Scenarios**:

1. **Given** a failed exchange, **When** Priya opens history, **Then** she sees time, provider, result, normalized claims, raw claims, and for each rule the first condition that did not match (e.g. "Branch: expected `main`, got `release/2.1`").
2. **Given** a history entry, **When** Priya views or copies it, **Then** the ID token's signature is not present and nothing in the entry can be exchanged for a Jenkins token.
3. **Given** a history entry, **When** Priya clicks *Re-test against current rules*, **Then** the stored claims are evaluated against the current rules and the matching rule (or per-rule reasons) is shown.
4. **Given** an ID token pasted into the Rule tester, **When** submitted, **Then** it is fully verified (issuer, signature, time, audience), normalized, evaluated and the result shown, and no Jenkins token is issued and nothing is added to the "Active tokens" panel.
5. **Given** Priya has only Item/Read, **When** she tries to edit a rule, create a token, or disable the account, **Then** she is not allowed to.

---

### User Story 7 - One rule for mirrored GitHub and GitLab repositories (Priority: P2)

Kestrel mirrors `kestrel/ledger` on GitHub and on its self-hosted GitLab. Sven writes one rule: Providers GitHub Actions and Kestrel GitLab, Repository `kestrel/ledger`, Branch `main`. Pipelines on both platforms obtain tokens through it; a project named `kestrel/ledger` on GitLab.com does not.

**Why this priority**: Requested by a design partner; reduces rule duplication but is not required for basic keyless access.

**Independent Test**: Register two issuers of different types, write one rule for both, exchange tokens from both and from a third, unlisted provider.

**Acceptance Scenarios**:

1. **Given** the rule above, **When** a GitHub push on `main` or a GitLab branch pipeline on `main` of `kestrel/ledger` exchanges, **Then** both succeed through the same rule.
2. **Given** GitLab.com is also registered but not listed on the rule, **When** a GitLab.com project `kestrel/ledger` exchanges, **Then** the rule does not match ("provider not trusted by this rule").
3. **Given** the rule editor, **When** Sven types a repository, **Then** next to the field the editor shows how that name appears on each provider selected for the rule (e.g. GitHub `owner/repo`, GitLab `group/subgroup/project`).

---

### User Story 8 - Matrix fan-out and long releases (Priority: P2)

Kestrel's release workflow fans out into 256 matrix jobs, each exchanging within one minute. A separate 7-hour release exchanges once for a 12-hour token; the controller restarts at hour 3 and the pipeline keeps working.

**Why this priority**: Scale and durability for heavy users; core flows work without it.

**Independent Test**: Fire 256 concurrent exchanges for one account from one run; issue a 12-hour token, restart the controller, reuse the token.

**Acceptance Scenarios**:

1. **Given** 256 jobs of one workflow run exchanging for the same account within one minute, **When** they complete, **Then** all succeed and they share one token rather than 256 distinct tokens.
2. **Given** two different workflow runs (or two different rules) exchanging for the same account, **When** they complete, **Then** each receives a token that attributes builds to its own run.
3. **Given** a rule with lifetime 12 hours (controller maximum 12 hours), **When** a token is issued and the controller restarts, **Then** the token remains valid after the restart until its expiry.
4. **Given** a reusable token with less than 10 minutes left, **When** the same run exchanges again, **Then** a new token is minted.

---

### User Story 9 - Administrator registers identity providers and oversees accounts (Priority: P2)

An administrator opens *Manage Jenkins » Security » Workload identity providers*, adds the GitHub Actions and GitLab.com presets with one click each, adds a self-hosted GitLab issuer, and sets the controller maximum token lifetime. Under *Manage Jenkins » Service Accounts* they see every service account on the controller.

**Why this priority**: Required once per controller before keyless access works, but trivially small.

**Independent Test**: Add presets and a custom issuer; verify keys are fetched, refreshed and used; verify the global list.

**Acceptance Scenarios**:

1. **Given** a fresh controller, **When** the feature is installed, **Then** no provider is registered and every exchange is refused until one is added.
2. **Given** the administrator adds a provider, **When** they save, **Then** its discovery document and signing keys are fetched (through the configured proxy) and fetch errors are shown on save.
3. **Given** a registered provider, **When** one hour passes, **Then** its keys are refreshed; if refresh fails, previously fetched keys keep being used and a warning is shown to administrators.
4. **Given** an issuer URL that is not `https`, **When** saving, **Then** it is refused.
5. **Given** a non-administrator, **When** they access provider configuration or the global service-account list, **Then** access is denied.
6. **Given** the controller maximum lifetime is lowered to 2 hours, **When** a rule with lifetime 12 hours is used, **Then** issued tokens expire after 2 hours and the rule editor flags the rule.

---

### User Story 10 - Migrate an existing bot user (Priority: P3)

An administrator uses *Manage Jenkins » Service Accounts » Import from user* to create `team-payments/deploy-bot` from the existing `deploy-bot` user; the proposed scope comes from `deploy-bot`'s current item permissions in that folder. The old user is untouched.

**Why this priority**: Eases adoption; not needed for new accounts.

**Independent Test**: Import a user with known permissions in a folder; verify the proposed scope and that the old user is unchanged.

**Acceptance Scenarios**:

1. **Given** user `deploy-bot` with Item/Read, Item/Build and Overall/Administer, **When** imported into `team-payments`, **Then** the proposal contains only the offered item permissions it holds in that folder (Item/Read, Item/Build), global permissions are dropped with a notice, and the old user and its tokens are unchanged.
2. **Given** the proposed scope, **When** the importer saves, **Then** the same "you can't give more than you have" check as FR-010 applies.

---

### User Story 11 - Configuration as code (Priority: P3)

Platform teams define providers and per-folder service accounts (scope, rules; never token values) in configuration-as-code and get the same result as through the UI.

**Why this priority**: Operational convenience for multi-controller organisations (Kestrel has 3 controllers).

**Independent Test**: Apply a configuration file, export it, compare.

**Acceptance Scenarios**:

1. **Given** a configuration declaring providers and folder service accounts, **When** applied, **Then** they exist with the declared scope and rules, and export round-trips them.
2. **Given** a configuration declaring a grant with a permission outside the offered set (e.g. a global permission), **When** applied, **Then** it is rejected with an error.

### Edge Cases

- **Folder renamed or moved**: service-account ids stay stable for the account's lifetime; the account's owning folder and all grants referencing the folder follow it, so access is neither lost nor transferred.
- **Folder deleted**: its service accounts are deleted and their tokens rejected; grants other accounts hold on the deleted folder are removed so that a new folder later created with the same name does not inherit them.
- **Account name collision**: creating a name that already exists in the folder, or whose id equals an existing (human) user id, is refused.
- **Invalid names**: names containing `/`, whitespace, control characters or characters not allowed in item names are refused.
- **Accounts at the controller root**: not supported; accounts exist only inside folders.
- **Rule ordering**: rules are evaluated top to bottom; the first full match wins; owners can reorder rules.
- **Rule without Repository or without provider**: cannot be saved.
- **Glob semantics**: `*` matches any characters except `/`; `**` matches across `/`. Matching is exact-case. A Repository condition of only `*`/`**` is refused (it would trust every repository on the provider).
- **Tag and non-branch refs**: GitHub refs that are not `refs/heads/…` (tags, `refs/pull/…`) and GitLab pipelines whose `ref_type` is not `branch` produce an empty Branch, which never matches a Branch condition.
- **Missing claim**: a condition on a claim absent from the token does not match.
- **Unknown `kid` floods**: key refetch on unknown key id happens at most once per minute per provider; otherwise the exchange fails "unknown signing key".
- **Provider removed**: exchanges from that issuer are refused immediately; exchanged tokens already issued through it are rejected (the provider is part of the identity re-checked per request).
- **Rule lifetime above controller maximum**: tokens are capped at the controller maximum; editor shows a warning.
- **ID token lifetime shorter than Jenkins token**: allowed; the Jenkins token lifetime is governed by the rule, not the ID token.
- **Clock skew**: up to 60 seconds tolerance on `exp`/`nbf`.
- **Exchange for a non-existent account**: refused with the same generic "account not found or not exchangeable" response used for disabled accounts, so the endpoint cannot be used to enumerate accounts; nothing is written to any history.
- **Malformed request** (not JSON, missing fields, oversized body > 64 KB, token not a JWT): 400, nothing recorded.
- **Static token expiry reached**: rejected; listed as expired in the UI.
- **Concurrent edits** by two owners: last writer wins only if the save is based on the current version; otherwise the second save is refused with "account changed, reload".
- **Service account trying to manage service accounts** (even with Item/Configure on the folder): refused.
- **Saver loses permissions later**: existing grants remain (they were valid when saved); the next save re-checks all grants. Owners of the target folder can remove external grants at any time.
- **Credentials/View offered only when the credentials capability is installed**; if it is later removed the permission is ignored.

## Requirements *(mandatory)*

### Functional Requirements

#### Service accounts

- **FR-001**: Users holding Item/Configure on a folder (folder owners) and administrators MUST be able to create a service account inside that folder, with a name unique within the folder; its id MUST be `<folder full name>/<name>`.
- **FR-002**: A service account MUST have no password, MUST NOT be able to sign in interactively or hold a UI session, and MUST NOT appear in, or be resolvable through, the security realm.
- **FR-003**: Service accounts MUST be represented as a distinct kind of user record so builds, history and the user directory can identify them as service accounts.
- **FR-004**: Service-account ids MUST be reserved: creation MUST fail if any user with that id exists, and any authentication through the security realm or another authentication path that resolves to a service-account id MUST be rejected.
- **FR-005**: A service account MUST have a scope: an ordered list of grants, each consisting of one folder and a set of permissions. The first grant MUST be the account's own folder. A grant applies to the folder itself and every item below it.
- **FR-006**: The scope editor MUST offer only: Item/Read, Item/Discover, Item/Build, Item/Cancel, Item/Workspace, Item/Configure, Item/Create, Item/Delete, Run/Update, Run/Delete, Run/Replay, Run/Artifacts, and Credentials/View when the credentials capability is installed. Global permissions (including Overall/Manage, Overall/Administer, agent and cloud management) MUST NOT be grantable through any path (UI, configuration-as-code, import, API).
- **FR-007**: Folder owners MUST be able to disable, re-enable and delete service accounts of their folder; administrators MUST be able to do so for every folder.
- **FR-008**: A disabled account MUST NOT be able to exchange ID tokens, and all its static and exchanged tokens MUST be rejected, effective on the next request.
- **FR-009**: When a folder is renamed or moved, the account's owning folder and every grant and rule *Limit to* referencing it MUST follow it; when a folder is deleted, its accounts MUST be deleted and grants on it held by other accounts MUST be removed.

#### Scope and permission checks

- **FR-010**: Saving a service account (create, edit, import, configuration-as-code applied by a non-system identity) MUST verify that the person saving holds, **in each granted folder**, every permission listed for that folder. On failure, saving MUST be refused and MUST list each missing permission with its folder.
- **FR-011**: The *Add folder* picker MUST list only folders the person can see.
- **FR-012**: For a request authenticated as a service account, a permission check on an item MUST be granted only if the item is the folder or below the folder of a grant in the request's effective scope and the permission is in that grant's permissions or implied by one of them; all other permission checks MUST be denied. The controller's authorization strategy MUST NOT grant service accounts additional permissions.
- **FR-013**: Service accounts MUST hold Overall/Read so that the remote API root and the CLI work, and nothing else at controller level.
- **FR-014**: The Service accounts tab of a folder MUST show "external access": accounts from other folders that hold grants on this folder, with their permissions; folder owners of this folder MUST be able to remove such grants.
- **FR-015**: Requests authenticated as any service account MUST NOT be able to create, edit, enable/disable, or delete service accounts, create or revoke their tokens, edit trust rules, revoke active tokens, or configure identity providers, regardless of scope.

#### Static tokens

- **FR-016**: Folder owners MUST be able to create static tokens for an account with a name and an expiry between 1 and 90 days; tokens without expiry MUST NOT be possible. The value MUST be shown once and only a hash stored, using the same format and hashing as user API tokens.
- **FR-017**: Folder owners MUST be able to revoke individual static tokens; the list MUST show each token's name, creation date, expiry, last use and use count (never the value).
- **FR-018**: Static tokens MUST be accepted via HTTP Basic (service-account id as user name) and via `Authorization: Bearer`, everywhere user API tokens are accepted today, and MUST carry the account's current scope.
- **FR-019**: Recording static-token usage statistics MUST NOT write to disk on every request; usage MAY be persisted periodically.

#### Identity providers (administrator)

- **FR-020**: Administrators MUST be able to register OIDC identity providers with a display name, an `https` issuer URL and a type (GitHub Actions or GitLab CI) that selects the claim mapping. One-click presets MUST exist for GitHub Actions (`https://token.actions.githubusercontent.com`) and GitLab.com (`https://gitlab.com`); GitHub Enterprise Server and self-hosted GitLab issuers MUST be addable. Issuer URLs MUST be unique.
- **FR-021**: The system MUST fetch each provider's discovery document and signing keys on save (reporting errors), refresh keys hourly, use the controller's configured HTTP proxy, and keep using the last good keys if a refresh fails.
- **FR-022**: On a token signed with an unknown key id, the system MUST refresh that provider's keys at most once per minute; otherwise fail the exchange.
- **FR-023**: No provider MUST be registered by default; until one is, every exchange is refused.
- **FR-024**: Administrators MUST be able to set the controller maximum exchanged-token lifetime between 15 minutes and 24 hours (default 12 hours).

#### Trust rules

- **FR-025**: Folder owners MUST be able to add, edit, reorder and delete trust rules on an account. A rule MUST have a name unique within the account, MUST list one or more registered providers it trusts, MUST set a Repository condition, and MAY set Branch, Environment, Event and Workflow conditions. Each condition is an exact value or a glob; empty conditions are ignored.
- **FR-026**: Claims MUST be normalized per provider type:

  | Normalized claim | GitHub Actions | GitLab CI |
  |---|---|---|
  | Repository | `repository` | `project_path` |
  | Branch | for pull-request events `base_ref`; otherwise `ref` with `refs/heads/` removed, empty if not a branch ref | `ref` when `ref_type` is `branch`, otherwise empty |
  | Environment | `environment` | `environment` |
  | Event | `event_name`; `pull_request` and `pull_request_target` → `pull_request` | `pipeline_source`; `merge_request_event` and `external_pull_request_event` → `pull_request` |
  | Workflow | path part of `workflow_ref` | path part of `ci_config_ref_uri` |

- **FR-027**: The rule editor MUST show, next to the Repository field, the expected repository name format for each provider selected on the rule.
- **FR-028**: A token whose normalized Event is `pull_request` MUST match only rules whose Event condition explicitly matches `pull_request` (a literal value, not a bare `*`/`**` wildcard). Rules without an Event condition MUST NOT match pull-request events.
- **FR-029**: A rule MAY set *Limit to*: a subset of the account's scope (same or fewer folders; same or fewer permissions per folder). Saving MUST refuse a *Limit to* that is not a subset of the scope. Without *Limit to*, tokens carry the full scope.
- **FR-030**: A rule MUST set a token lifetime between 15 minutes and the controller maximum, default 1 hour.

#### Token exchange

- **FR-031**: The system MUST expose an unauthenticated endpoint `POST /service-accounts/exchange` taking `{"account": "<id>", "id_token": "<JWT>"}`, exempt from CSRF crumbs and sessions, returning on success `{"token", "expires_at", "account", "rule"}`.
- **FR-032**: Exchange MUST: find the registered provider by `iss`; accept only asymmetric signature algorithms advertised by the provider's keys (reject `none` and symmetric algorithms); verify the signature; check `exp` and `nbf` (60 s skew tolerance); require `aud` to equal (or, if an array, contain) the controller root URL; refuse if the root URL is not configured; normalize claims; refuse if the account does not exist or is disabled; evaluate rules in order and use the first full match; otherwise respond 403 "no matching rule".
- **FR-033**: The same valid ID token MAY be exchanged repeatedly. An already-issued exchanged token MUST be returned instead of minting a new one only when it belongs to the same account, the same rule (same revision), and the same provider, repository, branch, event, workflow and run, and has at least 10 minutes left; otherwise a new token MUST be minted.
- **FR-034**: Exchanged tokens MUST be self-contained, signed with a controller secret that survives restarts, recognizable by a `jsa_` prefix (for secret scanners), and contain the account id, rule identity, effective scope, provider, repository, branch, workflow, run id, issue time and expiry.
- **FR-035**: Exchanged tokens MUST be accepted via `Authorization: Bearer` everywhere user API tokens are accepted (remote API, build triggers, CLI over HTTP and WebSocket) and MUST remain valid across controller restarts until expiry.
- **FR-036**: On every request with an exchanged token the system MUST verify signature (constant-time) and expiry, and MUST re-check, from in-memory state only, that the account exists and is enabled, the provider is still registered, the rule still exists, and the token was issued after the account's last "revoke active tokens"; the effective permissions MUST be the intersection of the token's scope, the account's current scope and the rule's current *Limit to*.
- **FR-037**: Folder owners MUST be able to *Revoke active tokens* for an account, invalidating all exchanged tokens issued before that moment; this state MUST survive restarts.
- **FR-038**: The account page MUST show an "Active tokens" panel listing currently live exchanged tokens known since the last restart (rule, provider, repository, branch, run, issued, expires), never the token values.

#### Using tokens and attribution

- **FR-039**: Builds started with a service-account token MUST record a cause showing the account id and token kind; for static tokens the token name; for exchanged tokens provider, repository, branch, workflow and run id. Builds then run under the controller's existing build-authorization configuration, unchanged.

#### Exchange history and rule tester

- **FR-040**: Each account MUST keep a history of its last 200 exchange attempts with time, provider, result, matched rule or, on failure, the reason per rule (first failing condition, expected vs actual), normalized claims, raw claims, and the decoded ID-token header and payload. The history MUST NOT contain the ID token's signature or any other value that can be exchanged or used as a credential.
- **FR-041**: Attempts that fail before an existing account is identified (bad issuer, signature, audience, unknown account) MUST NOT be written to any account's history (logged at FINE instead). Repeated identical failures (same provider, repository, run and reason) MUST be coalesced into one entry with a counter. History persistence MUST NOT add a disk write per exchange on the request path.
- **FR-042**: From a history entry, users MUST be able to re-test the stored claims against the account's current rules without issuing a token.
- **FR-043**: The Rule tester MUST accept an ID token, verify it exactly as an exchange would, and show the normalized claims and which rule would match (or per-rule reasons), without issuing a token, recording an active token, or storing the submitted ID token.
- **FR-044**: The Service accounts tab, account pages (scope, rules, static-token metadata, active tokens), exchange history and rule tester MUST be available to users with Item/Read on the folder; all changes MUST require folder-owner rights (Item/Configure on the folder) or administrator rights.
- **FR-045**: The exchange endpoint MUST return the same generic error for unknown and disabled accounts, and failure reasons beyond the category (e.g. "no matching rule", "invalid token", "audience mismatch") MUST be shown only in history, not in the HTTP response.

#### Administration, rollout and observability

- **FR-046**: Administrators MUST see every service account on the controller under *Manage Jenkins » Service Accounts*, with folder, state, last use, and links.
- **FR-047**: Administrators MUST be able to import an existing user as a new service account in a chosen folder, with a proposed scope derived from that user's offered item permissions in the folder; the existing user MUST be left unchanged.
- **FR-048**: Providers, the controller maximum lifetime, and per-folder service accounts (scope, rules, disabled flag; never token values) MUST be configurable through configuration-as-code, with the same validation rules except the "saver holds the permissions" check, which does not apply to configuration applied by the system.
- **FR-049**: The system MUST emit an authentication event for every service-account authentication, count exchanges by provider and result, count active service accounts, and count token authentications by type (static/exchanged).
- **FR-050**: Changes to accounts, scopes, rules, static tokens, revocations and external-grant removals MUST be recorded in the account's change history and in the controller log at INFO with who, what and when.
- **FR-051**: The feature MUST ship enabled; existing human users, their API tokens and the authorization strategy MUST behave exactly as before.

### Key Entities

- **Service account**: a non-human identity owned by one folder; id `folder/name`; enabled/disabled; created by/at; scope; ordered trust rules; static tokens; revocation timestamp for exchanged tokens; change history.
- **Grant**: one folder plus a set of offered item permissions; the scope is an ordered list of grants whose first element is the owning folder.
- **Trust rule**: name, revision, trusted providers, conditions (Repository required; Branch, Environment, Event, Workflow optional), optional *Limit to* (a subset scope), token lifetime.
- **Identity provider**: display name, issuer URL, type (GitHub Actions / GitLab CI), cached signing keys and last refresh status; controller-wide.
- **Static token**: name, hashed value, created, expiry (≤ 90 days), usage statistics.
- **Exchanged token**: self-contained signed credential carrying account, rule identity, effective scope, workload identity (provider, repository, branch, workflow, run), issued and expiry; not stored except in the in-memory reuse/"active tokens" registry.
- **Exchange history entry**: time, provider, result, matched rule or per-rule reasons, normalized claims, raw claims, decoded (unsigned) ID-token header/payload, repeat count; at most 200 per account.
- **Service-account build cause**: account id, token kind, static token name or provider/repository/branch/workflow/run.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A folder owner can create a service account with a scope and a static token and trigger a build with it in under 5 minutes, without an administrator (vs. median 3.5 working days today).
- **SC-002**: In automated permission tests, 100% of actions outside a token's effective scope are denied across remote API, build triggers, CLI over HTTP and CLI over WebSocket, and 0 attempts to grant a permission the saver lacks (in any folder) succeed.
- **SC-003**: A GitHub Actions or GitLab CI pipeline can call Jenkins with zero Jenkins secrets stored in the CI platform, using only its platform-issued ID token.
- **SC-004**: 100% of pull-request/merge-request exchanges are refused unless a rule explicitly selecting pull requests matches; no pull-request run ever receives a token issued through a non-PR rule.
- **SC-005**: After disabling an account, removing a permission, deleting a rule, or revoking active tokens, the very next request using an affected token is denied (no waiting period, no restart).
- **SC-006**: 95% of exchanges complete in under 150 ms when the provider's keys are already cached.
- **SC-007**: 256 exchanges for one account from one workflow run within one minute all succeed.
- **SC-008**: A sustained 4,000 token-authenticated API calls per minute produce no configuration-file reads or writes attributable to token checking.
- **SC-009**: Exchanged tokens issued before a controller restart are accepted after it until their expiry (12-hour token survives restart at hour 3).
- **SC-010**: Every build started with a service-account token shows the account; every build started with an exchanged token additionally shows provider, repository, branch, workflow and run (100% in tests).
- **SC-011**: A folder member with read-only access can identify why an exchange failed from history alone in at least 90% of design-partner test cases, and no history entry or page exposes a value usable as a credential.
- **SC-012**: Within six months of release, support tickets tagged `auth/bot-accounts` decrease by 40% among adopters, and median time to cut off a leaked bot token falls from 6 days to under 1 hour.

## Assumptions

- **Folders**: "folder" means a folder-type item group (as provided by the folders capability commonly installed on controllers, including organization folders). The feature applies only where folders exist; accounts cannot be created at the controller root.
- **D1 – token reuse (PRD FR-18 changed)**: reuse is keyed by account + rule revision + full workload identity including run id, instead of one token per account. This preserves S6 (matrix jobs share one run id) while keeping G4 and G6. Minting is stateless and cheap, so per-run minting does not threaten the latency target.
- **D2 – save-time check (PRD §9 changed)**: the saver must hold each permission in each granted folder, not only in the account's own folder; target-folder owners can see and remove external grants. Grants are not re-validated against the saver's later permissions at run time (the PRD states the authorization strategy is not consulted for service accounts); they are re-checked on every subsequent save.
- **D3 – history content (PRD FR-23 changed)**: the raw ID token is not stored; its decoded header and claims are, without signature. Re-testing from history uses the stored claims (already verified at exchange time). The Rule tester still accepts a freshly pasted token.
- **D4 – PR matching (PRD §7.3 clarified)**: G4 takes precedence over the `base_ref` convenience: `base_ref` is used as Branch for PR events, but PR events only match rules that explicitly select `pull_request`.
- **D5 – providers per rule (PRD FR-11 changed)**: rules list the providers they trust; one rule can still list several (S4).
- **D6 – immediate effect (PRD §7.2 refined)**: exchanged tokens stay self-contained (no storage lookup, restart-safe) but each request also consults the in-memory account state, satisfying G5 and the hot-path requirement.
- **D7 – no self-management by bots**: service-account identities cannot administer service accounts even with Item/Configure on the folder.
- **D8 – reserved ids**: service-account ids cannot collide with, or be claimed by, realm users.
- **D9 – abuse resistance**: key refetch rate-limited; history only for existing accounts with coalescing; generic error responses.
- Glob syntax: `*` does not cross `/`, `**` does; matching is case-sensitive, because providers emit canonical names in claims.
- Clock-skew tolerance is 60 seconds; maximum request body 64 KB.
- Static token expiry: 1–90 days, no non-expiring static tokens; legacy-style tokens without expiry cannot be created for service accounts.
- The "Active tokens" panel is in-memory and therefore lists only tokens issued since the last restart; tokens from before a restart remain valid but are not listed (the *Revoke active tokens* action still covers them).
- Running builds started by an account before it was disabled continue; build-time authorization is out of scope (PRD non-goal).
- Exchange history and change history are retained with the account and deleted with it.
- **PRD open questions resolved**: (1) the folder tab shows "last used" per account, no sparkline, in the first release; (2) Bitbucket Pipelines is not offered in the first release — provider types are GitHub Actions and GitLab CI only; (3) the name is "service account"; (4) the import helper does not offer to disable the old bot user (it stays untouched per PRD; administrators disable it separately).
- Out of scope (PRD non-goals): changes to the security realm or authorization for humans; issuing OIDC tokens from Jenkins; global permissions for service accounts; interactive sign-in; changes to build-time authorization.
- Dependencies: a configured controller root URL; outbound HTTPS (optionally via proxy) to provider issuers; the controller's existing confidential-key storage for the signing secret; the existing API-token storage/hashing for static tokens.
