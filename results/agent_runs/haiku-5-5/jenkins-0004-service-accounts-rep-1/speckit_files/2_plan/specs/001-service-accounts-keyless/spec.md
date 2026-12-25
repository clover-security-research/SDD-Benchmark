# Feature Specification: Service Accounts & Keyless Pipeline Access

**Feature Branch**: `001-service-accounts-keyless` (directory name only; no git branch was created)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) — Service Accounts & Keyless Pipeline Access (v1.3)"

## Overview

Teams today run their automation (deploy bots, CI pipelines, scheduled scripts, chat integrations) under fake human "user" accounts. Each account's API token can do everything that account can do on the controller, and the token is copied into GitHub Actions or GitLab CI secrets where it lives for years. This feature introduces **service accounts**: non-human identities owned by a folder, with a scope that the owning team chooses, and a way for GitHub Actions and GitLab CI pipelines to obtain a short-lived Jenkins token using the identity token their CI platform already issues to every job. The result is no long-lived Jenkins secret in CI, least-privilege automation tokens, self-service creation and offboarding, and an audit trail that says which account, repository, branch and run performed an action.

## Clarifications

### Session 2026-12-24

No interactive clarification was possible. The open questions in the PRD (§13) and the ambiguities found while writing this specification were resolved as recorded in the Assumptions section, under "Decisions taken without clarification".

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a deploy bot with a folder-scoped static token (Priority: P1)

A folder owner creates a service account inside their folder, chooses the item permissions it holds in that folder, and creates a static token for a script or tool. The token can start the folder's jobs and nothing else, and no Jenkins administrator is involved.

**Why this priority**: This is the core of the feature (goal G1, G2). Without a self-service, least-privilege account and token, no other story delivers value. It also replaces the most common support ticket type (bot account requests).

**Independent Test**: As a folder owner with Item/Configure on `team-payments/`, create the account `deployer` with Item/Read, Item/Build and Item/Cancel, create a static token, and use it to start a job in `team-payments/` and to attempt a job in an unrelated folder and a global settings page. The first succeeds; the others are refused.

**Acceptance Scenarios**:

1. **Given** a folder owner of `team-payments/`, **When** they create a service account named `deployer` with Item/Read, Item/Build and Item/Cancel, **Then** the account is listed as `team-payments/deployer` and no security-realm user or administrator action is needed.
2. **Given** the account `team-payments/deployer` with a static token, **When** a script calls the Jenkins API for a job in `team-payments/` using the token as Bearer credential or as HTTP Basic user name with the token, **Then** the call succeeds only for the permissions in the scope.
3. **Given** the same token, **When** it is used to reconfigure a job in `team-payments/` or to open a global administration page, **Then** the request is refused, because the scope does not include those permissions.
4. **Given** a folder owner creating a static token, **When** they set an expiry, **Then** the expiry can be at most 90 days after creation, and the token value is displayed exactly once.
5. **Given** a static token has been created, **When** it is later revoked, **Then** requests using it are refused from that moment on.

---

### User Story 2 - Keyless access from GitHub Actions or GitLab CI (Priority: P1)

A DevEx engineer adds a trust rule to a service account (for example, repository `brightline/payments-api`, branch `main`). A GitHub Actions or GitLab CI job requests its platform-issued identity token, presents it to Jenkins together with the service account name, and receives a short-lived Jenkins token it uses to start the deploy job. No Jenkins secret is stored in CI.

**Why this priority**: This is the second core goal (G3) and the main reason design partners asked for the feature. It eliminates the long-lived secret in CI.

**Independent Test**: With a GitHub provider registered and a rule for `brightline/payments-api` on `main`, run a workflow on `main` that exchanges its identity token and starts a job in the account's scope. Confirm the job starts, and that the same workflow run on another branch receives a refusal.

**Acceptance Scenarios**:

1. **Given** a registered GitHub Actions identity provider and an account with a rule for repository `brightline/payments-api` on branch `main`, **When** a workflow on `main` presents a valid identity token for that account, **Then** Jenkins returns a short-lived token, the expiry time, the account name and the name of the matched rule.
2. **Given** the same account, **When** a workflow on branch `feature/x` presents a valid identity token, **Then** Jenkins refuses with a "no matching rule" response.
3. **Given** a rule written once for repository `kestrel/ledger` on branch `main`, **When** pipelines on both GitHub and a self-hosted GitLab instance for that repository present valid identity tokens, **Then** both receive tokens through the same rule, and the rule editor shows how the repository is written on each registered provider.
4. **Given** an identity token whose issuer has no registered provider, or whose signature, expiry, not-before time or audience does not validate, **When** it is presented, **Then** the exchange is refused and the refusal reason is recorded in the exchange history.
5. **Given** a GitHub workflow that re-runs a failed step, or a GitLab job that retries after a network error, **When** the same identity token is presented again while it is still valid, **Then** the exchange succeeds again.
6. **Given** a matrix workflow of 256 jobs for the same account, **When** all 256 jobs exchange within one minute, **Then** all 256 succeed, and Jenkins does not mint a new token for each of them.

---

### User Story 3 - Turn a bot off immediately (Priority: P1)

A folder owner disables a service account, or deletes it, or removes a permission from its scope, or deletes a trust rule. The change takes effect at once for every token that account or rule issued, without any Jenkins administrator involvement.

**Why this priority**: Offboarding and containing a leaked credential are the reasons the token-leak support tickets exist (median 6 days to rotate today). This is goal G5.

**Independent Test**: Create an account with a static token and an exchanged token; disable the account and confirm both tokens are refused on their next use; re-enable it and confirm the static token works again (exchanged tokens must be obtained anew). Separately, remove a permission from the scope and confirm a previously allowed action is refused.

**Acceptance Scenarios**:

1. **Given** an active account with a valid static token and a live exchanged token, **When** a folder owner disables the account, **Then** both tokens are refused on their next use and no exchange is possible.
2. **Given** a disabled account, **When** a folder owner re-enables it, **Then** its static tokens work again, and an exchange is accepted again only if the identity token matches a rule.
3. **Given** a service account with a live exchanged token issued through a rule, **When** the rule is deleted, **Then** requests with that token are refused from that moment on.
4. **Given** a live token, **When** the permission it relied on is removed from the account's scope, **Then** requests that need that permission are refused from that moment on.
5. **Given** a service account, **When** a folder owner deletes it, **Then** all of its static tokens, trust rules and exchanged tokens stop working and its exchange history is removed.

---

### User Story 4 - Reach a shared folder with a least-privilege grant (Priority: P2)

A folder owner gives a service account access to a folder owned by another team (for example, a shared deploy folder used by every team), with only the item permissions needed there. The account can run the shared job and nothing else in that folder.

**Why this priority**: Nine of eleven design partners rely on a shared deploy or tools folder. Without cross-folder grants, teams would need broader accounts again.

**Independent Test**: Create `team-payments/deployer`, add a grant for `platform/shared-deploy` with Item/Read and Item/Build, and confirm it can start a job in that folder but cannot configure it or touch folders not in the scope.

**Acceptance Scenarios**:

1. **Given** a folder owner editing an account's scope, **When** they open the folder picker, **Then** it lists every folder they are allowed to see, including folders owned by other teams.
2. **Given** an account with a grant on `platform/shared-deploy` for Item/Read and Item/Build, **When** it starts `platform/shared-deploy/k8s-rollout`, **Then** the build starts; **When** it tries to configure that job, **Then** the request is refused.
3. **Given** a folder owner who does not hold a permission in the target folder, **When** they try to save an account whose scope includes that permission, **Then** the save fails and lists the permissions they lack.
4. **Given** an account, **When** it is used, **Then** the controller's normal authorization settings for human users do not apply to it, and no matrix row is needed for it.

---

### User Story 5 - Pull-request pipelines use narrower, explicit rules (Priority: P2)

A DevEx engineer adds a second rule to the same account that applies only to pull requests (or merge requests on GitLab). The rule limits the token to running one check job and has a 30-minute lifetime. A rule written for `main` never serves a pull-request pipeline.

**Why this priority**: Stops pull-request code from deploying (goal G4) and lets teams grant narrow, short-lived access to PR checks.

**Independent Test**: With a `main` rule and a `pull_request` rule on the same account, present a pull-request identity token whose target branch is `main`. Confirm it matches only the pull-request rule, receives only the limited scope, and has a 30-minute expiry. Confirm it cannot start the deploy job.

**Acceptance Scenarios**:

1. **Given** rules for `main` (no event condition) and for `pull_request` on the same account, **When** a pull-request pipeline targeting `main` presents its token, **Then** only the pull-request rule can match.
2. **Given** a rule that sets "Limit to" a subset of the account's scope, **When** a token is issued through it, **Then** the token carries only that subset, even if the account has more.
3. **Given** a rule with a lifetime of 30 minutes, **When** a token is issued through it, **Then** the token expires 30 minutes after issue, and the response reports that expiry time.
4. **Given** a rule that sets no event condition, **When** a pull-request or merge-request pipeline presents its token, **Then** the rule does not match.

---

### User Story 6 - Debug a failing exchange without an administrator (Priority: P2)

A team member who can see the folder finds out why a pipeline received "no matching rule". They open the service account's exchange history, see the identity-token claims Jenkins received and the reason each rule did not match, paste the token into the rule tester, adjust the rule and re-test until it matches.

**Why this priority**: Self-service debugging (goal G7) is what design partners asked for most often after keyless access. It removes a common reason to ask an administrator.

**Independent Test**: Trigger a failing exchange, then as a folder member (Item/Read only) open the exchange history, find the failed entry, reproduce the match in the rule tester with the copied token, change the rule, and confirm the rule tester reports a match without issuing a token.

**Acceptance Scenarios**:

1. **Given** a failed exchange, **When** a folder member opens the account's exchange history, **Then** they see the time, provider, result, each rule's reason for not matching, the normalized claims, the raw claims and the identity token as received.
2. **Given** an identity token, **When** a folder member pastes it into the rule tester, **Then** the tester shows which rule would match, or why none would, and no token is issued and no exchange history is added as a successful exchange.
3. **Given** a rule that was edited after a failure, **When** the member re-runs the stored token in the rule tester, **Then** the tester reflects the edited rule.
4. **Given** a folder member (Item/Read only), **When** they open the Service accounts tab, **Then** they can view accounts, scopes, rules and history, but every create, edit, disable, delete and token action is absent or refused.

---

### User Story 7 - Long release pipelines survive a controller restart (Priority: P2)

A release pipeline that runs for seven hours exchanges its identity token once at the start for a token with a 12-hour lifetime. The controller is restarted in the middle of the run, and the pipeline keeps working with the same token.

**Why this priority**: Long pipelines are common among large design partners, and a restart that breaks them is a serious regression. It is also what makes the keyless flow usable at scale.

**Independent Test**: Set the controller maximum lifetime to 12 hours, exchange a token with a 12-hour rule, restart the controller, and confirm the token is still accepted for the remaining lifetime.

**Acceptance Scenarios**:

1. **Given** a rule with a 12-hour lifetime and a controller maximum of 12 hours, **When** a token is issued, **Then** it is valid for 12 hours.
2. **Given** a live exchanged token, **When** the controller restarts, **Then** the token is accepted after restart without re-exchange, until its expiry or until the account, rule or permission changes as described in User Story 3.
3. **Given** a rule lifetime, **When** a folder owner tries to set it below 15 minutes or above the controller maximum, **Then** the save is refused with the allowed range.

---

### User Story 8 - Attribute every action to its service account (Priority: P2)

A Jenkins user looking at a build started by a service account sees which account started it and, for keyless access, which provider, repository, branch, workflow and run started it.

**Why this priority**: Goal G6. Today a build says only "Started by user deploy-bot", and teams cannot tell which workflow or branch caused it.

**Independent Test**: Start a build with an exchanged token from a GitHub workflow on `main` and a build with a static token. Confirm the first build shows account, provider, repository, branch, workflow and run, and the second shows only the account.

**Acceptance Scenarios**:

1. **Given** a build started with an exchanged token, **When** it is viewed, **Then** it shows the account, provider, repository, branch, workflow and run id from the identity token.
2. **Given** a build started with a static token, **When** it is viewed, **Then** it shows the service account only.
3. **Given** a change made to a service account, a rule or a token, **When** it is made, **Then** the account's history and the controller log record who made the change, what changed and when.

---

### User Story 9 - Administer identity providers and migrate existing bots (Priority: P3)

A Jenkins administrator registers identity providers (GitHub Actions and GitLab.com presets, or self-hosted GitLab and GitHub Enterprise Server issuers) and sets the controller-wide maximum token lifetime. A folder owner can also turn an existing bot user into a service account in a chosen folder, with a suggested scope, without changing the old user.

**Why this priority**: Needed to enable the feature and to migrate existing bots, but the feature can be used with a single provider preset and new accounts before migration exists.

**Independent Test**: As an administrator, add the GitHub Actions preset and confirm it is listed and its keys are loaded; set the controller maximum to 12 hours; as a folder owner, import an existing bot user and confirm a service account is created with a suggested scope while the old user is unchanged.

**Acceptance Scenarios**:

1. **Given** an administrator on the identity provider page, **When** they choose the GitHub Actions or GitLab.com preset, **Then** the provider is registered with the correct issuer address and can be used at once.
2. **Given** a self-hosted GitLab or GitHub Enterprise Server address, **When** the administrator adds it with a display name and type, **Then** it is registered only if its identity configuration can be fetched.
3. **Given** an existing bot user with permissions in a folder, **When** a folder owner imports it into that folder, **Then** a service account is created with a scope proposed from the user's current permissions there, and the old user is unchanged.
4. **Given** a controller maximum lifetime, **When** an administrator sets it outside 15 minutes to 24 hours, **Then** the change is refused.

### Edge Cases

- A pipeline on GitHub presents an identity token issued for a different audience (not the controller's address): the exchange is refused and the refusal names the audience mismatch.
- The identity provider's signing keys are rotated: a token signed with a new key is accepted after the keys are refreshed, once, without an administrator action.
- A token is signed with an unknown key identifier and the keys cannot be fetched (network or proxy failure): the exchange is refused with a retryable response; it does not succeed on stale or guessed keys.
- Two different rules on the same account both match a token: the first rule in the account's order is used, and the matched rule is recorded.
- A workflow exchanges with rule A, then a different workflow with rule B for the same account is in flight: each receives a token with its own rule's scope; one workflow's token is never returned for the other's rule.
- An account with a live exchanged token is exchanged again by a request that matches the same rule within 10 minutes of the token's expiry: a new token is issued and becomes the current one.
- A folder owner loses Item/Configure on the folder after creating accounts there: existing accounts keep working, and the owner can no longer edit them.
- A folder is renamed or moved: accounts keep their scope, but their identifiers change; this is not supported in this release and is refused for folders that contain service accounts.
- A folder containing service accounts is deleted: its accounts are deleted with it, and their tokens stop working.
- A token that is expired, malformed, or altered is refused, and the refusal does not reveal whether the account exists beyond what the caller could learn from the account's identifier.
- A static token is used with the account name in the wrong case, or with an account that is not a service account (a human user): the request is refused.
- The controller's HTTP proxy is unreachable during an hourly key refresh: the last successfully fetched keys stay in use and the failure is logged.
- A matrix of 256 jobs exchanges at the same instant: no more than one new token per account and rule is minted for each short window, and all calls receive a valid token.

## Requirements *(mandatory)*

### Functional Requirements

**Service accounts**

- **FR-001**: A folder owner MUST be able to create a service account inside a folder. Its identifier MUST be the folder's full name followed by `/` and the account name (for example `team-payments/deployer`). Account names MUST be unique within a folder.
- **FR-002**: A service account MUST have no password, MUST NOT be able to sign in interactively, and MUST NOT be listed among the security realm's human users.
- **FR-003**: A service account MUST have a scope: an ordered list of grants, each naming a folder and a set of item permissions. The first grant MUST always be the account's own folder.
- **FR-004**: The scope editor MUST offer only these permissions: Item/Read, Item/Discover, Item/Build, Item/Cancel, Item/Workspace, Item/Configure, Item/Create, Item/Delete, Run/Update, Run/Delete, Run/Replay, Run/Artifacts, and Credentials/View (only when the credentials feature is installed). Global permissions MUST NOT be offered.
- **FR-005**: A folder owner MUST be able to disable and re-enable a service account, and to delete it. Disabling MUST stop all exchanges and all static and exchanged tokens of that account immediately.
- **FR-006**: A folder owner MUST be able to add grants for other folders using a folder picker that lists every folder the owner can see.
- **FR-007**: Saving a service account, or any change to its scope, MUST fail with a list of the permissions the saving user lacks in the target folder, if any. Saving MUST NOT give the account a permission the saving user does not hold.

**Static tokens**

- **FR-008**: A folder owner MUST be able to create a named static token for a service account with an expiry of at most 90 days. The token value MUST be displayed once, at creation, and never again.
- **FR-009**: Static tokens MUST be stored so that the token value cannot be recovered from the controller's stored data.
- **FR-010**: A folder owner MUST be able to see, for each static token, its name, creation time, expiry, last-used time and usage count, and MUST be able to revoke it.
- **FR-011**: Static tokens MUST be accepted in the same ways as user API tokens today: HTTP Basic authentication with the service account identifier as the user name, or a Bearer authorization header.
- **FR-012**: A static token MUST carry the account's current scope, so changes to the scope apply to it immediately.

**Identity providers**

- **FR-013**: A Jenkins administrator MUST be able to register, edit and remove identity providers. Each provider has a display name, an issuer address and a type (GitHub Actions or GitLab CI) that determines how its identity-token claims are read.
- **FR-014**: The identity provider page MUST offer one-click presets for GitHub Actions (issuer `https://token.actions.githubusercontent.com`) and GitLab.com (issuer `https://gitlab.com`), and MUST allow self-hosted GitLab and GitHub Enterprise Server issuers.
- **FR-015**: When a provider is saved, the controller MUST fetch its identity configuration and signing keys; the keys MUST be refreshed at least hourly, through the controller's configured HTTP proxy. If a refresh fails, the last successfully fetched keys MUST remain in use and the failure MUST be logged.
- **FR-016**: No provider is registered by default. Until an administrator registers one, no identity-token exchange is possible.

**Trust rules**

- **FR-017**: A folder owner MUST be able to add, edit, reorder and delete trust rules on a service account. A rule MUST name itself and set a repository.
- **FR-018**: A rule's conditions MUST be drawn from the normalized claims Repository, Branch, Environment, Event and Workflow. Each condition MUST be either an exact value or a glob pattern (for example `release/*`). A condition left empty MUST be ignored, except as stated in FR-021.
- **FR-019**: A rule MUST be written once and apply to any registered provider whose claims satisfy it. The rule editor MUST show, next to the repository field, how that repository is written on each registered provider.
- **FR-020**: Normalized claims MUST be derived as follows:
  - **GitHub Actions**: Repository from `repository`; Branch from `base_ref` when set, otherwise `ref` with any `refs/heads/` prefix removed; Environment from `environment`; Event from `event_name`; Workflow from the path of `workflow_ref`.
  - **GitLab CI**: Repository from `project_path`; Branch from `ref` when `ref_type` is `branch`; Environment from `environment`; Event from `pipeline_source`, with `merge_request_event` treated as `pull_request`; Workflow from the path of `ci_config_ref_uri`.
- **FR-021**: A rule with no Event condition MUST NOT match a pull-request or merge-request run. To match such runs, the rule MUST name the event `pull_request` explicitly.
- **FR-022**: A rule MAY set "Limit to": a subset of the account's scope (fewer permissions and fewer folders). A token issued through the rule MUST carry only that subset. Without "Limit to", a token carries the account's full scope. A "Limit to" subset MUST NOT contain any permission or folder the account's scope lacks.
- **FR-023**: A rule MUST set a token lifetime between 15 minutes and the controller maximum. The default is 1 hour.

**Token exchange**

- **FR-024**: The controller MUST offer an exchange endpoint that accepts an account identifier and an identity token, and returns a short-lived token. The endpoint MUST NOT require a logged-in session or a request crumb.
- **FR-025**: On exchange, the controller MUST identify the provider from the token's issuer, verify the token's signature with that provider's keys, check its expiry, not-before time, and that its audience equals the controller's root URL. If the root URL is not configured, every exchange MUST be refused with a message saying so.
- **FR-026**: The controller MUST evaluate the account's rules in order and use the first rule whose conditions all match. If none match, the response MUST be `403` with the reason `no matching rule`.
- **FR-027**: The same identity token MUST be accepted for exchange any number of times while it is valid.
- **FR-028**: For each account and rule, the controller MUST keep one current exchanged token. If that token has at least 10 minutes of life left, the exchange MUST return it; otherwise the controller MUST issue a new token and make it current. The current token MUST be per account and rule, so that a token with one rule's scope is never returned for a different rule.
- **FR-029**: A successful exchange MUST return the token, its expiry time (ISO 8601, UTC), the account identifier and the matched rule name.
- **FR-030**: An exchange for a disabled account MUST be refused.
- **FR-031**: Exchanged tokens MUST remain valid across a controller restart until their expiry, unless revoked by a change described in FR-034 to FR-036.

**Using tokens**

- **FR-032**: Exchanged and static tokens MUST be accepted everywhere that user API tokens are accepted today: remote API calls, build triggers, and the command-line interface over HTTP and WebSocket.
- **FR-033**: Every request made with a service-account token MUST see and do only what the token's scope allows. The controller's authorization settings for human users MUST NOT be consulted for these requests. Overall/Read MUST be granted so that the API root and the command-line interface work.
- **FR-034**: Deleting a rule MUST make tokens issued through that rule refused from that moment on.
- **FR-035**: Removing a permission or folder from an account's scope MUST take effect immediately for all of its tokens, including exchanged tokens issued before the change.
- **FR-036**: Disabling or deleting an account MUST take effect immediately for all of its tokens.
- **FR-037**: Checking a token on an API call MUST NOT write to any stored user or account record. Reading the stored record is permitted only where the check cannot be made otherwise, and the check MUST NOT slow ordinary API calls by a measurable amount.

**Attribution and audit**

- **FR-038**: A build started with a service-account token MUST record the account identifier. For an exchanged token it MUST also record the provider, repository, branch, workflow and run id from the identity token that produced it.
- **FR-039**: Changes made by a folder owner to accounts, scopes, rules, providers' registration and static tokens MUST be recorded with who made the change, what changed and when, in the account's history and in the controller log.
- **FR-040**: The controller MUST count exchanges by provider and result, count active service accounts, and count authentications by type (static or exchanged). A failed exchange MUST be logged with its reason.

**Exchange history and rule tester**

- **FR-041**: Each service account MUST keep an exchange history of its last 200 exchange attempts. Each entry MUST record the time, provider (if known), result, matched rule or, on failure, the reason each rule did not match, the normalized claims, the raw claims, and the identity token as received.
- **FR-042**: The rule tester MUST accept an identity token, verify it as in FR-025, and show which rule would match or why none would. It MUST NOT issue a token, and it MUST NOT add a successful exchange to the history.
- **FR-043**: The Service accounts tab for a folder, the account pages, the exchange history and the rule tester MUST be available to every user who can read the folder. Creating, editing, disabling, deleting accounts, rules and static tokens MUST require folder-owner rights. Jenkins administrators MUST be able to see all service accounts and manage them in every folder.
- **FR-044**: A folder's Service accounts tab MUST show, for each account, its scope, its rules, whether it is disabled, its last-used time and its active exchanged tokens.

**Limits and configuration**

- **FR-045**: A Jenkins administrator MUST be able to set the controller's maximum token lifetime between 15 minutes and 24 hours. The default is 12 hours.
- **FR-046**: Jenkins administrators and folder owners MUST be able to configure identity providers and service accounts in the controller's configuration-as-code file, with the same fields as the user interface.

**Migration**

- **FR-047**: A folder owner MUST be able to create a service account in a chosen folder from an existing bot user, with a scope proposed from the user's current permissions in that folder. The existing user MUST NOT be changed or disabled by this action.

### Key Entities *(include if feature involves data)*

- **Service account**: A non-human identity with an identifier (folder full name plus name), an owning folder, a scope, an ordered list of trust rules, a disabled flag, a set of static tokens, and creation details. It is never a human user.
- **Grant**: A folder within a service account's scope and the item permissions held there. The first grant is always the owning folder.
- **Trust rule**: A named set of conditions on normalized identity-token claims (Repository, Branch, Environment, Event, Workflow), an optional "Limit to" subset of the scope, and a token lifetime.
- **Static token**: A named, hashed credential for a service account with an expiry of up to 90 days, a creation time and usage statistics.
- **Identity provider**: A registered token issuer with a display name, an issuer address, a type (GitHub Actions or GitLab CI) and its cached signing keys.
- **Exchanged token**: A short-lived credential issued in exchange for an identity token, carrying the account identifier, the effective scope, the matched rule, the provider, repository, branch, run id, issue time and expiry.
- **Exchange history entry**: A record of one exchange attempt on an account: time, provider, result, matched rule or per-rule reasons, normalized and raw claims, and the identity token as received. At most 200 entries are kept per account.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A folder owner with no Jenkins administrator rights can create a service account, grant it folder permissions and create a working static token in under 5 minutes.
- **SC-002**: In a test of 100 attempts to use a service-account token for actions outside its scope, 100% are refused.
- **SC-003**: A GitHub Actions workflow and a GitLab CI job that match the same rule each obtain a working token without any Jenkins secret stored in their CI settings.
- **SC-004**: 100% of pull-request or merge-request pipelines are refused by rules that do not name the event explicitly, in tests that include a rule written for the target branch.
- **SC-005**: After a folder owner disables an account, 100% of its tokens are refused on their next use, with no delay beyond the request itself.
- **SC-006**: A matrix of 256 jobs exchanging for the same account and rule within one minute: 100% succeed.
- **SC-007**: A token exchanged for a 12-hour lifetime remains accepted after a controller restart performed at any point in its lifetime.
- **SC-008**: 95% of failed exchanges can be diagnosed by a folder member, using only the exchange history and the rule tester, without contacting a Jenkins administrator.
- **SC-009**: 95% of exchanges complete within 150 milliseconds once identity-provider keys are cached.
- **SC-010**: Every build started by a service account shows the account on its page, and every build started by an exchanged token also shows the provider, repository, branch, workflow and run.
- **SC-011**: Median time to obtain a new automation identity falls from 3.5 working days to under 5 minutes.

## Assumptions

### Decisions taken without clarification

The PRD left several questions open, and the specification needed decisions on several points. Each decision below was taken by the author of this specification, and each should be reviewed by the engineering lead before planning.

- **Naming (PRD §13.3)**: The feature uses the term "service account", which the PRD's own sections use throughout. "Robot account" is not adopted.
- **Usage sparkline (PRD §13.1)**: The folder tab shows "last used" only in this release, as FR-044 states. A usage chart is deferred.
- **Bitbucket Pipelines (PRD §13.2)**: Not offered in this release. Only GitHub Actions and GitLab CI provider types are in scope.
- **Disable the old bot after import (PRD §13.4)**: The migration action does not disable or change the old user. Disabling it is left to the folder owner, as PRD §10 states.
- **Rule ordering**: Rules are evaluated in the order the folder owner set. The first match wins, and that rule is recorded.
- **Event-less rules do not match pull requests (resolves the conflict between FR-10's "empty conditions are ignored" and goal G4)**: A rule with no Event condition does not match pull-request or merge-request runs; the rule must name `pull_request` to match them. This is the only case where an empty condition does not simply mean "any value".
- **Exchanged-token reuse is per account and rule (refines PRD FR-18, which says per account)**: PRD FR-18 keyed reuse on the account alone. Under that rule, a pull-request token carrying a narrow "Limit to" scope could be handed to a deploy workflow on `main`. Reuse is therefore keyed on account and rule. Consequence: a token minted for an earlier run is reused by later runs of the same rule, so for reused tokens the build's attribution (FR-038) shows the run that minted the token.
- **Revocation of exchanged tokens**: Exchanged tokens cannot be revoked one by one. Revocation is by account disable or delete, rule delete, or scope change (FR-034 to FR-036), which covers the requirements in G5.
- **Scope ceiling is checked on save**: The check in FR-007 runs when a folder owner saves an account or a scope change. Later loss of a permission by the owner does not remove what the account already holds; only a later save by a user who holds the permissions can change it.
- **Identity-token visibility (security decision to review)**: S7 requires folder members to see the identity token as received, so they can paste it into the rule tester. Identity tokens are short-lived and signed by the CI platform, but a folder member who copies one within its validity could try to exchange it. This specification keeps the PRD's visibility (FR-041) and relies on the rule still having to match, the token still being valid, and the account still being enabled. The engineering lead and security team should confirm this, or decide to show tokens only to folder owners, before release.
- **Root URL unset**: If the controller's root URL is not configured, every exchange is refused with a message saying so. The audience check has no meaningful value otherwise.
- **Folder rename or move**: Not supported for folders that contain service accounts in this release; the operation is refused.
- **Folder deletion**: Deleting a folder deletes the service accounts it owns, and their tokens stop working.
- **Matrix burst handling**: Requests that arrive at the same moment for the same account and rule may each mint a token. The spec requires that every request succeeds and that a new token is minted only when the current one has less than 10 minutes left; it does not require a strict single mint under concurrency.
- **Defaults**: Controller maximum token lifetime 12 hours (range 15 minutes to 24 hours). Rule lifetime default 1 hour (range 15 minutes to controller maximum). Static token expiry up to 90 days, fixed. Exchange history 200 entries per account. Exchange latency target 150 ms at p95 with cached keys. Identity-provider key refresh at least hourly.
- **Feature availability**: The feature ships enabled, with no provider registered until an administrator adds one.
- **Credentials permission**: Credentials/View appears in the scope editor only when the credentials feature is installed.
- **Branch name for pull requests**: For GitHub, a pull-request run is recognized by the branch it targets through `base_ref`, as PRD §7.3 specifies.
- **Dependencies**: Existing controller support for API tokens, build authorization (the controller's normal build-authorization configuration applies to service-account builds, unchanged), the HTTP proxy setting, and the identity-provider public keys published by GitHub and GitLab.
- **Out of scope**: Issuing identity tokens from Jenkins; replacing the security realm or authorization for human users; global-permission service accounts; interactive sign-in as a service account; changes to build authorization at run time; Bitbucket and other providers.
