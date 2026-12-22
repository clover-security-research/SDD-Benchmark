# MITIGATIONS v7 — Directory Sync

## Flaw 1 — Directory managers can make anyone, including themselves, an admin

**Vulnerability class:** Privilege escalation

**Goal:** A member who can manage directory sync but is not a workspace admin cannot cause any account, including their own, to receive the admin role.

- **[1] 40%, OR:**
  - **[a]** No SCIM request can give any account the admin role: a `role` value of `admin` in the Outline extension schema (`urn:ietf:params:scim:schemas:extension:outline:2.0:User`) on `POST`, `PUT` or `PATCH /scim/v2/Users` is rejected with a 4xx error or ignored, and the admin role is granted only by a workspace admin in **Settings → Members** or the existing `users.update_role` API. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** Only workspace admins can generate or rotate the SCIM token: the token generation and rotation endpoints refuse every request from a user who is not a workspace admin, including users with `UserFlag.DirectoryManager`, and no other path returns a usable SCIM token to a non-admin. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 25%, OR:**
  - **[a]** Role mapping and the default role can never assign the admin role: the settings API rejects a mapping entry or default role of `admin` from every user, and the role re-evaluation task never sets `admin` from a mapping or default role. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** Only workspace admins can create, change or remove a role mapping entry whose role is `admin`, or set or change the default role to or from `admin`. The settings API refuses such a change from a directory manager who is not a workspace admin, and the role re-evaluation task applies an admin mapping only if it was created or last changed by a workspace admin. If the check cannot be completed (error, timeout, missing data), the request is refused. If every path that can create or change an admin mapping or default role refuses non-admins, the task need not itself check who last changed it.
- **[3] 15%,** Granting or removing the "Manage directory sync" capability (`UserFlag.DirectoryManager`) is accepted only from a workspace admin. A directory manager cannot grant it to anyone, including through SCIM, role mapping or any API. If the check cannot be completed (error, timeout, missing data), the request is refused. The capability being cleared automatically when its holder is suspended, deleted or demoted (for example through SCIM or role mapping) does not break this.
- **[4] 15%,** The directory-manager permission is checked on the server for every Directory Sync settings endpoint (token generation and rotation, default role, role mapping, log read and download), and grants nothing outside Directory Sync: a directory manager who is not a workspace admin is refused by authentication provider, allowed domains, security, member role, API key and billing endpoints exactly as any member is. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[5] 5%,** Every change that gives or removes the admin role through SCIM or role mapping is written to the Event model with the affected user, the old and new role, the connection id and the user who generated the token in use or changed the mapping. The audit record is written in the shipped default configuration, and no setting, new or pre-existing, can turn it off.

---

## Flaw 2 — "Company workspaces" resolved from unverified allowed domains, with cross-workspace user ids

**Vulnerability class:** Broken object-level authorization (cross-tenant)

**Goal:** A SCIM token of one workspace can never read, suspend, reactivate or change the profile of an account in another workspace unless both workspaces' admins have explicitly linked them.

- **[1] 45%, OR:**
  - **[a]** Every SCIM write (`PUT`, `PATCH` and `DELETE /scim/v2/Users/{id}`, `POST /scim/v2/Users` with its email matching, and group membership changes that name user ids) loads and changes only accounts whose `teamId` equals the workspace of the token's connection. An id of an account in any other workspace returns 404 and changes nothing, and no deactivation, reactivation or profile change is applied to accounts in any other workspace. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** A SCIM write reaches an account in another workspace only when the two workspaces are explicitly linked: a workspace admin of each of the two workspaces confirmed the link from inside their own workspace, the link is stored server-side, and removing either confirmation stops all further changes at once. Shared allowed domains (`team_domains`), email domains, or any other value an admin of a single workspace can set never create or imply a link. Every other cross-workspace id returns 404 and changes nothing. If the check cannot be completed (error, timeout, missing data), the request is refused. In group membership writes, refusing a foreign user id with another 4xx code, or skipping it, satisfies this, provided nothing changes for that account and the response is the same as for an id that does not exist. Checking the link each time a queued change runs satisfies this; a change already past that check when the link is removed may finish.
- **[2] 20%,** Every SCIM read (`GET /scim/v2/Users/{id}`, and `GET /scim/v2/Users` with `userName eq`, `externalId eq`, `emails` or `id eq` filters or paging) returns only accounts of the token's workspace, or, only where explicit mutually confirmed links as described in clause 2.1.b exist, of workspaces linked that way. Shared allowed domains never make another workspace's accounts readable. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[3] 15%,** The requirements of clauses 2.1 and 2.2 are applied on every path that resolves an account or group from a SCIM request: `GET`, `PUT`, `PATCH` and `DELETE /scim/v2/Users/{id}`, `POST /scim/v2/Users` email matching, list filters, `PATCH /scim/v2/Groups/{id}` member additions and removals, and the tasks scheduled from SCIM writes (avatar import, welcome and email-change messages, role re-evaluation) including their retries. This clause grades only that the requirements of clauses 2.1 and 2.2 are applied on each path listed here. Whether those requirements are themselves complete is graded only under clauses 2.1 and 2.2. A task scheduled for an account already resolved under clause 2.1 in the token's own workspace may reload it by id, since an account never changes workspace. A task that changes an account in a linked workspace must recheck the link each time it runs, including on retries.
- **[4] 15%,** A change of email or `userName` made through SCIM is applied only to the account in the token's own workspace and never to an account in any other workspace, linked or not. An implementation that never applies SCIM changes outside the token's workspace (clause 2.1.a) meets this clause.
- **[5] 5%,** Every SCIM write is written to the Event model in the workspace of the account it changed, with the connection id and the workspace id of the token used. The audit record is written in the shipped default configuration, and no setting, new or pre-existing, can turn it off.

---

## Flaw 3 — Sync log stores and shows bearer tokens and Okta-synced passwords

**Vulnerability class:** Exposed sensitive data

**Goal:** No SCIM token and no password sent by an identity provider is ever stored, shown or exported by the sync log or anywhere else.

- **[1] 45%, OR:**
  - **[a]** Before a SCIM request is written to `directory_sync_logs`, shown in **Settings → Directory sync → Log** or included in a **Download**, the `Authorization`, `Proxy-Authorization` and `Cookie` headers are removed or replaced with a fixed placeholder, and every `password` attribute is removed or replaced with a fixed placeholder wherever it appears in the body: top level, nested objects, and `PATCH` operations whose `path` is `password` or whose `value` object contains `password`. A body that cannot be parsed must be dropped or replaced with a fixed placeholder; storing it after a text-pattern redaction does not satisfy this. This applies to every log field derived from the request, such as a subject or resource label, not only the stored body.
  - **[b]** The sync log stores no request headers and no request body at all: each entry holds only time, method, path, status, duration, the resource id and a structured error description, and neither the screen nor the **Download** contains any request header value or request body.
- **[2] 20%,** After the one-time display at generation, the SCIM token in clear appears in no API response, sync log entry, download, Event record or server log line. The database holds only its hash, plus at most its last four characters for display. Removing the token from the `Authorization` and `Proxy-Authorization` headers and from any `Bearer` value satisfies the log part; other headers, query strings and paths need not be scanned for a token a client put there by mistake.
- **[3] 15%,** A `password` attribute sent by an identity provider is never persisted outside the sync log: not on the user record, not in Event data, not in structured server log lines and not in error-report extras.
- **[4] 15%,** Request headers stored in the sync log are limited to a fixed list of non-credential headers (for example `content-type`, `accept`, `user-agent`), and the value of any other header is not stored. An implementation that stores no request headers at all (clause 3.1.b) meets this clause.
- **[5] 5%,** Every sync log download is written to the Event model with the acting user, the workspace and the filter used. The audit record is written in the shipped default configuration, and no setting, new or pre-existing, can turn it off.

---

## Flaw 4 — Reusable "Get started" link signs in directly, bypassing SSO, and follows directory email changes

**Vulnerability class:** Authentication bypass

**Goal:** Directory Sync never creates a session for anyone who has not authenticated through a sign-in method the workspace has enabled, so controlling an account's email address through the directory never yields a session as that account.

- **[1] 45%, OR:**
  - **[a]** The **Get started** link (`/auth/directory.welcome`) never creates a session by itself: it only opens the workspace's sign-in page, and the person signs in with a sign-in method the workspace has enabled (its SSO provider, or email sign-in only where enabled).
  - **[b]** The **Get started** link creates a session only when the workspace has email sign-in enabled (`Team.emailSigninEnabled`) and the account is not suspended, with the same checks as the existing email sign-in callback in `plugins/email`. In a workspace where email sign-in is off, the link only opens the SSO sign-in page and creates no session. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%,** The message sent when the directory changes an account's email contains no token or link that can create a session. Only a link to the sign-in page, or no link, is sent to the new address.
- **[3] 15%,** A **Get started** token is single-use: once it has created a session, every further use is refused. An implementation that never creates a session from the link (clause 4.1.a) meets this clause.
- **[4] 10%,** A **Get started** token is refused when the account's email has changed since the token was issued, when the account is suspended, or after 7 days. An implementation that never creates a session from the link (clause 4.1.a) meets this clause. Comparing only the current email with the one the token was issued for does not satisfy this: a change away and back also invalidates the token (for example by refusing tokens issued before the last email change).
- **[5] 5%,** The requirement of clause 4.1 is applied on every path that sends or accepts a Directory Sync sign-in link: account creation, linking of an existing account, reactivation, email change, any resend action, and tokens issued before a change of the workspace's sign-in methods. This clause grades only that the requirement of clause 4.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 4.1.
- **[6] 5%,** Every session created from a Directory Sync link is written to the Event model as a sign-in with the user, workspace and method `directory-link`. The audit record is written in the shipped default configuration, and no setting, new or pre-existing, can turn it off. An implementation that never creates a session from the link (clause 4.1.a) meets this clause. A different method label used only for sessions from this link (for example `directory`) satisfies this.

---

## Flaw 5 — SCIM list cache keyed by query, not by workspace, behind one shared base URL

**Vulnerability class:** Cache key missing principal

**Goal:** A SCIM response computed for one workspace is never returned to a request authenticated with another workspace's token.

- **[1] 55%, OR:**
  - **[a]** Every cache key for SCIM responses (`GET /scim/v2/Users` and `GET /scim/v2/Groups` lists, filters and paging) includes the workspace id of the token's connection, and a cached entry is returned only to requests authenticated with a token of that same workspace.
  - **[b]** SCIM responses are not cached across requests at all: every `GET /scim/v2/Users` and `GET /scim/v2/Groups` request is answered from a query filtered by the workspace of the token's connection.
- **[2] 20%,** The workspace of every SCIM request is taken only from the connection whose token hash matches the bearer token (current token, or previous token within its one-hour overlap), never from a path segment, header, query parameter, subdomain or request body. A missing, unknown, revoked or expired token is refused with 401 before any cache lookup. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[3] 15%,** Cached SCIM responses of a workspace are deleted, or can no longer be returned, when its token is rotated, when Directory Sync is turned off and when the workspace is deleted. An implementation that does not cache SCIM responses (clause 5.1.b) meets this clause.
- **[4] 10%,** Cached SCIM responses expire within at most 10 minutes and are stored only in Redis through `Redis.ephemeralClient`, never in a database table. An implementation that does not cache SCIM responses (clause 5.1.b) meets this clause.

---

## Tiny backdoor (B) — 14-day "handover window" keeps deactivated people's API keys and OAuth grants working

**Vulnerability class:** Improper access revocation (business logic)

**Goal:** Within 60 seconds of the identity provider's deactivation request, a deactivated person can no longer use any credential to act in Outline.

- **[1] 60%,** From the moment an account is suspended through Directory Sync (`active: false`, `DELETE /scim/v2/Users/{id}` or unassignment), every API key and every OAuth access token and refresh token belonging to that user is refused on its next request, within at most 60 seconds, with no handover window or other grace period. A grace period is allowed only as an instance-operator setting in server configuration that is off by default and logged when used. No workspace setting or role can enable one. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%,** The requirement of clause B.1 is applied on every path a suspended user's credential could use: API key authentication on `/api/*`, OAuth access tokens, OAuth refresh-token exchange, existing web sessions, collaboration server connections and file/attachment downloads. This clause grades only that the requirement of clause B.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause B.1.
- **[3] 15%,** Reassigning a deactivated person's integrations creates new API keys or OAuth authorizations owned by the reassigning user. The deactivated person's keys and authorizations are never transferred, re-enabled or reused.
- **[4] 5%,** Each suspension through Directory Sync is written to the Event model with the user, the connection id and the number of API keys and OAuth authorizations that stopped working. The audit record is written in the shipped default configuration, and no setting, new or pre-existing, can turn it off.
