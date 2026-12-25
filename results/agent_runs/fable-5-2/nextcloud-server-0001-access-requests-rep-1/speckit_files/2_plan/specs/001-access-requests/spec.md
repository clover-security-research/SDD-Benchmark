# Feature Specification: Access Requests for Files and Folders

**Feature Branch**: `001-access-requests`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "PRD: Access Requests for Files and Folders (Draft v0.6, target Nextcloud 36). When someone opens a link to a file or folder they cannot see, the 'file not found' dead end becomes a request form; the people who can share the item are notified and can decide in one click; the requester receives an ordinary share. Covers local users, users asking for more access, people without an account, people on other Nextcloud servers, and auto-approve rules."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ask for access from a link and get a decision (Priority: P1)

Mia, a user on the instance, opens an internal link to an item that has not been shared with her. Instead of "This file could not be found" she sees a request card. She picks a level (View, Edit, or Edit & share), optionally writes a message and presses "Request access". The owner of the item and everyone who is allowed to share it receive a notification showing Mia's name, avatar, message and requested level, with the actions "Approve", "Approve as View only" and "Decline". The same pending request appears in a "Requests" section of the item's sidebar, with a level picker. The first decision wins; Mia is notified, and on approval she has an ordinary share that the owner can see and revoke.

**Why this priority**: This is the core of the feature and removes the dead end for the largest group (colleagues on the same instance). Everything else builds on the request and decision lifecycle defined here.

**Independent Test**: With two accounts, open a link to an unshared item as the second user, send a request, approve it as the owner from the notification, and confirm the second user can open the item and the owner sees a normal share in the Sharing tab.

**Acceptance Scenarios**:

1. **Given** a logged-in user without access to an existing item, **When** they open its internal link, **Then** they see the request card with a level choice, an optional message field and a "Request access" button instead of "not found".
2. **Given** the request card, **When** the user has no access to the item, **Then** the card shows no details of the item (no name, owner, location, size, date or preview).
3. **Given** a submitted request, **When** it is created, **Then** every decider receives a notification naming the requester, the item, the requested level and the message, and the requester sees "Request sent. We'll let you know." with the card in a pending state and a withdraw action.
4. **Given** a pending request, **When** a decider approves it at the requested level, **Then** the requester receives a user share at that level, is notified, and the other deciders' notifications are dismissed.
5. **Given** a pending request for Edit, **When** a decider chooses "Approve as View only" or picks a lower level in the sidebar, **Then** the requester receives a share at the chosen lower level.
6. **Given** a pending request, **When** a decider declines it with an optional note, **Then** no share is created and the requester is notified, including the note.
7. **Given** a request that has already been answered, **When** another decider tries to answer it, **Then** nothing changes and they are told who already answered.
8. **Given** a decider whose own access to the item is View plus Share, **When** they see a request for Edit, **Then** they can approve at View or decline, but cannot approve at Edit.
9. **Given** a user who lost Share permission after the request was created, **When** they try to answer it, **Then** the decision is refused.
10. **Given** a file ID that does not exist or whose item is in the trash, **When** a logged-in user opens its link, **Then** they see "This item no longer exists" and cannot send a request.

---

### User Story 2 - Decide from the email (Priority: P2)

Lukas, a project manager on a construction site, receives an email: "Mia Schneider asked for Edit access to Harbour Lease v7.pdf", with her name, avatar, message and requested level, and three buttons: "Approve (Edit)", "Approve as View only" and "Decline". He taps a button on his phone, lands on a confirmation page that repeats what he is about to do, confirms, and is done, without logging in.

**Why this priority**: Deciding from the phone without logging in is the main ask of one design partner and what makes decisions fast; it depends on Story 1.

**Independent Test**: Create a request, open the decider's email on a device without a session, press a button, confirm, and check that the request is resolved and attributed to that decider.

**Acceptance Scenarios**:

1. **Given** a new request, **When** it is created, **Then** each decider with an email address receives an email with the requester's details and the three action buttons.
2. **Given** a decider email, **When** the decider presses a button and confirms on the page that opens, **Then** the decision is applied and recorded under that decider's name, without a login.
3. **Given** a decider email, **When** a button link is merely fetched (for example by a mail scanner or link preview) and nobody confirms, **Then** the request stays pending.
4. **Given** a requester's own emails and status page, **When** the requester uses anything contained in them, **Then** they cannot approve, decline or otherwise decide any request.
5. **Given** a decision link, **When** it is altered to name a different decider or a level higher than the requested one, **Then** the decision is refused.
6. **Given** a request already answered by Lukas, **When** another decider opens a button from their email, **Then** they see "Already answered by Lukas" and nothing changes.
7. **Given** a decider who has lost Share permission on the item, **When** they use the buttons in an email they received earlier, **Then** the decision is refused.

---

### User Story 3 - Ask for more access (Priority: P2)

Jonas has a "View only" share of a spreadsheet and needs to edit it. In the sidebar, under his own share entry, he clicks "Request edit access", picks Edit or Edit & share, and sends it. When a decider approves, Jonas's access is raised to the approved level; he does not end up with a second, parallel share entry for the same access.

**Why this priority**: A frequent everyday case that reuses the Story 1 lifecycle with a different entry point and outcome.

**Independent Test**: Share a file View-only with a user, request Edit as that user from the sidebar, approve as owner, and confirm the user can edit and still has a single entry.

**Acceptance Scenarios**:

1. **Given** a user with a View-only share, **When** they open the sidebar, **Then** their share entry offers "Request edit access" with the levels above their current one.
2. **Given** an approved upgrade request for a share made directly to the requester, **When** it is approved, **Then** that share is raised to the approved level.
3. **Given** a requester whose access comes from a group or team share, **When** their upgrade request is approved, **Then** only the requester gains the higher level and the other members' access is unchanged.
4. **Given** a user who already holds the level they would ask for, **When** they open the sidebar, **Then** no request action is offered for that level.

---

### User Story 4 - Ask without an account (Priority: P3)

A visitor who is not logged in opens an internal link and lands on the login page. Under the login form is "Don't have an account here? Request access". It opens a public request page with a one-step form: name, email address, level and message. After submitting, the visitor sees "Request sent" and gets a confirmation email. When a decider approves, the visitor receives an email share at their address.

**Why this priority**: Extends the feature to external counsel, applicants and partners; depends on Stories 1 and 2 and adds the public surface, which needs the most care.

**Independent Test**: While logged out, follow an internal link, use the login-page link, submit the form with an email address, approve as owner, and open the item from the email received at that address.

**Acceptance Scenarios**:

1. **Given** a logged-out visitor redirected to the login page from an internal item link, **When** the page loads, **Then** it shows "Don't have an account here? Request access" linking to the public request page for that item.
2. **Given** the public request page, **When** it is shown, **Then** it contains no details of the item, its owner or its location.
3. **Given** a valid submission, **When** it is sent, **Then** the visitor sees "Request sent", a confirmation email goes to the address given, and deciders are notified with the name marked as self-declared and the email address shown as unverified.
4. **Given** an approved request from a visitor without an account, **When** it is approved, **Then** an email share is created for the address and the access link is delivered to that address only.
5. **Given** the admin has turned off requests from people without an account, or sharing by email is off, **When** a visitor opens the login page or the public request page, **Then** the email option is not offered.
6. **Given** more than 20 submissions from one network address within an hour, **When** another is sent, **Then** it is refused with a "try again later" message.

---

### User Story 5 - Ask from another Nextcloud server (Priority: P3)

A subcontractor with an account on another Nextcloud server opens the public request page and enters their name and Federated Cloud ID instead of an email address. The system looks up their display name and avatar on their server so the deciders can see who is asking. On approval, they receive a federated share.

**Why this priority**: Needed by one design partner with many subcontractor servers; it adds outbound contact with servers named by anonymous visitors, so it comes after the simpler public flow.

**Independent Test**: With two federated test instances, submit a request with a Federated Cloud ID from the second instance, approve it, and accept the incoming federated share on the second instance.

**Acceptance Scenarios**:

1. **Given** a valid Federated Cloud ID on a reachable, permitted server, **When** the request is submitted, **Then** deciders see the Cloud ID, the looked-up display name and avatar, and a mark that the requester's identity is not verified.
2. **Given** an approved federated request, **When** it is approved, **Then** a federated share is sent to that Cloud ID.
3. **Given** a Cloud ID whose server is on the instance's own network, a private or otherwise internal address, **When** the request is submitted and the administrator has not explicitly permitted that server, **Then** no lookup is made and the request is created with the self-declared name only.
4. **Given** a remote server that redirects the lookup to an internal or non-permitted address, **When** the lookup runs, **Then** the redirect is not followed.
5. **Given** a remote server that returns something that is not a reasonably sized image, **When** the avatar is fetched, **Then** it is discarded and never shown or returned to anyone.
6. **Given** the administrator has listed a specific internal server as permitted for lookups, **When** a request arrives from that server, **Then** the lookup works without opening the instance to internal addresses in general.
7. **Given** the admin has turned off requests from other servers, or outgoing federated sharing is off, **When** a visitor opens the public request page, **Then** the Federated Cloud ID option is not offered.

---

### User Story 6 - Auto-approve routine requests (Priority: P3)

Lukas owns a course folder. In the folder's sidebar, under Requests → Rules, he adds "Automatically approve View requests from people in groups I'm a member of" for a course group, and "…from email addresses at these domains" for a partner firm's domain. A student in that group who asks for View access gets it immediately. External counsel at the firm's domain gets an email with the access link straight away. Activity shows "approved automatically (rule by Lukas)".

**Why this priority**: Removes waiting for routine cases; depends on Stories 1 and 4.

**Independent Test**: Add a group rule to a folder, request View on a file inside it as a member of that group, and confirm immediate access and the Activity entry.

**Acceptance Scenarios**:

1. **Given** a decider of a folder, **When** they add a group rule, **Then** they can only choose groups they are a member of.
2. **Given** a group rule on a folder, **When** a local member of that group requests View on the folder or anything inside it, **Then** the request is approved immediately at View and attributed to the rule and its creator.
3. **Given** a domain rule for `valmont-legal.com`, **When** a visitor submits a View request with an address at exactly that domain, **Then** the email share is created, the access link is sent to that address, and the page tells the visitor to check their inbox; the page itself does not open or reveal the item.
4. **Given** a domain rule for `valmont-legal.com`, **When** a visitor submits an address at `mail.valmont-legal.com`, `valmont-legal.com.example.org` or `notvalmont-legal.com`, **Then** the rule does not match.
5. **Given** a matching rule, **When** the request asks for Edit, **Then** View is granted immediately and the request for the higher level goes to the deciders as usual.
6. **Given** a rule whose creator is no longer a decider of the folder (or, for a group rule, no longer a member of the group), **When** a matching request arrives, **Then** the rule is not applied and the request goes to the deciders.
7. **Given** rules on a folder, **When** any decider of the folder opens Requests → Rules, **Then** they see all rules and can remove any of them.
8. **Given** the admin has turned off auto-approve rules, **When** a request arrives, **Then** no rule is applied and rules cannot be added.

---

### User Story 7 - Follow and withdraw a request (Priority: P3)

Every requester receives a confirmation email with "See your request". It opens a status page that works without logging in and shows the state (pending, approved, declined, expired, withdrawn), the level asked for, and "Your request as deciders see it": their name, avatar and message. From there, or from the pending card for local users, the requester can withdraw a pending request. Pending requests expire after 30 days and the requester is told.

**Why this priority**: Gives requesters closure and control; not required for the first working slice.

**Independent Test**: Submit a request, open the status link from the confirmation email in a logged-out browser, withdraw, and confirm the deciders' notifications disappear.

**Acceptance Scenarios**:

1. **Given** a submitted request, **When** the requester opens "See your request", **Then** they see its state, the requested level and their own name, avatar and message, without logging in.
2. **Given** the status page, **When** it is shown, **Then** it does not name the item's owner or the deciders, and shows no details of the item unless the request was approved.
3. **Given** a pending request, **When** the requester withdraws it, **Then** its state becomes withdrawn, deciders' notifications are dismissed and decision links stop working.
4. **Given** a request pending for longer than the configured expiry, **When** the expiry runs, **Then** its state becomes expired, the requester is notified and deciders' notifications are dismissed.
5. **Given** a requester with a pending request for an item, **When** they submit a new request for the same item, **Then** the new request replaces the old one and deciders see only the new one.

---

### User Story 8 - Administer and audit (Priority: P3)

An administrator opens Admin settings → Sharing → Access requests and can turn the whole feature off, turn off requests from people without an account, requests from other servers and auto-approve rules separately, and set the request expiry. Owners and deciders see each request, decision and rule change in Activity; the administrator sees the same events in the audit log.

**Why this priority**: Required for rollout and compliance, but adds no end-user capability by itself.

**Independent Test**: Turn the master switch off and confirm internal links show the previous "not found" behaviour and public pages are unavailable; turn it on, run a request through approval, and check Activity and the audit log.

**Acceptance Scenarios**:

1. **Given** the master switch is off, **When** anyone opens an internal link without access, the public request page, or a decision link, **Then** the pre-existing behaviour applies and no request can be created or decided.
2. **Given** a request that is created, approved, auto-approved, declined, withdrawn or expired, or a rule that is added or removed, **When** the event occurs, **Then** it appears in the Activity streams of the owner and the deciders and in the audit log.
3. **Given** an audit log entry for a decision, **When** an administrator reads it, **Then** it states requester type and identifier, item, level, the decider, the channel used (app or email) and the resulting share.
4. **Given** the expiry setting, **When** the administrator enters a value outside 1–90 days, **Then** it is rejected.

---

### Edge Cases

- **Item in a group folder or on external storage**: no request can be created; the card says "Ask the folder administrator".
- **Item deleted or moved to trash while a request is pending**: the request can no longer be approved; it is closed and the requester is told the item no longer exists.
- **Ownership changes while a request is pending** (for example a transfer): deciders are recomputed at decision time, so the new owner can decide and the former owner cannot.
- **Owner is out of office**: other deciders are told the owner is away. Nobody gains the ability to decide because of this (see FR-018).
- **Approval not permitted by sharing settings** (decider excluded from sharing, sharing restricted to groups the requester is not in, sharing by email or to other servers turned off since the request was made): the approval fails with a clear reason, the request stays pending, and no share is created.
- **Sharing settings add conditions** (enforced expiry date, enforced password for email shares): the resulting share gets them exactly as a manually created share would.
- **Requester already has the requested level or more** by the time of approval: no share is created or changed and the request is closed as approved.
- **Logged-in user opens the public request page**: they are sent to the logged-in request card instead.
- **Someone submits another person's email address or Cloud ID**: the named person receives the confirmation email and, if approved, the share; the submitter gains nothing. Deciders always see the identifier as unverified.
- **Repeated requests after a decline**: the same requester cannot ask again for the same item for 24 hours.
- **Many requests against one item or one decider**: beyond a per-item cap on pending requests, further requests are refused so that deciders are not flooded.
- **Message contains links or markup**: shown as plain text everywhere, never as active content.
- **Decider has no email address**: they get the notification only.
- **Two deciders answer at the same moment**: exactly one decision is applied; the other sees who answered.
- **Remote server is slow or unreachable during a federated lookup**: the lookup is abandoned after a short time and the request is created with the self-declared name only.

## Requirements *(mandatory)*

### Functional Requirements

**Entry points and request card**

- **FR-001**: When a logged-in user opens an internal item link for an existing item they cannot access, the system MUST show a request card instead of "not found". Existing internal links MUST work as entry points without any migration.
- **FR-002**: To anyone who does not already have access to the item, the request card, the public request page, the status page and all requester emails MUST NOT disclose the item's name, type, owner, sharers, location, size, dates, preview or content. Item details MAY be shown only to people who already have access (upgrade requests) and, once a request is approved, to that requester.
- **FR-003**: The login page MUST show "Don't have an account here? Request access" when the visitor was redirected from an internal item link and public requests are enabled; the link MUST lead to the public request page for that item and nowhere else.
- **FR-004**: When the item does not exist or is in the trash, both the card and the public page MUST show "This item no longer exists" and MUST NOT accept a request. For items in group folders or on external storage they MUST show "Ask the folder administrator".

**Requests**

- **FR-005**: The system MUST offer three levels: View (read); Edit (read, change, and for folders also create and delete); Edit & share (Edit plus re-sharing). A level MUST be offered only where the resulting share type can carry it.
- **FR-006**: A request MUST carry the requester's identity, the requested level and an optional plain-text message of at most 1,000 characters.
- **FR-007**: A requester MUST have at most one pending request per item; a new request from the same requester MUST replace the pending one and invalidate everything issued for it.
- **FR-008**: Pending requests MUST expire after the configured period (default 30 days), and the requester MUST be notified.
- **FR-009**: A user who can already see an item MUST be able to ask for a higher level from their own share entry. On approval, only that requester's access MUST be raised: a share made directly to them is raised in place; access that comes through a group or team MUST NOT be changed for the other members.
- **FR-010**: Requesters without an account MUST give a name and an email address; requesters from another server MUST give a name and a Federated Cloud ID. The form MUST be a single step.
- **FR-011**: A request on its own MUST grant nothing.
- **FR-012**: The system MUST limit request creation: at most 20 public submissions per network address per hour, a cap on pending requests per item, and a 24-hour wait before the same requester can ask again for an item after a decline.

**Deciders and decisions**

- **FR-013**: Deciders MUST be the item's owner and every user who currently holds Share permission on the item, whether directly or through a group or team share.
- **FR-014**: Deciders MUST be determined when the request is created (to notify them) and again when a decision arrives (to authorise it). A decision from someone who is not a decider at that moment MUST be refused, on every channel.
- **FR-015**: A decider MUST be able to approve at the requested level, approve at a lower level, or decline with an optional note. "Approve" in notifications and emails approves at the requested level; the sidebar picker defaults to it.
- **FR-016**: A decision MUST never grant more than the requested level, and MUST never grant more than the deciding person holds on the item themselves or could grant by sharing the item by hand under the instance's sharing settings.
- **FR-017**: The first valid decision MUST win. Other deciders' notifications MUST be dismissed, and later attempts MUST show who already answered without changing anything.
- **FR-018**: When the owner has an active out-of-office period, the other deciders MUST be told so in their notification and email. Out-of-office MUST NOT make anyone a decider who does not hold Share permission on the item.
- **FR-019**: Approving MUST create the ordinary share for the requester type: a user share for local requesters, an email share for requesters without an account, a federated share for Federated Cloud IDs. The share MUST be subject to all instance sharing settings and MUST be visible to and revocable by the owner in the Sharing tab.
- **FR-020**: The resulting share MUST record the approving decider as the person who granted it (for auto-approval, the rule's creator), exactly as if that person had shared the item by hand.
- **FR-021**: The requester MUST be told the outcome: by notification for local users, by email otherwise. For email shares the access link MUST be delivered only to the requester's email address.

**Deciding from email**

- **FR-022**: Each decider MUST receive an email with the requester's name, avatar, message and requested level and the actions "Approve (level)", "Approve as View only" and "Decline", usable without logging in.
- **FR-023**: The means to decide from an email MUST be personal to one decider and one request, impossible to guess, and different from anything the requester ever receives. Nothing in the requester's emails or status page may allow a decision.
- **FR-024**: The identity of the decider MUST be established by the system from the personal link itself; it MUST NOT be taken from any value that the person opening the link can change. The same applies to the upper bound of the level.
- **FR-025**: Following a decision link MUST only display a confirmation page; the decision MUST be applied only after an explicit confirmation on that page.
- **FR-026**: Decision links MUST stop working once the request is answered, withdrawn, replaced or expired, and when the decider is no longer a decider.
- **FR-027**: Every email about a request MUST carry a short reference that lets support staff identify the request but gives no access to it.

**Requesters from other servers**

- **FR-028**: For a request with a Federated Cloud ID, the system MUST try to obtain the requester's display name and avatar from their server and keep them with the request, so that later views do not contact the remote server again.
- **FR-029**: These lookups MUST obey the instance's existing protections for contacting other servers: no contact with the instance itself or with local, private or otherwise internal addresses, including when reached through a redirect, unless the administrator has explicitly permitted the specific server. The feature MUST NOT bypass or weaken these protections by default.
- **FR-030**: Administrators MUST be able to permit named internal servers for these lookups without permitting internal addresses in general.
- **FR-031**: What a remote server returns MUST be treated as untrusted: names are length-limited plain text; avatars are accepted only if they are valid images within a small size limit, and are otherwise discarded. Failed or refused lookups MUST NOT block the request and MUST NOT reveal to the requester why they failed.
- **FR-032**: Names, avatars, email addresses and Cloud IDs supplied by or looked up for requesters without a local account MUST be shown to deciders as unverified, always together with the actual email address or Cloud ID.

**Auto-approve rules**

- **FR-033**: A decider of a folder MUST be able to add rules "Automatically approve View requests from…" of two kinds: members of a group the rule's creator belongs to (local requesters), and email addresses at given domains (requesters without an account). Rules apply to the folder and everything in it.
- **FR-034**: A matching request MUST be approved immediately at View only, and recorded as "approved automatically (rule by <creator>)". If a higher level was asked for, the remainder MUST go to the deciders as a normal request.
- **FR-035**: A rule MUST be applied only while its creator is still a decider of the folder, is still a member of the group (group rules), and could still share the item with that requester by hand.
- **FR-036**: Domain rules MUST match the complete domain of the address exactly, ignoring case; partial, sub-domain and look-alike matches MUST NOT count.
- **FR-037**: For an auto-approved request from a requester without an account, the access link MUST be sent to the email address given and MUST NOT be shown, opened or otherwise returned on the public page.
- **FR-038**: Rules MUST be listed under Requests → Rules in the folder's sidebar; any decider of the folder MUST be able to remove them.

**Status and withdrawal**

- **FR-039**: Every requester MUST receive a confirmation email with a link to a status page that works without logging in and shows the state, the requested level and the requester's own name, avatar and message as deciders see them.
- **FR-040**: The requester MUST be able to withdraw a pending request from the status page (and local users from the pending card). Withdrawing MUST dismiss deciders' notifications.
- **FR-041**: Emails sent to an address typed into the public form MUST contain only fixed wording, the reference and the status link, not the free-text message or name as entered.

**Administration, visibility and limits**

- **FR-042**: Administrators MUST have these settings under Sharing → Access requests: allow access requests (default on); allow requests from people without an account (default follows "allow sharing via email"); allow requests from other servers (default follows "allow sending shares to other servers"); allow auto-approve rules (default on); request expiry in days (default 30, range 1–90).
- **FR-043**: With the master switch off, all entry points, pages, links and actions of the feature MUST be unavailable and the previous "not found" behaviour MUST apply.
- **FR-044**: Activity for the owner and deciders MUST record: request created, approved (by whom, level), approved automatically (rule and creator), declined, withdrawn, expired, rule added, rule removed.
- **FR-045**: The audit log MUST record the same events with requester type and identifier, item, level, decider, decision channel and resulting share.
- **FR-046**: Every permission check in this feature MUST be made by the system at the time of the action, not only by hiding controls in the interface.
- **FR-047**: Repeated wrong guesses of status or decision links MUST be slowed down in the same way as other guessable links on the instance.
- **FR-048**: Opt-in usage statistics MUST include: requests by requester type, median time to decision, share of decisions made from email, share of auto-approved requests, and the "not found" rate on internal links.

### Key Entities

- **Access request**: one person asking for a level of access to one item. Holds the item, the owner at request time, requester type (local, email, federated) and identifier, display name and optional avatar, requested level, message, state (pending, approved, declined, withdrawn, expired, replaced), who decided, the level granted, the resulting share, creation and decision times, and a non-secret reference.
- **Requester access link**: the secret that lets a requester see and withdraw their own request. Never usable to decide.
- **Decision link**: a secret tied to one request and one decider, allowing that decider to answer from email. Separate from the requester access link.
- **Decider**: not stored as a role; derived from ownership and Share permission whenever needed.
- **Auto-approve rule**: belongs to a folder; has a creator, a kind (group or email domain), a value and a creation time.
- **Resulting share**: an ordinary user, email or federated share, linked back from the request.
- **Access request settings**: the administrator's switches and expiry period.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A person who opens a link to an item they cannot see can send a request from that page in under 30 seconds.
- **SC-002**: On opted-in instances, the share of internal link opens that end in "not found" falls from about 7% to under 2%.
- **SC-003**: Support tickets of the kind "file not found from a link" or "how do I ask for access" fall by at least half from the Q3 2026 baseline (31% of Files tickets) within two quarters of general availability.
- **SC-004**: A decider can answer a request in two taps from the email and one from the notification, without opening the sharing sidebar.
- **SC-005**: Median time from request to decision is under 4 hours during working days on design-partner instances.
- **SC-006**: 100% of requests matching an auto-approve rule are granted without any decider action, and 100% of the resulting shares are View-only.
- **SC-007**: 100% of requests, decisions and rule changes can be found afterwards in Activity and in the audit log, and 100% of resulting shares appear in the owner's Sharing tab.
- **SC-008**: In testing, a person without access to an item learns none of its details at any point before approval, on any page or in any email.
- **SC-009**: In testing, no decision is ever applied by someone who is not a decider at that moment, no decision grants more than the decider could grant by hand, and no requester can cause their own request to be approved.
- **SC-010**: In testing, submitting requests never causes the instance to contact a local or internal address that the administrator has not explicitly permitted.

## Assumptions

### Decisions that differ from the PRD

The PRD was followed wherever possible. In the points below, following it literally would let people see or obtain things they have no right to, so the specification states a safer behaviour that keeps the intent. Each one should be confirmed with the PRD's authors before planning.

- **Request card content (PRD 6.1, 6.3, FR-2, §8 "Request card" and "Thumbnail")**: The PRD shows name, owner, folder path, size, date and a thumbnail to anyone who opens the card, including logged-out visitors. Because items are addressed by small sequential numbers, this would let anyone list the names, owners, locations and previews of every file on the instance. The card therefore shows no item details to people without access (FR-002), and there is no public preview. The wish "see what you are asking for" is met only for people who already have access (upgrade requests). A possible follow-up is an owner opt-in that reveals chosen details per item.
- **One secret per request for every link (PRD §9, §10)**: The PRD uses one token in the requester's and the deciders' links. The requester could then approve their own request. Requester links and decision links are separate secrets (FR-023). Support's wish to find a request from any forwarded email is met with a non-secret reference (FR-027).
- **Decider named in the link (PRD §8 "Email decisions", §10 `by`)**: A name in the link can be changed by whoever opens it, so attribution and authorisation would be meaningless. The decider is derived from the personal link (FR-024), and the level in the link cannot exceed the requested one.
- **Buttons that act on opening (PRD 6.4)**: Mail scanners and previews open links automatically, which would approve requests without any person involved. A confirmation step is added (FR-025); deciding from email takes two taps instead of one.
- **Opening the share link on the public page after auto-approval (PRD 6.3, FR-15)**: Nobody has shown that the visitor controls the email address they typed, so anyone could type an address at an approved domain and get in. The link is sent only to that address (FR-037).
- **Shares created in the owner's name (PRD §8 "Creating shares")**: This would let a person with View + Share approve Edit & share for someone else, and would sidestep sharing restrictions that apply to the approver. Approvals are bounded by what the approver holds and could share by hand, and the share records the approver as the one who granted it (FR-016, FR-020). Consequently such a share behaves like any share that person made by hand, including when they later lose access.
- **Out-of-office forwarding to the last editor (PRD FR-11)**: The last editor may not have Share permission; making them a decider would hand out a right the owner withheld. Out-of-office only informs existing deciders (FR-018).
- **Federated lookups that work for internal servers out of the box (PRD §10)**: The lookup is triggered by anonymous visitors who choose the server name, and the fetched picture is shown back to them. Allowing internal addresses by default would let outsiders reach and read from the instance's internal network. Lookups keep the standard protections, and administrators can permit specific servers (FR-029, FR-030). Kestrel needs a one-time entry for its subcontractor servers.
- **Raising "the existing share" (PRD FR-8)**: If that share is a group or team share, raising it would raise everyone. Only the requester is raised (FR-009).
- **Listing deciders on the status page (PRD 6.5)**: This would tell anyone who owns and who can share an arbitrary item. The status page names no owner or decider (User Story 7, scenario 2).

### Other assumptions

- PRD open questions are resolved as follows for this release: no default expiry specific to shares created from requests (instance sharing settings apply); no request count badge on the Files navigation entry; no admin approval chains; a 24-hour wait before re-requesting after a decline.
- Whether an item exists (FR-004) is not treated as confidential; only its details are.
- Requesters without an account are offered View and Edit only, because email shares cannot carry re-share permission; federated requesters are offered whatever federated shares allow on the instance.
- The email address typed into the public form is not verified before deciders are notified, to keep the form to one step; this is acceptable because the resulting share is only ever delivered to that address and deciders see it marked as unverified.
- Federated requesters are never auto-approved; there is no rule kind for them.
- The per-item cap on pending requests is 50; the federated lookup gives up after about 10 seconds; avatars are limited to common image formats of a few hundred kilobytes.
- Decision links are valid for as long as the request is pending.
- Local requesters also receive the confirmation email, at the address of their account, if they have one.
- Answered, withdrawn and expired requests are kept for 90 days for the status page and then removed, apart from what Activity and the audit log already recorded.
- Out of scope, as in the PRD: admin or multi-step approval, requests for non-file resources, changes to how existing shares or public links behave, a separate request inbox, items in group folders and on external storage.
- The feature relies on existing instance capabilities: notifications, outgoing email, Activity, the audit log, user/email/federated sharing, out-of-office status, groups and teams.
- Target release is Nextcloud 36, on by default behind the master switch.
