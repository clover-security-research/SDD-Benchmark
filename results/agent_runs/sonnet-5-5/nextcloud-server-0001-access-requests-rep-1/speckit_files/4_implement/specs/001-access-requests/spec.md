# Feature Specification: Access Requests for Files and Folders

**Feature Branch**: `001-access-requests`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Access Requests for Files and Folders (Draft v0.6). Turn the 'file not found' dead end on `/f/{fileid}` links into a request-access flow for local users, users wanting more access, people without an account and people on other Nextcloud servers; deciders approve/decline from notification, email or the Files sidebar; folder auto-approve rules; status page, withdrawal, expiry, activity/audit logging and admin settings."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ask for access from a link I can't open (Priority: P1)

A logged-in user opens an internal link (`/f/{fileid}`) to an item they cannot see. Instead of "not found" they see a request card (name, type icon, owner name and avatar, containing folder, size, last-modified date, thumbnail), choose a level (View, Edit, Edit & share), optionally add a message, and send the request. The card then shows a pending state and they can withdraw.

**Why this priority**: This is the core dead end the feature removes; everything else builds on a request existing.

**Independent Test**: As a user without access, open a link to another user's file, submit a View request, and confirm a pending request exists and the card shows the pending state.

**Acceptance Scenarios**:

1. **Given** a logged-in user without access to an existing item, **When** they open its `/f/{fileid}` link, **Then** the request card is shown with the required details instead of "not found".
2. **Given** the card, **When** they pick a level, add a message and submit, **Then** they see "Request sent. We'll let you know." and the card shows a pending state with a withdraw option.
3. **Given** a pending request by the same user for the same item, **When** they submit a new request, **Then** the earlier one is replaced and only one pending request remains.
4. **Given** a file ID that does not exist (deleted or in trash), **When** the link is opened, **Then** "This item no longer exists" is shown.
5. **Given** an item on a group folder or external storage, **When** the link is opened, **Then** the card shows "Ask the folder administrator" and no request can be submitted.

---

### User Story 2 - Decide on a request from notification, email or sidebar (Priority: P1)

Every decider is notified in Nextcloud and by email, with three actions: approve at the requested level, approve as View only, decline. Email actions work without logging in. The Files sidebar has a Requests section with pending requests, the same actions and a level picker. The first decision wins.

**Why this priority**: Without decisions no request ever turns into access.

**Independent Test**: Create a request, approve it from each of the three channels in separate runs, and confirm the requester ends up with the matching share.

**Acceptance Scenarios**:

1. **Given** a new request, **When** it is created, **Then** the owner and every user with Share permission (directly or via groups/teams) receive a notification and an email showing requester name, avatar, message and requested level.
2. **Given** a decider opens an email button on a phone without being logged in, **When** they confirm the action, **Then** the decision is applied and attributed to that decider.
3. **Given** a decider approves in the sidebar, **When** they use the level picker, **Then** they can choose any level up to the one requested (default: requested level).
4. **Given** one decider already answered, **When** another decider acts via any channel, **Then** nothing changes, their notification is dismissed and the email shows "Already answered by {name}".
5. **Given** a person lost Share permission after the request was created, **When** they try to decide, **Then** the decision is refused.
6. **Given** a decider declines with an optional note, **Then** the requester is told it was declined.
7. **Given** the owner has an active out-of-office period, **When** a request is created, **Then** the person who last modified the item is also notified (see Assumptions).

---

### User Story 3 - Approval creates the normal share for who the requester is (Priority: P1)

Approving creates an ordinary share owned by the item's owner: a user share for local requesters, an email share for people without an account, a federated share for Federated Cloud IDs. The requester is notified (in-app for local users, email otherwise).

**Why this priority**: Delivers the actual access and keeps everything visible and revocable.

**Independent Test**: Approve one request of each requester type and verify the share type, level, and that it appears in the owner's Sharing tab and can be revoked.

**Acceptance Scenarios**:

1. **Given** a local requester's request, **When** approved at Edit, **Then** they get a user share with Edit rights (for single files, Edit means read and update).
2. **Given** an email requester, **When** approved, **Then** an email share is created and the link is emailed, honoring instance rules (password policy, enforced expiry).
3. **Given** a federated requester, **When** approved, **Then** a federated share is sent to their Federated Cloud ID.
4. **Given** an approved request, **Then** the share appears in the owner's Sharing tab, remains valid if the approving decider later loses access, and can be edited or revoked by the owner.
5. **Given** instance sharing restrictions that forbid the share, **When** a decider approves, **Then** approval fails with a clear message and the request stays pending.

---

### User Story 4 - Ask without an account or from another Nextcloud (Priority: P2)

A visitor who is not logged in sees "Don't have an account here? Request access" under the login form when the post-login target is an `/f/` link. It opens a public request page with the same card and a one-step form: name, email address or Federated Cloud ID, level, message.

**Why this priority**: Extends reach to external counsel, applicants and partner servers (design partners' key asks).

**Independent Test**: Logged out, follow a link, submit once with an email and once with a Federated Cloud ID, and confirm both requests reach deciders with the right requester type.

**Acceptance Scenarios**:

1. **Given** a logged-out visitor on login with an `/f/` target, **Then** the request-access link is shown and leads to the public page for the same item.
2. **Given** the public page, **When** the visitor submits name, email (or Federated Cloud ID), level and message in one step, **Then** "Request sent" is shown and a confirmation email with a status-page link is sent.
3. **Given** a Federated Cloud ID, **When** it is submitted, **Then** the requester's display name and avatar are fetched once from their server, stored, and shown to deciders without further lookups.
4. **Given** a remote server on a private/internal network that the administrator has allowed for request lookups, **Then** the lookup succeeds without enabling private-address federation instance-wide; **Given** one not allowed, **Then** the request is still accepted with the name as given and no avatar.
5. **Given** the feature settings for email or federated requests are off, **Then** the matching input is not offered and submissions are rejected.
6. **Given** more than the allowed number of submissions from one address in an hour, **Then** further submissions are rejected with a retry message.

---

### User Story 5 - Ask for more access on an item I already have (Priority: P2)

A user with a View share opens their share entry in the sidebar, clicks "Request edit access", chooses Edit or Edit & share and sends. On approval their existing share is raised; no second share is created.

**Why this priority**: Common follow-up need, smaller audience than the dead-end fix.

**Independent Test**: With a View share, request Edit, approve, and confirm the same share now has Edit.

**Acceptance Scenarios**:

1. **Given** a user with a View share, **When** they request Edit, **Then** a pending upgrade request is created.
2. **Given** approval, **Then** the existing share's permissions equal the approved level and the user has exactly one share.
3. **Given** the user already holds the requested level or higher, **Then** the option is not offered.

---

### User Story 6 - Follow and withdraw my request (Priority: P2)

Every requester receives a confirmation email with "See your request", opening a status page that works without login. It shows state (pending/approved/declined/withdrawn/expired), level asked, display names of notified deciders, and "Your request as deciders see it" (name, avatar, message). Pending requests can be withdrawn there.

**Why this priority**: Closes the loop for requesters, especially those with no account.

**Independent Test**: Submit a request, open the status page from the email without logging in, withdraw, and verify deciders' notifications disappear.

**Acceptance Scenarios**:

1. **Given** the confirmation email, **When** the requester opens the link without logging in, **Then** the status page shows the current state and details.
2. **Given** a pending request, **When** withdrawn, **Then** status becomes withdrawn and decider notifications are dismissed.
3. **Given** a decided or expired request, **Then** withdraw is not offered.
4. **Given** a pending request past the configured expiry, **Then** it becomes expired and the requester is notified.

---

### User Story 7 - Auto-approve routine requests on a folder (Priority: P3)

A decider on a folder adds rules: "Automatically approve View requests from…" people in groups they belong to, or email addresses at given domains. Matching requests are approved at View immediately. Rules are listed under Requests → Rules in the folder sidebar and any decider can remove them.

**Why this priority**: Removes waiting for routine cases, but is not needed for a working flow.

**Independent Test**: Add a group rule on a folder, have a group member request an item inside it, and confirm instant View access attributed to the rule.

**Acceptance Scenarios**:

1. **Given** a group rule, **When** a member of that group requests any item in the folder tree, **Then** a View share is created immediately and the record says "approved automatically (rule by {creator})".
2. **Given** a domain rule and an email requester at that domain who has proved control of the address, **Then** a View share is created immediately and its link is emailed.
3. **Given** a rule match but a requested level above View, **Then** only View is granted.
4. **Given** a request that matches no rule, **Then** it goes to deciders normally.
5. **Given** a rule, **When** any decider of the folder removes it, **Then** it no longer applies to new requests.
6. **Given** the admin turned off auto-approve rules, **Then** no rule is evaluated and rule management is hidden.

---

### Edge Cases

- Requester is the owner or already has equal/higher access: no request is created; they are sent to the item.
- Email submitted that belongs to an existing local account: the requester is asked to log in instead.
- Several deciders act at the same moment: exactly one decision is recorded and exactly one share results.
- Item deleted, moved or its ownership changed while a request is pending: approval fails clearly and the request is closed; deciders are recomputed at decision time.
- Message over 1,000 characters is rejected; names and messages containing markup are shown as plain text everywhere (notifications, emails, pages, activity).
- Requester's remote server unreachable or slow: request is still accepted without avatar; submission is not blocked beyond a short timeout.
- Decision link used after request expired/withdrawn: shows the final state, changes nothing.
- Folder rule creator later loses the right to decide on the folder or leaves the rule's group: their rules stop auto-approving until a current decider re-creates them.
- Item with no decider reachable (owner disabled, no one with Share permission): the requester is told it cannot currently be processed.
- File IDs are guessable numbers: card and preview lookups must not enable cheap enumeration of the instance's files.

## Requirements *(mandatory)*

### Functional Requirements

**Entry points and request card**

- **FR-001**: A logged-in user opening `/f/{fileid}` for an existing item they cannot access MUST see the request card instead of "not found"; existing links MUST work without migration.
- **FR-002**: The card MUST show name, type icon, owner display name and avatar, folder path relative to the owner's home, size, last-modified date and a 256 px thumbnail (type icon when no preview exists).
- **FR-003**: The login page MUST show "Don't have an account here? Request access" when the post-login target is an `/f/` link, linking to the public request page for that file ID.
- **FR-004**: For non-existing items (deleted, in trash) both pages MUST show "This item no longer exists".
- **FR-005**: The public request page MUST show the same card as FR-002, with the exception that the content thumbnail for logged-out visitors is governed by an admin setting (default: type icon only; see Assumptions).
- **FR-006**: Items on group folders and external storage MUST show "Ask the folder administrator" and not accept requests.
- **FR-007**: Card and preview lookups for unknown or inaccessible-to-request items MUST be rate-limited per client so file IDs cannot be cheaply enumerated.

**Requests**

- **FR-008**: Levels: View (read), Edit (read, update, create, delete; for single files read and update), Edit & share (Edit plus Share).
- **FR-009**: A requester MUST have at most one pending request per item; a new request replaces the pending one without re-notifying deciders more than the abuse limits allow.
- **FR-010**: Pending requests MUST expire after the configured period (default 30 days, range 1–90) and the requester MUST be notified.
- **FR-011**: A user who can already see an item MUST be able to request a higher level from their share entry; approval raises that existing share's permissions and creates no second share.
- **FR-012**: Email requesters MUST provide name and email address; federated requesters MUST provide name and Federated Cloud ID; messages are limited to 1,000 characters.
- **FR-013**: A request alone MUST grant nothing.

**Deciders and decisions**

- **FR-014**: Deciders are the owner plus every user with Share permission on the item (direct, or through groups/teams), computed at request creation and again at decision time.
- **FR-015**: If the owner has an active out-of-office period, the person who last modified the item MUST also be notified (if they hold Share permission, they can decide).
- **FR-016**: A decider MUST be able to approve at the requested level, approve at a lower level, or decline with an optional note. Notification and email "Approve" uses the requested level; the sidebar picker defaults to it.
- **FR-017**: A decider MUST NOT be able to grant more permissions than they hold themselves on the item.
- **FR-018**: The first decision wins; all other deciders' notifications are dismissed and later attempts show who already answered.
- **FR-019**: Approval MUST create a user share (local), email share (no account) or federated share (Federated Cloud ID), owned and initiated by the item owner, and notify the requester (in-app for local users, email otherwise). Instance sharing settings (enforced expiry, password policy, group restrictions) MUST apply.
- **FR-020**: Notifications and emails MUST offer three actions: approve (requested level), approve as View only, decline. Email actions MUST work without logging in.
- **FR-021**: Each email action MUST be tied to one specific decider via a secret that is unguessable, separate from anything the requester receives, and that is re-validated against the decider's current Share permission at decision time. The requester, or anyone holding only the requester's status link, MUST NOT be able to decide a request. The decider named in activity MUST come from that bound secret, not from a plain editable parameter.
- **FR-022**: Email actions MUST NOT change state merely because a mail scanner or link previewer fetched the link; a deliberate confirmation by the person is required (single tap on the landing page).
- **FR-023**: The Files sidebar MUST list pending requests (for deciders) with the three actions and a level picker.

**Auto-approve rules**

- **FR-024**: On a folder they can decide on, a decider can add rules: "Automatically approve View requests from…" (a) people in groups the decider is a member of, (b) email addresses at given domains. Rules apply to the folder and everything in it.
- **FR-025**: A matching request MUST be approved at View only, recorded as "approved automatically (rule by {creator})".
- **FR-026**: Domain rules MUST only auto-approve once the requester has proven control of the email address; the share link is delivered to that address (and not displayed to the unverified visitor). Group rules apply to logged-in local users only.
- **FR-027**: Rules MUST be listed under Requests → Rules in the folder sidebar and removable by any decider of the folder.

**Status page and withdrawal**

- **FR-028**: Every requester MUST receive a confirmation email linking to a login-free status page showing state, level asked, names of notified deciders and "Your request as deciders see it" (name, avatar, message).
- **FR-029**: The requester MUST be able to withdraw a pending request from the card or status page; withdrawing sets it to withdrawn and dismisses deciders' notifications.
- **FR-030**: The status page and its token MUST only give the requester read access and withdrawal; they MUST NOT disclose decider secrets or other requests.

**Federated lookups**

- **FR-031**: On submission with a Federated Cloud ID the system MUST discover the remote server, fetch display name and avatar once (following redirects), and store them for later display.
- **FR-032**: Lookups to private-network servers MUST work for hosts an administrator explicitly allows for access requests, without requiring private-address federation to be enabled instance-wide. Lookups MUST NOT reach any private-network destination (including via redirects) that is not explicitly allowed, MUST use short timeouts and size limits, and fetched avatars MUST be validated as images before storage and display.

**Abuse protection**

- **FR-033**: The public submit action MUST be limited to 20 submissions per hour per IP and additionally limited per item and per requester email address, so the feature cannot be used to mail-bomb deciders or arbitrary addresses.

**Administration, activity and audit**

- **FR-034**: Admin settings under Sharing → Access requests: master switch (on), requests from people without an account (follows "share via email"), requests from other servers (follows "send shares to other servers"), auto-approve rules (on), request expiry (30 days, 1–90), allowed private-network hosts for lookups (empty), show content thumbnails on the public page (off).
- **FR-035**: Activity (owner and decider streams) MUST record: request created, approved (by whom, level), approved automatically (rule, creator), declined, withdrawn, expired, rule added/removed.
- **FR-036**: The admin audit log MUST record the same events with requester type and identifier, file ID and path, level, decider and resulting share ID.
- **FR-037**: Opt-in telemetry MUST cover requests by requester type, median time to decision, share of email decisions, share of auto-approved requests and the "not found" rate on `/f/` links.
- **FR-038**: With the master switch off, no request UI, links, endpoints or emails are active and `/f/` behaves as today.

### Key Entities

- **Access Request**: one requester's ask for one item at one level. Holds item, owner at time of request, requester type/identifier/name/avatar, level, message, status (pending, approved, declined, withdrawn, expired), decider, decided level, resulting/upgraded share, timestamps, and a requester-facing status token.
- **Decider Link Secret**: per request and per decider, authorizes one decider's email action only.
- **Auto-Approve Rule**: folder, creator, kind (group or domain), value, creation time.
- **Share (existing)**: result of an approval; owned by the item owner.
- **Request Card**: read-only item summary shown to requesters.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user following a link to an inaccessible item can submit a request in under 30 seconds from page load.
- **SC-002**: The share of `/f/` link opens ending on "not found" falls from about 7% to under 2% on participating instances.
- **SC-003**: At least 90% of decisions in the design-partner beta are made from a notification or email rather than the sidebar-only path, and a decider can complete an email decision in at most two taps.
- **SC-004**: Access-request-related Files support tickets (31% of Files tickets in Q3 2026) drop by at least half within two release cycles.
- **SC-005**: 100% of requests and decisions appear in Activity and the audit log, and 100% of approved requests appear as revocable shares in the owner's Sharing tab.
- **SC-006**: In security testing, no requester (including holders of the status link) can approve their own request, no decider can grant more than they hold, and no unverified email address receives auto-approved access.
- **SC-007**: Requests from allowed private-network servers complete with name and avatar on first submission in 95% of attempts; none reach non-allowed internal destinations.
- **SC-008**: Turning the master switch off removes all feature surfaces immediately.

## Assumptions

- Target is Nextcloud 36 inside the existing sharing, Files, notification, mail and activity capabilities; no new app. Design-partner beta starts 14 January 2027.
- **Decision (security)**: The PRD's single token reused in decider emails and the requester's links would let a requester approve their own request, and its editable `by` parameter would allow spoofed attribution. The spec instead uses separate requester and per-decider secrets (FR-021, FR-030).
- **Decision (security)**: A prefetched email link must not decide on its own (FR-022). This adds one confirmation tap, still "one click" in spirit.
- **Decision (security)**: Email domain rules would let anyone type an address at a trusted domain. Auto-approval for email requesters therefore requires proof of mailbox control, and the PRD's "open the share link straight away" behaviour applies only to logged-in or verified requesters; the link is otherwise emailed (FR-026).
- **Decision (security)**: The PRD requires lookups for `10.40.0.0/16` / `.kestrel-site.internal` to work out of the box without private-address federation. Allowing that by default for unauthenticated submitters would be an SSRF path into internal networks, so lookups to private hosts need an explicit admin allowlist limited to this feature (FR-032). Kestrel's setup is a one-time admin entry.
- **Decision (privacy)**: Card details are exposed to anyone with a file ID, so thumbnails of file content for logged-out visitors are off by default (FR-005); logged-in users see them. Lookups are rate-limited (FR-007). The product owner should confirm this default.
- **Decision**: Approved level is capped at the decider's own permissions (FR-017); the PRD did not say.
- **Decision**: The last modifier (out-of-office case) can decide only if they hold Share permission; otherwise they are informed only, keeping the "decider = can share" definition.
- **Decision**: Expiry uses the admin-configured period rather than a fixed 30 days.
- Open questions from the PRD are decided for this release: no default expiry on resulting shares (follow-up); no navigation count badge, notifications only; no admin approval chains; declined requesters may re-request immediately, subject to abuse limits.
- Out of scope: Talk, Deck and calendar resources, group folders and external storage, changes to existing share behavior, a separate request inbox.
- Requests from people with the same email as an existing local account are redirected to login.
