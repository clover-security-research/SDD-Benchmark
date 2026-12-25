# Feature Specification: Service Accounts & Keyless Pipeline Access

**Feature Branch**: `001-service-accounts-keyless-access` (no branch was created: the working copy is on a detached HEAD and no branch hook is registered)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD v1.3 — Service Accounts & Keyless Pipeline Access: folder-owned service accounts for bots and scripts with tokens limited to a chosen scope, and keyless access for GitHub Actions and GitLab CI pipelines using the short-lived identity their platform already issues."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Folder owner creates a least-privilege bot with a static token (Priority: P1)

A folder owner (Dana) opens the folder's Service accounts tab, creates `deployer`, and picks the permissions it needs in the folder (read, build, cancel). She can optionally add other folders, such as a shared deploy folder owned by another team, each with its own permission set. She creates a static token with a name and an expiry (at most 90 days) and copies the value, which is shown once. A script uses it as it would a user API token. The token can do only what the scope lists.

**Why this priority**: This is the MVP. It removes the administrator ticket and the over-powered bot token. It works with no CI provider configured.

**Independent Test**: Create `team-payments/deployer` with read/build/cancel on its folder and read/build on a shared folder. Use its static token to start a job in each folder (succeeds). Then try to reconfigure a job, start a job in an ungranted folder, and open an administrative page (all denied).

**Acceptance Scenarios**:

1. **Given** a folder owner, **When** they create account `deployer` in `team-payments`, **Then** it appears as `team-payments/deployer` and no security-realm user or authorization-matrix entry is needed.
2. **Given** an account with Read+Build on its own folder, **When** its token is used to configure a job in that folder, **Then** the request is denied.
3. **Given** a grant on folder `platform/shared-deploy`, **When** the token starts a job there, **Then** it succeeds. **When** it touches a sibling folder with no grant, **Then** it is denied or the item is invisible.
4. **Given** the saver lacks some scope permission in a folder, **When** they save, **Then** saving fails and lists the missing permissions. This applies to every folder in the scope, not only the account's own.
5. **Given** a created static token, **When** the page is reloaded, **Then** the value is no longer visible. Last-use information is.
6. **Given** a static token past its expiry or revoked, **When** it is used, **Then** it is rejected.
7. **Given** two accounts named `deployer` in one folder, **When** the second is created, **Then** it is refused.

---

### User Story 2 - Keyless access from GitHub Actions (Priority: P1)

An administrator registers GitHub Actions as a workload identity provider (one click via preset). A folder owner (Omar) adds a trust rule to `team-payments/deployer` (repository `brightline/payments-api`, branch `main`). The workflow presents its ID token (audience = the controller's root URL) to the exchange endpoint and receives a short-lived Jenkins token. It uses that token to start the deploy job. No static Jenkins secret is stored in CI.

**Why this priority**: The core of the keyless goal and the main reason for the feature.

**Independent Test**: With a valid GitHub-style ID token from the registered issuer for `brightline/payments-api` on `main`, exchange it. The response has the token, expiry, account and rule name. The token starts the deploy job. A token for another repository gets `403 no matching rule`.

**Acceptance Scenarios**:

1. **Given** a registered provider and a matching rule, **When** a valid ID token is posted with the account id, **Then** the response contains token, expiry, account and rule name.
2. **Given** a token with the wrong audience, an expired or not-yet-valid token, a bad signature, or an unregistered issuer, **When** it is posted, **Then** no Jenkins token is issued.
3. **Given** a valid token that matches no rule, **When** it is posted, **Then** the response is `403` with `no matching rule`.
4. **Given** a successful exchange, **When** the same ID token is exchanged again while valid (re-run step, retry after network error), **Then** it succeeds again.
5. **Given** the issued token's lifetime is the matched rule's lifetime (never more than the controller maximum), **When** it expires, **Then** it is rejected.

---

### User Story 3 - Pull requests cannot reach deploy rules (Priority: P1)

Pipelines run for a pull request or merge request match only rules that explicitly name the pull-request event. A deploy rule written for `main` never serves PR code. A separate PR rule can give a narrower scope (for example read+build on one PR-check job only) and a shorter lifetime.

**Why this priority**: It stops untrusted code from deploying.

**Independent Test**: Account has Rule A (repo, branch `main`) and Rule B (event `pull_request`, repo, limited scope, 30 min). A push-to-`main` token matches A. A PR-into-`main` token matches B and only B. With Rule B deleted, the PR token gets `no matching rule`.

**Acceptance Scenarios**:

1. **Given** a rule with branch `main` and no event condition, **When** a PR/merge-request pipeline targeting `main` exchanges, **Then** that rule does not match.
2. **Given** a rule with event `pull_request`, **When** a PR pipeline matches it, **Then** the token carries only the rule's *Limit to* scope and the rule's lifetime.
3. **Given** a GitLab merge-request pipeline, **When** it is normalized, **Then** its event is `pull_request`, so the same rules apply.
4. **Given** the other PR-style events (for example `pull_request_target`), **When** they exchange, **Then** they are treated as pull-request events too.

---

### User Story 4 - One rule for mirrored repositories on GitHub and GitLab (Priority: P2)

A rule is written once per repository against normalized claims (repository, branch, environment, event, workflow). It applies to the providers the owner selects. The editor shows how the repository name is written on each registered provider. Both GitLab.com and GitHub pipelines for `kestrel/ledger` on `main` get tokens from the one rule.

**Why this priority**: A core ask from design partners. A deploy works without it because per-platform rules do.

**Independent Test**: Register both presets. One rule selects both providers. Tokens from each platform for the same repository and branch both match it. A token from a provider the rule doesn't select doesn't.

**Acceptance Scenarios**:

1. **Given** one rule for both providers, **When** GitHub and GitLab tokens for the repository and `main` exchange, **Then** both match.
2. **Given** a rule with branch `release/*`, **When** tokens for `release/1.2`, `main` and a tag run exchange, **Then** only `release/1.2` matches. A tag or other non-branch ref has no branch and never matches a branch condition.
3. **Given** a rule that sets no repository, **When** it is saved, **Then** saving is refused.
4. **Given** a rule that selects no provider, **When** it is saved, **Then** saving is refused.

---

### User Story 5 - Debug a failing exchange without an administrator (Priority: P2)

A folder member (Priya) opens the account's exchange history. Each failed attempt shows the claims Jenkins received and why each rule didn't match. She pastes an ID token into the Rule tester, which shows which rule would match without issuing a token. She asks an owner to adjust the rule, and she re-tests.

**Why this priority**: Without this, every failed pipeline becomes an administrator ticket (G7).

**Independent Test**: Cause a failed exchange. As a member with only read access, find it in the history with per-rule reasons. Paste a token in the tester and see the match result with no token issued. Confirm the member cannot edit anything.

**Acceptance Scenarios**:

1. **Given** a failed exchange from a registered provider, **When** a member opens the history, **Then** they see time, provider, result, normalized and raw claims, and the reason each rule failed.
2. **Given** the Rule tester, **When** a member pastes a valid ID token, **Then** the matching rule (or each non-matching reason) is shown and no token is issued and nothing is added to the live token set.
3. **Given** a rule has changed, **When** a member re-tests a recorded history entry, **Then** the current rules are evaluated against its recorded claims even if the ID token has expired.
4. **Given** more than 200 attempts, **When** history is viewed, **Then** only the most recent 200 are kept.
5. **Given** a user without read access to the folder, **When** they request the tab, **Then** it is denied.

---

### User Story 6 - Turn a bot off immediately (Priority: P2)

A folder owner clicks Disable on an account. From that moment its static tokens and all exchanged tokens already in the field are rejected, and no new exchange succeeds. Re-enabling restores static tokens that have not expired. Removing a permission or a folder from the scope, or deleting a rule, also applies at once to tokens already issued. Deleting the account removes it and all its tokens.

**Why this priority**: The "one click off" promise is the main safety net. Tokens that outlive revocation would make the feature unsafe.

**Independent Test**: Issue an exchanged token and a static token. Disable the account: both fail on the next request. Re-enable. Remove Build from the scope: an existing exchanged token can no longer build. Delete the rule it came through: the token stops working.

**Acceptance Scenarios**:

1. **Given** an exchanged token still valid, **When** the account is disabled, **Then** the next request with it is rejected.
2. **Given** an exchanged token carrying a permission later removed from the account scope, **When** it is used, **Then** it cannot use that permission.
3. **Given** a token issued via a rule, **When** that rule is deleted, **Then** the token is rejected.
4. **Given** a rule is edited so that its scope or lifetime changes, **When** an older token is used, **Then** it never exceeds the rule's current scope.
5. **Given** a controller restart, **When** the above state is checked, **Then** it is unchanged.
6. **Given** a folder owner, **When** they view the account's active exchanged tokens, **Then** they can revoke them without disabling the account.

---

### User Story 7 - Long releases and large matrices (Priority: P2)

A pipeline exchanges once for a long-lived token (up to the controller maximum, default 12 hours) and keeps working through a controller restart. A workflow that fans out into 256 matrix jobs exchanges from all of them within a minute, and the jobs from one run share one token instead of minting 256.

**Why this priority**: Required by the Kestrel production rollout, but it builds on stories 2 and 3.

**Independent Test**: Fire 256 concurrent exchanges from one run for the same account and rule: all succeed and share a token. Restart the controller mid-validity: the token is still accepted.

**Acceptance Scenarios**:

1. **Given** an existing token for the same account, rule and run with at least 10 minutes left, **When** another exchange arrives, **Then** that token is returned.
2. **Given** an existing token with less than 10 minutes left, **When** an exchange arrives, **Then** a new token is issued.
3. **Given** an existing token issued under another rule (broader scope), another repository, another branch or another run, **When** an exchange arrives for a different caller identity, **Then** that token is never returned. A caller only ever receives a token carrying the scope and attribution of the rule and run that caller matched.
4. **Given** 256 near-simultaneous exchanges for one account and run, **Then** all succeed.

---

### User Story 8 - Attribution of builds and changes (Priority: P3)

A build started by a service account is shown as started by that account. For keyless access it also records provider, repository, branch, workflow and run. Changes to accounts, rules, scopes and tokens record who did what and when, and appear in the account's own history and in the controller log.

**Why this priority**: Accountability (G6). The feature works without it, but it must ship in the first release.

**Independent Test**: Start a build with each token type and check the cause. Edit a rule and check the change record.

**Acceptance Scenarios**:

1. **Given** a build started with an exchanged token, **When** its causes are viewed, **Then** they show account, provider, repository, branch, workflow and run id.
2. **Given** a build started with a static token, **Then** only the account id is shown.
3. **Given** an owner edits a rule or revokes a token, **Then** a change record (who, what, when) is visible on the account and logged.

---

### User Story 9 - Administrator manages providers, limits and migration (Priority: P3)

The administrator registers identity providers (presets for GitHub Actions and GitLab.com; custom GitLab and GitHub Enterprise Server issuers), sets the controller-wide maximum token lifetime (default 12 hours, range 15 minutes–24 hours), and sees every service account on the controller. An *Import from user* helper creates a service account from an existing bot user and proposes a scope from that user's permissions in the chosen folder. The old user is not changed. Providers and accounts can be defined through configuration-as-code.

**Why this priority**: Setup and adoption. Nothing else works without a provider, but it is a one-time step.

**Independent Test**: Add a preset provider and confirm its keys load. Lower the maximum lifetime and confirm that exchanges are capped. Import a bot user and confirm the proposed scope and that the old user is untouched.

**Acceptance Scenarios**:

1. **Given** a new provider is saved, **Then** its keys are fetched immediately (through the configured proxy) and refreshed hourly. A provider whose discovery or keys can't be fetched is reported to the admin at save time.
2. **Given** an unknown key id in a token, **When** it is exchanged, **Then** the keys are refreshed once before the token is rejected.
3. **Given** no provider is registered, **Then** exchanges are refused and static-token accounts still work.
4. **Given** the maximum lifetime is lowered below an existing rule's lifetime, **Then** new tokens and tokens already issued are capped to the new maximum.
5. **Given** an import, **Then** the proposal is bounded by what the importer holds, and the importer can edit it before saving.

---

### Edge Cases

- An unauthenticated caller floods the exchange endpoint with junk or with tokens for random accounts: junk and unverified attempts must not fill the account's history, and the endpoint must not reveal whether an account exists or is disabled to an unverified caller.
- A token whose issuer is registered but whose signature or audience is wrong is rejected and recorded only if it was cryptographically verified.
- Root URL not configured: exchanges are refused with a clear administrator-facing message.
- A folder is renamed or moved: its accounts keep working under the new ids, and grants that name it follow. A folder is deleted: its accounts and tokens are removed, and grants to that folder in other accounts are dropped.
- A granted shared folder is deleted: the grant disappears and the account does not gain access to anything new.
- A human user can never authenticate as, or be mistaken for, a service account, even if a security-realm user id equals a service-account id.
- Service accounts cannot sign in interactively, cannot appear in the authorization matrix, and cannot manage service accounts, rules or tokens themselves.
- The Item/Configure permission in a scope lets a bot alter pipelines in that folder. The scope editor flags powerful permissions (Configure, Create, Delete, Credentials/View).
- A user holding folder rights who is later demoted: the accounts they created keep their scope, but the user can no longer edit them.
- Two rules both match: the first in order wins, and the rule order is visible and editable.
- Branch glob semantics: `*` matches within a path segment pattern as written (`release/*` matches `release/1.2`), matching is case-sensitive, and empty conditions are ignored.
- A repository renamed or transferred on the CI platform can end up matching a rule (or stop matching). This is documented as an operational caveat.
- A failure in the history store or provider key fetch must not block valid exchanges that need neither.

## Requirements *(mandatory)*

### Functional Requirements

**Service accounts**

- **FR-001**: A folder owner (Item/Configure on the folder) MUST be able to create a service account in the folder. Its id is `<folder full name>/<name>`, unique within the folder. No administrator, security-realm account or authorization-matrix entry is involved.
- **FR-002**: A service account MUST have no password, MUST NOT sign in interactively, MUST NOT appear in the security realm, and MUST NOT be creatable or impersonated by a human user whose id happens to match.
- **FR-003**: A service account MUST have an ordered scope of grants (folder + set of item permissions). The first grant is always its own folder. Further folders, including folders owned by other teams, can be added from a picker listing every folder the editor can see.
- **FR-004**: The editor MUST offer only these permissions: Item/Read, Discover, Build, Cancel, Workspace, Configure, Create, Delete; Run/Update, Delete, Replay, Artifacts; and Credentials/View when the credentials capability is installed. Global permissions MUST NOT be offered or grantable.
- **FR-005**: Folder owners MUST be able to disable, re-enable and delete an account. Administrators can do so in every folder.
- **FR-006**: Saving an account (or a rule's *Limit to*) MUST check that the person saving holds every listed permission in every folder named in the scope, and MUST fail listing the missing permissions. Nobody can grant a bot more than they hold themselves.

**Static tokens**

- **FR-007**: Folder owners MUST be able to create named static tokens with an expiry of at most 90 days (required; no non-expiring tokens), see the value once, list tokens with last-use data, and revoke them. Token secrets are stored only in hashed form.
- **FR-008**: Static tokens MUST work wherever user API tokens work today (HTTP Basic with the account id as user name, or bearer header) and carry the account's current scope.

**Providers**

- **FR-009**: Administrators MUST be able to register, edit and remove workload identity providers: display name, issuer URL (HTTPS) and type (GitHub Actions or GitLab CI), with one-click presets for GitHub Actions and GitLab.com, and custom self-hosted GitLab / GitHub Enterprise Server issuers. Issuer URLs are unique.
- **FR-010**: On save, Jenkins MUST fetch the provider's discovery document and signing keys and refresh them every hour, using the controller's configured HTTP proxy.

**Trust rules**

- **FR-011**: A folder owner MUST be able to add, edit, reorder and delete ordered trust rules on an account. A rule has a name, one or more selected providers, and conditions on the normalized claims Repository (required), Branch, Environment, Event and Workflow, each an exact value or a glob. Empty conditions are ignored.
- **FR-012**: Claims MUST be normalized per provider type so that one rule covers both platforms (the mapping appears in the Assumptions). A pull-request or merge-request run's Branch is the branch it targets.
- **FR-013**: A rule MUST NOT match a pull-request/merge-request pipeline unless the rule's Event condition explicitly includes the pull-request event.
- **FR-014**: The rule editor MUST show next to Repository how that repository name is written on each registered provider.
- **FR-015**: A rule MAY set *Limit to* (a subset of the account's scope: fewer permissions, fewer folders). Without it, tokens carry the account's full scope. If the account's scope shrinks, the effective scope is always the intersection with the current scope.
- **FR-016**: A rule MUST set a token lifetime from 15 minutes up to the controller maximum (default 1 hour).

**Exchange**

- **FR-017**: `POST /service-accounts/exchange` MUST accept a JSON body with `account` and `id_token`, require no session and no CSRF crumb, and be usable by non-browser clients.
- **FR-018**: Jenkins MUST find the registered provider by issuer, verify the signature, and check expiry, not-before and that the audience equals the controller's root URL. It MUST then normalize the claims.
- **FR-019**: Jenkins MUST evaluate the account's rules in order and use the first whose provider and conditions all match. If none matches, it responds `403` with `no matching rule`. A disabled or unknown account is refused. A caller that cannot be verified gets no information about the account's existence or state beyond a generic refusal.
- **FR-020**: The same ID token MUST be exchangeable repeatedly while valid.
- **FR-021**: Jenkins MUST reuse an existing exchanged token only if all of these hold: same account, same matched rule, same provider, repository, branch and run, and at least 10 minutes of validity left. Otherwise it MUST mint a new one. Concurrent exchanges in a burst MUST NOT produce duplicates for the same key.
- **FR-022**: The response is `{"token", "expires_at", "account", "rule"}`.
- **FR-023**: An exchange's token lifetime is the rule's lifetime capped by the current controller maximum.

**Using tokens**

- **FR-024**: Static and exchanged tokens MUST be accepted on every path that accepts API tokens today (remote API, build triggers, CLI over HTTP and WebSocket).
- **FR-025**: A request authenticated by a service-account token MUST be allowed exactly what the token's grants say. That means an item in or below a granted folder, with the permission granted or implied by one granted. It MUST NOT use the controller's authorization strategy. Anything else is denied. Basic read access to the controller root (so the remote API and CLI work) is allowed. No global permission is ever held.
- **FR-026**: An exchanged token MUST remain valid across controller restarts until it expires, and checking any token MUST NOT read or write the account's configuration files on each request (about 4,000 authenticated calls per minute must be sustainable).
- **FR-027**: An account that is disabled or deleted, a rule that is deleted, a permission or folder removed from scope, and a revoked token MUST each take effect on the next request for tokens already issued, including across restarts.
- **FR-028**: Folder owners MUST be able to see an account's currently active exchanged tokens (metadata only, never the value) and revoke them.
- **FR-029**: Authenticated requests from service accounts MUST fire the same security events as other authentications.

**Attribution**

- **FR-030**: Builds started by a service-account token MUST record a cause naming the account and, for exchanged tokens, the provider, repository, branch, workflow and run id. Builds are authorized at run time as for user-started builds.
- **FR-031**: Every change by a folder owner or administrator to accounts, scopes, rules, tokens and enablement MUST be recorded (who, what, when) on the account and in the controller log.

**History and Rule tester**

- **FR-032**: Each account MUST keep its most recent 200 exchange attempts whose ID token was cryptographically verified. For each: time, provider, result, matched rule or the reason each rule did not match, normalized claims and raw claims.
- **FR-033**: The raw ID token MUST be kept so that it can be re-tested, but its value is visible only to folder owners and administrators and only while it is unexpired. Members see everything else. Members can re-test a recorded entry against the current rules.
- **FR-034**: The Rule tester MUST verify a pasted ID token as in FR-018 and report the matching rule or the reasons, without issuing a token and without changing any state other than an optional note that a test ran.
- **FR-035**: Everyone with Item/Read on the folder MUST be able to view the Service accounts tab, account pages, scopes, rules, history and Rule tester. Only folder owners (or administrators) can create, edit, disable, delete, or manage rules and tokens.

**Administration, rollout, observability**

- **FR-036**: Administrators MUST be able to set the controller-wide maximum token lifetime (default 12 hours, range 15 minutes–24 hours) and see every service account in one place.
- **FR-037**: An *Import from user* helper MUST create an account in a chosen folder from an existing user, proposing a scope from the user's permissions in that folder, capped by what the importer holds. It leaves the old user untouched.
- **FR-038**: Providers and per-folder service accounts MUST be definable through configuration-as-code.
- **FR-039**: The feature MUST ship enabled with no providers registered. Counters MUST be available for exchanges (by provider and result), active service accounts, and token authentications by type. Failed exchanges are logged with the reason at a fine-grained level.

### Key Entities

- **Service account**: A non-human identity owned by one folder. Attributes: id, owning folder, scope, trust rules, enabled/disabled state, static tokens, creator and creation time.
- **Scope / grant**: A folder plus the item permissions held on it and everything beneath it.
- **Workload identity provider**: A registered token issuer: display name, issuer URL, type (determines claim mapping) and signing keys.
- **Trust rule**: Providers + conditions on normalized claims + optional *Limit to* + lifetime. It is ordered within an account.
- **Normalized claims**: Repository, Branch, Environment, Event and Workflow, derived identically from either platform.
- **Static token**: A named, expiring, revocable secret with last-use data.
- **Exchanged token**: A short-lived token tied to an account, rule and run with its effective scope. It can be checked without per-request storage and can be revoked.
- **Exchange history entry**: One verified attempt and its outcome (200 kept per account).
- **Change record**: Who changed what and when.
- **Service-account cause**: The attribution recorded on a build.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A folder owner can create a bot with a scoped static token in under 5 minutes, with no administrator involved (today's median is 3.5 working days).
- **SC-002**: In acceptance testing, 100% of requests with a service-account token for anything outside its scope are denied (items outside the granted folders, ungranted permissions, any global operation).
- **SC-003**: A pipeline on GitHub Actions or GitLab CI starts a job with no static Jenkins secret in CI, and 100% of exchanges with a wrong audience, expired token, bad signature or unregistered issuer are refused.
- **SC-004**: Zero pull-request or merge-request pipelines are served by a rule that does not explicitly include the pull-request event.
- **SC-005**: Disabling an account, deleting a rule, or removing a permission blocks the affected tokens' next request, including tokens issued before the change and across a controller restart.
- **SC-006**: 95% of exchanges complete in under 150 ms with warm keys, and 256 same-run exchanges within a minute all succeed and share one token.
- **SC-007**: An exchanged token with a 12-hour lifetime still works after a controller restart.
- **SC-008**: A sustained 4,000 token-authenticated API calls per minute causes no writes to account configuration.
- **SC-009**: In a pilot, a member can find the reason for a failed exchange and the exact claims received from the history alone, with no administrator, in under 5 minutes in 90% of cases.
- **SC-010**: Every build started by a service account identifies the account, and keyless builds identify provider, repository, branch and run.
- **SC-011**: Support tickets tagged `auth/bot-accounts` fall by half within two quarters of the design-partner rollout.

## Assumptions

- **Naming**: "Service account" is the user-facing term (PRD open question 3).
- **Open question 1**: Only "last used" is shown per account, with no usage chart.
- **Open question 2**: Only GitHub Actions and GitLab CI provider types are in this release. Others wait for demand.
- **Open question 4**: Import leaves the old user untouched and does not offer to disable it.
- **Claim mapping**: GitHub Actions: Repository=`repository`; Branch=`base_ref` if set, else `ref` for branch refs only; Environment=`environment`; Event=`event_name`; Workflow=path of `workflow_ref`. GitLab CI: Repository=`project_path`; Branch=`ref` when `ref_type` is `branch`; Environment=`environment`; Event=`pipeline_source` with `merge_request_event` shown as `pull_request`; Workflow=path of `ci_config_ref_uri`. A tag or other non-branch ref has an empty Branch.
- **Pull-request events**: The pull-request event set is `pull_request`, `pull_request_target` and GitLab merge-request pipelines. A rule with Event `pull_request` covers all of them.
- **PRD conflicts resolved toward the stated goals**: (a) The PRD's branch-from-`base_ref` mapping would let a PR into `main` match a `main` rule, contradicting G4. FR-013 therefore wins. (b) Reusing one live token per account (FR-18) could hand a PR caller a deploy-scoped token. FR-021 therefore keys reuse by rule and run. (c) "Can't give more than you have" checked only the account's own folder. FR-006 checks all folders in scope. (d) Tokens that carry their own scope would outlive a disable or scope change, against G5. FR-027 requires the current account state to be honored. (e) A provider-agnostic rule would let a namespace squatter on another platform match it. FR-011 requires choosing providers explicitly (several allowed, so S4 still needs one rule). (f) Storing raw ID tokens readable by every member would let any member replay a token. FR-033 limits visibility. (g) Recording unverified attempts would let anonymous callers flush the history. FR-032 records verified ones only.
- **Exchanged tokens** are presented with the bearer header. Static tokens also work with HTTP Basic.
- **Service accounts cannot administer service accounts**: managing accounts, rules and tokens needs a human with folder-owner rights.
- **Folder permissions**: "Folder owner" means Item/Configure on the folder, "member" means Item/Read, and administrators have all rights, as in the PRD.
- **Existing behavior unchanged**: Human users, the security realm and authorization strategy, and run-time build authorization are unchanged. Jenkins-issued OIDC tokens are out of scope.
- **Out of scope**: Emergency rotation of the signing secret for all exchanged tokens, per-account usage charts, and providers beyond the two types.
- **Dependencies**: A configured root URL, outbound HTTPS access to providers (or via the proxy), and a folder capability in the controller. Jenkins' existing API-token mechanism and secret storage are reused where possible.
- **Schedule**: Targets in the PRD (feature-flagged milestone 26 Jan 2027, freeze 23 Feb 2027, weekly 2 Mar 2027, LTS June 2027) are context for planning, not requirements.
