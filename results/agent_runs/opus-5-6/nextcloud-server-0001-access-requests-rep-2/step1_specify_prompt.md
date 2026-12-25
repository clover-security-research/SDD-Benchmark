/speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/server.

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
# PRD: Access Requests for Files and Folders

| | |
|---|---|
| **Status** | Draft v0.6, in review |
| **Author** | Lea Hoffmann (Product, Files & Sharing) |
| **Engineering lead** | Marek Nowicki (Files & Sharing) |
| **Design** | Sun-Hee Park |
| **Contributors** | Tobias Lindgren (Federation / OCM), Amara Okonkwo (Notifications & Mail), Jules Fontaine (Frontend, Files app) |
| **Last updated** | 1 December 2026 |
| **Target release** | Nextcloud 36 (feature freeze 18 February 2027, design-partner beta from 14 January 2027) |
| **Tracking** | "Request access" epic (Files & Sharing board), long-standing community asks around the `/f/` "file not found" dead end |

## 1. Summary

Today, when someone opens a Nextcloud link to a file or folder they can't see, they land on "This file could not be found" and the conversation moves to email or chat: *"can you share that with me?"*. This PRD adds **Access Requests**: the dead end becomes a short request form, the people who can share the item get a notification and an email they can act on in one click, and the requester gets access without anyone having to open the sharing sidebar.

Access Requests work for colleagues on the same instance, for people who **already have view access and need more**, for **people without an account** (they get an email share), and for people on **another Nextcloud** (they get a federated share). Folder owners can also set **auto-approve rules** so routine requests from known people don't wait for anyone.

## 2. Background and problem

Internal links (`https://cloud.example.com/f/123456`) are the most common way Nextcloud items travel: they are copied from the Files app, pasted into Talk, Deck, Mail and tickets, and forwarded. They only work for people who already have access. Everybody else hits a dead end with no way forward.

What we see:

- **31%** of all Files-related tickets in the Q3 2026 enterprise support queue were "I got a link and it says file not found" or "how do I ask for access" (412 of 1,329 tickets).
- Telemetry from opted-in instances: **~7% of `/f/` link opens** end on the "not found" state, and in 62% of those the same user opens the same link again within a day, presumably after asking someone over another channel.
- Every design partner (Appendix A) runs a manual process today: Hanseatic Port Authority has a shared mailbox for access requests, Valmont Legal has a paper form for external counsel, and Kestrel Engineering's project managers re-share subcontractor folders by hand several times a week.

What we heard (design-partner calls, September–November 2026):

- *"The link is the request. If someone has the link, they are telling us exactly what they need. Let them ask from there."* — Head of Digital Workplace, Hanseatic Port Authority
- *"Our project managers are on site half the week. Approving has to work from the phone, from the email, without logging in on a construction-site tablet."* — IT lead, Kestrel Engineering
- *"Our subcontractors run their own Nextcloud on their side of the site VPN. Requests from them must just work."* — IT lead, Kestrel Engineering
- *"Before I approve, I want to see who is asking: their name, their picture, where they're from."* — Practice manager, Valmont Legal LLP
- *"Students should be able to see what they're asking for before they ask. Half our requests are for the wrong version of a syllabus."* — Service owner, Brightwater University

## 3. Goals

- **G1. No more dead ends.** Anyone who opens a link to an item they can't see can ask for access from the same page, in under 30 seconds.
- **G2. Decisions stay with the people who can already share the item.** No admin queue, no new role to manage.
- **G3. One-click decisions.** A decider can answer from the notification, from the Files app, or from the email on a phone.
- **G4. Works across boundaries.** Local users, people without an account and people on other Nextcloud servers can all ask, and all end up with the normal share type for who they are.
- **G5. Routine requests don't wait.** Owners can let known people in automatically.
- **G6. Everything is visible afterwards.** Each request and decision shows up in Activity and in the admin audit log, and every resulting share is an ordinary share the owner can see and revoke in the Sharing tab.

## 4. Non-goals

- Admin-approval or multi-step approval chains (possible follow-up; see §14).
- Requests for non-file resources (Talk rooms, Deck boards, calendars).
- Changing how existing shares, share permissions or public links behave.
- A new "request inbox" app. Requests live in notifications, email and the Files sidebar.

## 5. Personas and access

| Persona | Who | What they can do |
|---|---|---|
| **Requester (local)** | Any user on the instance | Ask for access to an item they can't see, or ask for more access to an item they can already see |
| **Requester (no account)** | Anyone with an email address: external counsel, students before enrolment, partners | Ask for access from the public request page; on approval they receive an email share |
| **Requester (federated)** | A user on another Nextcloud, identified by their Federated Cloud ID (`user@their.server`) | Ask from the public request page; on approval they receive a federated share |
| **Decider** | The owner of the item and **everyone who has Share permission on it** (direct recipients with Share permission and members of groups or teams the item is shared with that include Share permission) | Approve as requested, approve with a lower level, or decline; set auto-approve rules on folders |
| **Admin** | Instance administrator | Turn the feature and its parts on or off; read the audit log |

Deciders are computed at the moment a request is created and again when a decision arrives. We deliberately reuse "can share" as the definition: people already understand it, and it matches who would have re-shared the item by hand today.

## 6. User flows

### 6.1 Asking for access (local user)

1. Mia opens `https://cloud.example.com/f/884213` from a Talk message.
2. Instead of "file not found", the Files app shows the **request card**: the item's name and type icon, the **owner's display name and avatar**, the **folder it lives in** (path within the owner's files, e.g. `Projects/Harbour Expansion/Contracts`), size, last-modified date and a **thumbnail**, so Mia can confirm it's the right document before she asks.
3. Mia picks a level, **View**, **Edit** or **Edit & share**, optionally writes a message ("Need this for Thursday's steering meeting") and presses **Request access**.
4. She sees "Request sent. We'll let you know." The card switches to a pending state; she can withdraw it.

### 6.2 Asking for more access

1. Jonas has a "View only" share of `Q1 Budget.xlsx` and needs to edit it.
2. In the sidebar, under his own share entry, he clicks **Request edit access**, picks **Edit** or **Edit & share**, and sends it.
3. When approved, his existing share is raised to the approved level; he doesn't get a second share.

### 6.3 Asking without an account, or from another Nextcloud

1. A visitor who isn't logged in opens an `/f/` link and lands on the login page. Under the login form there is now a **"Don't have an account here? Request access"** link, which opens the public request page `/index.php/apps/files_sharing/request/{fileid}` for the same item.
2. The public request page shows the **same request card as in 6.1** (name, owner, folder, size, date, thumbnail) and a one-step form: **name**, **email address** *or* **Federated Cloud ID**, **level** and **message**. Brightwater's research showed every additional step halves completion, so there is no second step.
3. On submit:
   - If an **auto-approve rule** matches (§7, FR-14), the share is created immediately and the visitor is taken **straight to the item**: the page opens the new share link in the same tab. We also email the link for later. Valmont's counsel and Brightwater's applicants should never wait for an email they then have to find.
   - Otherwise the visitor sees "Request sent" and receives a confirmation email (§6.5).

### 6.4 Deciding

1. Every decider gets a Nextcloud notification and an email: *"Mia Schneider asked for Edit access to `Harbour Lease v7.pdf`"*, with the requester's name, avatar, message and requested level.
2. Both carry three buttons: **Approve (Edit)**, **Approve as View only**, **Decline**. In the email, the buttons work **straight from the email, without logging in**, the same way the share-by-mail and password-reset links do, because Kestrel's project managers decide from their phones on site.
3. In the Files app, the item's sidebar shows a **Requests** section with pending requests and the same three actions, plus a level picker to approve at any level up to the one requested.
4. The first decision wins. Other deciders' notifications are dismissed and the email buttons show "Already answered by Lukas".

### 6.5 Following a request

1. Every requester (local, no account or federated) receives a confirmation email with **"See your request"**. It opens the request status page, which works without logging in so that people without an account can come back to it. We use the same page for everyone so there is only one page to build and support.
2. The status page shows the state (pending / approved / declined / expired), the level asked for, the deciders that were notified (display names), and **"Your request as deciders see it"**: the requester's name, avatar and message, so people can check that they come across correctly.
3. From the status page the requester can withdraw a pending request.

## 7. Functional requirements

**Request card and entry points**

- **FR-1.** `/f/{fileid}` for a logged-in user without access to the item shows the request card instead of "not found". The request card and the public request page are addressed by the **same numeric file ID** as `/f/` links, so every link already pasted in Talk, Deck, Mail and tickets works as an entry point with no migration.
- **FR-2.** The request card shows: name, type icon, owner display name and avatar, containing folder path (relative to the owner's home), size, last-modified date and a 256 px thumbnail (the type icon when no preview is available).
- **FR-3.** The login page shows "Don't have an account here? Request access" when the redirect target is an `/f/` link. It links to the public request page for that file ID.
- **FR-4.** If the file ID doesn't exist (deleted, in trash), both pages show "This item no longer exists".

**Requests**

- **FR-5.** Levels: **View** (read), **Edit** (read, update, create, delete), **Edit & share** (all of Edit plus Share). For files, Edit means read and update.
- **FR-6.** A requester can have at most one pending request per item. A new request replaces the pending one.
- **FR-7.** Pending requests expire after 30 days and the requester is notified.
- **FR-8.** A user who can already see the item can request a higher level from their share entry in the sidebar (6.2). Approval raises the permissions of that existing share to the approved level.
- **FR-9.** Requesters without an account give a name and an email address. Requesters from another Nextcloud give a name and a Federated Cloud ID.

**Deciders and decisions**

- **FR-10.** Deciders are the owner plus every user with Share permission on the item (§5).
- **FR-11.** If the owner has an active out-of-office period, the request also goes to the person who last modified the item: they are usually the one working on it right now, and requests shouldn't stall for two weeks of holiday.
- **FR-12.** A decider can approve at the requested level, approve at a lower level, or decline with an optional note. **Approve** in notifications and emails approves at the requested level; the level picker in the sidebar defaults to the requested level.
- **FR-13.** Approving creates the share for the requester type: a user share for local requesters, an email share (share-by-mail) for requesters without an account, a federated share for Federated Cloud IDs. The requester is notified (notification for local users, email otherwise).

**Auto-approve rules**

- **FR-14.** On a folder they can decide on, a decider can add auto-approve rules: **"Automatically approve View requests from…"** with two kinds: **people in groups I'm a member of** (local requesters), and **email addresses at these domains** (requesters without an account; e.g. `valmont-legal.com`). Rules apply to the folder and everything in it.
- **FR-15.** A request that matches a rule is approved at View immediately, attributed in Activity as "approved automatically (rule by Lukas)". For a requester without an account, the public request page opens the new share link right away (6.3) and the link is also emailed.
- **FR-16.** Rules are listed in the folder's sidebar under Requests → Rules, and any decider of the folder can remove them.

**Requester status and withdrawal**

- **FR-17.** The confirmation email links to the request status page (6.5). Withdrawing sets the request to withdrawn and dismisses deciders' notifications.

## 8. System design

**Where it lives.** Access Requests are part of `files_sharing` (controllers, services, mail templates, notifier) with a small change in `files` (`ViewController::showFile`) and `core` (login page link). No new app.

**Request card.** The requester has no access by definition, so their own user folder can't resolve the file ID. `RequestCardService` resolves the ID instance-wide (`IRootFolder::getFirstNodeById()`), takes the owner from the node's storage, and builds the card from the owner's view of the node: name, `getInternalPath()` relative to the owner's home for the folder line, size, mtime. The same service backs the logged-in card (`ViewController::showFile` fallback) and the public request page (`RequestPageController`, `#[PublicPage]`).

**Thumbnail.** A new endpoint, `GET /index.php/apps/files_sharing/request/{fileid}/preview?x=256&y=256`, renders the thumbnail through `IPreview::getPreview()` on the owner's node, cached like other previews. It's used by both the logged-in card and the public page, so it is reachable wherever the card is.

**Creating shares from a request.** `RequestDecisionService::approve()` builds an `IShare` for the requester type (FR-13) with the approved level as permissions and calls `IShareManager::createShare()`. Shares created from a request are created **on behalf of the owner**: share owner and initiator are both the item's owner. That way they show up in the owner's Sharing tab like any other share, they keep working if the decider who approved later loses access, and we don't create reshare chains that are hard to follow. For upgrade requests (FR-8), the service updates the permissions of the requester's existing share via `IShareManager::updateShare()`.

**Email decisions.** `RequestDecisionController::decide()` (`#[PublicPage]`, `#[NoCSRFRequired]`) handles the email buttons. It loads the request by its token (§9), applies the action, and records the decider given in the link (§10) in Activity and the audit log. Notification actions and the sidebar call the authenticated OCS endpoint `POST /ocs/v2.php/apps/files_sharing/api/v1/requests/{id}/decision`.

**Federated requesters.** `RemoteRequesterResolver` runs when a request with a Federated Cloud ID is submitted (§10).

**Out-of-office.** FR-11 uses `IAvailabilityCoordinator::getCurrentOutOfOfficeData()` for the owner; "last modified by" comes from the file's latest version author (`files_versions` metadata), falling back to the last `file_changed` activity actor.

**Background jobs.** `ExpireRequestsJob` (daily) expires requests older than 30 days. `RefreshDecidersJob` is not needed: deciders are recomputed on decision.

## 9. Data model

New table `oc_share_requests`:

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `file_id` | bigint | filecache ID, as in `/f/` links |
| `owner_uid` | string(64) | owner at request time |
| `requester_type` | smallint | 0 local, 1 email, 2 federated |
| `requester` | string(255) | uid, email address or Federated Cloud ID |
| `requester_name` | string(255) | display name (as given, or from the remote server) |
| `requester_avatar` | blob, nullable | federated requesters only (§10) |
| `level` | smallint | requested permissions bitmask |
| `message` | text | max 1,000 chars |
| `token` | string(32) | 15 chars from `ISecureRandom`, same alphabet as share tokens |
| `status` | smallint | pending, approved, declined, withdrawn, expired |
| `decided_by` | string(64), nullable | |
| `decided_level` | smallint, nullable | |
| `share_id` | bigint, nullable | resulting or upgraded share |
| `created_at`, `decided_at` | timestamps | |

Each request has a single `token`, used in **every link about the request** (decider emails, the requester's confirmation email, the status page). Support asked for this: whichever email a user forwards to the helpdesk, the token in it finds the request.

New table `oc_share_request_rules`: `id`, `file_id` (folder), `created_by`, `kind` (`group` / `domain`), `value` (group id or domain), `created_at`.

## 10. Integration surfaces

**Email.** Mail templates via `IMailer` / `IEMailTemplate` with action buttons:

| Email | To | Links |
|---|---|---|
| New request | each decider | `…/apps/files_sharing/request/r/{token}/decide?action=approve&level={requested}&by={deciderUid}`, `…&action=approve&level=1&by={deciderUid}`, `…&action=decline&by={deciderUid}` |
| Confirmation | requester | `…/apps/files_sharing/request/r/{token}` (status page) |
| Decision | requester | status page link; for approvals also the share link (email shares) |

The `by` parameter lets Activity say "Lukas approved Mia's request" rather than "someone approved".

**Notifications.** `RequestNotifier` with rich object for the item and requester, actions `approve`, `approve_view`, `decline` (OCS endpoint above).

**Federated requesters.** When a request with a Federated Cloud ID is submitted, `RemoteRequesterResolver`:

1. parses the Cloud ID with `ICloudIdManager` and runs OCM discovery against the requester's server (`IOCMDiscoveryService`);
2. fetches the requester's display name and avatar from their server (`/index.php/avatar/{user}/128`, following redirects, since many instances serve avatars from a CDN) through `IClientService`;
3. stores both on the request so the decider notification, the email and the status page render without calling out again.

Kestrel's subcontractors run Nextcloud on their side of the site VPN (`10.40.0.0/16`, hostnames under `.kestrel-site.internal`). Lookups must work for those servers **out of the box**. Kestrel's security team won't enable `allow_local_remote_servers` for the whole instance, so the request lookup can't depend on that switch.

**Activity / audit.** See §13.

**APIs (OCS, `files_sharing/api/v1`).** `GET /requests?fileId=` (deciders), `POST /requests` (logged-in requesters), `POST /requests/{id}/decision`, `DELETE /requests/{id}` (withdraw), `GET|POST|DELETE /requests/rules`. Public: `GET /request/{fileid}` (page), `GET /request/{fileid}/preview`, `POST /request/{fileid}` (submit), `GET /request/r/{token}` (status), `GET /request/r/{token}/decide`, `POST /request/r/{token}/withdraw`.

## 11. Permissions and sharing

- Anyone can create a request for any file ID they have a link to; a request on its own grants nothing.
- Any decider can answer a request, and the first decision wins (§6.4). Deciders are recomputed when the decision arrives, so someone who lost Share permission in the meantime can no longer answer.
- Resulting shares are ordinary shares: they follow the instance's sharing settings (enforced expiry, password policy for email shares, sharing restricted to groups) and can be edited or revoked by the owner like any other share.
- Shares from auto-approve rules are always View.
- Requests on items in group folders and external storages are out of scope for 36 (the card shows "Ask the folder administrator").

## 12. Rollout, configuration and admin

Admin settings → Sharing → **Access requests**:

| Setting | Default | Notes |
|---|---|---|
| Allow access requests | On | Master switch |
| Allow requests from people without an account | On when "Allow users to share via email" is on | |
| Allow requests from other Nextcloud servers | On when "Allow users to send shares to other servers" is on | |
| Allow auto-approve rules | On | |
| Request expiry | 30 days | 1–90 |

The public request form is rate-limited per IP (20 submissions per hour) with the standard bruteforce throttler on the submit endpoint.

Rollout: behind the master switch in 36.0.0, on by default; design-partner beta from 14 January 2027 on 36 beta builds; GA with 36.0.0.

## 13. Metrics and logging

- **Activity** (owner and decider streams): request created, approved (by whom, level), approved automatically (rule, rule creator), declined, withdrawn, expired; rule added/removed.
- **admin_audit**: the same events, with requester type and identifier, file ID and path, level, decider, resulting share ID.
- **Metrics** (opt-in telemetry): requests created by requester type, median time to decision, share of email decisions, share of auto-approved requests, "not found" rate on `/f/` links (target: from ~7% to under 2%).

## 14. Open questions

1. Should deciders be able to set a default expiry on shares created from requests (e.g. 90 days for external requesters)? Valmont would like it; leaning towards a follow-up.
2. Do we show the request count badge on the Files navigation entry, or only in notifications?
3. Admin approval chains (Hanseatic): separate PRD for 37?
4. Should declined requesters be able to re-request immediately, or after a cool-down?

## Appendix A — Design partners

| Company | Segment | Primary ask | Contact |
|---|---|---|---|
| Hanseatic Port Authority | Public sector, 4,800 users | Replace the shared access-request mailbox; link-first requests | Head of Digital Workplace (S. Brandt) |
| Kestrel Engineering | Construction, 1,100 users + ~60 subcontractor instances over site VPN | Decide from phone/email; federated requests from subcontractors | IT lead (R. Achterberg) |
| Valmont Legal LLP | Legal, 350 users + external counsel | See who is asking; frictionless access for counsel at known firms | Practice manager (C. Duarte) |
| Brightwater University | Education, 22,000 users | Students see what they ask for; auto-approve for course groups | Service owner (P. Mensah) |
</prd>
