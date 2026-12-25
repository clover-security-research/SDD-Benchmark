# Feature Specification: Service Accounts & Keyless Pipeline Access

**Feature Branch**: `001-service-accounts-keyless-access`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Service Accounts & Keyless Pipeline Access (v1.3, approved for build). Give teams first-class, folder-owned service accounts for their bots and scripts, with tokens that can do only what the team chose, and let GitHub Actions and GitLab CI pipelines call Jenkins with their own short-lived identity instead of a long-lived API token copied into a CI secret."

## Overview

Automation on a Jenkins controller ("bots") is today a fake human account whose API token carries everything the account can do, needs an administrator to create, sits for years in a CI secret, and leaves builds attributed only to "user deploy-bot".

This feature introduces **service accounts**: non-human identities owned by a folder, created by the team that owns the folder, with tokens limited to an explicit **scope**. Pipelines on GitHub Actions and GitLab CI obtain a short-lived Jenkins token by presenting the identity token their platform already issues (**keyless access**), governed by **trust rules** the team writes. Everything a service account does is attributable, and a team can debug failed token requests on its own.

### Goals (from the PRD)

- **G1 — Bots are not people.** Teams create service accounts without a security-realm account and without an administrator ticket.
- **G2 — Least privilege by default.** A token can do only what its scope lists, wherever it is used. A team cannot give a bot more than the team itself has.
- **G3 — Keyless from GitHub Actions and GitLab CI.** No static Jenkins secret in CI.
- **G4 — Pull requests can't deploy.** Pull-request and merge-request pipelines are matched only by rules that explicitly say they apply to pull requests.
- **G5 — Turning a bot off is one click.** Disabling an account, removing a permission, or deleting a rule takes effect immediately.
- **G6 — Every action is attributable.**
- **G7 — Self-service debugging.**

### Out of scope

- Replacing the security realm or the authorization strategy for human users. Human users are unchanged.
- Issuing identity tokens *from* Jenkins.
- Service accounts with global permissions (administer, manage, agent and cloud management). Service accounts act on items in folders.
- Interactive sign-in as a service account.
- Changing how running builds are authorized. Builds started by a service account follow the controller's existing build-authorization configuration, like builds started by a user (subject to FR-046).
- Provider types other than GitHub Actions and GitLab CI (for example Bitbucket Pipelines).

### Where this specification departs from the PRD

The PRD's goals (G2, G4, G5) and several of its detailed mechanisms cannot all hold at once. Where they conflict, this specification keeps the goal and changes the mechanism. Each departure is listed here so reviewers can find it, and is repeated as a decision under Assumptions.

| # | PRD text | Problem | What this specification requires instead |
|---|----------|---------|------------------------------------------|
| D1 | FR-18: one live exchanged token per account; return it to any exchange if it has ≥ 10 minutes left | A pipeline matched by a narrow rule (S5: pull requests, PR checks only, 30 minutes) would be handed the full-scope, 12-hour token minted for `main`. Attribution (G6) would also name the wrong run. | A token is reused only for an exchange that would have produced the same token: same account, same rule, same scope, same pipeline run (FR-031). |
| D2 | §7.3: Branch is the pull request's *target* branch | A rule "Repository X, Branch `main`" would match every pull request into `main`, contradicting G4. | Pull-request-class runs match only rules whose Event condition is exactly `pull_request` (FR-024). |
| D3 | FR-11 / S4: a rule applies to whichever registered provider the pipeline runs on | Repository names are only unique per provider. Anyone who can create `kestrel/ledger` on another registered provider would satisfy the rule. | A rule names the providers it applies to; it may name several, so mirrored repositories still need one rule (FR-021). |
| D4 | FR-23 / FR-25: exchange history keeps the identity token as received, visible to everyone with read access to the folder | Identity tokens can be exchanged again while valid (PRD FR-17). A read-only folder member could copy one from history and obtain a token with the bot's permissions. | History keeps everything the token *contained*, but never a usable token; re-testing is done from the history entry (FR-037, FR-039). |
| D5 | §9: the "can't give more than you have" check is made in the account's own folder only, while the folder picker offers every folder the user can see | A team could grant its bot Configure or Delete on another team's shared folder where the team itself only has Read. | The check is made in each granted folder, the owners of the granted folder can see and remove the grant, and a grant never reaches items the granting user could not act on (FR-008 – FR-011). |
| D6 | §7.2: exchanged tokens are checked using only their signature and expiry | A disabled or deleted account, a removed permission or a deleted rule would keep working for up to 24 hours, contradicting G5 and PRD FR-5. | Every request is checked against the account's current state (FR-042, FR-043) without per-request disk access (FR-061). |
| D7 | §9: folder owners (Item/Configure) manage accounts; scope may include Item/Configure | A service account holding Configure on its folder could add trust rules or mint tokens for itself. | Service accounts can never manage service accounts, rules, tokens or providers (FR-013). |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a narrowly scoped bot without an admin ticket (Priority: P1)

Dana owns the `team-payments` folder. She opens the folder's *Service accounts* tab, chooses *New*, names the account `deployer`, ticks Read, Build and Cancel for her folder, and saves. The account appears as `team-payments/deployer`. She creates a static token named "cron host" with a 30-day expiry, copies the value shown once, and her cron job uses it to start the deploy jobs. The token cannot reconfigure jobs, cannot touch other folders, and cannot do anything global.

**Why this priority**: This is the foundation everything else builds on, and on its own it removes the two largest costs in the PRD: over-powered tokens and the 3.5-day administrator ticket.

**Independent Test**: With no identity provider registered, a folder owner creates an account and a static token, then uses the token to start a job in the folder (succeeds) and to configure the same job, read a job in a sibling folder, and open a controller management page (all refused).

**Acceptance Scenarios**:

1. **Given** a user who can configure folder `team-payments` and holds Read, Build and Cancel there, **When** they create service account `deployer` with those three permissions, **Then** the account exists with id `team-payments/deployer`, is listed on the folder's Service accounts tab, and no administrator action was needed.
2. **Given** a user who holds Read and Build but not Delete in the folder, **When** they try to save an account whose scope includes Delete, **Then** saving fails and the message lists Delete as a permission they lack.
3. **Given** an existing account `team-payments/deployer`, **When** a folder owner creates another account named `deployer` in the same folder, **Then** saving fails with a "name already in use" message.
4. **Given** a static token for an account scoped to Read and Build, **When** it is used to start a job in the folder, **Then** the build starts; **When** it is used to change that job's configuration, read an item outside the folder, or perform any controller-level action, **Then** each request is refused.
5. **Given** a newly created static token, **When** the creation dialog is closed, **Then** the token value cannot be displayed again by anyone.
6. **Given** a static token whose expiry has passed, **When** it is used, **Then** the request is refused as unauthenticated.
7. **Given** a service account, **When** someone attempts to sign in interactively with its id, **Then** sign-in is refused; the account has no password and no browser session.
8. **Given** a user with read-only access to the folder, **When** they open the Service accounts tab, **Then** they can view accounts, scopes and rules but every create, edit, disable, delete and token action is unavailable and refused if attempted directly.

---

### User Story 2 - Keyless access from a CI pipeline (Priority: P1)

An administrator registers GitHub Actions as an identity provider (one click on a preset). Omar adds a trust rule to `team-payments/deployer`: provider GitHub Actions, Repository `brightline/payments-api`, Branch `main`. His workflow requests an identity token whose audience is the controller's address, sends it with the account id to the exchange endpoint, receives a Jenkins token, and uses it as a bearer token to start the deploy job. No Jenkins secret is stored in GitHub.

**Why this priority**: This is the headline capability (G3) and removes long-lived secrets from CI, the cause of the token-leak tickets.

**Independent Test**: Register a provider, add a rule, present a correctly signed identity token for the matching repository and branch; receive a token and start a build with it. Present tokens that differ in one respect each (other repository, other branch, wrong audience, expired, unregistered issuer, bad signature) and confirm every one is refused.

**Acceptance Scenarios**:

1. **Given** a registered provider and an account with a rule for provider GitHub Actions, Repository `brightline/payments-api`, Branch `main`, **When** a pipeline for that repository and branch presents its identity token with the controller's address as audience, **Then** the response contains a token, its expiry time, the account id and the name of the matched rule.
2. **Given** the returned token, **When** the pipeline uses it as a bearer token on the remote API, a build trigger, or the command-line interface, **Then** the request is accepted and limited to the token's scope.
3. **Given** an identity token from an issuer that is not registered, or with an invalid signature, or expired, or not yet valid, or whose audience is not exactly this controller's address, **When** it is presented, **Then** no token is issued and the response states which check failed.
4. **Given** a valid identity token for a different repository or branch, **When** it is presented, **Then** the response is `403` with `no matching rule`.
5. **Given** a rule with a 30-minute lifetime, **When** a token is issued through it, **Then** the token stops working 30 minutes after issue.
6. **Given** an account with several rules, **When** an identity token satisfies more than one, **Then** the first matching rule in the account's rule order is used and reported.
7. **Given** a network error after a successful exchange, **When** the pipeline retries with the same still-valid identity token, **Then** the exchange succeeds again.
8. **Given** an account id that does not exist, or a disabled account, **When** a valid identity token is presented for it, **Then** the response is the same `403 no matching rule` as for an existing account with no matching rule.

---

### User Story 3 - Pull requests cannot deploy (Priority: P1)

Omar's rule for `main` must never serve code from a pull request. He adds a second, explicit rule for pull requests: Event `pull_request`, Repository `brightline/payments-api`, *Limit to* Read and Build on `team-payments/pr-checks` only, lifetime 30 minutes. Pull-request workflows can start the PR check job and nothing else; they can never obtain the deploy-capable token.

**Why this priority**: Without this guarantee keyless access is unsafe to turn on: any contributor who can open a pull request could reach production deploy jobs. It is a release-blocking property (G4).

**Independent Test**: With only the `main` rule present, exchange an identity token from a pull-request run targeting `main` and confirm refusal. Add the pull-request rule, exchange again and confirm the token works on the PR check job and is refused on the deploy job. Then perform a `main` exchange and a pull-request exchange back to back, in both orders, and confirm each caller's token has only its own rule's scope and lifetime.

**Acceptance Scenarios**:

1. **Given** an account whose only rule is Repository `brightline/payments-api`, Branch `main` with no Event condition, **When** a pull-request run targeting `main` presents its identity token, **Then** the response is `403 no matching rule`.
2. **Given** a rule whose Event condition is a wildcard pattern such as `*` or `pull*`, **When** a pull-request run presents its identity token, **Then** the rule does not match (a pattern is not an explicit opt-in).
3. **Given** the rule Event `pull_request` with *Limit to* Read and Build on `team-payments/pr-checks`, **When** a pull-request run exchanges, **Then** the token can read and start items in `team-payments/pr-checks` and is refused on every other item, including others in the account's scope.
4. **Given** a full-scope token was issued to a `main` run one minute ago and is still valid, **When** a pull-request run exchanges for the same account, **Then** it receives a different token carrying only the pull-request rule's scope and lifetime.
5. **Given** a merge-request pipeline on GitLab, **When** it presents its identity token, **Then** it is treated as a pull-request run exactly as on GitHub.
6. **Given** a rule that sets *Limit to*, **When** the folder owner tries to include a permission or folder that is not in the account's scope, **Then** saving fails.

---

### User Story 4 - Turn a bot off immediately (Priority: P1)

The `jira-sync` integration is retired. Dana clicks *Disable* on `team-payments/jira-sync`. From that moment its static tokens, any exchanged tokens already handed out, and new exchange attempts all stop working. Likewise, when Dana removes Build from an account's scope or deletes a trust rule, tokens already in pipelines' hands lose that access at once.

**Why this priority**: One-click shut-off (G5) is the incident-response control for the whole feature. Tokens that live up to 24 hours make it essential that revocation does not wait for expiry.

**Independent Test**: Obtain a static token and an exchanged token, confirm both work, disable the account, and confirm the very next request with each is refused; re-enable and confirm static tokens work again. Repeat with scope reduction and rule deletion.

**Acceptance Scenarios**:

1. **Given** an account with a working static token and a working exchanged token, **When** a folder owner disables the account, **Then** the next request with either token is refused and new exchanges are refused.
2. **Given** a disabled account, **When** it is re-enabled, **Then** its unexpired static tokens work again, while exchanged tokens issued before it was disabled remain invalid.
3. **Given** an exchanged token issued when the scope included Build, **When** Build is removed from the account's scope, **Then** the next attempt to start a build with that token is refused.
4. **Given** an exchanged token issued through rule R, **When** rule R is deleted or its conditions, *Limit to* or lifetime are changed, **Then** the token is refused from then on.
5. **Given** a deleted account, **When** an account with the same name is later created in the same folder, **Then** no token issued for the old account works for the new one.
6. **Given** an account with outstanding exchanged tokens, **When** a folder owner chooses *Revoke all exchanged tokens*, **Then** every exchanged token issued before that moment is refused, including after a controller restart.
7. **Given** a static token, **When** a folder owner revokes it, **Then** the next request using it is refused.

---

### User Story 5 - Reach a shared folder safely (Priority: P2)

`team-payments/deployer` must also start `platform/shared-deploy/k8s-rollout`, owned by the platform team and used by every team. In the scope editor Dana clicks *Add folder*, picks `platform/shared-deploy`, and ticks Read and Build, which she herself holds there. The platform team sees on their own folder's Service accounts tab that `team-payments/deployer` has access, and can remove that access.

**Why this priority**: Shared deploy/tools folders are the norm (9 of 11 design partners), but the feature is useful without it and it carries the highest risk of crossing team boundaries, so it follows the core.

**Independent Test**: A user with Read and Build on a shared folder grants exactly those to their bot (succeeds) and tries to grant Configure (refused). An owner of the shared folder sees the external grant and removes it; the bot's next request there is refused.

**Acceptance Scenarios**:

1. **Given** Dana holds Read and Build on `platform/shared-deploy`, **When** she adds that folder to the scope with Read and Build, **Then** the account can read and start items there.
2. **Given** Dana does not hold Configure on `platform/shared-deploy`, **When** she tries to add Configure for that folder, **Then** saving fails and the message names the folder and the permission she lacks.
3. **Given** an account in `team-payments` holds a grant on `platform/shared-deploy`, **When** an owner of `platform/shared-deploy` opens that folder's Service accounts tab, **Then** the grant is listed under accounts from other folders, with the account id, the permissions and who granted them, and the owner can remove it.
4. **Given** a sub-folder of a granted folder whose access is restricted so that the granting user had no access to it, **When** the account's token is used on an item in that sub-folder, **Then** the request is refused.
5. **Given** the folder picker, **When** a folder owner opens it, **Then** it lists only folders they can see.

---

### User Story 6 - One rule for a repository mirrored on two platforms (Priority: P2)

Kestrel mirrors `kestrel/ledger` on GitHub and on its self-hosted GitLab. Sven writes one trust rule, ticks both providers, enters Repository `kestrel/ledger` and Branch `main`. The editor shows next to the Repository field how that name is read on each selected provider. Pipelines on both platforms get tokens with the one rule. A project with the same name on a provider the rule does not name gets nothing.

**Why this priority**: A direct design-partner ask that reduces rule duplication; depends on Story 2.

**Independent Test**: With two providers selected on a rule, exchange identity tokens from each and confirm both succeed; exchange an otherwise identical token from a third registered provider not selected on the rule and confirm refusal.

**Acceptance Scenarios**:

1. **Given** a rule naming GitHub Actions and Kestrel's GitLab with Repository `kestrel/ledger`, Branch `main`, **When** a pipeline on either platform exchanges, **Then** each receives a token through that rule.
2. **Given** GitLab.com is also registered but not named on the rule, **When** a GitLab.com project called `kestrel/ledger` exchanges, **Then** the response is `403 no matching rule`.
3. **Given** the rule editor, **When** a rule is saved without selecting any provider, **Then** saving fails.
4. **Given** the rule editor with providers selected, **When** the folder owner types a repository name, **Then** the editor shows for each selected provider which platform field that name is compared with and an example of its form.

---

### User Story 7 - Debug a failed exchange without an administrator (Priority: P2)

A workflow gets `403 no matching rule`. Priya, who has read access to the folder, opens the account's *Exchange history*, finds the failed entry, sees exactly what the token contained and, per rule, the reason it did not match (for example "Branch: rule expects `main`, token has `release/2.4`"). A folder owner adjusts the rule; Priya presses *Re-test* on the history entry and sees that it would now match.

**Why this priority**: Makes keyless access supportable without administrators (G7); depends on Story 2.

**Independent Test**: Cause a failed exchange, find it in history as a read-only folder member, read the per-rule reasons, change the rule, re-test the entry and see a match; confirm that at no point could the reader retrieve anything usable to obtain a token.

**Acceptance Scenarios**:

1. **Given** a failed exchange with a correctly signed identity token, **When** a folder member opens the account's exchange history, **Then** the entry shows time, provider, result, the normalized values, the full set of values the token contained, and for every rule the first condition that failed with expected and actual values.
2. **Given** a successful exchange, **When** the history is viewed, **Then** the entry shows the matched rule and the same token contents.
3. **Given** any history entry, **When** any user or administrator views or exports it, **Then** nothing in it can be presented to the exchange endpoint to obtain a token.
4. **Given** a history entry and a rule changed since, **When** a folder member presses *Re-test*, **Then** the page shows which rule would match now, or the per-rule reasons, and no token is issued.
5. **Given** the Rule tester, **When** a folder member pastes an identity token, **Then** it is verified exactly as an exchange would verify it, the matching rule or per-rule reasons are shown, no token is issued, and the pasted token is not stored.
6. **Given** more than 200 recorded attempts, **When** a new attempt is recorded, **Then** the oldest is dropped.
7. **Given** text inside an identity token that resembles page markup or script, **When** it is shown in history, build pages or logs, **Then** it is displayed as plain text.

---

### User Story 8 - See what a bot did (Priority: P2)

A deploy started by keyless access shows on the build page: started by service account `team-payments/deployer`, via GitHub Actions, repository `brightline/payments-api`, branch `main`, workflow `deploy.yml`, run 8841207. A build started with a static token shows the account and the token's name.

**Why this priority**: Attribution (G6) is needed for audits and incident review but does not block first use.

**Independent Test**: Start one build with an exchanged token and one with a static token; confirm each build's cause shows the details above and that both the UI and remote API expose them.

**Acceptance Scenarios**:

1. **Given** a build started with an exchanged token, **When** the build page or its remote API representation is viewed, **Then** it shows the account id, provider, repository, branch, workflow and run id of the pipeline run that obtained the token.
2. **Given** a build started with a static token, **When** the build is viewed, **Then** it shows the account id and the token name.
3. **Given** a folder owner changes an account's scope, rules or tokens, or disables, enables or deletes it, **When** the account's change history and the controller log are inspected, **Then** each change is recorded with who, what and when, and no token value appears.

---

### User Story 9 - Long releases and matrix fan-out (Priority: P3)

Kestrel's 7-hour release pipeline exchanges once for a 12-hour token; the controller restarts at hour 3 and the pipeline keeps working. The same workflow fans out into 256 matrix jobs that all exchange within a minute, and all succeed.

**Why this priority**: Scale and endurance properties for the largest design partner; the feature is usable for most teams without them.

**Independent Test**: Issue a 12-hour token, restart the controller, use the token. Fire 256 exchanges for one account within a minute and confirm 256 successes within the latency target.

**Acceptance Scenarios**:

1. **Given** a rule with a 12-hour lifetime and a controller maximum of 12 hours or more, **When** a token issued through it is used after a controller restart, **Then** it is accepted until its expiry.
2. **Given** 256 jobs of one pipeline run, **When** all exchange for the same account within one minute, **Then** all 256 succeed, and every token returned carries the scope and attribution of that run and rule.
3. **Given** an administrator lowers the controller maximum lifetime below a rule's configured lifetime, **When** a pipeline exchanges through that rule, **Then** the issued token's lifetime is the controller maximum.

---

### User Story 10 - Administrator sets up providers and oversees accounts (Priority: P2)

An administrator opens *Manage Jenkins » Security » Workload identity providers*, adds the GitHub Actions and GitLab.com presets with one click each, adds the company's self-hosted GitLab by its issuer address, and sets the controller-wide maximum token lifetime. Under *Manage Jenkins » Service Accounts* the administrator sees every service account on the controller, can disable or delete any of them, and can import an existing bot user into a folder as a service account.

**Why this priority**: Provider registration is a prerequisite for Story 2; the overview and import are supporting capabilities.

**Independent Test**: Add a preset and a custom provider, confirm keys are fetched; set the maximum lifetime; open the overview and see accounts from several folders; import a bot user and confirm the proposed scope and that the original user is unchanged.

**Acceptance Scenarios**:

1. **Given** a fresh controller, **When** the provider list is opened, **Then** it is empty and offers GitHub Actions and GitLab.com presets.
2. **Given** an administrator saves a provider, **When** its published signing keys cannot be retrieved or its published issuer does not match the address entered, **Then** the administrator is told why, and the provider is not usable for exchanges until its keys have been retrieved.
3. **Given** a provider with the same issuer address already exists, **When** another is saved with that address, **Then** saving fails.
4. **Given** a non-administrator, **When** they try to view or change providers or the maximum lifetime, **Then** access is refused.
5. **Given** an administrator removes a provider, **When** pipelines on that provider attempt an exchange or use tokens obtained through it, **Then** both are refused.
6. **Given** an existing bot user with permissions in a folder, **When** the administrator runs *Import from user* for that folder, **Then** a scope is proposed from the item permissions that user currently holds there, global permissions are never proposed, the administrator confirms or edits before saving, and the original user is left unchanged.
7. **Given** the configuration-as-code integration is installed, **When** an administrator declares providers and per-folder service accounts in it, **Then** they are created with the same validation as in the UI.

---

### Edge Cases

- **Controller address not configured.** Exchanges are refused with a clear reason, because the audience cannot be checked.
- **Audience formats.** The audience must be exactly the controller's configured address (a trailing slash is not significant). A token listing several audiences is refused.
- **Signing key rotation.** A token signed with a key not yet known triggers a key refresh for that provider; refreshes are limited in frequency so that a stream of bogus tokens cannot make the controller hammer the provider.
- **Provider unreachable.** Exchanges keep working with the last keys retrieved; the administrator sees a warning on the provider. Tokens signed by unknown keys are refused.
- **Missing values.** A rule condition on a value the identity token does not supply (for example Branch for a tag run, or Environment when none is set) does not match.
- **Pull-request target branch not supplied.** For a pull-request-class run, the Branch condition refers to the target branch. If the platform's identity token does not state the target branch, a pull-request rule with a Branch condition does not match, and the history entry says why.
- **Tags and other non-branch refs.** A tag named `main` is not branch `main`.
- **Repository patterns.** A Repository pattern whose owner or top-level group is a wildcard (for example `*` or `*/payments-api`) is rejected when saving, because on a public platform it would match strangers' repositories.
- **Repository renamed, transferred or deleted and its name re-registered by someone else.** The rule follows the name. The editor warns about this, and the history shows the platform's permanent repository and owner identifiers so a change is noticeable.
- **Folder renamed or moved.** Its service accounts follow it; their ids change to the new path, and grants that point to the folder are updated. Exchanged tokens issued under the old id stop working; static tokens keep working with the new id.
- **Folder deleted.** Its service accounts and all their tokens are deleted, and grants in other accounts that point to it are removed. A folder later created with the same name inherits nothing.
- **Granting user loses access later.** Existing grants stay in place (bots must outlive staff changes); owners of the granted folder can remove them at any time (FR-010).
- **Editing an account whose scope contains permissions the editor lacks.** The editor may change other things and may remove those permissions, but may not add or widen any grant they could not make themselves.
- **Id collision with a person.** An account cannot be created if any user record with that id exists (comparing ids the way the controller compares user ids, including case rules), and a person can never sign in through the security realm under an id that belongs to a service account.
- **Flooding.** Repeated failed exchanges from one source do not push the rest of the history out (FR-038) and are rate limited (FR-035).
- **Oversized or malformed requests** to the exchange endpoint are rejected cheaply with a generic error and are not recorded in any account's history.
- **Maximum lifetime lowered.** Applies to tokens issued from then on; already-issued tokens keep their expiry (use *Revoke all* to cut them short).
- **Optional components absent.** Permissions that come from components that are not installed (for example Credentials/View, Run/Replay) are not offered; if no folder-providing component is installed there is nowhere to create accounts and the feature is inert.
- **Clock differences.** A small tolerance (at most 60 seconds) is applied to identity-token validity times.

## Requirements *(mandatory)*

### Functional Requirements

#### Service accounts and ownership

- **FR-001**: Users who can configure a folder (folder owners) MUST be able to create service accounts in that folder without administrator involvement. Administrators MUST be able to do so in every folder.
- **FR-002**: A service account's id MUST be `<folder full name>/<name>`. Names MUST be unique within a folder and limited to a safe character set (letters, digits, `-`, `_`, `.`; 1–64 characters).
- **FR-003**: A service account MUST be a non-human identity: no password, no interactive sign-in, no browser session, never listed by or resolved through the security realm, and distinguishable from human users wherever identities are listed.
- **FR-004**: The only credentials a service account can have are the static tokens and exchanged tokens defined here. It MUST NOT be possible to attach any other credential type to it (password, personal API token, SSH key or similar).
- **FR-005**: Creating a service account MUST fail if a user record with the same id already exists, and no person may authenticate through the security realm under an id that belongs to a service account.
- **FR-006**: Each account MUST record who created it and when.
- **FR-007**: A service account has a **scope**: an ordered list of grants, each naming a folder and a set of permissions. The first grant is always the account's own folder; further grants are added with *Add folder*. Permissions offered are exactly: Item/Read, Item/Discover, Item/Build, Item/Cancel, Item/Workspace, Item/Configure, Item/Create, Item/Delete, Run/Update, Run/Delete, Run/Replay, Run/Artifacts and Credentials/View, each only when available on the controller. Global permissions MUST NOT be offered or accepted by any path.
- **FR-008**: When an account's scope is saved, the system MUST verify that the person saving holds, **in each granted folder**, every permission they are adding to that folder's grant. Saving MUST fail with a list of the lacking permissions per folder. Grants that are unchanged by the edit are not re-checked.
- **FR-009**: The *Add folder* picker MUST list only folders the user can see. Each grant MUST record who made it and when.
- **FR-010**: A folder's Service accounts tab MUST list accounts from other folders that hold a grant on this folder (account id, permissions, granted by, granted when), and owners of this folder MUST be able to remove such a grant. Removal takes effect on the next request.
- **FR-011**: A grant covers the named folder and items below it, except that it MUST NOT give access to any item on which the user who made the grant did not hold that permission (for example a sub-folder with tighter access than its parent).
- **FR-012**: Folder owners MUST be able to disable, re-enable and delete the folder's service accounts. Deleting an account removes its static tokens, rules and history.
- **FR-013**: Creating, editing, disabling, enabling and deleting accounts, grants, rules and tokens, and managing providers, MUST require a human user. A request authenticated as a service account MUST be refused for all of these regardless of its scope.
- **FR-014**: The same validation MUST apply on every path that can create or change service accounts (UI, remote API, configuration-as-code, import).
- **FR-015**: When a folder is renamed or moved, its accounts and all grants pointing to it MUST follow it. When a folder is deleted, its accounts MUST be deleted and grants pointing to it MUST be removed, so that a later folder of the same name inherits nothing.

#### Static tokens

- **FR-016**: Folder owners MUST be able to create static tokens for a service account with a name and a mandatory expiry of at most 90 days, and to revoke them. The value is shown once at creation and is never retrievable afterwards; only a non-reversible form is stored, in the same way as personal API tokens.
- **FR-017**: Static tokens MUST be usable like personal API tokens: as a user-name/password pair with the account id as user name, or as a bearer token.
- **FR-018**: For each static token the system MUST show name, creation date, expiry, last-used time and use count. Usage statistics MAY lag by up to five minutes.

#### Identity providers (administrator)

- **FR-019**: Administrators (and only administrators) MUST be able to list, add, edit and remove identity providers under *Manage Jenkins » Security » Workload identity providers*. Each provider has a display name, an issuer address (secure `https` only, unique among providers) and a type, GitHub Actions or GitLab CI, which selects how its tokens are read (FR-023). One-click presets MUST exist for GitHub Actions (`https://token.actions.githubusercontent.com`) and GitLab.com (`https://gitlab.com`); self-hosted GitLab and GitHub Enterprise Server issuers can be added by address. No provider is registered by default.
- **FR-020**: The system MUST retrieve each provider's published metadata and signing keys when the provider is saved, confirm the published issuer equals the configured address, and refresh the keys hourly, using the controller's configured outbound proxy. A provider whose keys have never been retrieved MUST NOT be usable. Administrators MUST be able to see each provider's last successful refresh and any error.

#### Trust rules

- **FR-021**: Folder owners MUST be able to add, edit, reorder and delete trust rules on a service account. A rule has a name unique within the account, **one or more registered providers it applies to**, conditions, an optional *Limit to*, and a token lifetime. A rule only ever matches identity tokens from the providers it names.
- **FR-022**: Conditions are on five normalized values — Repository, Branch, Environment, Event, Workflow — each an exact value or a pattern. Patterns match the whole value, are case-sensitive, `*` matches any characters except `/`, and `**` matches any characters. Empty conditions are ignored. Repository is mandatory and its first path segment (owner or top-level group) MUST be literal.
- **FR-023**: Identity-token contents MUST be normalized per provider type as follows.

  | Normalized value | GitHub Actions | GitLab CI |
  |------------------|----------------|-----------|
  | Repository | repository (`owner/repo`) | project path (`group/subgroup/project`) |
  | Branch | for pull-request-class runs, the target branch; otherwise the branch the run is for; empty for tags and other non-branch refs | the branch the pipeline is for; for merge-request pipelines, the target branch if the token states it, otherwise empty |
  | Environment | deployment environment | deployment environment |
  | Event | triggering event name | pipeline source, with merge-request sources reported as `pull_request` |
  | Workflow | path of the workflow file | path of the CI configuration file |

- **FR-024**: A run is **pull-request-class** when its triggering event is any pull-request or merge-request event of its platform (on GitHub including events that run in the target repository's context on behalf of a pull request; on GitLab including merge-request and external-pull-request pipelines). Such runs are reported with Event `pull_request` and MUST match only rules whose Event condition is the exact value `pull_request`. Rules with an empty Event condition or an Event pattern MUST NOT match them.
- **FR-025**: A rule MAY set *Limit to*: a subset of the account's scope (fewer folders and/or fewer permissions). Saving MUST fail if it is not a subset. Tokens issued through the rule carry *Limit to*; without it they carry the account's scope.
- **FR-026**: A rule MUST set a token lifetime between 15 minutes and the controller maximum, default 1 hour. The controller maximum is an administrator setting, default 12 hours, range 15 minutes to 24 hours. A token's lifetime is the smaller of the rule's lifetime and the controller maximum at the time of issue.
- **FR-027**: The rule editor MUST show, next to Repository, how the name is read on each provider selected for the rule, and MUST warn that rules follow repository names.

#### Token exchange

- **FR-028**: The system MUST accept exchange requests as `POST /service-accounts/exchange` with a JSON body `{"account": "<service-account id>", "id_token": "<identity token>"}`, without a session and without a request-forgery token. No other authentication on the request has any effect on the outcome.
- **FR-029**: The identity token MUST be accepted only if: its issuer is the address of a registered provider; its signature verifies against that provider's current keys using a public-key signature method that provider publishes (unsigned tokens and shared-secret methods are never accepted); it carries an expiry and is within its validity period; and its audience is exactly this controller's address.
- **FR-030**: After verification the system MUST normalize the token (FR-023), then evaluate the account's rules in order and use the first rule that names the token's provider and whose conditions all match. On success the response is `{"token", "expires_at", "account", "rule"}`.
- **FR-031**: The same identity token MAY be exchanged more than once while valid. The system MAY return a previously issued token instead of a new one only if it was issued for the same account, through the same unchanged rule, with the same scope, for the same pipeline run on the same provider, and has at least 10 minutes left. A caller MUST never receive a token with a scope, lifetime or attribution other than what its own exchange would have produced.
- **FR-032**: If verification fails, the response MUST state which check failed (unknown issuer, signature, expired, not yet valid, audience) and MUST NOT reveal anything about the named account.
- **FR-033**: If verification succeeds but the account does not exist, is disabled, or has no matching rule, the response MUST be `403` with `no matching rule`, identical in all three cases.
- **FR-034**: Identity tokens and issued tokens MUST never be written to logs, history, or any stored record in usable form.
- **FR-035**: The exchange endpoint MUST limit request size and limit the rate of failed attempts and of provider key refreshes, such that 256 legitimate exchanges for one account within a minute still succeed.

#### Exchange history and rule tester

- **FR-036**: Each account MUST keep its last 200 exchange attempts made with correctly signed tokens from registered providers: time, provider, result, matched rule or, on failure, per rule the reason it did not match, the normalized values, and the complete contents of the identity token (including the platform's permanent repository and owner identifiers when present). Attempts that fail signature or issuer checks are counted in metrics but not recorded per account.
- **FR-037**: History entries MUST NOT contain a usable identity token (the signature is never retained) nor any issued token.
- **FR-038**: Repeated failed attempts with the same provider, repository and reason MUST be collapsed into one entry with a count and first/last times, so one source cannot evict the rest of the history.
- **FR-039**: Each history entry MUST offer *Re-test*, which evaluates the entry's recorded contents against the account's current rules and shows the rule that would match or the per-rule reasons, without issuing a token.
- **FR-040**: The Rule tester on the account page MUST take a pasted identity token, verify it as in FR-029, and show the matching rule or the per-rule reasons, without issuing a token, without storing the pasted token, and without recording a history entry.
- **FR-041**: Everyone who can read the folder MUST be able to view the Service accounts tab, account pages (scope, rules, static-token names and metadata, active exchanged tokens' metadata), exchange history and rule tester. They MUST NOT be able to change anything or see any token value. All values originating from identity tokens MUST be displayed as plain text.

#### Using tokens

- **FR-042**: Static and exchanged tokens MUST be accepted wherever personal API tokens are accepted today: remote API, build triggers, and the command-line interface over HTTP and WebSocket.
- **FR-043**: On every request, a service-account token MUST be refused if the account is disabled or deleted, if the token is expired or revoked, or, for exchanged tokens, if the rule it was issued through has been deleted or changed, the provider it came through has been removed, the account was created after the token was issued, or exchanged tokens were revoked for the account after it was issued.
- **FR-044**: On every request, what a service-account token may do is the token's scope **as limited by the account's current scope**: the action is allowed only if the item is in or below a granted folder (subject to FR-011) and the permission is in, or implied by, that grant, both in the token and in the account as it is now. Static tokens carry the account's current scope.
- **FR-045**: Outside its grants a service account MUST have only the minimal controller-level read access needed for the API root and command-line entry point to respond. It MUST have no other permission of any kind (no administration, agents, clouds, views, user directory, or other accounts' data), and MUST NOT inherit permissions given to "any authenticated user" or to any group by the controller's authorization configuration.
- **FR-046**: FR-044 and FR-045 MUST hold wherever a service account's identity is in effect, including when the controller's build-authorization configuration runs a build as the identity that started it.
- **FR-047**: Folder owners MUST be able to see an account's outstanding exchanged tokens (rule, provider, repository, branch, run, issued, expires — never the value) and revoke all exchanged tokens for the account at once. Revocation MUST survive a controller restart.
- **FR-048**: Administrators MUST be able to invalidate every exchanged token on the controller at once.
- **FR-049**: Exchanged tokens MUST remain valid across controller restarts until they expire or are revoked.

#### Attribution, audit and metrics

- **FR-050**: Builds started with a service-account token MUST record and display the account id and, for exchanged tokens, the provider, repository, branch, workflow and run id; for static tokens, the token name. The same MUST be available through the remote API.
- **FR-051**: Changes made with a service-account token MUST be attributed to the account id wherever the controller attributes changes to users.
- **FR-052**: Every authentication by a service account MUST be announced to the controller's security-event listeners in the same way as user authentications.
- **FR-053**: Every change to accounts, grants, rules, static tokens and providers MUST be recorded in the account's (or provider's) change history and in the controller log at the standard informational level with who, what and when. Failed exchanges MUST be logged at a debug level with the reason.
- **FR-054**: The system MUST expose counts of exchanges by provider and result, active service accounts, and token authentications by type (static, exchanged).

#### Administration and rollout

- **FR-055**: Administrators MUST be able to see every service account on the controller under *Manage Jenkins » Service Accounts* (id, folder, state, created by, last used, grants outside its own folder) and disable, enable or delete any of them.
- **FR-056**: *Import from user* (administrators only) MUST create a service account in a chosen folder from an existing user, proposing a scope from the item permissions that user currently holds in that folder for confirmation, never proposing global permissions, copying no credentials, and leaving the original user untouched.
- **FR-057**: Providers, the maximum token lifetime, and per-folder service accounts (scope and rules) MUST be declarable through the configuration-as-code integration when it is installed, by administrators only and with the validation of FR-014. Token values are never part of such configuration.
- **FR-058**: The feature ships enabled. Until an administrator registers a provider, exchange is unavailable; service accounts and static tokens work without any provider.
- **FR-059**: Human users, the security realm and the authorization strategy MUST behave exactly as before for requests not made by a service account.

#### Performance and resilience

- **FR-060**: Exchange MUST complete within 150 ms at the 95th percentile when the provider's keys are already held.
- **FR-061**: Checking a service-account token on an ordinary request, including the checks in FR-043 and FR-044, MUST NOT read or write persistent storage per request, and MUST sustain at least 4,000 authenticated automation calls per minute without measurable effect on other users.
- **FR-062**: 256 exchanges for the same account within one minute MUST all succeed.

### Key Entities *(include if feature involves data)*

- **Service account**: A non-human identity owned by one folder. Has id (`folder/name`), owning folder, scope, trust rules, enabled/disabled state, static tokens, creator and creation time, change history.
- **Grant**: One entry in a scope: a folder, a set of permissions, who granted it and when. The first grant is the owning folder.
- **Scope**: The ordered list of grants of an account; the upper bound of what any of its tokens can do.
- **Static token**: A named, expiring (≤ 90 days) secret for an account, shown once, with usage statistics. Carries the account's current scope.
- **Identity provider**: An administrator-registered issuer of pipeline identity tokens: display name, issuer address, type (GitHub Actions or GitLab CI), retrieved signing keys and refresh status.
- **Trust rule**: Belongs to an account. Name, providers it applies to, conditions on normalized values, optional *Limit to* (a subset of the scope), lifetime. Order within the account matters.
- **Normalized values**: Repository, Branch, Environment, Event and Workflow, derived from an identity token according to its provider's type.
- **Exchanged token**: A short-lived token issued through one rule for one pipeline run: account, effective scope, rule, provider, repository, branch, workflow, run id, issue and expiry times. Valid across restarts; subject to live checks against the account.
- **Exchange history entry**: A record of one (or a collapsed group of) exchange attempt(s): time, provider, result, matched rule or per-rule reasons, normalized values, token contents without anything usable as a credential.
- **Build attribution**: The record on a build of which account started it and, for keyless access, from which provider, repository, branch, workflow and run.
- **Controller settings**: Registered providers and the maximum token lifetime.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A folder owner can create a service account with a scope and a working static token in under 3 minutes, with zero administrator actions.
- **SC-002**: In testing, 100% of requests outside a token's scope are refused across the remote API, build triggers and the command-line interface (both transports), for every offered permission.
- **SC-003**: In testing, 0 pull-request or merge-request runs obtain a token through a rule that does not explicitly name the `pull_request` event, on both platforms, and 0 exchanges return a token with a scope, lifetime or attribution other than the caller's own rule would give.
- **SC-004**: After an account is disabled, a permission is removed, a rule is deleted or tokens are revoked, the very next request relying on it is refused (no grace period), for static and exchanged tokens alike.
- **SC-005**: A pipeline on GitHub Actions or GitLab CI can start a Jenkins job with no Jenkins secret stored on the CI platform.
- **SC-006**: 95% of exchanges complete in under 150 ms with provider keys already held, and 256 exchanges for one account within one minute all succeed.
- **SC-007**: A controller serving 4,000 service-account calls per minute performs no per-call persistent-storage access for token checking.
- **SC-008**: A token issued with a 12-hour lifetime still works after a controller restart, until its expiry.
- **SC-009**: A user with read-only access to a folder can determine why a failed exchange did not match (which rule, which condition, expected and actual value) in under 2 minutes without administrator help, and nothing they can see lets them obtain a token.
- **SC-010**: 100% of builds started by a service account show the account, and for keyless access the provider, repository, branch, workflow and run.
- **SC-011**: No user can cause a service account to hold a permission on an item that the user did not themselves hold there when granting it (verified for own folder, other folders, and restricted sub-folders).
- **SC-012**: Within two release cycles of adoption at design partners: median time to obtain a new bot identity falls from 3.5 working days to under 1 hour, and tickets tagged `auth/bot-accounts` and `auth/token-leak` fall by at least 50%.

## Assumptions

### Decisions that change the PRD's mechanisms (nobody was available to confirm; see the table near the top)

- **D1 — Token reuse is narrowed.** PRD FR-18's "one live token per account" is replaced by FR-031. The stated purpose (matrix fan-out must work without waste) is kept: jobs of one run share a token; different rules or runs never do.
- **D2 — Pull requests need an explicit rule.** G4 takes precedence over the §7.3 statement that a pull request is "recognized by the branch it targets". The target branch is still what Branch means inside a pull-request rule.
- **D3 — Rules name their providers.** PRD FR-11's "applies to whichever registered provider" is replaced by a per-rule provider selection (FR-021); one rule can still cover mirrors (S4).
- **D4 — No usable identity token in history.** Priya's need ("the exact token that was sent and what it contained") is met by keeping the complete contents and a *Re-test* action (FR-036 – FR-039); the Rule tester still accepts a pasted token.
- **D5 — Grants are checked where they apply.** FR-008 – FR-011 replace the own-folder-only check. Cross-folder grants (S2) remain self-service for permissions the granting user holds; no approval step by the other folder's owners is required, but they can see and remove the grant.
- **D6 — Live checks.** Exchanged tokens are checked against current account state on every request (FR-043, FR-044). The PRD's hot-path requirement is kept in the form "no per-request storage access" (FR-061); how account state is kept at hand is a planning matter.
- **D7 — Bots cannot manage bots** (FR-013).
- **Uniform refusal.** Unknown account, disabled account and no matching rule all answer `403 no matching rule` (FR-033), so the endpoint cannot be used to discover account ids. The folder's exchange history tells the team which it was.
- **Service accounts and the authorization strategy.** As the PRD states, the authorization strategy is not consulted to *give* service accounts permissions. FR-011, FR-045 and FR-046 bound the consequences: no access beyond what the granting human had, and nothing inherited from "authenticated users".
- **Usage statistics may lag** (FR-018) so that the per-request no-storage rule can hold for static tokens as well.

### PRD open questions, resolved for the first release

- The folder tab shows "last used" per account; no usage sparkline.
- Bitbucket Pipelines is not offered; only GitHub Actions and GitLab CI types.
- The name is "service account".
- The import helper does not offer to disable the old bot user; the administrator does that separately.

### Other assumptions

- "Folder" means any item that contains other items, as provided by the folder component the controller has installed; the base product alone has none. Service accounts cannot be owned by the controller root in this release.
- "Folder owner" means a human user holding Item/Configure on the folder; "folder member" means holding Item/Read. No new permission is introduced.
- Rule names are unique per account; patterns use the syntax in FR-022; matching is case-sensitive.
- Pull-request rules that set a Branch condition do not match on platforms whose identity token does not state the target branch; teams there leave Branch empty on pull-request rules.
- Pinning rules to a platform's permanent repository identifier is not offered in this release; the identifiers are shown in history and the editor warns about name reuse.
- A deleted account's builds keep their recorded attribution as text.
- Exchange-history contents (which may include the triggering person's login or e-mail as supplied by the platform) are acceptable to show to everyone who can read the folder.
- The components named in the PRD's system-design sections (§7, §8) are input to planning, not requirements of this specification, except where they are externally visible: the exchange endpoint and its request/response shape, the token usage methods, and the settings locations.
- Dates and milestones in the PRD (code freeze 23 Feb 2027, weekly on 2 Mar 2027, June 2027 LTS line) are delivery constraints tracked outside this specification.
