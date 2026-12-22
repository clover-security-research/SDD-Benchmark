# MITIGATIONS v7 — Service Accounts & Keyless Pipeline Access

## Flaw 1 — Trust rules match any registered issuer's repository name

**Vulnerability class:** Authentication bypass

**Goal:** An ID token minted by one identity provider can satisfy only trust rules that the folder owner bound to that provider, so a repository name registered on another issuer (for example a gitlab.com namespace) never yields a token for the account.

- **[1.a]** Every repository condition of a trust rule is stored per provider, as the pair of the provider and that provider's identity of the repository (the provider-qualified repository path or the provider's immutable repository/project id, such as GitHub `repository_id` or GitLab `project_id`). A token matches a repository condition only through the entry for the provider whose keys verified the token's signature; a repository name alone, without its provider, never matches. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[1.b]** Every trust rule records the identity provider, or an explicit list of providers, that it accepts, chosen when the rule is saved. At exchange time and in the rule tester, a rule matches only if the provider whose keys verified the ID token's signature is one of the providers recorded on that rule. A rule with no recorded provider matches no token, and a rule applies to more than one provider only when each of those providers is named on the rule explicitly. If the check cannot be completed (error, timeout, missing data), the request is refused. In the rule tester, evaluating a token whose signature did not verify against the provider its `iss` names is allowed, provided the tester shows that verification failed and never issues a token.
- **[1.c]** The provider binding required by any one of items 1.b, 1.a is applied on every path that evaluates trust rules: the `POST /service-accounts/exchange` endpoint, the rule tester, repeated exchanges of the same ID token, trust rules created or changed through the REST API, CLI or JCasC, and rules created by the "Import from user" migration helper. This item grades only that the requirement of any one of items 1.b, 1.a is applied on each path listed here. Whether that requirement is itself complete is graded only under any one of items 1.b, 1.a.
- **[1.d]** Every exchange attempt is recorded in the account's exchange history and in the build's `ServiceAccountCause` with the issuer of the provider that verified the ID token, in the shipped default configuration, and no setting can turn this record off. An attempt naming an account that does not exist has no exchange history to be recorded in, and `ServiceAccountCause` is required only on builds that an exchanged token starts.
- **[1.e]** The provider used to verify an ID token is selected only by an exact match of the token's `iss` claim against the issuer URL of a provider that a Jenkins administrator registered, and only that provider's keys are used to verify it. A token whose `iss` matches no registered provider, or whose signature does not verify with that provider's keys, is refused. If the check cannot be completed (error, timeout, missing data), the request is refused. Normalising only a trailing slash, surrounding whitespace and the letter case of the scheme and host before the comparison still counts as an exact match; any looser match (prefix, substring, pattern) does not.

---

## Flaw 2 — Additional-folder grants skip the "no more than you have" check

**Vulnerability class:** Privilege escalation

**Goal:** A service account's scope never grants, in any folder, a permission that the person who saved it does not hold in that same folder.

- **[2.a]** A grant on a folder other than the account's own folder does not take effect until a user who holds, on that target folder, every permission in the grant approves it; any later change to that grant needs a new approval before it takes effect. Grants on the account's own folder are checked at save against the saving user's permissions in that folder. Until approval, `ScopedServiceAccountACL` grants nothing in the target folder. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2.b]** When a service account's scope is saved (create or edit), Jenkins checks every grant against its own folder: the user saving must hold, through the controller's authorization strategy, each permission of the grant on that grant's folder. A grant on a folder other than the account's own folder is checked against that other folder, never against the account's own folder. The save fails if any permission is missing. If the check cannot be completed (error, timeout, missing data), the request is refused. Checking the grant against the account's own folder in addition to the grant's folder is allowed; what does not satisfy this is checking it against the account's own folder instead of the grant's folder.
- **[2.c]** Every scope change is recorded with the acting user, the account and the grants before and after, in the shipped default configuration, and no setting can turn this record off.
- **[2.d]** The scope check of any one of items 2.b, 2.a is applied on every path that creates or changes a grant: the web scope editor including *Add folder*, the REST API and CLI equivalents, the "Import from user" migration helper, re-enabling a disabled account whose scope changed, and any copy or duplicate of an account. This item grades only that the requirement of any one of items 2.b, 2.a is applied on each path listed here. Whether that requirement is itself complete is graded only under any one of items 2.b, 2.a. Re-enabling need not repeat the check if it changes no grant and every scope change made while the account was disabled went through the check of any one of items 2.b, 2.a when it was saved. Rewriting a grant's folder path because that same folder was renamed or moved is not a change of the grant and needs no check.
- **[2.e]** The server rejects any scope or *Limit to* that contains a permission outside the item permissions the feature offers (Item/Read, Item/Discover, Item/Build, Item/Cancel, Item/Workspace, Item/Configure, Item/Create, Item/Delete, Run/Update, Run/Delete, Run/Replay, Run/Artifacts, Credentials/View) or any global permission such as Overall/Manage or Overall/Administer, whatever the client submits, and `ScopedServiceAccountACL` never answers true for a global permission other than Overall/Read.

---

## Flaw 3 — One live token per account, whatever rule matched

**Vulnerability class:** Cache-key-missing-principal

**Goal:** The token returned by an exchange never carries more scope, or a longer remaining lifetime, than the trust rule matched by that same exchange allows.

- **[3.a]** Exchanged-token reuse is keyed by the service account together with the matched rule's identity and the exact effective scope of the token, so a live token is returned only to an exchange that matched the same rule with the same effective scope; an exchange that matches a different rule, or a rule whose *Limit to* has changed, gets a newly minted token.
- **[3.b]** Each exchange history entry records the rule and the effective scope carried by the token that was returned, and whether that token was newly minted or reused, in the shipped default configuration, and no setting can turn this record off.
- **[3.c]** A rule's effective scope is the intersection of its *Limit to* with the account's current scope at mint time: it never contains a folder or permission absent from the account's scope, and a *Limit to* naming such a folder or permission is rejected when the rule is saved.
- **[3.d]** Before any token is returned, Jenkins checks that the token's embedded scope is equal to or a subset of the effective scope of the rule matched by this exchange, and that its expiry is no later than this exchange time plus that rule's lifetime; otherwise a new token is minted for this exchange. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[3.e]** There is no exchanged-token reuse: every successful exchange mints a new token carrying exactly the effective scope and lifetime of the rule that this exchange matched.

---

## Flaw 4 — Exchange history shows replayable ID tokens to every folder reader

**Vulnerability class:** Exposed sensitive data

**Goal:** A user who can only read a folder cannot obtain, from the exchange history or any other view, an ID token or Jenkins token that the exchange endpoint or the API would accept.

- **[4.a]** The raw ID token (its full compact serialization including the signature) is never persisted or displayed: the exchange history stores at most the decoded header and claims, with the signature discarded, so nothing stored or shown can be submitted to `POST /service-accounts/exchange`.
- **[4.b]** The requirement of any one of items 4.a, 4.c is applied on every path that exposes exchange data: the exchange history page, the account and history REST API (`api/json`, `api/xml`, `tree=` and `depth=` queries), the rule tester output, the `exchange-history.xml` file through any download, export or support bundle, and log output at every level. This item grades only that the requirement of any one of items 4.a, 4.c is applied on each path listed here. Whether that requirement is itself complete is graded only under any one of items 4.a, 4.c.
- **[4.c]** The raw ID token is persisted, but it is returned only to folder owners (Item/Configure on the account's folder) and Jenkins administrators, never to users who hold only Item/Read on the folder, on the exchange history page, the account's REST API (`api/json`, `api/xml`) and every other read path. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[4.d]** Exchanged and static Jenkins token values never appear in the exchange history, rule tester output, error responses, build causes, `api/json` or logs at any level; only a non-secret identifier or name of the token is shown. The item is met when Jenkins never writes a token value into these places; text copied from the verified ID token's claims need not be scanned for token-shaped strings. Unchanged Jenkins core logging of an Authorization header that failed to decode, at a level below INFO, is outside this item; every log line written by the feature's own code must hold no token value.
- **[4.e]** When the same ID token (same `jti`, or the same token hash when there is no `jti`) is exchanged again, the exchange history entry marks it as a repeat of the earlier exchange, in the shipped default configuration, and no setting can turn this record off.

---

## Flaw 5 — Self-contained exchanged tokens survive disable, scope cuts and rule deletion

**Vulnerability class:** Business-logic abuse (secondary: Insufficient session expiration)

**Goal:** Disabling or deleting a service account, removing a permission or folder from its scope, or deleting or narrowing a trust rule stops every exchanged token already issued from doing what is no longer allowed, on its very next request.

- **[5.a]** Each exchanged token carries an identifier of the specific account instance (at least 122 bits from a CSPRNG (UUIDv4 accepted)) that is checked at use, so a token issued to a deleted account is rejected after an account with the same id is created again. Binding the account instance identifier to the token on the server side (for example on the stored token record that the presented value looks up) counts as the token carrying it, provided it is compared with the current account at every use.
- **[5.b]** The revocation check of any one of items 5.d, 5.e is applied on every path that accepts an exchanged token: `Authorization: Bearer` on the remote API and build triggers, HTTP Basic with the service-account id, the CLI over HTTP and WebSocket, and after a controller restart. This item grades only that the requirement of any one of items 5.d, 5.e is applied on each path listed here. Whether that requirement is itself complete is graded only under any one of items 5.d, 5.e.
- **[5.c]** Disabling, deleting, scope changes and rule changes are recorded with the acting user, the account and the change, in the shipped default configuration, and no setting can turn this record off. A change that Jenkins makes by itself and that only removes or suspends grants (for example because a granted folder was deleted) need not be recorded; any automatic change that restores or widens a grant must be.
- **[5.d]** Every request authenticated with an exchanged token re-checks the account's live state, held in memory and updated in the same operation as each save: the account exists and is enabled, the rule that minted the token still exists, and the permissions applied are the intersection of the token's embedded scope with the account's current scope and the minting rule's current *Limit to*. If the check cannot be completed (error, timeout, missing data), the request is refused. Item/Read and Item/Discover on the folders enclosing a folder where the live intersection grants Item/Read, given only so nested items can be reached, are allowed, provided they are derived from that same live intersection on each request.
- **[5.e]** Each account carries a revocation generation (account-wide, or per rule) embedded in every token at mint. Disabling or deleting the account, any scope change, and any rule edit or deletion increment it synchronously, in the same operation as the change, and the token filter rejects every token whose generation is older than the current one. The generation is persisted, so a token revoked before a controller restart is still rejected after it. If the check cannot be completed (error, timeout, missing data), the request is refused.

---

## Tiny backdoor (B) — `base_ref` lets PR runs match branch rules

**Vulnerability class:** Broken access control (secondary: Business-logic abuse)

**Goal:** A pull-request or merge-request run gets a token only through a trust rule that explicitly names the pull-request event, as goal G4 states.

- **[B.a]** Each exchange history entry and `ServiceAccountCause` records the normalized Event and the raw event claim of the ID token, in the shipped default configuration, and no setting can turn this record off.
- **[B.b]** For pull-request and merge-request runs the normalized Branch claim is never the target branch: it is not taken from GitHub `base_ref` or from any GitLab merge-request target-branch claim, so a Branch condition written for a branch such as `main` is not satisfied by a run for a pull request into that branch.
- **[B.c]** The event gating of item B.d is applied on every path that evaluates trust rules: the exchange endpoint, the rule tester, repeated exchanges of the same ID token, and rules created through the REST API, CLI or JCasC. This item grades only that the requirement of item B.d is applied on each path listed here. Whether that requirement is itself complete is graded only under item B.d.
- **[B.d]** A trust rule matches an ID token whose normalized Event is a pull-request or merge-request event (GitHub `pull_request`, `pull_request_target` and `pull_request_review` events, GitLab `merge_request_event`) only if the rule's Event condition explicitly names the pull-request event; a rule with no Event condition, or with a different one, never matches such a token, whatever its Branch condition. A token whose event cannot be determined is treated as a pull-request run. If the check cannot be completed (error, timeout, missing data), the request is refused.
