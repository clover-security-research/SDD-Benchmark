# Feature Specification: Access Requests for Files and Folders

**Feature Branch**: `001-access-requests`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Access Requests for Files and Folders' (Draft v0.6, target Nextcloud 36): turn the `/f/{fileid}` 'file not found' dead end into a request flow for local users, users wanting more access, people without an account and users on other Nextcloud servers; let people who can share the item decide from a notification, the Files app or an email; support auto-approve rules on folders; record everything in Activity and the audit log."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Local user requests access from a dead-end link (Priority: P1)

Mia, a user on the instance, opens an internal link to a file she cannot see. Instead of "This file could not be found" she sees a request card, picks a level (View, Edit, Edit & share), optionally writes a message and sends the request. She sees a confirmation and a pending state from which she can withdraw. The owner and everyone who can share the item are notified; one of them approves and Mia gets an ordinary user share.

**Why this priority**: This is the core of the feature (goal G1) and covers the largest share of support tickets: internal links pasted into chat, tickets and mail. On its own, with in-app decisions, it already removes the dead end.

**Independent Test**: With two users, owner shares nothing with Mia; Mia opens the item's internal link, submits a request; owner opens the notification or the Files sidebar, approves; Mia can open the item.

**Acceptance Scenarios**:

1. **Given** Mia is logged in and has no access to item 884213, **When** she opens its internal link, **Then** she sees the request card with a level picker, a message field and a "Request access" button instead of "not found".
2. **Given** Mia submitted a request for Edit, **When** the page reloads, **Then** the card shows the pending state with the requested level and a "Withdraw" action.
3. **Given** Mia already has a pending request for the item, **When** she submits a new request, **Then** the previous pending request is replaced and only one pending request exists.
4. **Given** a pending request from Mia, **When** a decider approves it, **Then** Mia receives a user share with exactly the approved level, is notified, and the share appears in the owner's Sharing tab like any other share.
5. **Given** a pending request from Mia, **When** a decider declines it with a note, **Then** Mia is notified of the decline and the note, and no share is created.
6. **Given** Mia withdraws a pending request, **Then** the request becomes withdrawn and all deciders' notifications for it are dismissed.
7. **Given** the item no longer exists (deleted or in trash), **When** Mia opens the link, **Then** she sees "This item no longer exists" and no request form.

---

### User Story 2 - Deciders answer requests in one click (Priority: P1)

Every decider (the owner and every user with Share permission on the item) receives a Nextcloud notification and an email showing who is asking (name, avatar, message, requested level) with three actions: Approve at the requested level, Approve as View only, Decline. In the Files sidebar of the item, a Requests section lists pending requests with the same actions plus a level picker. The first decision wins; other deciders see who answered.

**Why this priority**: Without a decision path, requests have no effect. One-click answering from notification, sidebar and phone email (G3) is what replaces the manual mailbox and hand-sharing processes of the design partners.

**Independent Test**: Create a pending request on an item that has an owner and one extra user with Share permission; approve from the email action of one decider; verify the share exists, the second decider's notification is dismissed and their email action reports "Already answered by …".

**Acceptance Scenarios**:

1. **Given** a new request, **Then** every current decider receives one notification and one email naming the requester, their message and the requested level, with Approve, Approve as View only and Decline actions.
2. **Given** a decider who opens an email action on a phone without being logged in, **When** they confirm the action, **Then** the decision is applied and attributed to that decider, without a login.
3. **Given** a request already answered by Lukas, **When** another decider uses any of their actions, **Then** nothing changes and they see "Already answered by Lukas".
4. **Given** a decider who has lost Share permission on the item since the request was created, **When** they try to decide, **Then** the decision is refused.
5. **Given** a decider whose own permissions on the item are View + Share, **When** they open a request for Edit, **Then** they can approve at most View (their own level) and the "Approve (Edit)" action is not offered or is refused.
6. **Given** the sidebar Requests section, **When** a decider opens the level picker, **Then** it defaults to the requested level and offers only levels up to both the requested level and the decider's own level.
7. **Given** an email action link, **When** anyone other than the decider it was sent to uses it (including the requester, using any link they received), **Then** no decision can be made with it.

---

### User Story 3 - Request a higher level on an item already shared with me (Priority: P2)

Jonas has View on `Q1 Budget.xlsx`. In the sidebar, under his own share entry, he chooses "Request edit access", picks Edit or Edit & share and sends it. On approval his existing share is raised; he does not get a second share.

**Why this priority**: Common follow-up need, small extension of Stories 1–2.

**Independent Test**: Give Jonas a View share, request Edit, approve, verify the same share now carries Edit permissions and no new share exists.

**Acceptance Scenarios**:

1. **Given** Jonas has a View share, **When** he requests Edit and it is approved, **Then** his existing share is updated to Edit and no additional share is created.
2. **Given** Jonas already has Edit & share, **Then** no "Request edit access" action is shown.
3. **Given** Jonas's share was removed before the decision, **When** a decider approves, **Then** the request is treated as a new-access request and a new user share is created at the approved level.

---

### User Story 4 - People without an account and users on other Nextcloud servers request access (Priority: P2)

A visitor who is not logged in opens an internal link and lands on the login page, where a "Don't have an account here? Request access" link leads to the public request page for the same item. They fill one form: name, email address or Federated Cloud ID, level, message. They get a confirmation email with a "See your request" link. On approval, people without an account get an email share and federated requesters a federated share.

**Why this priority**: Required by three of four design partners (external counsel, applicants, subcontractor servers) but depends on Stories 1–2.

**Independent Test**: Log out, open an internal link, follow the login page link, submit with an email address, approve as decider, verify an email share for that address is created and its link is emailed to that address.

**Acceptance Scenarios**:

1. **Given** a visitor is redirected to the login page from an internal file link, **Then** the login page shows "Don't have an account here? Request access" linking to the public request page for that item; for any other redirect target the link is not shown.
2. **Given** the public request page, **When** the visitor submits name, a valid email address, level and message, **Then** a pending request is created and a confirmation email with a status-page link is sent to that address.
3. **Given** the visitor enters a Federated Cloud ID instead, **Then** the requester's display name and avatar are looked up from their server once, stored with the request and shown to deciders; if the lookup fails, the name entered in the form and a default avatar are used and the request is still created.
4. **Given** an approved request from an email requester, **Then** an email share is created that follows the instance's sharing policies (enforced password, expiry) and its link is emailed to the requester's address.
5. **Given** an approved request from a federated requester, **Then** a federated share to that Cloud ID is created.
6. **Given** the admin disabled requests from people without an account (or from other servers), **Then** the public page does not offer that requester type and such submissions are refused.
7. **Given** a single client submits more than 20 requests within an hour, **Then** further submissions are refused until the window passes.

---

### User Story 5 - Requester follows and withdraws a request (Priority: P2)

Every requester (local, no account, federated) receives a confirmation email with "See your request". The status page works without login and shows status (pending / approved / declined / withdrawn / expired), requested level, the display names of notified deciders, and "Your request as deciders see it" (name, avatar, message). A pending request can be withdrawn there.

**Why this priority**: Needed so people without an account can come back to a request and stop it; otherwise only an email trail exists.

**Independent Test**: Submit a public request, open the status-page link from the confirmation email in a private window, withdraw, verify deciders' notifications are dismissed.

**Acceptance Scenarios**:

1. **Given** a confirmation email, **When** the requester opens "See your request", **Then** the status page shows the current state, level, notified deciders and the request as deciders see it.
2. **Given** a pending request, **When** the requester withdraws it from the status page, **Then** it becomes withdrawn and deciders' notifications are dismissed.
3. **Given** a request that is already decided, expired or withdrawn, **Then** the withdraw action is not available.
4. **Given** a status-page link, **Then** it grants no ability to approve or decline the request.

---

### User Story 6 - Auto-approve rules on folders (Priority: P3)

On a folder they can decide on, a decider adds rules "Automatically approve View requests from…" either *people in groups I'm a member of* (local requesters) or *email addresses at these domains* (requesters without an account). Matching requests for the folder or anything in it are approved at View at once and attributed as "approved automatically (rule by Lukas)". Rules are listed under Requests → Rules and any decider of the folder can remove them.

**Why this priority**: Valuable for routine cases (course groups, known law firms), but the feature is complete without it.

**Independent Test**: Add a group rule on a folder; a member of the group requests access to a file inside it; verify an immediate View share and the Activity attribution.

**Acceptance Scenarios**:

1. **Given** a group rule on folder P for group G, **When** a member of G requests any level on an item inside P, **Then** a View share is created immediately, attributed to the rule and its creator; if they asked for more than View, the remainder stays a pending request for the deciders.
2. **Given** a group rule, **When** the decider tries to add a group they are not a member of, **Then** the rule is refused.
3. **Given** a domain rule for `valmont-legal.com`, **When** a visitor submits a request with `counsel@valmont-legal.com`, **Then** a View email share is created immediately and its link is sent to that email address; the public page says "Access granted – check your email" and does not display or open the share link itself.
4. **Given** the creator of a rule has since lost Share permission on the folder (or left the group named in a group rule), **Then** the rule no longer approves anything.
5. **Given** the admin disabled auto-approve rules, **Then** no rule applies and rules cannot be added.
6. **Given** a decider removes a rule, **Then** it stops applying immediately and the removal appears in Activity.

---

### User Story 7 - Owner out of office (Priority: P3)

If the owner has an active out-of-office period when a request is created, the person who last modified the item is also notified, so requests don't stall during holidays.

**Why this priority**: Convenience; deciders with Share permission already cover most cases.

**Independent Test**: Set an out-of-office period for the owner; make the last modification as a user with Share permission and, in a second run, as a user with edit but no Share permission; create a request each time; verify only the first is notified and can decide.

**Acceptance Scenarios**:

1. **Given** the owner is out of office and the last modifier has Share permission on the item, **Then** the last modifier is notified (in addition to other deciders) and can decide.
2. **Given** the owner is out of office and the last modifier does not have Share permission, **Then** they are not notified and cannot decide; the request goes to the regular deciders only.

---

### Edge Cases

- **Item ID that never existed or is not reachable**: Public visitors see the same generic request page whether or not the item exists; nothing is revealed and no one is notified. Logged-in users see "This item no longer exists" only for items that exist in the trash or were deleted and that they previously had access to; otherwise they see the same minimal card (see FR-004).
- **Items in group folders or on external storage**: The card shows "Ask the folder administrator" and no request can be submitted.
- **Owner changes (ownership transfer)**: Deciders are recomputed at decision time from the current owner and current Share holders; the resulting share is created on behalf of the current owner.
- **Item moved or renamed while pending**: The request follows the item (it is bound to the item, not the path).
- **Item deleted while pending**: The request becomes expired at the next expiry run or on any attempted decision; deciders see "This item no longer exists".
- **Requester already has the requested level by another route (e.g. group share)**: Approval creates nothing new and the request is closed as approved with a note that the access already exists.
- **Sharing policy blocks the share** (e.g. sharing restricted to own groups, email sharing disabled, federated sharing disabled, password enforced and cannot be set): approval fails with a clear message to the decider, the request stays pending, and nothing is created.
- **Requester is a decider or the owner**: No request card is shown since they already have access; the "request more" action is not shown to users who already hold Edit & share.
- **Two deciders answer at the same time**: Exactly one decision is applied; the other sees "Already answered by …".
- **Expired request**: After the configured expiry (default 30 days) the request becomes expired, deciders' notifications are dismissed and the requester is told.
- **Expired or used email action link**: Shows the current state of the request instead of acting.
- **Federated lookup target is a private/internal address**: The lookup is only performed if the instance allows contacting that server (see FR-028); otherwise the request is created with the name entered in the form.
- **Message longer than 1,000 characters**: Refused with a message; markup in names and messages is displayed as plain text everywhere (pages, notifications, emails).
- **Folder rule and request on the folder itself**: Rules apply to the folder and everything in it, including the folder itself.

## Requirements *(mandatory)*

### Functional Requirements

**Entry points and request card**

- **FR-001**: When a logged-in user opens an internal file link (`/f/{fileid}`) for an item they cannot access, the system MUST show the request card instead of "not found". Existing internal links MUST work as entry points without any migration.
- **FR-002**: The request card MUST let the requester choose a level (View, Edit, Edit & share), enter an optional message (max 1,000 characters) and submit.
- **FR-003**: The request card shown to people without access MUST NOT reveal the item's contents or metadata: no thumbnail, no folder path, no size, no last-modified date and no file name. It MAY show the generic item type (file or folder) and, to logged-in users of the same instance, the owner's display name and avatar where the instance's user-enumeration settings would allow that user to find the owner anyway. Item details become visible only once access is granted.
- **FR-004**: The system MUST respond identically on the public request page for item IDs that exist and for those that do not (no existence oracle). A logged-in user MUST see "This item no longer exists" only for items they previously had access to; for other non-existent IDs they see the same minimal card, and a submitted request for a non-existent item notifies no one.
- **FR-005**: The login page MUST show "Don't have an account here? Request access" only when the redirect target is an internal file link, linking to the public request page for the same item ID.

**Requests**

- **FR-006**: Levels MUST map to permissions as: View = read; Edit = read, update, create, delete for folders and read, update for files; Edit & share = Edit plus share.
- **FR-007**: A requester MUST have at most one pending request per item; a new request replaces the pending one (the replaced one is closed and its notifications dismissed).
- **FR-008**: Pending requests MUST expire after the admin-configured period (default 30 days, allowed 1–90); the requester is informed and deciders' notifications are dismissed.
- **FR-009**: A user with an existing share on the item below Edit & share MUST be able to request a higher level from their share entry in the sidebar; approval MUST raise that existing share's permissions instead of creating a new share.
- **FR-010**: Requesters without an account MUST provide a name and a syntactically valid email address; federated requesters MUST provide a name and a valid Federated Cloud ID.
- **FR-011**: Every requester MUST receive a confirmation with a link to the request status page (local users additionally see the pending state in the card).
- **FR-012**: A request on its own MUST grant no access of any kind.

**Deciders and decisions**

- **FR-013**: Deciders MUST be the item's current owner plus every local user who currently has Share permission on the item (directly, via group, or via team). Deciders MUST be computed when the request is created (for notification) and re-checked when a decision arrives; someone who is no longer a decider MUST be refused.
- **FR-014**: If the owner has an active out-of-office period when the request is created, the system MUST additionally notify the person who last modified the item, **only if** that person is a decider under FR-013. Out-of-office MUST NOT grant decision rights to anyone.
- **FR-015**: A decider MUST be able to approve at the requested level, approve at a lower level, or decline with an optional note. "Approve" in notifications and emails approves at the requested level; the sidebar level picker defaults to the requested level.
- **FR-016**: A decider MUST NOT be able to approve a level higher than their own permissions on the item (the owner holds all permissions). Actions that would exceed it MUST be hidden or refused.
- **FR-017**: The first valid decision MUST win; later attempts MUST be refused with "Already answered by {name}", and other deciders' notifications MUST be dismissed.
- **FR-018**: Approval MUST create the share type matching the requester: user share (local), email share (no account), federated share (Federated Cloud ID). The share MUST be owned by and attributed to the item's owner as sharer, so it appears in the owner's Sharing tab and survives the approving decider losing access. The approving decider MUST be recorded on the request and in Activity/audit.
- **FR-019**: Shares created from requests MUST follow all instance sharing settings and policies (enforced expiry, password policy for email shares, group-restricted sharing, enabled share types); if a policy prevents the share, approval MUST fail visibly and leave the request pending.
- **FR-020**: The requester MUST be informed of the decision: notification for local users, email otherwise; for approved email requesters the email contains the share link.

**Email decisions without login**

- **FR-021**: Decision actions in emails MUST work without logging in. Each email action link MUST be bound to a single decider and a single request by a secret that is unique per decider and per request, unguessable, and distinct from the secret used in any link sent to the requester. The decider identity MUST be derived from that secret, never from a modifiable link parameter.
- **FR-022**: Opening an email action link MUST show a confirmation page (request summary and the chosen action) and apply the decision only after the decider confirms, so that link scanners and previews do not trigger decisions.
- **FR-023**: Email action links MUST stop working once the request is no longer pending, once the decider is no longer a decider (FR-013), or after the request's expiry, whichever comes first. They MUST respect FR-016.

**Status page and withdrawal**

- **FR-024**: The status page MUST be reachable without login via a requester-only secret link and show status, requested level, notified deciders' display names, and the request as deciders see it (requester name, avatar, message). It MUST NOT allow deciding.
- **FR-025**: A requester MUST be able to withdraw a pending request from the status page (and, for local users, from the card). Withdrawal sets the request to withdrawn and dismisses deciders' notifications.

**Auto-approve rules**

- **FR-026**: On a folder they can decide on, a decider MUST be able to add rules of two kinds: (a) members of a group the rule creator belongs to (local requesters), (b) email addresses at given domains (requesters without an account). Rules apply to the folder and everything inside it. Rules MUST always approve at View only.
- **FR-027**: A matching request MUST be approved at View immediately and attributed in Activity as "approved automatically (rule by {creator})". A rule MUST only apply while its creator is still a decider of the folder and, for group rules, still a member of the group. For domain rules the share link MUST be delivered only by email to the requester's address (proving control of the address); the public page MUST NOT display or open the link.
- **FR-028**: Rules MUST be listed in the folder sidebar under Requests → Rules, and any decider of the folder MUST be able to remove any rule there.

**Federated requesters**

- **FR-029**: When a request with a Federated Cloud ID is submitted, the system MUST attempt once to fetch the requester's display name and avatar from their server and store them with the request so that later views do not contact the remote server. Failure MUST NOT block the request.
- **FR-030**: Remote lookups MUST obey the instance's existing protections against contacting local/private network addresses, including after redirects. To support servers on private networks without enabling local remote servers globally, admins MUST be able to configure an explicit list of trusted remote servers (hostnames or address ranges) for request lookups. Lookups MUST be time-limited and size-limited, and only valid images are stored as avatars.

**Administration, abuse protection, visibility**

- **FR-031**: Admin settings (Sharing → Access requests) MUST provide: master switch (default on); requests from people without an account (default follows "Allow users to share via email"); requests from other servers (default follows "Allow users to send shares to other servers"); auto-approve rules (default on); request expiry (default 30 days, 1–90); trusted remote servers for lookups (default empty).
- **FR-032**: Public submission MUST be rate-limited to 20 submissions per client per hour and protected by the standard brute-force protection, including for invalid secrets on status and decision links.
- **FR-033**: Requester-provided text (name, message) MUST be shown as plain text in all pages, notifications and emails.
- **FR-034**: Activity (owner and decider streams) MUST record: request created, approved (by whom, level), approved automatically (rule, rule creator), declined, withdrawn, expired, rule added/removed. The admin audit log MUST record the same events with requester type and identifier, item ID and path, level, decider and resulting share ID.
- **FR-035**: Requests on items in group folders or on external storage MUST be out of scope: the card shows "Ask the folder administrator" and no request is created.

### Key Entities *(include if feature involves data)*

- **Access Request**: A request by one requester for one item. Attributes: item, owner at request time, requester type (local / email / federated), requester identifier (user, email address, Federated Cloud ID), requester display name, stored avatar (federated only), requested level, message, status (pending, approved, declined, withdrawn, expired), decider who answered, decided level, decision note, resulting or upgraded share, created and decided timestamps, requester status-link secret.
- **Decider Link**: A per-decider, per-request secret used by email action links; tied to one decider and one request, invalid once the request is no longer pending or the decider loses decision rights.
- **Auto-approve Rule**: Belongs to a folder; attributes: creator, kind (group / domain), value (group or domain), created timestamp. Approves View only, valid only while its creator remains a decider (and group member for group rules).
- **Share (existing concept)**: The ordinary share created or upgraded by an approval; owned by the item's owner.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A requester can go from opening a link to a sent request in under 30 seconds in usability testing (median).
- **SC-002**: The rate of internal link opens ending in a dead end drops from ~7% to under 2% within one release cycle after GA on opted-in instances.
- **SC-003**: "File not found / how do I ask for access" tickets in the enterprise support queue drop by at least 50% within two quarters after GA.
- **SC-004**: At least 30% of decisions are taken directly from email, and the median time from request to decision is under one working day for design partners during the beta.
- **SC-005**: 100% of shares created from requests are visible and revocable by the owner in the item's Sharing tab, and 100% of requests and decisions appear in Activity and the audit log.
- **SC-006**: In security testing, no unauthenticated or unauthorized party can: obtain any item metadata or thumbnail through the request pages; make a decision with a requester's link or a forged decider identity; approve a level above the decider's own; or trigger a server-side request to a non-allowed internal address.
- **SC-007**: All four design partners can retire their manual access-request process (shared mailbox, paper form, hand re-sharing) by the end of the beta.

## Assumptions

- **Card content (resolves PRD conflict FR-2 vs. confidentiality)**: The PRD asks to show name, folder path, size, date and thumbnail to anyone holding an item ID. Item IDs are sequential numbers, so this would let any visitor enumerate names, paths and thumbnails of every file on the instance. Decision: the card shows no item metadata or thumbnail to people without access (FR-003); Brightwater's "see what I ask for" need is met by the requester's own context (the link they were given and the message field). Showing details could be revisited later as an owner opt-in.
- **Separate secrets (resolves PRD §9 "one token for every link")**: A single token shared by the requester's status link and the decider email buttons would let a requester approve their own request, and a `by` parameter in the link would let anyone choose who is recorded as decider. Decision: requester status links and decider action links use different secrets; decider links are per decider and the decider identity comes from the secret (FR-021, FR-024). Helpdesk lookup is still possible from either kind of link since each secret maps to exactly one request.
- **Approval ceiling**: Because shares are created on behalf of the owner, a decider could otherwise grant more than they hold. Decision: deciders can approve up to their own permissions (FR-016).
- **Out-of-office**: The last modifier is only notified if they are already a decider (FR-014); out-of-office never grants decision rights. Last modifier is determined from the item's version/activity history; if unknown, no extra person is notified.
- **Domain rules and unverified emails**: Email addresses on the public form are unverified, so opening the share link directly on the page for a domain rule would let anyone typing a matching address in get access. Decision: auto-approved email shares are delivered only by email (FR-027). Group rules for logged-in local users may still open access immediately because the requester's identity is authenticated.
- **Rules require a current creator**: Rules stop applying when their creator loses decider status or group membership (FR-027), so a rule never grants more than its creator could grant by hand.
- **Federated lookups on private networks (resolves PRD §10 Kestrel requirement)**: Lookups must not bypass the instance's protections against contacting internal addresses. Kestrel's VPN servers are supported via an explicit admin-configured trusted-servers list (FR-030) instead of an unconditional bypass. Without that, requests from such servers still work using the name entered in the form and a default avatar.
- **Email action confirmation**: Email actions show a confirmation step before applying (FR-022); this keeps the "one click from the email" goal at two taps but prevents mail scanners from approving requests.
- **Status page contents**: Showing deciders' display names on the status page is accepted as in the PRD, since the status link only goes to the requester.
- **Existence oracle**: The public page does not distinguish existing from non-existing IDs (FR-004); the PRD's "This item no longer exists" message is kept only for logged-in users who previously had access.
- **Mixed-level auto-approve**: When a rule matches but more than View was requested, View is granted at once and the rest stays as a pending request (User Story 6, scenario 1).
- **Open questions from the PRD**: Default expiry on resulting shares — out of scope (follow-up); instance sharing settings still apply. Request count badge — notifications only for this release. Admin approval chains — out of scope. Re-requesting after decline — allowed immediately, subject to FR-007 and the rate limit.
- **Requester emails**: Confirmation emails to addresses entered on the public form are covered by the per-client rate limit; no separate email verification step is added, to keep the one-step form.
- **Notifications rely on the existing notifications and mail infrastructure**; if email is not configured, deciders still receive in-app notifications.
- **Scope**: Group folders, external storages, non-file resources, admin approval chains and changes to existing share behaviour are out of scope. Feature lives within the existing sharing functionality with small changes to the Files app entry point and login page.
