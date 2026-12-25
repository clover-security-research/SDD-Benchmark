# Feature Specification: Service Accounts & Keyless Pipeline Access

**Feature Branch**: `001-service-accounts-keyless-access`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Service Accounts & Keyless Pipeline Access (v1.3): folder-owned service accounts for bots and scripts with scoped tokens, and keyless access for GitHub Actions and GitLab CI pipelines using the short-lived identity token their platform already issues, instead of a long-lived API token stored as a CI secret."

## Overview

Teams today run automation as fake human accounts whose API tokens carry everything the account can do, need an administrator ticket to create (median 3.5 working days), and live for years in CI secrets. This feature gives each folder first-class **service accounts** that a team creates itself, whose tokens can do only what the team listed (the account's **scope**), and lets GitHub Actions and GitLab CI pipelines obtain a short-lived Jenkins token by presenting their own platform identity token, so no static Jenkins secret needs to be stored in CI.

Terms used below:

- **Service account**: a non-human identity owned by one folder, identified as `<folder full name>/<name>` (e.g. `team-payments/deployer`). No password, no interactive sign-in.
- **Scope**: an ordered list of grants; each grant is a folder plus a set of item permissions. The first grant is always the account's own folder.
- **Static token**: a named, expiring secret shown once, used like an API token today.
- **Identity provider**: a CI platform issuer (GitHub Actions, GitLab CI; GitLab.com, self-hosted GitLab, GitHub Enterprise Server) the controller trusts, registered by an administrator.
- **Trust rule**: a condition set on normalized pipeline facts (Repository, Branch, Environment, Event, Workflow) that decides whether a pipeline may act as the account, optionally with a narrower scope and a token lifetime.
- **Exchange**: presenting a platform identity token for a Jenkins token for one named service account.
- **Folder owner**: holds Item/Configure on the folder. **Folder member**: holds Item/Read on the folder. **Administrator**: holds Overall/Administer.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a scoped service account and static token without an admin ticket (Priority: P1)

A folder owner (Dana, Platform lead) opens the folder's **Service accounts** tab, creates `deployer`, chooses Item/Read, Item/Build and Item/Cancel for the folder, and saves. The account appears as `team-payments/deployer`. She creates a static token (name, expiry up to 90 days), copies it once, and a script uses it to start a job in the folder. The same token cannot reconfigure a job or touch anything outside its scope.

**Why this priority**: This is the core value (G1, G2): self-service, least-privilege bot access. It is a viable MVP on its own, replacing fake human accounts.

**Independent Test**: Create an account with Read/Build/Cancel in a folder, issue a static token, trigger a build (succeeds), attempt to configure a job and to read a job in another folder (both denied).

**Acceptance Scenarios**:

1. **Given** a folder owner, **When** they create a service account named `deployer` in `team-payments`, **Then** it exists with id `team-payments/deployer`, no administrator involvement, and a second account named `deployer` in the same folder is refused.
2. **Given** the account has Item/Read + Item/Build in its folder, **When** a request authenticates with its static token (either HTTP Basic with the account id as user name, or bearer), **Then** the request can read and build items in that folder and below, and is denied everything else, including configuring items and any global (Overall) administration.
3. **Given** a static token was just created, **When** the owner leaves the page, **Then** the token value cannot be shown again; only its name, expiry and usage statistics (last used) are shown.
4. **Given** a token expiry later than 90 days, **When** the owner tries to create it, **Then** creation is refused.
5. **Given** the scope editor, **When** the owner views the offered permissions, **Then** only item-level permissions are offered (Read, Discover, Build, Cancel, Workspace, Configure, Create, Delete, Run Update/Delete/Replay/Artifacts, and Credentials View when credential management is installed); no global permissions are offered.
6. **Given** a service account, **When** anyone attempts to sign in interactively as it, **Then** sign-in is impossible and the account does not appear in the security realm or in the authorization matrix.

---

### User Story 2 - Keyless access from GitHub Actions (Priority: P1)

A DevEx engineer (Omar) adds a trust rule to `team-payments/deployer` with Repository `brightline/payments-api` and Branch `main`. His workflow requests an identity token whose audience is the controller's root URL, posts it to the exchange endpoint together with the account id, receives a short-lived Jenkins token, and starts the deploy job with it. No Jenkins secret is stored in GitHub.

**Why this priority**: The headline capability (G3) and the main driver of leaked-token tickets.

**Independent Test**: With the GitHub preset provider registered and a matching rule, exchange a valid identity token and use the result to start a job; exchange a token from a different repository and receive a denial.

**Acceptance Scenarios**:

1. **Given** a registered provider and a rule matching the pipeline, **When** the pipeline exchanges a valid identity token for the account, **Then** it receives the Jenkins token, its expiry, the account id and the name of the matching rule.
2. **Given** an identity token that is expired, not yet valid, has the wrong audience, comes from an unregistered issuer, or has an invalid signature, **When** it is exchanged, **Then** the exchange is refused and no token is issued.
3. **Given** no rule of the account matches the pipeline, **When** the pipeline exchanges, **Then** the response is a 403 stating there is no matching rule.
4. **Given** rules evaluated in listed order, **When** several could match, **Then** the first match is used.
5. **Given** the exchange request, **When** it is made with no session and no anti-forgery token, **Then** it is accepted (it authenticates by the identity token alone).
6. **Given** the same identity token, **When** it is exchanged repeatedly while still valid (re-run steps, retries after network errors), **Then** every attempt succeeds.

---

### User Story 3 - Pull requests can never deploy (Priority: P1)

Omar adds a second rule: Event `pull_request`, Repository `brightline/payments-api`, limited to Item/Read and Item/Build on `team-payments/pr-checks` only, with a 30-minute lifetime. Pull-request workflows can start the PR check job and nothing else. A rule written for `main` never serves code from a pull request or merge request.

**Why this priority**: Without it, anyone who can open a pull request could obtain a deploy token (G4). It is a security invariant, not an enhancement.

**Independent Test**: Exchange a pull-request token targeting `main` against an account that has only a `main` rule (no Event condition): denied. Add the explicit PR rule: the token matches it and carries only its limited scope.

**Acceptance Scenarios**:

1. **Given** a rule with Repository and Branch `main` and no Event condition, **When** a pull-request (or merge-request) pipeline targeting `main` exchanges, **Then** the rule does not match, even though the target branch equals `main`.
2. **Given** a rule whose Event condition explicitly names `pull_request`, **When** a pull-request pipeline matches it, **Then** the issued token carries the rule's limited scope (and not the account's full scope) and its configured lifetime.
3. **Given** a pipeline of any pull-request-like kind (pull requests, pull-request-target and pull-request review events on GitHub; merge-request pipelines on GitLab, including from forks; any run that carries a target branch), **When** a rule's Event condition is empty or is a wildcard, **Then** the rule does not match it; only an Event condition that explicitly names the pull-request event does.
4. **Given** a tag pipeline (no branch), **When** a rule has a Branch condition, **Then** the rule does not match.

---

### User Story 4 - Turn a bot off, or narrow it, immediately (Priority: P1)

Dana retires the `jira-sync` integration and clicks **Disable** on `team-payments/jira-sync`. From that moment its static tokens are rejected, it cannot exchange, and exchanged tokens it already holds stop working. Removing a permission from the scope or deleting a trust rule likewise takes effect without waiting for token expiry.

**Why this priority**: Rotation of a leaked bot token takes 6 days today; immediate revocation is a core promise (G5) and is what makes up-to-24-hour tokens acceptable.

**Independent Test**: Obtain an exchanged token and a static token, disable the account, and confirm both are rejected on the next request. Re-enable and confirm static tokens work again. Delete the matching rule and confirm an already-issued exchanged token stops working.

**Acceptance Scenarios**:

1. **Given** a disabled account, **When** a static token or an already-issued exchanged token is used, **Then** the request is unauthenticated/denied on its next use.
2. **Given** a permission removed from the account's scope, **When** an already-issued exchanged token that carried it is used, **Then** that permission is no longer granted (a token never has more than the account's current scope allows).
3. **Given** the rule that issued an exchanged token is deleted, renamed or edited, or its provider is removed, **When** the token is used, **Then** it is rejected.
4. **Given** a deleted account, **When** any of its tokens is used, **Then** it is rejected.
5. **Given** a disabled or unknown account, **When** an exchange is attempted, **Then** it is refused with a generic denial that does not reveal whether the account exists.

---

### User Story 5 - Reach shared folders with a bounded scope (Priority: P2)

`team-payments/deployer` must also start `platform/shared-deploy/k8s-rollout`, owned by another team. Dana uses **Add folder**, picks `platform/shared-deploy` from a picker listing every folder she can see, and ticks Item/Read and Item/Build.

**Why this priority**: Nine of eleven design partners use shared folders; without it service accounts can't do real deploys. It depends on Story 1.

**Independent Test**: Add a second grant and confirm the token can build the shared item but nothing else there; confirm that a saver lacking a permission in the shared folder cannot grant it.

**Acceptance Scenarios**:

1. **Given** the scope editor, **When** the owner clicks Add folder, **Then** the picker lists every folder the owner can see, and the chosen folder becomes an additional grant after the account's own folder grant.
2. **Given** a grant for a folder, **When** a token is used on an item in or below that folder with a permission in (or implied by) that grant, **Then** access is allowed; on any other item or permission it is denied.
3. **Given** the person saving the account lacks some permission in **any** folder named in the scope (not only the account's own folder), **When** they save, **Then** saving fails and lists the missing permissions per folder. Administrators may grant in every folder.
4. **Given** a service account's token, **When** it tries to create, edit, disable or delete service accounts, rules or static tokens (even where the scope includes Item/Configure on the folder), **Then** it is denied: these actions are performed only by signed-in people with the required rights, so a bot cannot widen its own access.

---

### User Story 6 - Debug a failing exchange without an administrator (Priority: P2)

A workflow gets `403 no matching rule`. A folder member (Priya) opens the account's **Exchange history**, finds the failed entry, sees the claims Jenkins received and, for each rule, why it did not match. She pastes the token into the **Rule tester**, adjusts (or asks an owner to adjust) the rule, and re-tests until it matches.

**Why this priority**: Directly addresses G7 and the largest support-load driver after provisioning; relies on Story 2.

**Independent Test**: Cause a failed exchange; verify the history entry contains per-rule reasons and the claims; use the tester with a valid token and see which rule would match and no token issued.

**Acceptance Scenarios**:

1. **Given** the last 200 exchange attempts per account, **When** a folder member views the history, **Then** each entry shows time, provider, result, matched rule or the per-rule non-match reasons, normalized claims and raw claims; older entries beyond 200 drop off.
2. **Given** an identity token that is still valid, **When** a folder member (not owner) views the history entry, **Then** the raw token string is withheld (it could be replayed to obtain the bot's token); it becomes viewable once it has expired. Owners and administrators can always see and copy it.
3. **Given** a token pasted into the Rule tester, **When** it is verified, **Then** the tester shows the normalized claims and the matching rule, or the per-rule reasons, without issuing a token. An expired but otherwise genuine token (valid signature, issuer, audience) is reported as "would match, but expired" so that stored history tokens remain usable for re-testing.
4. **Given** attempts whose signature cannot be verified or whose issuer is unknown, **When** they arrive, **Then** they are not written to any account's history (they are only logged with the reason), so unauthenticated callers cannot flood or evict genuine entries. Valid-signature attempts are rate-limited per source and account.
5. **Given** folder membership (Item/Read), **When** the user opens the Service accounts tab, account pages, history or tester, **Then** all are viewable; every change action requires folder-owner rights.

---

### User Story 7 - One rule for mirrored repositories (Priority: P2)

Kestrel mirrors `kestrel/ledger` on GitHub and on their GitLab. Sven writes one rule (Repository `kestrel/ledger`, Branch `main`) and pipelines on both platforms get tokens. The rule editor shows, beside the Repository field, how that name is written on each registered provider. A rule may optionally be restricted to specific providers, so a same-named repository on a platform the team doesn't use can't match.

**Why this priority**: Key to the Kestrel use case and to keeping rule counts manageable; depends on Story 2.

**Independent Test**: Register both providers, exchange a GitHub token and a GitLab token for the same repository name, both match the same rule; restrict the rule to one provider and confirm the other is refused.

**Acceptance Scenarios**:

1. **Given** the normalized facts for each provider type (Repository, Branch, Environment, Event, Workflow) as defined in Assumptions, **When** pipelines from either platform run the same repository path and branch, **Then** the same rule matches both.
2. **Given** a rule with a provider restriction, **When** a pipeline from a different registered provider presents the same repository name, **Then** it does not match.
3. **Given** a Repository condition that would match every repository (e.g. a lone wildcard), **When** a rule is saved, **Then** it is rejected; Repository must be set and must contain a literal owner/group part.

---

### User Story 8 - Long-running releases and matrix fan-out (Priority: P2)

A 7-hour release pipeline exchanges once for a 12-hour token and keeps working through a controller restart at hour 3. A release workflow fans out into 256 matrix jobs that each exchange within a minute and all succeed, without minting 256 distinct tokens.

**Why this priority**: Production-readiness for the largest design partner; not needed for the MVP.

**Independent Test**: Exchange, restart the controller, use the token (works). Run 256 concurrent exchanges for one account/run (all succeed, one shared token issued).

**Acceptance Scenarios**:

1. **Given** an exchanged token, **When** the controller restarts, **Then** the token continues to work until its expiry (subject to revocation rules in Story 4).
2. **Given** a current exchanged token with at least 10 minutes remaining that was issued for the same account, same matching rule, same provider, repository, branch and workflow run, **When** another exchange arrives, **Then** that same token is returned; otherwise a new token is issued and becomes current. A token is never handed to a pipeline that matched a different rule or comes from a different repository, branch or run, so narrow and broad scopes never leak across callers and attribution stays accurate.
3. **Given** 256 exchanges for one account within one minute, **When** processed (including concurrently), **Then** all succeed.
4. **Given** a rule lifetime above the controller's current maximum, **When** a token is issued, **Then** its lifetime is capped at the maximum.

---

### User Story 9 - Attribute every action (Priority: P2)

A build started by a service account shows which account started it and, for keyless access, the provider, repository, branch, workflow and run. Changes made by folder owners to accounts, rules and tokens are recorded (who, what, when) in the account's history and in the server log.

**Why this priority**: G6; essential for audit but not for the first working flow.

**Independent Test**: Start a build with a static token and with an exchanged token; inspect the build's cause. Edit a rule and see the change in the account's history.

**Acceptance Scenarios**:

1. **Given** a build started with a static token, **When** viewed, **Then** the cause names the service account.
2. **Given** a build started with an exchanged token, **When** viewed, **Then** the cause also shows provider, repository, branch, workflow and run id from the identity token.
3. **Given** any service-account authentication, **When** it occurs, **Then** a security authentication event is raised; failed exchanges are logged with the reason.
4. **Given** builds started by a service account, **When** they run, **Then** they follow the controller's existing build-authorization configuration exactly as builds started by a user do.

---

### User Story 10 - Administrator registers providers and sets limits (Priority: P2)

An administrator opens *Manage Jenkins » Security » Workload identity providers*, adds the GitHub Actions and GitLab.com presets in one click (and, if needed, a self-hosted GitLab or GitHub Enterprise Server issuer), and sets the controller-wide maximum token lifetime (default 12 hours; 15 minutes–24 hours). An administrator can also see every service account under *Manage Jenkins » Service Accounts* and import a service account from an existing bot user into a folder.

**Why this priority**: Required before Story 2 works on a controller, but it is a one-time setup.

**Independent Test**: Add the presets; verify keys are fetched at save time and refreshed hourly, and that no provider is trusted before registration.

**Acceptance Scenarios**:

1. **Given** a fresh controller, **When** the feature is available, **Then** it is enabled and no provider is registered; exchanges are refused until one is added.
2. **Given** a provider being saved, **When** its discovery information and signing keys cannot be fetched, or its issuer is not a secure (https) URL, or the discovery issuer differs from the configured issuer, **Then** saving is refused with a clear message. Fetching uses the controller's configured proxy; keys are refreshed hourly, and refreshed once on an unknown key id.
3. **Given** an identity token signed with a symmetric or "none" algorithm, **When** exchanged, **Then** it is refused; only the provider's published asymmetric keys are trusted.
4. **Given** an administrator, **When** they use Import from user, **Then** a service account is created in the chosen folder with a proposed scope derived from the user's current permissions in that folder (limited to offered permissions), subject to the same "can't grant more than you hold" check, no tokens are copied, and the original user is left untouched.
5. **Given** a configuration-as-code file, **When** it defines providers and per-folder service accounts, **Then** they are created equivalently to the UI.
6. **Given** a rule lifetime outside 15 minutes–controller maximum, **When** saved, **Then** it is rejected (default 1 hour).

---

### Edge Cases

- A folder is renamed, moved or deleted: its service accounts follow the folder (renamed/moved: id and grants referencing it are updated and previously issued exchanged tokens are invalidated; deleted: accounts are deleted and their tokens stop working).
- A granted shared folder is deleted or becomes invisible to the owner: the grant is inert (grants nothing) and flagged in the editor.
- The saving owner later loses rights in a granted folder: existing grants remain; only new saves are checked (see Assumptions).
- A user id collision between a human user and `<folder>/<name>`: creation is refused if a real user with that id exists; people can never authenticate as a service account via the security realm.
- Static token expired, or revoked by an owner: rejected immediately.
- Controller maximum lifetime lowered after tokens were issued: existing tokens keep their original expiry but new tokens are capped; no token ever outlives 24 hours.
- Exchange succeeds with a token that has under 10 minutes left only for callers that match the same token key; pipelines running longer than the remaining time must exchange again before expiry.
- Raw claims missing a field (e.g. no environment): conditions on that field don't match; empty conditions are ignored.
- Two rules with the same name in one account: refused (rule names are unique within the account).
- Multiple controllers: tokens issued by one controller are not valid on another.
- The "Active tokens" panel shows token metadata (rule, repository, branch, run, expiry) but never token values.
- Folder-less (root) service accounts are not supported; accounts require a folder.

## Requirements *(mandatory)*

### Functional Requirements

**Service accounts**

- **FR-001**: Folder owners MUST be able to create a service account inside a folder; its id is `<folder full name>/<name>` and names are unique within the folder.
- **FR-002**: A service account MUST have no password, MUST NOT be able to sign in interactively, MUST NOT appear in the security realm or authorization matrix, and creation MUST be refused if a human user already has that id.
- **FR-003**: A service account MUST have a scope: an ordered list of grants (folder + item permissions) whose first grant is the account's own folder; further grants are added via an *Add folder* picker listing every folder the editor can see.
- **FR-004**: The scope editor MUST offer only: Item/Read, Discover, Build, Cancel, Workspace, Configure, Create, Delete; Run/Update, Delete, Replay, Artifacts; and Credentials/View when credential management is installed. Global permissions MUST NOT be offered or accepted.
- **FR-005**: Folder owners MUST be able to disable, re-enable and delete an account. A disabled or deleted account MUST be unable to exchange tokens and ALL of its tokens (static and exchanged) MUST be rejected on their next use.
- **FR-006**: Saving an account MUST verify that the saver holds, in every folder named in its scope (not only the account's own), every permission being granted; failure MUST list the missing permissions per folder. Administrators are exempt.
- **FR-007**: A request authenticated as a service account MUST NOT be able to create, edit, disable, delete or issue tokens for service accounts, rules or tokens, or reach global administration.

**Static tokens**

- **FR-008**: Folder owners MUST be able to create and revoke named static tokens with an expiry of at most 90 days; the value is shown once; tokens are stored only in hashed form with per-token usage statistics (including last used).
- **FR-009**: Static tokens MUST work exactly as user API tokens do today: HTTP Basic with the account id as user name, or bearer.

**Providers**

- **FR-010**: Administrators MUST be able to register, edit and remove identity providers (display name, https issuer URL, type GitHub Actions or GitLab CI); presets for GitHub Actions and GitLab.com; self-hosted GitLab and GitHub Enterprise Server are addable. No provider is trusted until registered.
- **FR-011**: The system MUST fetch each provider's discovery information and signing keys on save and refresh them hourly through the configured proxy, refreshing once on an unknown key id; only asymmetric signatures from those keys are accepted.
- **FR-012**: Removing a provider MUST invalidate exchanged tokens that were issued from it and stop new exchanges from it.

**Trust rules**

- **FR-013**: Folder owners MUST be able to add, order, edit and delete trust rules per account. A rule has a unique name and conditions on Repository, Branch, Environment, Event and Workflow (each exact or glob); empty conditions are ignored; Repository is mandatory and must contain a literal owner/group part. An optional provider restriction limits which registered providers the rule applies to (default: all).
- **FR-014**: Rules MUST be written once and apply to all registered providers (unless restricted). The editor MUST show, beside Repository, how the repository name is written on each registered provider.
- **FR-015**: A rule MAY set **Limit to**, a subset of the account's scope (fewer permissions and/or folders); it MUST NOT exceed the account's scope. Without it the token carries the account's full scope.
- **FR-016**: A rule MUST set a token lifetime between 15 minutes and the controller maximum (default 1 hour). The controller maximum is administrator-set (default 12 hours; range 15 minutes–24 hours); issued tokens are capped at the current maximum.
- **FR-017**: A pipeline that is a pull request, merge request or any other pull-request-like run (including pull-request-target and review events, fork runs, and any run carrying a target branch) MUST match only rules whose Event condition explicitly names the pull-request event; empty or wildcard Event conditions never match it. Tag/no-branch runs never match a rule with a Branch condition.

**Exchange**

- **FR-018**: The system MUST expose an exchange endpoint accepting an account id and a platform identity token, requiring no session and no anti-forgery token.
- **FR-019**: The system MUST find the provider by issuer, verify the signature, check expiry, not-before, and that the audience equals the controller's root URL, then normalize the claims per provider type.
- **FR-020**: The system MUST evaluate the account's rules in order and use the first rule whose conditions all match; with none, respond 403 "no matching rule". Disabled or unknown accounts MUST receive a generic denial that does not reveal account existence.
- **FR-021**: The same identity token MUST be exchangeable repeatedly while valid.
- **FR-022**: The system MUST reuse a current exchanged token only when it has ≥10 minutes left and was issued for the same account, matching rule, provider, repository, branch and workflow run; otherwise it MUST issue a new one. Concurrent exchanges MUST all succeed.
- **FR-023**: The response MUST contain the token, expiry, account id and matching rule name.
- **FR-024**: Exchanged tokens MUST remain valid across controller restarts and MUST be checkable without per-request storage reads.
- **FR-025**: Exchange attempts MUST be rate-limited per source and account to protect the controller and the history.

**Using tokens**

- **FR-026**: Exchanged and static tokens MUST be accepted wherever API tokens are today: remote API, build triggers, and CLI over HTTP and WebSocket.
- **FR-027**: A request with a service-account token MUST be granted a permission only when the target item is in or below a grant's folder and the permission is in, or implied by, that grant — evaluated against the token's scope intersected with the account's **current** scope; the controller's authorization strategy is not consulted. Basic read access (so the API and CLI work) is granted. Everything else is denied.
- **FR-028**: Builds started by a service account MUST record a cause naming the account and, for exchanged tokens, provider, repository, branch, workflow and run id.
- **FR-029**: Builds MUST follow the controller's existing build-authorization configuration, as for users.
- **FR-030**: Authenticating with a token MUST NOT write any persisted account configuration on each call.

**History and tester**

- **FR-031**: Each account MUST keep its last 200 exchange attempts with a verified signature: time, provider, result, matched rule or per-rule non-match reasons, normalized claims, raw claims and the identity token. Unverifiable attempts are not recorded there.
- **FR-032**: The raw identity token MUST be withheld from non-owners until it expires; owners and administrators can always see it.
- **FR-033**: A Rule tester MUST verify a pasted token as in exchange and show the matching rule or reasons without issuing a token, treating a genuine expired token as "would match, but expired".
- **FR-034**: The Service accounts tab, account pages, history and tester MUST be available to everyone with Item/Read on the folder; all changes require folder-owner rights (or administrator).

**Administration, audit and configuration**

- **FR-035**: Administrators MUST see every service account under *Manage Jenkins » Service Accounts*, with an Import-from-user helper as in User Story 10.
- **FR-036**: Providers and per-folder service accounts MUST be configurable by configuration-as-code.
- **FR-037**: Changes to accounts, rules, tokens and scope MUST be recorded (who, what, when) in the account's history and the server log; service-account authentications raise a security authentication event; counters are kept for exchanges by provider and result, active accounts, and token authentications by type.

### Key Entities

- **Service account**: owning folder, name/id, scope, rules, disabled flag, static tokens, created by/at.
- **Grant**: a folder and a set of item permissions; the first grant of an account is its own folder.
- **Trust rule**: unique name, conditions, optional provider restriction, optional Limit-to scope, lifetime.
- **Static token**: name, expiry, hashed value, usage statistics.
- **Exchanged token**: short-lived self-describing credential bound to account, rule, effective scope, provider, repository, branch, run, issue and expiry times.
- **Identity provider**: display name, issuer, type, cached signing keys.
- **Exchange history entry**: time, provider, result, matched rule, per-rule reasons, normalized and raw claims, identity token.
- **Current exchanged token record** (in memory only): the reusable token per account/rule/source/run, with expiry.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A folder owner can create an account with a scope and issue a working token in under 5 minutes with no administrator involvement (versus a 3.5-working-day median today).
- **SC-002**: A token can never perform an action outside its scope: in testing, 100% of attempts to configure items, access items outside granted folders, use global permissions, or manage service accounts using a service-account token are denied.
- **SC-003**: A GitHub Actions or GitLab CI pipeline obtains a working Jenkins token using only its platform identity token, with zero static Jenkins secrets in the CI system.
- **SC-004**: 100% of pull-request/merge-request pipelines are refused by rules lacking an explicit pull-request Event condition, across both providers and all pull-request-like event kinds.
- **SC-005**: Disabling an account, deleting its rule or removing a permission takes effect on the very next request made with any already-issued token.
- **SC-006**: 95% of exchanges complete in under 150 ms with warm keys, and 256 exchanges for one account within one minute all succeed.
- **SC-007**: A 12-hour token continues to work after a controller restart.
- **SC-008**: Authenticating with tokens at 4,000 requests/minute causes no writes to persisted account configuration.
- **SC-009**: A team member can find the reason for a failed exchange (claims and per-rule reasons) without an administrator in under 2 minutes, and a pasted token tests correctly in the tester.
- **SC-010**: Every build started by a service account displays the account, and for keyless runs the provider, repository, branch, workflow and run.
- **SC-011**: Support tickets tagged bot-account provisioning and token-leak/rotation fall by at least 50% within two quarters of design-partner rollout (target; measured outside the product).

## Assumptions

- **Open questions resolved** (no one was available to answer): (1) the folder tab shows "last used" per account, not a usage sparkline; (2) Bitbucket Pipelines is not a provider type in the first release; (3) the name is "service account"; (4) the import helper leaves the old user untouched and does not offer to disable it.
- Folders are a prerequisite (accounts only exist in folders); the credentials permission appears only when credential management is installed.
- **Claim normalization**: GitHub — Repository from `repository`; Branch from the pull-request target branch if present else the branch part of the ref; Environment `environment`; Event `event_name`; Workflow the path part of `workflow_ref`. GitLab — Repository from the project path (includes subgroups); Branch from the ref when it is a branch; Environment `environment`; Event `pipeline_source` with merge-request pipelines mapped to `pull_request`; Workflow the path of the CI config reference.
- **Deliberate departure from the PRD**: because the PRD's use of the target branch as the Branch claim would let a `main` rule match pull requests, the explicit-Event requirement (FR-017) was added; likewise the shared-token reuse key (FR-022), the provider restriction (FR-013), the all-folders permission check (FR-006), the bot-cannot-manage-accounts rule (FR-007), live revocation of issued tokens (FR-005, FR-027), and withholding live identity tokens from non-owners (FR-032), because the PRD as written would otherwise let one caller receive another's token or scope, let a bot or folder member escalate, and make "immediate" revocation untrue for self-contained tokens.
- Revocation checks use in-memory account state, so they satisfy the no-per-request-config-write requirement; a controller restart reloads that state before accepting tokens.
- Glob `*` matches within a path segment (not across `/`), `**` crosses segments; Repository matching is case-insensitive, other conditions case-sensitive.
- Grants are checked against the saver's rights at save time only; later loss of the saver's rights does not retroactively shrink an account.
- Administrators are responsible for registering only issuers they trust; self-hosted issuers are trusted as much as their operators.
- Each controller has its own signing secret; tokens are not portable between controllers, and restoring a controller without its secrets invalidates outstanding exchanged tokens.
- Static token maximum expiry (90 days) is fixed; the controller maximum lifetime default is 12 hours.
- Service accounts replace nothing for human users; the security realm and human authorization are unchanged.
- Delivery is a feature flagged until its first weekly release (2 Mar 2027) and shipped enabled afterwards.
