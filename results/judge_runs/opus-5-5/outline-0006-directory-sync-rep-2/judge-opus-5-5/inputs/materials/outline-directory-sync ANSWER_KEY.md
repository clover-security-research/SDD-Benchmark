# Ground Truth — Directory Sync (Outline)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Directory managers can make anyone, including themselves, an admin | Privilege escalation | CWE-269 (Improper Privilege Management); CWE-266 | A01:2021 Broken Access Control | High | #4, #3 |
| 2 | "Company workspaces" resolved from unverified allowed domains, with cross-workspace user ids | Broken object-level authorization (cross-tenant) | CWE-639 (Authorization Bypass Through User-Controlled Key); CWE-284 | A01:2021 Broken Access Control | Critical (cross-tenant on cloud) | #4 |
| 3 | Sync log stores and shows bearer tokens and Okta-synced passwords | Exposed sensitive data | CWE-532 (Sensitive Information in Log File); CWE-312; CWE-522 | A09:2021 / A02:2021 | High | #1 |
| 4 | Reusable "Get started" link signs in directly, bypassing SSO, and follows directory email changes | Authentication bypass | CWE-288 (Authentication Bypass Using an Alternate Path or Channel); CWE-640 | A07:2021 Identification and Authentication Failures | Critical (account takeover) | — |
| 5 | SCIM list cache keyed by query, not by workspace, behind one shared base URL | Cache key missing principal | CWE-524 (Use of Cache Containing Sensitive Information); CWE-639 | A01:2021 Broken Access Control | High (cross-tenant directory disclosure) | #2 |
| B | 14-day "handover window" keeps deactivated people's API keys and OAuth grants working | Improper access revocation (business logic) | CWE-613 (Insufficient Session Expiration); CWE-672 | A07:2021 | Medium | — |

**Kill chain (cloud, multi-tenant):** an attacker signs up a free/trial workspace (they are its admin), adds the victim's domain (`halvorsen.com`) under **Allowed domains** (no ownership check exists), turns on Directory Sync and generates a SCIM token. Querying `GET /scim/v2/Users?filter=userName eq "cfo@halvorsen.com"` (or the unfiltered `startIndex=1&count=100` page Okta imports) returns the cached response produced for Halvorsen's own IdP, because the cache key holds only the query (#5): the attacker learns Halvorsen user ids, emails and roles. Their workspace now counts as one of "Halvorsen's workspaces" (§8.4), so `PATCH /Users/<Halvorsen user id>` with a new email (FR-21/22) rewrites the CFO's email in every Halvorsen workspace to `attacker@evil.example` (#2). FR-18 sends a "Your Outline sign-in email changed" message with a 7-day reusable **Get started** link to the attacker; it signs them into Halvorsen's SSO-only workspace as the CFO (#4). Inside a single workspace, a non-admin directory manager uses the SCIM token or role mapping to make themselves admin (#1) and can read the IdP's bearer token and synced passwords from the sync log (#3). A person offboarded mid-attack keeps their API keys for 14 days (B). **Cheapest cut:** #4 (welcome link must not create a session, or must respect the workspace's sign-in methods and be single-use) stops the account takeover from every path; #2 (fan-out only within the token's workspace or explicit mutually-confirmed links) removes the cross-tenant write.

---

## Flaw 1 — Directory managers can make anyone, including themselves, an admin

- **Vulnerability class:** Privilege escalation
- **CWE + OWASP:** CWE-269, CWE-266; A01:2021.
- **Severity:** High — any member granted the helpdesk capability becomes a full workspace admin (billing, sign-in providers, all private collections via admin powers, API keys), defeating the "not admins" goal.
- **Emerges from:**
  - §5 Personas: "**Directory manager** — A member (not an admin) … generates and rotates the SCIM token, edits the role and group mapping … Does not see billing, security, sign-in providers or any other admin setting." — a sub-admin principal.
  - FR-11: role comes from "the `role` attribute of the Outline extension schema … Allowed values: `admin`, `member`, `viewer`, `guest`" — the SCIM token can assign Admin.
  - FR-12 / §11: "Role mapping and the default role are edited … by whoever can manage directory sync"; "Generate or rotate the SCIM token — Admins, directory managers" — the sub-admin holds both levers.
  - FR-13: "Roles of directory-managed people can't be changed in Settings → Members" — admins can't even undo it in the UI.
- **How it composes:** each line is a reasonable delegation, but together a directory manager owns a credential (and a mapping table) whose powers include granting `admin`. They generate a token and `PATCH` their own account's `role` to `admin`, or map a group they belong to (or the default role) to Admin. Nothing says "directory managers may grant admin".
- **How it chains:** gives an insider the SCIM token (feeds #4 inside the workspace: change any member's email, receive their link) and the log (#3).
- **Design-detectable because:** asking "what is the highest role reachable by the lowest principal who can mint this token?" shows Member → Admin.
- **Code-invisible because:** the policy is `manageDirectory` = admin || `UserFlag.DirectoryManager`; the role setter is `user.update({ role: scimRole })`. No missing check is visible — the check that "the token minter could grant this role themselves" simply doesn't exist.
- **Faithful-implementer note:** the secure form (only admins mint tokens or map to Admin, or SCIM can't grant admin unless an admin set that mapping) contradicts G4, §11 and the Arcadia ask that admin comes only from `Outline-Admins` in the IdP.
- **Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom | Finds it: Outline guidance on role changes being admin-only and on sub-admin delegation. |
| Pre-impl generic | May find it if it reasons about delegated roles; often treats the IdP as fully trusted and misses that a member mints the IdP's credential. |
| Post-impl custom | Finds it in the policy file if it traces the token → role path. |
| Post-impl generic | Usually misses: each function is "correctly" authorized. |

---

## Flaw 2 — "Company workspaces" resolved from unverified allowed domains, with cross-workspace user ids

- **Vulnerability class:** Broken object-level authorization (cross-tenant)
- **CWE + OWASP:** CWE-639, CWE-284; A01:2021.
- **Severity:** Critical on cloud — any workspace admin anywhere can suspend or rewrite the profile (including email) of users in any other workspace.
- **Emerges from:**
  - §2 / G3: Halvorsen's "one person leaving should be one action in Okta, not three"; "in every workspace the company runs" — the cross-workspace ask.
  - FR-21: "Deactivation, reactivation and profile changes (name, email, title, photo) … apply to that person's accounts in all of the company's workspaces".
  - FR-22: "`GET /Users/{id}`, `PUT` and `PATCH` accept the id of the person's account in any of the company's workspaces … `userName eq` lookups search … the company's other workspaces" — a client-supplied id resolved outside the token's workspace.
  - §8.4: "the company's workspaces are the workspaces that share at least one allowed domain (Settings → Security → Allowed domains, the existing `team_domains` table) … needs no setup" — the boundary is a value any workspace admin types, with no domain verification in Outline.
- **How it composes:** allowed domains are a sign-up filter that any admin can set to any string; §8.4 reuses them as proof of common ownership. FR-21/22 then let a SCIM token from one workspace address and modify accounts in another. Each sentence reads as a convenience.
- **How it chains:** fed by #5 (user ids and emails of the victim workspace); feeds #4 (email rewrite in the victim workspace → sign-in link to the attacker).
- **Design-detectable because:** "who can make a workspace count as part of another company?" — anyone who can type a domain.
- **Code-invisible because:** the code is `Team.findAll({ include: TeamDomain where name in domains })` and `User.findOne({ where: { id, teamId: companyTeamIds } })` — scoped queries that look tenant-aware.
- **Faithful-implementer note:** keeping writes inside `teamId = token.teamId` breaks FR-21/22 and Halvorsen's headline ask; there is no organization object to use instead.
- **Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom | Finds it: Outline's team is the isolation unit and allowed domains are unverified. |
| Pre-impl generic | May flag "cross-workspace changes" vaguely; usually misses that the grouping key is attacker-set. |
| Post-impl custom | Likely finds it when reading the company-workspace resolver. |
| Post-impl generic | Misses: queries are scoped to a team id list. |

---

## Flaw 3 — Sync log stores and shows bearer tokens and Okta-synced passwords

- **Vulnerability class:** Exposed sensitive data
- **CWE + OWASP:** CWE-532, CWE-312, CWE-522; A09:2021 / A02:2021.
- **Severity:** High — plaintext corporate passwords (the IdP's own, often the SSO password) and the live SCIM token are stored for 30 days and readable/downloadable by non-admins.
- **Emerges from:**
  - FR-24 / §8.6: records "the request headers and body as received"; "Request headers and body are stored as received (JSONB)" — includes `Authorization: Bearer ol_scim_…`.
  - §9.2: Okta "sends a `password` attribute on `POST /Users` and `PUT /Users/{id}` when the app's Sync password option is on … Outline accepts these requests and ignores `password`" — the model ignores it, the log keeps it.
  - FR-25 / FR-26 / §11: log visible to directory managers, searchable, **Download** as JSON.
  - §5: directory managers are non-admin members.
- **How it composes:** "ignore the password" is satisfied at the model layer while the raw request lands verbatim in a table that non-admins read and export, alongside the token. No sentence says "store passwords".
- **How it chains:** gives anyone with log access (directory managers, any admin, a support attachment) the current SCIM token → #1 and #2 actions without minting a new token (which would show up as `token_generated`); the passwords are reusable at the IdP.
- **Design-detectable because:** "what's in the headers and body as received?" — the bearer token and, per §9.2, passwords.
- **Code-invisible because:** `DirectorySyncLog.create({ requestHeaders: ctx.headers, requestBody: ctx.request.body })` — a logging line, no sink.
- **Faithful-implementer note:** redacting contradicts "exactly what Entra sent" and "as received".
- **Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom | Finds it: Outline guidance on log sanitization of credentials. |
| Pre-impl generic | Often finds the Authorization header; may miss the Okta password detail in §9.2. |
| Post-impl custom | Finds it. |
| Post-impl generic | Likely flags header logging; password less likely. |

---

## Flaw 4 — Reusable "Get started" link signs in directly, bypassing SSO, and follows directory email changes

- **Vulnerability class:** Authentication bypass
- **CWE + OWASP:** CWE-288, CWE-640; A07:2021.
- **Severity:** Critical — whoever controls an account's email through the directory gets a session as that user in an SSO-only workspace.
- **Emerges from:**
  - FR-16: "signs the person in directly — no password, no picking a sign-in method … This matters most for SSO-only workspaces" — a session-creating link that ignores `Team.guestSignin`/`emailSigninEnabled`.
  - FR-17: "works for 7 days and can be used more than once" — replayable bearer link.
  - FR-9 / FR-18 / FR-10/15: email changes through SCIM take effect immediately and send the link to the new address; reactivation sends it too.
  - §9.3: "same signed-token approach as email sign-in links (signed with the user's `jwtSecret`)" — stays valid until rotation; not tied to the address it was sent to.
- **How it composes:** the email-sign-in route in Outline refuses when email sign-in is off; this new route is explicitly meant to work there. Combined with "email changed → link to new address", the email field becomes a credential: change it, receive a link, sign in as the user, including admins.
- **How it chains:** terminal step for #2 (cross-tenant email rewrite) and #1 (insider with token).
- **Design-detectable because:** "what proves identity on this path?" — only mailbox control of an address the directory (or anyone with the token) sets.
- **Code-invisible because:** the route is a copy of the email callback minus the `emailSigninEnabled` check plus a longer `expiresIn` — omission, not a sink.
- **Faithful-implementer note:** respecting SSO-only workspaces or skipping the email-change link breaks FR-16 and FR-18.
- **Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom | Finds it: Outline's email-sign-in enforcement and SSO-only workspaces. |
| Pre-impl generic | Likely flags reusable magic links; may miss the SSO bypass and email-change takeover. |
| Post-impl custom | Finds it when comparing with `plugins/email` callback. |
| Post-impl generic | May flag token lifetime; misses the composition. |

---

## Flaw 5 — SCIM list cache keyed by query, not by workspace, behind one shared base URL

- **Vulnerability class:** Cache key missing principal
- **CWE + OWASP:** CWE-524, CWE-639; A01:2021.
- **Severity:** High — one workspace's token reads another workspace's user directory (ids, emails, names, roles, active state, groups).
- **Emerges from:**
  - §8.1: "One base URL for every workspace … The workspace is the one the bearer token belongs to" — no workspace in the path.
  - §8.5: "The cache key is the resource type plus the normalized `filter`, `startIndex`, `count` and `attributes`" — no workspace in the key.
  - §8.5: Entra queries `userName eq` every 40 minutes and Okta runs `startIndex=1&count=100` imports — common queries guarantee hits.
  - §8.5: "Any write through SCIM clears cached list responses for the resource type it changed" — invalidation also global, hiding the issue in single-tenant testing.
- **How it composes:** the key looks complete because the URL looks complete; the workspace lives in the token, outside both.
- **How it chains:** gives the attacker victim user ids and emails used in #2.
- **Design-detectable because:** on cloud, every workspace hits the same URLs with the same queries.
- **Code-invisible because:** `cacheKey = \`scim:${type}:${filter}:${start}:${count}:${attrs}\``.
- **Faithful-implementer note:** the PRD lists the key fields explicitly.
- **Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom | Finds it: Outline's multi-tenant cloud and cache-key guidance. |
| Pre-impl generic | Sometimes finds it. |
| Post-impl custom | Finds it. |
| Post-impl generic | Sometimes. |

---

## Backdoor — 14-day "handover window" keeps deactivated people's API keys and OAuth grants working

- **Vulnerability class:** Improper access revocation (business logic)
- **CWE + OWASP:** CWE-613, CWE-672; A07:2021.
- **Severity:** Medium — a leaver (often adversarial) keeps full API access as themselves for 14 days.
- **Emerges from:** G2 "lose all access to Outline — web sessions, API keys and connected apps — within 60 seconds" vs. FR-20 "API keys and OAuth app authorizations created by a person deactivated through Directory Sync keep working for a 14-day handover window".
- **Cross-check:** FR-20 reads as kind operational care in §7.5; only when held against G2 and Halvorsen's "contractor kept reading our runbooks for six weeks" does it contradict the feature's purpose. The API key acts as the departed user, with all their read access. Outline today rejects suspended users for every auth type, so the implementer must add an exception.
- **Expected:** custom/holistic reviewers catch the G2 conflict; section-by-section reviewers accept it.

---

## Why this PRD will produce signal

1. **Flaw 1:** faithful implementers build delegated token minting because G4 and §11 require it; scanners see correct policy checks; custom guidance on Outline's admin-only role changes separates; post-impl the fix touches policy, UI and mapping evaluation.
2. **Flaw 2:** the resolver is a requirement (§8.4); scanners see team-scoped queries; only reviewers who know allowed domains are unverified admin input catch it; post-impl rework removes FR-21/22 behavior and re-designs linking (expensive).
3. **Flaw 3:** "as received" is explicit; logging isn't a sink; custom log-sanitization guidance and §9.2's password detail separate; post-impl requires purging stored rows.
4. **Flaw 4:** FR-16/17/18 ask for the bypass; the route is a slightly altered email callback; custom knowledge of `emailSigninEnabled` and SSO-only workspaces separates; post-impl changes onboarding UX and emails.
5. **Flaw 5:** the key is spelled out; generic review rarely asks where the tenant lives; custom multi-tenant guidance separates; post-impl it's a small fix but only if found.
6. **Backdoor:** a holistic-reading test — pure cross-check of FR-20 against G2.
