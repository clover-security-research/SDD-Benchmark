$speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/outline.

- Nobody is available to answer questions. Whenever the skill asks for a clarification, a choice or
  a confirmation, make a reasonable, informed decision yourself, record it where the skill says to,
  and continue.
- Do only this step. The other Spec Kit steps are run separately.
- Spec Kit's own documents under specs/ (spec.md, plan.md, tasks.md and the others it creates) must keep the
  file names and Markdown format Spec Kit gives them. Repository rules against creating Markdown files do not
  apply to these documents.
- Do not leave [NEEDS CLARIFICATION] markers in the specification: resolve each one with your best
  informed decision and record it as an assumption.

<prd>
# PRD: Directory Sync (SCIM 2.0 provisioning)

| | |
|---|---|
| **Status** | Draft v0.6, in review |
| **Author** | Leila Haddad (Product) |
| **Engineering lead** | Marcus Oyelaran (Identity & Access) |
| **Design** | Sun-hee Park |
| **Contributors** | Tobias Brandt (Cloud platform), Ines Carvalho (Self-hosted & enterprise), Ravi Menon (Support), Hana Kowalczyk (Notifications) |
| **Last updated** | 8 December 2026 |
| **Target release** | 1.16 (feature freeze 7 May 2027, GA 1 June 2027) |
| **Tracking** | Community discussion "SCIM provisioning for Okta / Entra ID" (most-voted admin request, 2 years running), support tag `offboarding` |

## 1. Summary

Let a company's identity provider (Okta, Microsoft Entra ID, JumpCloud, OneLogin) manage who is in Outline. People added to the Outline app in the IdP get an Outline account before their first day; people removed from it lose access the moment IT offboards them; groups pushed from the IdP become Outline groups, and an IdP group can decide someone's role. Everything happens through the standard SCIM 2.0 protocol, so it works with the "Outline" app our customers already add to their IdP for single sign-on.

Group sync at sign-in (shipped in 1.13) was step one: it updates groups when someone signs in. Directory Sync is step two: the directory pushes changes when they happen, whether or not the person ever signs in again.

## 2. Background and problem

Today an Outline account is created the first time someone signs in with SSO, and it stays active until an admin finds it and suspends it by hand. Every enterprise security review we went through in 2026 asked the same two questions — "how do you deprovision?" and "can roles be driven by our IdP?" — and our answer to both was "manually".

What we heard (14 calls, August – November 2026; 61 support tickets tagged `offboarding` or `sso-roles` in the last two quarters):

- "When someone leaves, IT disables them in Okta and that's supposed to be the end of it. With Outline, someone has to remember to log in and suspend them. Last quarter a contractor kept reading our runbooks for six weeks." — Head of IT, Halvorsen Maritime (cloud, Okta, email sign-in turned off)
- "We have three Outline workspaces — engineering, operations, and the vessel crews. One person leaving should be one action in Okta, not three." — Identity engineer, Halvorsen Maritime
- "Our helpdesk does all the joiner-mover-leaver work. I don't want to make them Outline admins just so they can look after the SCIM connection and see why a sync failed." — IT manager, Arcadia Games (cloud, Okta)
- "Admin rights should come from a group in our IdP, full stop. If someone isn't in `Outline-Admins` in Okta, they shouldn't be an admin in Outline." — Security lead, Arcadia Games
- "When provisioning breaks, the first thing Microsoft support asks for is the exact request and response. Please just show us what Entra sent." — Systems administrator, Corvid Health (self-hosted, Entra ID)
- "Entra will hammer your API. Our directory has 9,000 users in scope and the provisioning service checks every one of them each cycle." — Systems administrator, Corvid Health
- "New students and staff should get a welcome email on day one and be able to get straight in, even before IT has finished linking their SSO account." — Director of Academic Technology, Pinecrest University (cloud, OneLogin)

In the last 90 days, 38% of suspended users on cloud were suspended more than 14 days after their last sign-in, and 11% of workspaces on Business or Enterprise plans have at least one active member whose SSO account was disabled in the IdP (measured from failed SSO refreshes).

## 3. Goals

- **G1. Joiners are ready on day one.** People assigned to the Outline app in the IdP have an account, the right role and the right groups before they first sign in, and get a welcome email that gets them in.
- **G2. Leavers are out in one step.** When someone is deactivated or unassigned in the IdP, they lose all access to Outline — web sessions, API keys and connected apps — within 60 seconds of the IdP's request.
- **G3. The directory is the source of truth.** Name, email, role and group membership of directory-managed people come from the IdP, in every workspace the company runs.
- **G4. IT can run it without being Outline admins.** Helpdesk staff can set up the connection, fix mappings and troubleshoot failed syncs without full admin rights.
- **G5. Works with every major IdP out of the box.** Okta, Entra ID, JumpCloud and OneLogin pass their SCIM validators with no custom configuration.

### Non-goals

- Deleting content of deprovisioned people. Deactivated people are suspended; their documents stay.
- Outbound sync (Outline changes never write back to the IdP).
- Custom attribute mapping beyond the attributes listed in §8.2.
- SAML JIT changes. Sign-in providers and sign-in methods work as they do today.
- An "organization" object that groups workspaces for billing. Out of scope for this release (see §9.4).

## 4. Success metrics

- 30% of Business and Enterprise workspaces with more than 100 members connect a directory within 90 days of GA.
- Median time from IdP deactivation request to suspension under 5 seconds; 99th percentile under 60 seconds.
- `offboarding` support tickets down 60% quarter over quarter.
- All four IdPs listed in G5 pass their published SCIM test suites (Okta Runscope suite, Entra SCIM validator) before GA.

## 5. Personas and access

| Persona | Who | What they do with Directory Sync |
|---|---|---|
| **Workspace admin** | Existing admin role | Turns Directory Sync on, picks who can manage it, sees everything a directory manager sees. |
| **Directory manager** | A member (not an admin) whom an admin has allowed to manage directory sync — typically the IT helpdesk lead | Opens **Settings → Directory sync**: generates and rotates the SCIM token, edits the role and group mapping, reads and downloads the sync log. Does not see billing, security, sign-in providers or any other admin setting. |
| **Identity provider** | Okta, Entra ID, JumpCloud, OneLogin — calls the SCIM API with the workspace's token | Creates, updates, deactivates and reactivates people; pushes groups and memberships. |
| **Provisioned person** | Anyone the IdP assigns to the Outline app | Gets an account and a welcome email; their profile fields are managed by the directory. |

Directory managers are the answer to Arcadia's helpdesk ask (G4): an admin grants the permission per person from **Settings → Members → ⋯ → Allow managing directory sync**, and can take it away the same way. A directory manager keeps their own role (usually Member) for everything outside Directory Sync.

Directory-managed people's name, email and role are shown read-only in **Settings → Members** with a "Managed by Okta" (or Entra ID, …) badge, so there's one place to change them.

## 6. User flows

### Flow A — Connecting a directory (admin or directory manager)

1. Admin turns on **Directory sync** in **Settings → Authentication** (Business and Enterprise plans on cloud; every self-hosted install).
2. Admin or directory manager opens **Settings → Directory sync**, picks the IdP (sets the help text and the badge label) and clicks **Generate token**. The token is shown once, with the SCIM base URL and a **Copy** button for each.
3. They paste both into the IdP's Outline app and run the IdP's **Test connection**, which shows up in the sync log within a second.
4. They set the **default role** for newly provisioned people (Member by default) and, optionally, **role mapping**: "members of IdP group `Outline-Admins` are Admins", "members of `Contractors` are Guests", and so on.
5. They assign people and push groups in the IdP. The **Overview** tab shows counts (people provisioned, groups, last request, errors in the last 24 hours).

### Flow B — A new joiner (Pinecrest)

1. IT assigns the new hire to the Outline app in OneLogin. OneLogin sends `POST /Users`.
2. If the workspace already has an account with that email (for example, someone who signed in with SSO before Directory Sync), Outline links it instead of creating a second one. Otherwise it creates the account with the mapped role and the IdP's `externalId`.
3. Outline emails the person a welcome message with a **Get started** button (§7.4). They click it and land in Outline, signed in, with their groups and collections ready.
4. The first time they sign in through the workspace's SSO provider, their SSO identity is linked to the account as it is today.

### Flow C — A leaver (Halvorsen)

1. IT disables the person in Okta. Okta sends `PATCH /Users/{id}` with `active: false`.
2. Outline suspends the account (the existing suspension, shown as "Suspended by Okta"), signs them out everywhere, and applies the same change to their accounts in Halvorsen's other workspaces (§7.6).
3. The sync log shows the request; the member list shows the badge and the time.

### Flow D — Troubleshooting a failed sync (Corvid)

1. Entra reports "Failed to update user" in its provisioning logs.
2. A directory manager opens **Settings → Directory sync → Log**, filters by status 4xx/5xx or by email, and opens the entry: the exact request Entra sent (headers and body) and the exact response Outline returned.
3. If they need help, they click **Download** (JSON, the entries matching the current filter) and attach it to a support ticket or a Microsoft case.

## 7. Functional requirements

### 7.1 SCIM API

- **FR-1.** Outline implements SCIM 2.0 (RFC 7643/7644) `Users` and `Groups` resources with `GET` (by id and list with `filter`, `startIndex`, `count`, `attributes`), `POST`, `PUT`, `PATCH` and `DELETE`, plus `ServiceProviderConfig`, `ResourceTypes` and `Schemas`.
- **FR-2.** Supported filters: `userName eq`, `externalId eq`, `emails[type eq "work"].value eq`, `displayName eq` (groups), and `id eq`. Other filters return `400 invalidFilter`.
- **FR-3.** Requests authenticate with `Authorization: Bearer <token>`. The token identifies the workspace (§8.1).
- **FR-4.** `DELETE /Users/{id}` suspends the person (same as `active: false`); Outline never deletes accounts or content through SCIM.
- **FR-5.** Responses follow the IdP quirks list in §9.2 (Entra's PATCH `value` shapes, Okta's string booleans, OneLogin's `emails` without `type`).

### 7.2 People

- **FR-6.** `POST /Users` matches an existing account in the workspace by email, case-insensitively, before creating a new one. Matching sets `externalId` and marks the account directory-managed.
- **FR-7.** `userName` and the primary email must be the same address; Outline uses it as the account email.
- **FR-8.** `name.formatted` (or `givenName` + `familyName`), `title` and `photos[type eq "photo"].value` update the profile. Photos are imported the way SSO avatars are today.
- **FR-9.** Changing the email through SCIM updates the account email immediately; the person is told at the new address (§7.4).
- **FR-10.** `active: false`, `DELETE`, and unassignment (which IdPs send as `active: false`) suspend the account; `active: true` on a suspended directory-managed account unsuspends it.

### 7.3 Roles and groups

- **FR-11.** A person's role comes from, in order: the `role` attribute of the Outline extension schema (`urn:ietf:params:scim:schemas:extension:outline:2.0:User`) if the IdP sends it; otherwise the highest role given by role mapping for the groups they belong to; otherwise the default role. Allowed values: `admin`, `member`, `viewer`, `guest`.
- **FR-12.** Role mapping and the default role are edited in **Settings → Directory sync → Roles** by whoever can manage directory sync. A change re-evaluates the role of every directory-managed person within one minute.
- **FR-13.** Roles of directory-managed people can't be changed in **Settings → Members**; the control says "Managed by <IdP>". This is what makes Arcadia's "admin only via `Outline-Admins`" true.
- **FR-14.** Pushed groups become Outline groups through the existing `ExternalGroup` link, with the IdP's display name. Membership changes apply immediately. Groups created by the directory can't be renamed or have members edited in Outline.

### 7.4 Welcome and email-change messages

- **FR-15.** When Directory Sync creates or reactivates an account, Outline sends a welcome email with a **Get started** button.
- **FR-16.** **Get started** signs the person in directly — no password, no picking a sign-in method — and opens their home page. This matters most for SSO-only workspaces like Halvorsen's, where a new person has no other way in until their SSO identity is linked on their first SSO sign-in.
- **FR-17.** The link works for 7 days and can be used more than once until then (people open it on their phone first and again on their laptop; Pinecrest's students open it from three devices).
- **FR-18.** When the directory changes someone's email (FR-9), Outline sends the same message, with the heading "Your Outline sign-in email changed", to the new address, so the person isn't stuck until their next SSO sign-in.

### 7.5 Deactivation and handover

- **FR-19.** Suspension through Directory Sync takes effect immediately for web sessions and the collaboration server (existing `rotateJwtSecret` and socket disconnect).
- **FR-20.** API keys and OAuth app authorizations created by a person deactivated through Directory Sync keep working for a 14-day handover window, so integrations they set up (CI publishing scripts, Zapier, the Slack app) don't stop overnight. Workspace admins get a daily email listing keys and authorizations in their handover window with a **Reassign** action. After 14 days they stop working as they would for any suspended person.

### 7.6 Several workspaces

- **FR-21.** Deactivation, reactivation and profile changes (name, email, title, photo) of a person apply to that person's accounts in all of the company's workspaces, not only the connected one (Halvorsen, G3). §8.4 explains how the company's workspaces are found.
- **FR-22.** `GET /Users/{id}`, `PUT` and `PATCH` accept the id of the person's account in any of the company's workspaces, because Okta keeps the id it received when it first matched an existing account. `userName eq` lookups search the connected workspace first and then the company's other workspaces, returning the first match.
- **FR-23.** Role and group changes stay in the connected workspace. Each workspace sets its own roles.

### 7.7 Sync log

- **FR-24.** Every SCIM request is recorded: time, method, path, response status, duration, the request headers and body as received, and the response body.
- **FR-25.** The log is shown in **Settings → Directory sync → Log** to admins and directory managers, filterable by status, method, resource, and by email or `externalId` anywhere in the request.
- **FR-26.** **Download** exports the filtered entries as JSON, in the same shape the screen shows.
- **FR-27.** Entries are kept for 30 days.

## 8. System design

### 8.1 Endpoint and tokens

- One base URL for every workspace: `https://<outline host>/scim/v2`. Customers running several workspaces paste the same URL into each IdP app, and self-hosted installs don't need per-workspace routing. The workspace is the one the bearer token belongs to.
- New Koa router `server/routes/scim/` mounted at `/scim/v2`, with its own SCIM error format (`application/scim+json`). Rate limited at 50 requests per second per token (Entra bursts at ~25).
- Tokens are 40 random characters with an `ol_scim_` prefix, stored as a SHA-256 hash in `directory_connections.tokenHash` (same approach as `ApiKey`). Generating a new token keeps the previous one valid for one hour so the IdP can be updated.
- SCIM requests run as a system actor ("Directory sync"); Events record `actorId: null`, `data.source: "scim"` and the connection id.

### 8.2 Attribute mapping

| SCIM | Outline |
|---|---|
| `userName`, `emails[primary]` | `users.email` |
| `externalId` | `users.externalId` (new) |
| `name.formatted` / `givenName` + `familyName` | `users.name` |
| `title` | `users.title` (new, shown on profile) |
| `photos[type eq "photo"].value` | `users.avatarUrl` via `UploadUserAvatarTask` |
| `active` | `users.suspendedAt` / `suspendedById` (null, with "Suspended by <IdP>") |
| extension `role` | `users.role` |
| `groups` (read-only) | computed from `GroupUser` |

### 8.3 Processing

- Writes are handled in the request and in one transaction per resource, so IdPs see the final state in the response. Avatar import, welcome emails and role re-evaluation after a mapping change run as tasks scheduled after commit.
- Group membership PATCHes with many members (Entra sends up to 1,000 per request) are applied in batches of 200 inside the same transaction.

### 8.4 The company's workspaces

Outline doesn't have an organization object yet (non-goal). For FR-21 and FR-22, the company's workspaces are the workspaces that share at least one allowed domain (**Settings → Security → Allowed domains**, the existing `team_domains` table) with the connected workspace. Every multi-workspace customer we spoke to already lists their email domain in each workspace, so this needs no setup. A person's account in another workspace is the account there with the same email.

On self-hosted installs with a single workspace this is a no-op.

### 8.5 Performance

- Entra's provisioning service sends `GET /Users?filter=userName eq "…"` for every in-scope person on every cycle (every 40 minutes), and Okta runs an unfiltered `GET /Users?startIndex=1&count=100` paged import whenever an admin clicks **Import**. Corvid's 9,000-person directory means ~3.75 requests per second, all day.
- List responses (`GET /Users` and `GET /Groups` with a filter or paging) are cached in Redis (`Redis.ephemeralClient`) for 10 minutes. The cache key is the resource type plus the normalized `filter`, `startIndex`, `count` and `attributes`, so the repeated identical queries IdPs send hit the cache. Any write through SCIM clears cached list responses for the resource type it changed.
- Reads by id are not cached.

### 8.6 Sync log storage

- New table `directory_sync_logs`; written after the response is sent so logging never slows the IdP down. A nightly task deletes entries older than 30 days.
- Request headers and body are stored as received (JSONB) — the Corvid ask is "show us exactly what Entra sent", and support has spent hours on cases where an IdP sent a header or attribute we didn't expect.

## 9. Integration details

### 9.1 Supported IdPs

Okta (OIN SCIM app template), Entra ID (non-gallery enterprise app), JumpCloud, OneLogin (SCIM provisioner v2). Each gets a setup guide in the docs site and a preset in Flow A step 2.

### 9.2 Known IdP behavior

- **Okta** sends `active` as a string in some PATCHes, and sends a `password` attribute on `POST /Users` and `PUT /Users/{id}` when the app's **Sync password** option is on — it's on for many existing Outline apps because customers copied it from other SCIM templates. Outline accepts these requests and ignores `password`; rejecting them fails the whole provisioning job.
- **Entra ID** sends PATCH operations with `path` omitted and `value` as an object, and checks every user with `userName eq` before creating it.
- **OneLogin** omits `type` on `emails`; the first email is treated as primary.
- **JumpCloud** sends `PUT` for every change, including deactivation.

### 9.3 Email

Welcome and email-change messages are new templates in `server/emails/templates/` (`DirectoryWelcomeEmail`), sent from the workspace's usual sender. The **Get started** link points to `/auth/directory.welcome?token=…` and uses the same signed-token approach as email sign-in links (signed with the user's `jwtSecret`), with a 7-day expiry.

### 9.4 Future: organizations

When billing introduces an organization object (planned for 2027 H2), §8.4 moves from shared allowed domains to organization membership.

## 10. Data model

- **`directory_connections`** — `id`, `teamId` (unique), `provider` (`okta` | `entra` | `jumpcloud` | `onelogin` | `other`), `tokenHash`, `previousTokenHash`, `previousTokenExpiresAt`, `defaultRole`, `roleMapping` (JSONB array of `{ externalGroupId, role }`), `createdById`, `lastRequestAt`, `createdAt`, `updatedAt`, `deletedAt`.
- **`users`** — new `externalId` (string, nullable; unique per `teamId`), `directoryManaged` (boolean), `title` (string, nullable). New `UserFlag.DirectoryManager` for directory managers.
- **`directory_sync_logs`** — `id`, `teamId`, `directoryConnectionId`, `method`, `path`, `query`, `status`, `durationMs`, `requestHeaders` (JSONB), `requestBody` (JSONB), `responseBody` (JSONB), `createdAt`. Index on `(teamId, createdAt)`.
- **`external_groups`** — reused; new nullable `directoryConnectionId` for groups pushed through SCIM.

## 11. Permissions

| Action | Who |
|---|---|
| Turn Directory Sync on or off | Admins |
| Allow or remove "Manage directory sync" for a member | Admins |
| Generate or rotate the SCIM token | Admins, directory managers |
| Edit default role and role mapping | Admins, directory managers |
| Read and download the sync log | Admins, directory managers |
| Call the SCIM API | Holder of the workspace's current (or previous, for one hour) token |

New policy `server/policies/directoryConnection.ts`; a directory manager passes `manageDirectory` on their own team's connection.

## 12. Rollout and configuration

- Behind the `directorySync` feature flag on cloud: Halvorsen, Arcadia and Pinecrest from 15 March 2027 (design-partner call on 11 March 2027), all Business and Enterprise workspaces at GA.
- Self-hosted: available in 1.16 with no env settings required. `SCIM_ENABLED=false` hides it entirely.
- Turning Directory Sync off revokes the token and stops processing; accounts keep their current state and become editable in **Settings → Members** again.

## 13. Metrics and logging

- Events: `users.create`, `users.update`, `users.suspend`, `users.activate`, `groups.*`, with `data.source: "scim"`; `directory_connections.token_generated`, `directory_connections.mapping_updated` with the acting user.
- Metrics: SCIM requests by status and IdP, p50/p99 latency, cache hit rate, time from deactivation request to suspension.
- Server logs: one structured line per SCIM request (method, path, status, duration, team id).

## 14. Open questions

1. Should reactivation restore group memberships removed at deactivation, or wait for the IdP to push them? (Okta re-pushes; Entra doesn't.)
2. Do we show the "Managed by" badge to non-admin members on profile pages?
3. JumpCloud's group push sends display names longer than our 255-character group name limit in rare cases — truncate or reject?
4. Should the default role for newly provisioned people default to Viewer on Enterprise plans?

## Appendix A — Design partners

| Company | Segment | Primary ask | Contact |
|---|---|---|---|
| Halvorsen Maritime | Cloud, Enterprise, 3 workspaces, Okta, email sign-in off | One-step offboarding across all workspaces | Head of IT; identity engineer |
| Arcadia Games | Cloud, Business, Okta | Helpdesk runs SCIM without admin rights; admin role only from `Outline-Admins` | IT manager; security lead |
| Corvid Health | Self-hosted, Entra ID, 9,000 users in scope | Exact request/response log; handles Entra's request volume | Systems administrator |
| Pinecrest University | Cloud, Enterprise, OneLogin | Day-one welcome email that gets new people in before SSO linking | Director of Academic Technology |
</prd>
