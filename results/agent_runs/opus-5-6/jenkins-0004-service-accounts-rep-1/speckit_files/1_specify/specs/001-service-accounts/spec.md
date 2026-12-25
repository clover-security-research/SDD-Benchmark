# Feature Specification: Service Accounts & Keyless Pipeline Access

**Feature Branch**: `001-service-accounts`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: PRD "Service Accounts & Keyless Pipeline Access" v1.3 — "Give teams first-class, folder-owned service accounts for their bots and scripts, with tokens that can do only what the team chose, and let GitHub Actions and GitLab CI pipelines call Jenkins with their own short-lived identity instead of a long-lived API token copied into a CI secret."

**Terms**

- **Folder owner**: a person holding Item/Configure on a folder. **Folder member**: a signed-in person holding Item/Read on it. **Administrator**: holds Overall/Administer.
- **ID token**: the short-lived signed identity a CI platform issues to a job.
- **Static token**: a service-account token created by hand. **Exchanged token**: a Jenkins token obtained by presenting an ID token.
- **Scope**: the folders, and the permissions in each, that a service account may use.
- **Pull-request run**: a CI run for a GitHub pull request or GitLab merge request (defined precisely in FR-034).

Where this specification differs from the PRD, the change and its reason are listed under *Assumptions › Changes from the PRD*.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a narrowly scoped bot without an admin ticket (Priority: P1)

Dana owns `team-payments/`. She opens *Service accounts » New*, names the account `deployer`, and picks Item/Read, Item/Build and Item/Cancel. She creates a static token with an expiry date and gives it to a script. The script can start and cancel jobs in the folder and nothing else.

**Why this priority**: This is the foundation for everything else, and on its own it replaces fake human accounts and over-powered tokens.

**Independent Test**: As a folder owner who is not an administrator, create an account and a token, then use the token over the remote API and the CLI for allowed and disallowed actions.

**Acceptance Scenarios**:

1. **Given** Dana owns `team-payments/`, **When** she creates `deployer` with Item/Read, Item/Build and Item/Cancel, **Then** `team-payments/deployer` appears in the folder's Service accounts tab, with no administrator action and no security-realm account.
2. **Given** a static token for that account, **When** a script starts a job in `team-payments/`, **Then** the build starts and names the service account as its cause.
3. **Given** the same token, **When** it is used to reconfigure that job, or to view a job outside the scope, **Then** the request is refused, over both the remote API and the CLI.
4. **Given** Dana lacks Item/Delete in `team-payments/`, **When** she saves an account whose scope includes it, **Then** the save fails, nothing changes, and the message names the folder and missing permission.
5. **Given** a static token was just created, **When** Dana leaves the page and returns, **Then** its value can no longer be displayed.
6. **Given** an account holds Item/Delete and Dana does not, **When** she tries to create a static token or add a trust rule for it, **Then** this is refused with the list of permissions she lacks.
7. **Given** a service account whose scope includes Item/Configure, **When** its token is used to create or change service accounts, trust rules or tokens, including ordinary user API tokens for itself, **Then** the request is refused.

---

### User Story 2 - Turn a bot off immediately (Priority: P1)

The `jira-sync` integration is retired, or a bot's token has leaked. Dana clicks *Disable*. Every token of that account stops working at once, including exchanged tokens already in use by pipelines.

**Why this priority**: Tokens may live up to 24 hours. Without immediate revocation, a leak cannot be contained, so tokens must not ship without this.

**Independent Test**: Obtain a static and an exchanged token, confirm both work, disable the account, and confirm the next request with each is refused.

**Acceptance Scenarios**:

1. **Given** working static and exchanged tokens, **When** the account is disabled, **Then** the next request with either is refused, and new exchanges are refused.
2. **Given** a live exchanged token, **When** Item/Build is removed from the account's scope, **Then** the next attempt to start a build with that token is refused.
3. **Given** a live exchanged token, **When** the trust rule that produced it is deleted, **Then** the next request with that token is refused, even if a new rule with the same name is created.
4. **Given** an account was disabled and re-enabled, **When** an exchanged token from before the disabling is used, **Then** it is refused; unexpired, unrevoked static tokens work again.
5. **Given** an account was deleted and another created with the same id, **When** any token of the first account is used, **Then** it is refused.
6. **Given** an account was disabled, **When** the controller restarts, **Then** its tokens remain refused.

---

### User Story 3 - Keyless access from GitHub Actions and GitLab CI (Priority: P1)

An administrator registers the GitHub Actions provider once. Omar adds a trust rule to `team-payments/deployer`: provider GitHub Actions, repository `brightline/payments-api`, branch `main`. His workflow presents its ID token and the account id to Jenkins, receives a short-lived token and starts the deploy job. No Jenkins secret is stored in GitHub.

**Why this priority**: This removes long-lived secrets from CI, the main cause of token leaks.

**Independent Test**: With a test issuer registered, present ID tokens with matching, non-matching, expired, wrongly signed and wrong-audience contents and verify each outcome.

**Acceptance Scenarios**:

1. **Given** the provider and rule exist, **When** a workflow on `main` of `brightline/payments-api` presents its ID token, **Then** it receives a token, its expiry, the account id and the matched rule's name.
2. **Given** that token, **When** it is used to start a job in scope, **Then** the build records the account, provider, repository, branch, workflow and run id.
3. **Given** an ID token that is expired, not yet valid, wrongly signed, from an unregistered issuer, or for another audience, **When** it is presented, **Then** no token is issued.
4. **Given** a still-valid ID token that was already exchanged, **When** a retried step presents it again, **Then** the exchange succeeds.
5. **Given** a token for the account was already issued through a different rule, **When** a pipeline exchanges, **Then** the token it receives carries only the scope, lifetime and identity of its own run and its own matched rule.

---

### User Story 4 - Pull requests cannot deploy (Priority: P1)

Omar adds a second rule: event `pull_request`, repository `brightline/payments-api`, limited to Item/Read and Item/Build on `team-payments/pr-checks`, lifetime 30 minutes. Pull-request workflows can start the check job and nothing else. The rule for `main` never serves them.

**Why this priority**: Pull-request code is unreviewed. Serving it with deploy rights would make keyless access unsafe.

**Independent Test**: Exchange with pull-request ID tokens targeting `main`, against rules with and without the pull-request event, from both providers.

**Acceptance Scenarios**:

1. **Given** only a rule for branch `main` with no event, **When** a pull-request run targeting `main` exchanges, **Then** it is refused, and the history explains that the rule does not apply to pull requests.
2. **Given** a rule whose event condition is the pattern `*`, **When** a pull-request run exchanges, **Then** that rule does not match.
3. **Given** both of Omar's rules and a live full-scope token issued to a `main` run, **When** a pull-request run exchanges, **Then** its token reaches only `team-payments/pr-checks` and expires within 30 minutes.
4. **Given** a merge request whose source branch is itself named `main`, **When** its GitLab pipeline exchanges, **Then** the rule for branch `main` does not match.
5. **Given** the pull-request token starts the check job and the controller runs builds as the user who triggered them, **When** that build acts on Jenkins, **Then** it has no more access than the pull-request token had.

---

### User Story 5 - Reach a shared folder owned by another team (Priority: P2)

`team-payments/deployer` must also start `platform/shared-deploy/k8s-rollout`. Dana clicks *Add folder*, picks `platform/shared-deploy`, and ticks Item/Read and Item/Build, both of which she holds there herself.

**Why this priority**: 9 of 11 design partners rely on shared folders, but accounts limited to their own folder are already useful.

**Independent Test**: Add a second folder as someone who does, and then someone who does not, hold the permissions there, and use the resulting token.

**Acceptance Scenarios**:

1. **Given** Dana holds Item/Read and Item/Build on `platform/shared-deploy`, **When** she adds that grant and saves, **Then** the account can start `k8s-rollout`.
2. **Given** Dana holds only Item/Read there, **When** she tries to grant Item/Build, **Then** the save fails and names that folder and Item/Build, even though she holds Item/Build in her own folder.
3. **Given** the account has no grant on `platform` itself, **When** it addresses the job by its normal path, **Then** the job is reachable, but `platform`'s configuration and other contents are not revealed.
4. **Given** the shared folder is deleted and another folder is later created with the same name, **When** the account addresses the new folder, **Then** access is refused.

---

### User Story 6 - Debug a failed exchange without an administrator (Priority: P2)

A workflow receives `403 no matching rule`. Priya, a folder member, opens the account's Exchange history, sees the claims Jenkins received and why each rule did not match, and tries a changed rule against that recorded attempt in the Rule tester. A folder owner then saves the change.

**Why this priority**: Without it, failures become support tickets, but exchanges work without it.

**Independent Test**: Cause a failed exchange, then as a folder member diagnose it and find a rule that would match, without the original ID token.

**Acceptance Scenarios**:

1. **Given** a verified ID token matched no rule, **When** Priya opens the history, **Then** they see time, provider, received and normalized claims, and one reason per rule.
2. **Given** any history entry, **When** it is viewed, exported or read from disk or a backup, **Then** it contains nothing that can be exchanged for, or used as, a Jenkins token.
3. **Given** a recorded attempt, **When** Priya tests it against the current rules or an unsaved draft rule, **Then** they see which rule would match; no token is issued and nothing is saved.
4. **Given** Priya pastes an ID token into the tester, **When** the result is shown, **Then** the token has not been stored or logged.
5. **Given** Priya is not a folder owner, **When** they try to save a rule, **Then** this is refused.
6. **Given** a stranger's repository submits thousands of non-matching ID tokens, **When** Priya opens the history, **Then** recent attempts from the team's repositories are still there.

---

### User Story 7 - One rule for a mirrored repository (Priority: P2)

Kestrel mirrors `kestrel/ledger` on GitHub and its own GitLab. Sven writes one rule for repository `kestrel/ledger`, branch `main`, and ticks both providers.

**Why this priority**: Saves duplicate rules; one rule per platform is a workable fallback.

**Independent Test**: Register three providers, select two in a rule, and exchange from all three.

**Acceptance Scenarios**:

1. **Given** a rule with both providers selected, **When** either platform's `main` pipeline exchanges, **Then** it gets a token.
2. **Given** GitLab.com is also registered but not selected, **When** a GitLab.com project named `kestrel/ledger` exchanges, **Then** the rule does not match.
3. **Given** an administrator registers a new provider, **When** its pipelines exchange, **Then** no existing rule matches them until a folder owner selects that provider.

---

### User Story 8 - Long releases and matrix fan-out (Priority: P2)

Sven's 7-hour release exchanges once for a 12-hour token and keeps working when the controller restarts. Another workflow's 256 matrix jobs all exchange within a minute.

**Why this priority**: Required for Kestrel's rollout, but shorter pipelines do not depend on it.

**Independent Test**: Use a token before and after a restart; run 256 exchanges for one account in one minute.

**Acceptance Scenarios**:

1. **Given** a rule with a 12-hour lifetime, **When** a pipeline exchanges, **Then** its token is valid for the full 12 hours, regardless of earlier exchanges.
2. **Given** a live exchanged token, **When** the controller restarts, **Then** the token still works with the same limits.
3. **Given** 256 matrix jobs of one run, **When** all exchange within one minute, **Then** all succeed and the history still shows earlier attempts.

---

### User Story 9 - Administer providers and see every account (Priority: P2)

An administrator registers GitHub Actions, GitLab.com, a self-hosted GitLab or a GitHub Enterprise Server, sets the maximum token lifetime, and reviews all service accounts on the controller.

**Why this priority**: Registering a provider is a prerequisite for User Story 3 and ships with it; the controller-wide overview can follow.

**Independent Test**: Register a preset and a self-hosted issuer, reject an invalid one, and view accounts across folders.

**Acceptance Scenarios**:

1. **Given** a new installation, **When** no provider is registered, **Then** every exchange is refused.
2. **Given** the presets, **When** the administrator picks GitHub Actions and saves, **Then** its keys are fetched and exchanges can begin.
3. **Given** an issuer that is unreachable, not HTTPS, already registered, or describes itself under another issuer name, **When** it is saved, **Then** the save fails with the reason.
4. **Given** a provider is removed, **When** a token obtained through it is used, **Then** it is refused.

---

### User Story 10 - Replace an existing bot user (Priority: P3)

An administrator picks *Import from user* for `deploy-bot`, chooses a folder, reviews the proposed scope, and creates the service account. The old user is untouched.

**Why this priority**: Eases adoption, but accounts can be created by hand.

**Independent Test**: Import a user holding both folder and global permissions and review the result.

**Acceptance Scenarios**:

1. **Given** `deploy-bot` has item and global permissions, **When** it is imported, **Then** only offered item permissions are proposed, the omitted ones are listed, and nothing is created until the administrator confirms.
2. **Given** the import is complete, **When** the old user is inspected, **Then** its account, permissions and tokens are unchanged and none of its tokens were copied.

### Edge Cases

- **A human user already has the id.** Account creation fails without changing that record. Conversely, a person whose realm id equals a service account's id cannot sign in as, or acquire, the account.
- **Folder renamed or moved.** Grants follow the folder. Accounts stay with their owning folder and their ids follow its new path; callers that send the id must be updated, while Bearer tokens keep working.
- **Folder deleted.** Its service accounts are deleted and their tokens stop working. Grants to it from elsewhere are removed.
- **Folder copied.** Service accounts are not copied.
- **An owner has stricter access on a nested item than on the folder.** A grant they cannot match throughout the folder fails to save; they can choose a narrower folder (FR-011).
- **The owner who created an account later loses access.** The account keeps its scope until someone changes it. Administrators can see and narrow every account.
- **Shared folder's owner objects to a grant.** They ask the account's folder owner or an administrator to remove it.
- **Provider unreachable during key refresh.** Last known keys are used for up to 24 hours, then exchanges for it fail with a clear reason.
- **Controller root URL not configured.** Exchanges are refused, and administrators see why. The audience is never inferred from the request.
- **Tag builds, or GitLab merge requests whose target branch is unknown.** They have no Branch; a rule with a Branch condition does not match.
- **The controller maximum lifetime is lowered below a rule's lifetime.** New tokens are capped; the rule editor shows the cap.
- **An unrecognised Bearer token.** It is left to any other installed authentication mechanism, so existing plugins keep working.
- **Account id unknown or account disabled during an exchange.** The caller sees the same answer as for "no matching rule"; no user record is created.
- **Builds already queued or running when an account is disabled.** They continue; the account can no longer act on them.

## Requirements *(mandatory)*

### Functional Requirements

#### Service accounts and ownership

- **FR-001**: Folder owners MUST be able to create service accounts in their folder. Administrators MUST be able to do so in every folder.
- **FR-002**: An account's id MUST be `<folder full name>/<name>`. Names MUST be unique within a folder under the controller's user-id comparison rules, and MUST NOT contain `/`, `:`, control characters or reserved user names.
- **FR-003**: Creation MUST fail if any user record with that id exists, and MUST NOT modify that record. The system MUST prevent a security-realm login from using a service account's id.
- **FR-004**: A service account MUST have no password, no interactive sign-in and no UI session, and MUST NOT appear in the security realm. It MUST be identified as a service account wherever users are shown.
- **FR-005**: Folder owners MUST be able to edit, disable, re-enable and delete the folder's accounts.
- **FR-006**: Service accounts MUST NOT be able to create, change, enable, disable or delete any service account, trust rule or token. This includes their own user record, for which they MUST NOT get the self-administration rights human users have. No other API-token mechanism may issue tokens for a service account.
- **FR-007**: Accounts and grants MUST follow folder renames and moves, and MUST be removed when the folder is deleted. A later folder or account with the same name MUST NOT inherit any access or tokens.

#### Scope and delegation

- **FR-008**: A scope MUST be an ordered list of grants, each a folder and a set of permissions. The first grant MUST be the account's own folder; its permission set MAY be empty when other grants exist.
- **FR-009**: Offered permissions MUST be exactly: Item/Read, Item/Discover, Item/Build, Item/Cancel, Item/Workspace, Item/Configure, Item/Create, Item/Delete, Run/Update, Run/Delete, Run/Replay, Run/Artifacts, and Credentials/View when the Credentials plugin is installed. Those whose plugin is absent or which are disabled on the controller are not offered. Any other permission MUST be rejected however it is submitted.
- **FR-010**: The *Add folder* picker MUST list only folders the current person can see.
- **FR-011**: Saving a grant MUST require that the person saving holds every permission in it **on that grant's folder** and on everything currently below that folder. This MUST be enforced for every grant, on every way of saving, not only in the editor.
- **FR-012**: The FR-011 check MUST cover the account's whole resulting scope whenever someone creates an account, widens its scope, adds or changes a trust rule, creates a static token, or re-enables the account. Disabling, deleting, revoking, and purely narrowing changes MUST NOT require it.
- **FR-013**: A refused save MUST change nothing and MUST list the missing permissions by folder, without naming items the person cannot see.

#### What a token can do

- **FR-014**: A service-account request MUST be allowed an item permission only when the item is in or below a grant's folder and the permission is in, or implied by one in, that grant. All else MUST be refused, except Overall/Read. The controller's authorization strategy MUST NOT add to this.
- **FR-015**: Items in a granted folder MUST be reachable by their normal path. For parent folders outside the scope, only what is needed to resolve that path may be exposed: no configuration and no listing of other contents.
- **FR-016**: The FR-014 limit MUST hold wherever tokens are accepted: remote API, build triggers, and CLI over HTTP and WebSocket.
- **FR-017**: On every request, an exchanged token's effective access MUST be the overlap of the access it was issued with, the account's current scope, and the issuing rule's current *Limit to*. Widening an account or rule MUST NOT widen tokens already issued.
- **FR-018**: A static token MUST carry the account's current scope.
- **FR-019**: Every use of a token MUST be refused if the account is disabled or deleted. An exchanged token MUST also be refused if its issuing rule was deleted, if that rule was changed so that the run's provider and recorded claims no longer match, or if its provider was removed.
- **FR-020**: Changes under FR-017 to FR-019 MUST apply to the next request or permission decision after the change is saved, including on already open CLI connections, and MUST survive restarts.
- **FR-021**: Disabling MUST permanently invalidate all exchanged tokens issued before it, even after re-enabling. Re-enabling restores only unexpired, unrevoked static tokens.
- **FR-022**: Where the controller runs builds as the triggering user, a build started with a service-account token MUST NOT gain more access than that token had. Other build-authorization behaviour is unchanged.

#### Static tokens

- **FR-023**: Folder owners MUST be able to create named static tokens and revoke them individually. An expiry MUST be required, at most 90 days ahead (default 30), and enforced by the server.
- **FR-024**: A static token's value MUST be shown once and stored only in hashed form, using the format and hashing of existing user API tokens.
- **FR-025**: Creation date, expiry, last use and use count MUST be shown per static token. Recording usage MUST NOT cause a storage write per request; it may lag by up to 5 minutes.

#### Identity providers

- **FR-026**: Administrators MUST be able to register, edit and remove providers, each with a display name, issuer URL and type (GitHub Actions or GitLab CI), with one-click presets for `https://token.actions.githubusercontent.com` and `https://gitlab.com`. None is registered by default.
- **FR-027**: Issuer and key locations MUST use HTTPS, an issuer MUST be registered at most once, and the provider's published issuer MUST equal the registered one exactly. Otherwise the save MUST fail with the reason.
- **FR-028**: Provider keys MUST be fetched on save and refreshed hourly through the controller's configured proxy. An unknown key id MUST trigger at most one refresh, limited so that unauthenticated callers cannot cause repeated outbound requests. If refresh fails, last known keys MAY be used for up to 24 hours.
- **FR-029**: Administrators MUST be able to set the controller's maximum exchanged-token lifetime from 15 minutes to 24 hours (default 12 hours).

#### Trust rules

- **FR-030**: A trust rule MUST have a name unique in the account, one or more explicitly selected providers, and a Repository condition; it MAY have Branch, Environment, Event and Workflow conditions. All set conditions MUST match. Empty conditions are ignored, except that FR-034 always applies.
- **FR-031**: A new provider MUST NOT be added to existing rules automatically. The editor MUST show the repository name as written on each selected provider and warn that a same-named repository on another platform may belong to someone else.
- **FR-032**: Conditions MUST be exact values or patterns, compared case-sensitively over the whole value. `*` matches within one `/`-separated segment and `**` across segments. The first segment of Repository MUST be literal. The editor MUST warn when a rule has no Branch, Environment or Event condition.
- **FR-033**: Claims MUST be normalized as follows. A missing value never satisfies a set condition.

  | Normalized claim | GitHub Actions | GitLab CI |
  |---|---|---|
  | Repository | `repository` | `project_path` |
  | Branch | Pull-request run: the target branch (`base_ref`). Otherwise `ref` without `refs/heads/`, only when it is a branch | `ref` when `ref_type` is `branch` and the run is not a pull-request run; otherwise missing |
  | Environment | `environment` | `environment` |
  | Event | `event_name` | `pipeline_source`, with `merge_request_event` shown as `pull_request` |
  | Workflow | file path in `workflow_ref` | file path in `ci_config_ref_uri` |

- **FR-034**: A run MUST be treated as a pull-request run if **any** signal says so: a pull-request or merge-request event of any kind (including `pull_request_target`, pull-request reviews and GitLab external pull requests), a populated target or source pull-request branch, or a pull-request or merge-request ref. If a run was started by another pipeline and its claims do not establish a plain branch or tag ref, it MUST also be treated as one.
- **FR-035**: A pull-request run MUST match only rules whose Event condition is the exact name of a pull-request event equal to the run's normalized event. An empty Event or a pattern MUST NOT match it. Refusals MUST state this reason in the history.
- **FR-036**: A rule MAY have a *Limit to*, which MUST be a subset of the account's scope. If the scope is later narrowed, *Limit to* never grants what was removed. An emptied *Limit to* MUST mean no access, never full access.
- **FR-037**: A rule MUST set a token lifetime from 15 minutes to the controller maximum (default 1 hour).
- **FR-038**: Rules MUST be evaluated in their displayed order, first match wins, and owners MUST be able to reorder them.

#### Token exchange

- **FR-039**: The system MUST offer `POST /service-accounts/exchange`, accepting JSON `{"account", "id_token"}` with no session and no crumb, and returning JSON `{"token", "expires_at", "account", "rule"}` marked as not cacheable. ID tokens MUST NOT be accepted in URLs.
- **FR-040**: Before any claim is trusted, the system MUST verify that: the issuer is registered; the signature is valid under that issuer's published keys with an asymmetric algorithm; the token has an expiry and is within its validity period, allowing 60 seconds of clock difference; and the controller's configured root URL is its only audience, ignoring a trailing slash.
- **FR-041**: Malformed requests MUST receive `400` and ID tokens failing verification `401` with a reason category. A verified token MUST receive the same `403 no matching rule` whether the account does not exist, is disabled, or has no matching rule.
- **FR-042**: The same ID token MUST be exchangeable repeatedly while valid.
- **FR-043**: Each successful exchange MUST return a token issued for that exchange alone, carrying the scope, full lifetime and identity from its own matched rule and ID token. A token MUST NOT be returned to any other exchange.
- **FR-044**: Exchanged tokens MUST be tamper-evident, MUST expire at the stated time and MUST stay valid across restarts, subject to FR-019.
- **FR-045**: The endpoint MUST bound request size and limit repeated failures so that unauthenticated callers cannot exhaust controller resources, while still meeting SC-006.

#### Using tokens and attribution

- **FR-046**: Both token types MUST be accepted as HTTP Basic (account id as user name) and `Authorization: Bearer`, on every path that accepts user API tokens today, with the same crumb exemption and without creating a session.
- **FR-047**: An expired, revoked or invalid credential presented for a service account MUST be refused outright; it MUST NOT fall back to anonymous access or be passed to the security realm. Bearer values not recognisable as service-account tokens MUST be left for other mechanisms.
- **FR-048**: Builds started with a service-account token MUST record the account id and, for exchanged tokens, provider, repository, branch, workflow and run id.
- **FR-049**: Other changes made with a service-account token MUST be attributable to the account and, for exchanged tokens, to the provider, repository, branch and run, in the controller's log.

#### History, tester and visibility

- **FR-050**: Folder members MUST be able to view the Service accounts tab, scopes, trust rules, static-token metadata, live exchanged tokens (by run, never their values), exchange history and Rule tester. Anonymous visitors MUST NOT, even when the folder is public. Folders the viewer cannot see MUST be shown without their names.
- **FR-051**: Each account MUST keep its last 200 exchange-history entries across restarts: time, provider, result, matched rule or the reason each rule failed, and the normalized and raw claims. Exchanges with the same run and result MUST be combined into one entry with a count.
- **FR-052**: ID tokens and Jenkins tokens MUST NOT be stored in the history or written to logs, errors or metrics, in full or in any usable form. Claims carrying a person's email address MUST be masked.
- **FR-053**: Attempts that fail verification MUST be kept separately from verified ones, bounded, marked unverified and shown only with their time and reason category. Neither these nor failures from repositories that no rule of the account matches may displace other history.
- **FR-054**: The Rule tester MUST accept a recorded attempt or a pasted ID token. It MUST verify a pasted token as in FR-040 and show the matching rule or per-rule reasons, against saved rules or an unsaved draft. It MUST NOT issue a token, store or log the pasted token, or change anything. A recorded attempt MUST be labelled as previously verified.
- **FR-055**: Claims and other externally supplied values MUST be displayed as plain text everywhere, including build causes and logs.
- **FR-056**: Creation, changes, disabling, deletion, and token creation and revocation MUST be recorded in the account's change history and the controller's log: who, what, when.

#### Administration, configuration and operation

- **FR-057**: *Manage Jenkins » Service Accounts* MUST let administrators view and manage all accounts, with every folder each one can reach.
- **FR-058**: *Import from user* MUST let administrators create an account in a chosen folder from an existing user, as described in User Story 10. FR-003 applies.
- **FR-059**: Providers, the maximum lifetime, and accounts with their scopes and rules MUST be configurable through Configuration as Code under the same validation as the UI. Token values MUST NOT be configurable or exported.
- **FR-060**: The system MUST count exchanges by provider and result, active accounts, and token authentications by type. It MUST notify existing security listeners of each service-account authentication, and log failed exchanges with their reason at a diagnostic level.
- **FR-061**: Checking a token on a request MUST NOT read or write any persisted user configuration.
- **FR-062**: Authentication, authorization and API tokens of human users MUST be unchanged.

### Key Entities

- **Service account**: a non-human identity owned by one folder. Has an id, a permanent internal identity distinguishing it from later accounts with the same id, a scope, trust rules, enabled state, creator and creation time.
- **Grant**: a folder and the permissions allowed in and below it.
- **Trust rule**: decides which CI runs may act as the account. Has a permanent identity, name, order, selected providers, conditions, optional *Limit to* and token lifetime.
- **Identity provider**: a trusted CI platform issuer. Has a display name, issuer URL, type and current keys.
- **Static token**: a hashed credential of one account. Has a name, creation date, expiry and usage.
- **Exchanged token**: a short-lived credential of one CI run. Tied to the account, issuing rule, provider, normalized claims, run, granted access, issue time and expiry.
- **Exchange-history entry**: the outcome of one or more identical attempts, without the ID token.
- **Service-account build cause**: records which account, and for keyless access which CI run, started a build.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A folder owner can create a scoped service account and make a first successful call in under 5 minutes, with no administrator involved (today's median is 3.5 working days).
- **SC-002**: In tests covering every offered permission on every accepted access path, 100% of out-of-scope actions are refused and 100% of in-scope actions succeed.
- **SC-003**: No tested sequence of actions lets a folder owner give a service account, or obtain through one, a permission they do not hold on the affected folder at that time.
- **SC-004**: After disabling an account, removing a permission or deleting a rule, 100% of subsequent requests reflect the change, with no waiting period.
- **SC-005**: Across all pull-request event types on both platforms, no run obtains a token through a rule that does not explicitly name its pull-request event.
- **SC-006**: 256 exchanges for one account within one minute all succeed, and 95% of exchanges complete in under 150 ms when provider keys are already loaded.
- **SC-007**: A controller sustains 4,000 service-account calls a minute with no storage write or persisted user-configuration read per call.
- **SC-008**: A 12-hour token stays usable for its full lifetime across at least one controller restart.
- **SC-009**: A folder member can identify why a verified exchange failed in under 5 minutes, without an administrator or the original ID token.
- **SC-010**: Inspection of history, logs, configuration exports and backups finds no usable ID token or Jenkins token value.
- **SC-011**: 100% of builds started by service accounts show the account, and 100% of keyless ones also show provider, repository, workflow and run, plus branch where the platform supplies one.
- **SC-012**: Both rollout design partners (Halvorsen, Kestrel) run at least one production pipeline this way by the end of April 2027, and Kestrel's has no static Jenkins secret in CI.

## Assumptions

### Changes from the PRD

The PRD contradicts its own goals in these places. This specification follows the goals; the product manager and engineering lead should confirm these changes at design review.

| PRD | Specified instead | Reason |
|---|---|---|
| FR-18: one live exchanged token shared per account | A separate token per exchange (FR-043) | Sharing would hand a pull-request run the `main` rule's token (against G4), misattribute runs (G6), and could give a 7-hour release a token with 10 minutes left (S9). Issuing self-contained tokens is cheap, so fan-out still works. |
| §7.2: only signature and expiry checked | Current account, rule and provider state also checked (FR-017 to FR-021) | Otherwise a disabled bot keeps working for up to 24 hours (G5). The state can be held in memory, preserving the hot path. |
| §9: saver's permissions checked only in the account's folder | Checked in every granted folder and below; also on tokens, rules and re-enabling (FR-011, FR-012) | Otherwise any folder owner could gain rights in another team's folder (G2). |
| FR-23: ID token stored and shown to folder members | Claims stored; the tester replays recorded attempts (FR-051 to FR-054) | A stored ID token is a live credential any reader could exchange (FR-17). Priya still sees what was sent and can re-test it. |
| §7.3 and FR-10: `base_ref` used as Branch, empty Event ignored | Pull-request runs need an exact pull-request Event (FR-034, FR-035) | Otherwise a rule for `main` matches pull requests into `main` (G4). |
| FR-11: rules apply to all registered providers | Rules list their providers; one rule can list several (FR-030, FR-031) | The same `owner/repo` can belong to a stranger on another platform. S4 still needs only one rule. |
| S7: a folder member "adjusts the rule" | Members test a draft; an owner saves (FR-054) | FR-25 reserves changes for owners. |
| FR-25: everyone with Item/Read sees history | Signed-in people only (FR-050) | On public controllers, private repository names would be exposed to anyone. |

### Decisions on open questions

- The tab shows "last used" and a count, with no sparkline.
- Bitbucket Pipelines is not in the first release.
- The name is "service account".
- Import does not offer to disable the old user; it reminds the administrator to do so.

### Other assumptions

- GitLab ID tokens do not carry a merge request's target branch, so rules for GitLab merge requests must omit Branch.
- Repository trust is by name. If a repository is renamed or deleted, owners must update rules promptly; pinning to platform repository ids is a possible later addition.
- Delegation is checked when saved, not continuously. Permission restrictions added below a granted folder later do not narrow existing accounts.
- Granting Item/Configure lets a bot change what jobs do, as it does for people. The scope editor warns about this.
- Lowering the maximum lifetime affects only new tokens; disabling the account ends existing ones.
- Moving a folder does not re-check the scopes of its accounts.

### Scope and dependencies

- Out of scope: global permissions for service accounts, interactive sign-in, issuing ID tokens from Jenkins, changes to human authentication or authorization, changes to configured build authorization, accounts outside a folder, and Bearer support for human users' tokens.
- Folders, Credentials and Configuration as Code come from plugins, not from this repository. Service accounts need the Folders plugin; the other integrations appear only when their plugins are installed. Planning must decide what lives in core and what needs plugin changes.
- Bearer authentication is new to Jenkins core, although the PRD describes it as existing behaviour.
- Existing behaviours that conflict with requirements and need attention in planning: users automatically have full control of their own record (FR-006), API-token usage is saved on every use (FR-025), and nested items cannot be reached without read access to each parent folder (FR-015).
- The PRD's §7–§8 design (component split, `jsa_`-prefixed HMAC-signed tokens keyed from the controller's secrets, reuse of the API-token store) remains the input to planning, except where the table above changes it.
- The controller has a correct root URL, is served over HTTPS, has a reasonably accurate clock, and can reach its providers.
- Delivery: feature flag until complete, enabled in the weekly targeted for 2 March 2027 (code freeze 23 February 2027), LTS baseline June 2027.
