# Feature Specification: Access Requests for Files and Folders

**Feature Branch**: `001-access-requests`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "PRD: Access Requests for Files and Folders (Draft v0.6, 1 December 2026, target Nextcloud 36). Turn the 'file not found' dead end on internal `/f/` links into a way to ask for access. People who can share the item decide from a notification, the Files sidebar or an email. Works for local users, users who need more access, people without an account (email share) and people on another Nextcloud (federated share). Folder deciders can set auto-approve rules."

## User Scenarios & Testing *(mandatory)*

Terms used throughout:

- **Item**: a file or folder addressed by an internal link.
- **Requester**: the person asking for access. A requester is *local* (signed-in user of this instance), *no-account* (identified by an email address) or *federated* (identified by a Federated Cloud ID on another server).
- **Decider**: a person who could share the item by hand today: its owner and everyone who currently holds Share permission on it and is allowed to share under the instance's sharing settings.
- **Level**: View, Edit, or Edit & share.

### User Story 1 - Ask for access from a dead-end link and get a decision in the app (Priority: P1)

Mia, a signed-in user, opens an internal link to an item she cannot see. Instead of "file not found" she gets a request card: she picks a level, optionally writes a message and sends the request. The owner and the other deciders get a notification, see the request in the item's sidebar, and approve (at the requested level or lower) or decline. On approval Mia receives an ordinary share and a notification; the first decision wins.

**Why this priority**: This is the core loop (ask, decide, receive access) and removes the dead end for the largest group, colleagues on the same instance. Everything else builds on it.

**Independent Test**: With two users, open an internal link to the first user's private file as the second user, send a request, approve it as the first user from the notification, and confirm the second user can now open the file and that the share appears in the owner's Sharing tab.

**Acceptance Scenarios**:

1. **Given** a signed-in user without access to an existing item, **When** they open its internal link, **Then** they see a request card with a level choice (View, Edit, Edit & share), an optional message field and a "Request access" action, and the card shows nothing about the item itself (no name, owner, location, size, date or preview).
2. **Given** the request card, **When** the user sends a request, **Then** they see "Request sent. We'll let you know.", the card shows the pending state with a withdraw action, and every decider receives a notification and an email naming the requester, the item, the message and the requested level.
3. **Given** a pending request, **When** a decider approves it from the notification, **Then** the requester gains access at the requested level through an ordinary user share, is notified, and the other deciders' notifications are dismissed.
4. **Given** a pending request for Edit, **When** a decider uses the sidebar's level picker to approve at View, **Then** the requester receives View access only.
5. **Given** a pending request, **When** a decider declines with an optional note, **Then** no access is granted and the requester is notified of the decline and the note.
6. **Given** a request already decided by one decider, **When** another decider tries to decide, **Then** nothing changes and they are told who already answered.
7. **Given** a decider who holds only View and Share permission on the item, **When** a request for Edit arrives, **Then** that decider can approve at View at most, and the option to approve at Edit is not offered to them.
8. **Given** a user who lost Share permission after the request was created, **When** they try to decide, **Then** the attempt is refused and the request stays pending.
9. **Given** a requester with a pending request for an item, **When** they send a new request for the same item, **Then** the new request replaces the old one and anything that could decide the old one stops working.

---

### User Story 2 - Decide from the email without signing in (Priority: P2)

Lukas is on site with only his phone. The request email carries three buttons: Approve (requested level), Approve as View only, Decline. He taps one, sees a short confirmation page showing exactly what he is about to do, confirms, and is done, without signing in.

**Why this priority**: Deciders who are away from a desk are the main reason requests stall; this is the design partners' most repeated ask after the core loop.

**Independent Test**: Trigger a request, open the decider's email on a device with no active session, tap "Approve as View only", confirm, and verify the requester has View access and the decision is attributed to that decider.

**Acceptance Scenarios**:

1. **Given** a decider's request email, **When** they tap a button on a device where they are not signed in, **Then** a confirmation page shows the requester, the item, and the action and level, and the decision is only carried out when they confirm on that page.
2. **Given** a decider's email link, **When** it is fetched automatically (mail scanner, link preview) without the confirm step, **Then** the request stays pending.
3. **Given** a decision made through an email link, **When** it is recorded, **Then** Activity and the audit log attribute it to the decider the email was sent to and mark it as decided via email link.
4. **Given** a request that was already decided, withdrawn, replaced or expired, **When** a decider opens an email button, **Then** they see the current state (for example "Already answered by Lukas") and no action is possible.
5. **Given** an email link issued to a person who is no longer a decider or whose account is disabled, **When** it is used, **Then** it is refused.
6. **Given** any link sent to the requester (confirmation, status page), **When** someone tries to use it or anything derived from it to approve or decline, **Then** it does not work: requester links can never decide a request.
7. **Given** an email decision link, **When** someone alters it to name a different decider or a higher level than requested, **Then** the alteration has no effect or the link is refused.

---

### User Story 3 - Ask without an account and receive an email share (Priority: P2)

A visitor without an account opens an internal link and lands on the login page. A "Don't have an account here? Request access" link leads to a one-step public form: name, email address, level and message. After submitting they see "Request sent" and get a confirmation email. When a decider approves, they receive an email share by email.

**Why this priority**: External counsel, applicants and partners are today's biggest source of manual re-sharing; this opens the core loop to them.

**Independent Test**: Signed out, follow the login-page link for an item, submit the form with an external email address, approve as the owner, and confirm that an email share for that address exists and its link arrives at that mailbox only.

**Acceptance Scenarios**:

1. **Given** a signed-out visitor redirected to the login page from an internal item link, **When** the page renders and requests from people without an account are enabled, **Then** it shows "Don't have an account here? Request access", which opens the public request page for that item.
2. **Given** the public request page, **When** it is displayed, **Then** it shows the one-step form and nothing about the item (no name, owner, location, size, date or preview).
3. **Given** a valid submission, **When** it is sent, **Then** the visitor sees "Request sent", a confirmation email with a "See your request" link goes to the address given, and deciders are notified with the requester's email address shown prominently and the name marked as provided by the requester.
4. **Given** a pending no-account request, **When** a decider approves, **Then** an email share for the requester's address is created under the instance's normal email-share rules, and the access link is delivered only by email to that address.
5. **Given** a no-account requester, **When** they choose a level, **Then** only View and Edit are offered.
6. **Given** more submissions than the allowed rate from one network address, for one item, or to one email address, **When** another submission arrives, **Then** it is rejected with a "try again later" message and no email is sent.

---

### User Story 4 - Follow and withdraw a request (Priority: P2)

Every requester gets a confirmation email with "See your request". The status page works without signing in and shows the state, the level asked for and the request as deciders see it (name, picture, message). A pending request can be withdrawn from there, or by local users from the request card.

**Why this priority**: Requesters without an account have no other way to come back to a request, and withdrawal keeps deciders' queues clean.

**Independent Test**: Submit a request, open the status link from the confirmation email in a fresh browser, verify the displayed state, withdraw, and confirm deciders' notifications disappear and the request can no longer be approved.

**Acceptance Scenarios**:

1. **Given** a confirmation email, **When** the requester opens "See your request", **Then** the status page shows pending / approved / declined / expired / withdrawn, the level asked for, and the requester's own name, picture and message.
2. **Given** the status page of a request for an item the requester cannot access, **When** it is displayed, **Then** it does not reveal the item's name, location or owner, nor who the deciders are.
3. **Given** a pending request, **When** the requester withdraws it, **Then** its state becomes withdrawn, deciders' notifications are dismissed and all decision actions stop working.
4. **Given** a request pending for longer than the configured expiry (default 30 days), **When** the expiry runs, **Then** the request becomes expired, the requester is told, and deciders' notifications are dismissed.

---

### User Story 5 - Ask for more access to an item you can already see (Priority: P3)

Jonas has a View-only share and needs to edit. In the sidebar, under his own share entry, he chooses "Request edit access", picks Edit or Edit & share, and sends it. When approved, his own access is raised; he does not get a duplicate share and nobody else's access changes.

**Why this priority**: Common and valuable, but these users are not at a dead end and have a workaround.

**Independent Test**: Share a file View-only with a user, send an upgrade request as that user, approve it, and confirm the user can edit and still has a single share entry.

**Acceptance Scenarios**:

1. **Given** a user with View access through a share to them personally, **When** their request for Edit is approved, **Then** that share is raised to Edit and no second share exists.
2. **Given** a user whose View access comes from a group or team share, **When** their request for Edit is approved, **Then** only that user gains Edit and the other members' access is unchanged.
3. **Given** a user who already holds the highest level, **When** they open their share entry, **Then** no request action is offered.

---

### User Story 6 - Ask from another Nextcloud and receive a federated share (Priority: P3)

A user of another Nextcloud server enters their name and Federated Cloud ID on the public request page. Deciders see who is asking, including the server they come from and, where it can be retrieved safely, the display name and picture from that server. On approval a federated share is sent to that Cloud ID.

**Why this priority**: Important for organisations working with partner instances, but depends on the public request flow and on federation being enabled.

**Independent Test**: With two federated test instances, submit a request with a Cloud ID of the second instance, approve, and confirm the federated share arrives for that user.

**Acceptance Scenarios**:

1. **Given** requests from other servers are enabled, **When** a visitor submits a valid Federated Cloud ID, **Then** the request is created, deciders see the full Cloud ID prominently, and any name or picture retrieved from the other server is marked as coming from that server.
2. **Given** a pending federated request, **When** a decider approves, **Then** a federated share to that Cloud ID is created under the instance's normal federated-sharing rules.
3. **Given** a Cloud ID whose server address points to the instance itself, its internal network or any other destination the instance's outbound-connection protections forbid, **When** it is submitted, **Then** the instance makes no connection to that destination, and the visitor's response is the same as for any other submission.
4. **Given** a server the administrator has explicitly allowed for internal-network federation, **When** a requester from that server submits, **Then** the lookup works for that server.
5. **Given** a lookup that fails or times out, **When** the request is processed, **Then** the request is still created and deciders see the Cloud ID and the name the requester typed.

---

### User Story 7 - Auto-approve routine View requests (Priority: P3)

On a folder she can decide on, a decider adds rules: "Automatically approve View requests from people in [a group I'm a member of]" and "…from email addresses at [domain]". Matching requests on the folder and everything in it are approved at View without anyone acting, and are attributed to the rule and its creator.

**Why this priority**: Removes waiting for routine cases, but it is an optimisation on top of the manual flow and carries the most risk if wrong.

**Independent Test**: Add a group rule on a folder, request access to a file inside it as a member of that group, and confirm View access is granted immediately with "approved automatically (rule by …)" in Activity.

**Acceptance Scenarios**:

1. **Given** a group rule on a folder, **When** a signed-in member of that group requests any level on an item inside it, **Then** they immediately receive View access, and Activity shows "approved automatically (rule by <creator>)".
2. **Given** a domain rule for `valmont-legal.com`, **When** a visitor submits the public form with an address at exactly that domain, **Then** a View email share is created and its link is sent by email to that address; the page shown to the visitor is the same "Request sent, check your email" page as for any other submission and does not contain or open the link.
3. **Given** a domain rule for `valmont-legal.com`, **When** a request comes from `someone@mail.valmont-legal.com` or `someone@valmont-legal.com.example.org`, **Then** the rule does not match and the request goes to the deciders.
4. **Given** a rule whose creator is no longer a decider of the folder (or, for a group rule, no longer a member of the group), **When** a matching request arrives, **Then** the rule is not applied and the request goes to the deciders.
5. **Given** a folder with rules, **When** any decider of the folder opens Requests → Rules in the sidebar, **Then** they see all rules with their creators and can remove any of them.
6. **Given** a user who is not a decider of a folder, **When** they try to list, add or remove its rules, **Then** the attempt is refused.
7. **Given** the administrator has turned auto-approve rules off, **When** a matching request arrives, **Then** it is handled as a normal request.

---

### User Story 8 - Administer and audit the feature (Priority: P3)

An administrator turns access requests, and each of its parts, on or off under Sharing settings and can see every request, decision and rule change in the audit log. Owners and deciders see the same events in Activity.

**Why this priority**: Needed for rollout and compliance but not for the feature to deliver value in a test instance.

**Independent Test**: Turn the master switch off and confirm internal links show the previous "not found" behaviour; turn it on, run one request through approval, and check Activity and the audit log entries.

**Acceptance Scenarios**:

1. **Given** the master switch is off, **When** anyone opens an internal link to an item they cannot see, **Then** they see the existing "not found" behaviour, no request entry points are shown, and pending requests cannot be approved.
2. **Given** email sharing is disabled on the instance, **When** the admin has not changed the access-request settings, **Then** requests from people without an account are off; the same holds for federated requests when sending federated shares is disabled.
3. **Given** any request event (created, approved, approved automatically, declined, withdrawn, expired, rule added, rule removed), **When** it happens, **Then** it appears in the owner's and deciders' Activity and in the audit log with requester type and identifier, item, level, decider and how the decision was made, and the resulting share.

---

### Edge Cases

- **Item gone**: the item was deleted or is in the trash. The request card and public page show "This item no longer exists" and no request can be sent. If the item disappears while a request is pending, approval fails with a clear message and the request is closed.
- **Items in group folders or on external storage**: the card shows "Ask the folder administrator" and no request can be sent (out of scope for this release).
- **No valid decider**: the owner's account is disabled and nobody else can share. The request stays pending until it expires; the requester sees only "pending".
- **Approval blocked by sharing settings**: sharing is restricted to the decider's own groups, the decider is excluded from sharing, email shares require a password, an expiry date is enforced, and so on. The approval follows the same rules as sharing by hand; where the share cannot be created the decider gets the reason and the request stays pending.
- **Requester already has access** by the time a decider acts: approval raises their access if the approved level is higher, otherwise the request is closed as approved with no change.
- **Simultaneous decisions**: two deciders act at the same moment. Exactly one decision takes effect and exactly one share results.
- **Typed someone else's email address**: the confirmation and any access link go only to that mailbox; the person who typed it gains nothing. Per-address limits bound how many emails a third party can receive this way.
- **Replacing a pending request** from the public form: the earlier request's status link and decision links stop working.
- **Requester's account is deleted** while a request is pending: the request is closed and deciders' notifications dismissed.
- **Requester-supplied text** (name, message) contains links, markup or very long content: it is shown as plain text, never as active links or formatting, within length limits (message 1,000 characters).
- **Master switch or sub-switch turned off** with pending requests: they cannot be approved while it is off and continue to expire normally.
- **Internal link opened by a signed-in user who does have access**: unchanged behaviour, no request card.

## Requirements *(mandatory)*

### Functional Requirements

**Entry points and request card**

- **FR-001**: When a signed-in user opens an internal item link for an item they cannot access, the system MUST show a request card instead of "not found". Existing links MUST work as entry points without any change to them.
- **FR-002**: The request card and the public request page MUST NOT reveal anything about the item to a person without access: not its name, type, owner, location, size, modification date or any preview of its content. The only item-dependent states they may show are "can be requested", "This item no longer exists" (FR-004) and "Ask the folder administrator" (FR-005).
- **FR-003**: The login page MUST show "Don't have an account here? Request access" when the visitor was redirected from an internal item link and requests from people without an account or from other servers are enabled. The link MUST lead only to this instance's public request page for that item.
- **FR-004**: If the item does not exist or is in the trash, the request card and the public request page MUST show "This item no longer exists" and MUST NOT accept a request.
- **FR-005**: For items in group folders or on external storage, the card MUST show "Ask the folder administrator" and MUST NOT accept a request.

**Requests**

- **FR-006**: The system MUST offer three levels: View (read), Edit (read, change, and for folders also create and delete), and Edit & share (Edit plus Share). Requesters without an account MUST be offered View and Edit only. Any other level value MUST be rejected.
- **FR-007**: A request MUST record the requester, the item, the requested level and an optional plain-text message of up to 1,000 characters.
- **FR-008**: A requester MUST have at most one pending request per item; a new one replaces the pending one and invalidates every link and action tied to the replaced request.
- **FR-009**: Pending requests MUST expire after the configured period (default 30 days) and the requester MUST be told.
- **FR-010**: A user who can already see an item MUST be able to request a higher level from their own share entry in the sidebar.
- **FR-011**: Requesters without an account MUST give a name and an email address; requesters from another server MUST give a name and a Federated Cloud ID. The form MUST be a single step.
- **FR-012**: A request on its own MUST grant nothing.
- **FR-013**: Request creation MUST be rate-limited: the public form per network address (20 submissions per hour), per item and per recipient email address; signed-in requesters per user. Limited submissions MUST NOT send any email or notification.
- **FR-014**: Text supplied by a requester (name, message) MUST always be presented as plain text, clearly identified as coming from the requester, and MUST NOT be rendered as links or formatting in pages, notifications or emails.

**Deciders and decisions**

- **FR-015**: Deciders of an item MUST be exactly the people who could share it by hand at that moment: the owner, plus every user who currently holds Share permission on it (directly or through a group or team) and is allowed to reshare under the instance's sharing settings. No other circumstance (for example the owner's absence, or having edited the item) makes a person a decider.
- **FR-016**: Deciders MUST be determined when a request is created (to notify them) and determined again when a decision is attempted; a decision by someone who is not a decider at that moment MUST be refused.
- **FR-017**: Each decider MUST receive a notification and an email showing the requester's verified identifier (account, email address or Federated Cloud ID), display name, picture where available, message and requested level, with the actions Approve (requested level), Approve as View only and Decline.
- **FR-018**: The item's sidebar MUST show deciders a Requests section listing pending requests with the same actions and a level picker that defaults to the requested level.
- **FR-019**: A decider MUST be able to approve at the requested level or any lower level, or decline with an optional note. An approved level MUST never exceed the requested level and MUST never exceed what that decider could grant when sharing the item by hand.
- **FR-020**: The first decision MUST win. Exactly one decision takes effect even when several arrive together; the other deciders' notifications MUST be dismissed and any later attempt MUST show who already answered.
- **FR-021**: Approval MUST create the ordinary share type for the requester: a user share for local requesters, an email share for requesters without an account, a federated share for Federated Cloud IDs. The requester MUST be informed (notification for local users, email otherwise).
- **FR-022**: A share created by approval MUST be subject to the same rules and checks as if the approving decider had shared the item by hand (sharing restrictions, enforced expiry, password policy for email shares, federation settings). It MUST be visible to the owner in the Sharing tab, show who granted it, and be editable and revocable like any other share. It MUST NOT receive any special treatment compared with a share that decider created by hand.
- **FR-023**: Approving a request for more access MUST raise only the requester's own access. Where the requester's access comes from a share to them personally, that share is raised and no second share is created. Where it comes from a group or team share, other members' access MUST remain unchanged.

**Deciding from email**

- **FR-024**: The email actions MUST work without signing in, when the administrator allows this (FR-042).
- **FR-025**: Each decider's email actions MUST rely on a secret that is unique to that decider and that request, cannot be guessed, and is different from anything sent or shown to the requester. Nothing the requester receives MUST allow approving or declining.
- **FR-026**: The decider recorded for an email decision MUST be the person the email was issued to. It MUST NOT be taken from any value a link holder can change.
- **FR-027**: The level applied by an email action MUST be limited to the options offered in that email (requested level or View) and to FR-019, regardless of how the link is altered.
- **FR-028**: Opening an email action MUST only show a confirmation page; the decision MUST take effect only after an explicit confirm on that page, so that automatic link fetching never decides a request.
- **FR-029**: Email actions MUST stop working once the request is decided, withdrawn, replaced or expired, once the decider is no longer a decider or their account is disabled, and in any case 7 days after the email was sent. After that the decider can still decide while signed in.
- **FR-030**: Decisions made through an email action MUST be recorded as such in Activity and the audit log.

**Requester status and withdrawal**

- **FR-031**: Every requester MUST receive a confirmation email with a "See your request" link to a status page that works without signing in. The link MUST be unguessable and unique to the request.
- **FR-032**: The status page MUST show the state, the level asked for and the request as deciders see it (requester name, picture, message). For a request that has not been approved it MUST NOT reveal the item's name, location or owner, or the identities of the deciders. It MUST never grant access to the item.
- **FR-033**: A requester MUST be able to withdraw a pending request from the status page (and local users from the request card). Withdrawing MUST dismiss deciders' notifications and disable all decision actions.
- **FR-034**: Emails about a request MUST carry a short request reference that support staff can use to find the request. The reference MUST NOT give access to the request, its status page or any action.

**Federated requesters**

- **FR-035**: When a Federated Cloud ID is submitted, the system MAY contact the requester's server to retrieve their display name and picture, and MUST store the result with the request so later views do not contact that server again.
- **FR-036**: Any connection made on behalf of a requester MUST obey the instance's protections for outbound connections, including for every redirect: no connection to the instance itself, to local or internal network addresses, or to other forbidden destinations. The only exception is a server the administrator has explicitly allowed for this purpose; it MUST NOT apply to all servers by default.
- **FR-037**: Retrieved pictures MUST be accepted only if they are valid images within a size limit, and retrieved names only as length-limited plain text. Lookups MUST be time-limited. A failed lookup MUST NOT block the request and MUST NOT change what the visitor sees.
- **FR-038**: Deciders MUST always see the full Federated Cloud ID, with the retrieved name and picture marked as provided by the other server.

**Auto-approve rules**

- **FR-039**: A decider of a folder MUST be able to add, and any decider of that folder to list and remove, auto-approve rules for View requests of two kinds: members of a group the rule's creator belongs to (local requesters), and email addresses at a listed domain (requesters without an account). Rules apply to the folder and everything in it. People who are not deciders of the folder MUST NOT be able to see or change its rules.
- **FR-040**: A matching request MUST be approved at View immediately, whatever level was requested, as a decision by the rule's creator: it is subject to FR-019 and FR-022 for that person and attributed as "approved automatically (rule by <creator>)". A rule MUST be applied only while its creator is still a decider of the folder and, for group rules, still a member of the group. Domain rules MUST match the address's domain exactly, ignoring letter case.
- **FR-041**: For a requester without an account, access obtained through a rule MUST be delivered only by email to the address given. The page shown after submitting MUST be identical whether or not a rule matched and MUST NOT contain or open the access link.

**Administration, visibility and data**

- **FR-042**: Administrators MUST have these settings under Sharing: allow access requests (default on; master switch); allow requests from people without an account (default follows "share via email"); allow requests from other servers (default follows "send shares to other servers"); allow auto-approve rules (default on); allow deciding from email without signing in (default on); request expiry in days (default 30, range 1–90). A part that is switched off MUST offer no entry points and perform no approvals.
- **FR-043**: Activity (owner and deciders) and the audit log MUST record: request created, approved (by whom, how, level), approved automatically (rule, creator), declined, withdrawn, expired, rule added and rule removed. Audit entries MUST include requester type and identifier, item, level, decider and resulting share.
- **FR-044**: Every operation on a request or rule MUST check that the caller is that request's requester, or a current decider of the item, as the operation requires, before doing anything; for anyone else the request or rule MUST be indistinguishable from one that does not exist.
- **FR-045**: Personal data of requesters without an account and of federated requesters (name, address, picture, message) MUST be removed from stored requests 90 days after the request was closed; Activity and audit entries follow their own retention.
- **FR-046**: Where the instance takes part in opt-in usage statistics, it MUST report only aggregate counts: requests by requester type, median time to decision, proportion decided by email, proportion auto-approved, and the "not found" rate on internal links.

### Key Entities *(include if feature involves data)*

- **Access Request**: one person asking for one level on one item. Holds the item, its owner at request time, requester type and identifier, requester display name and picture, requested level, message, state (pending, approved, declined, withdrawn, expired), who decided, how (in app, email, rule), approved level, the resulting share, creation and decision times, and a support reference.
- **Requester status link**: the secret that lets one requester view and withdraw one request. Confers nothing else.
- **Decision link**: the secret that lets one named decider answer one request from an email. Separate per decider, time-limited, void once the request is closed.
- **Auto-approve Rule**: belongs to a folder; has a creator, a kind (group or email domain), a value and a creation time.
- **Decider**: not stored as a role; derived from current ownership and Share permission whenever needed.
- **Share**: the existing share created or raised by an approval; linked from the request.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A person who opens an internal link to an item they cannot see can send a request in under 30 seconds.
- **SC-002**: On instances with the feature on, the share of internal-link opens ending in a state with no way forward drops from about 7% to under 2%.
- **SC-003**: A decider can answer a request from the email on a phone in at most two taps after opening the email, without signing in.
- **SC-004**: At least 80% of requests receive a decision within one working day in the design-partner beta.
- **SC-005**: "Link says file not found" and "how do I ask for access" tickets fall by at least half from the Q3 2026 baseline (31% of Files tickets) within two releases.
- **SC-006**: 100% of requests, decisions and rule changes are visible in Activity and the audit log, and 100% of shares resulting from requests are visible and revocable in the owner's Sharing tab.
- **SC-007**: In security testing, a person without access to an item learns nothing about it (name, owner, location, content) from any page, email or response of this feature, and no request can be approved using only what a requester receives.
- **SC-008**: In security testing, no access is ever granted above the requested level, above what the approving decider could grant by hand, or to an email address whose mailbox the recipient does not control.

## Assumptions

**Decisions where this specification departs from the PRD.** Nobody was available to confirm, so each was decided here and should be reviewed by the PRD author before planning.

- **Request card shows no item details** (PRD FR-2, §6.1, §6.3, §8 thumbnail). The PRD shows name, owner, folder path, size, date and a thumbnail to anyone who has the link, including signed-out visitors. Internal links use sequential numbers, so that would let anyone read the name, location, owner and a preview of every file on the instance by counting. The card therefore shows nothing about the item, and there is no preview for people without access. An owner-controlled "let requesters see a preview" option could meet the Brightwater ask and is left as a follow-up.
- **Status page does not list deciders or name the item** (PRD §6.5). Listing who can share an item, to someone who cannot see it and may be anonymous, discloses the organisation's people and sharing structure. Requester-facing emails follow the same rule until access is granted.
- **Separate secrets for requester and deciders; no decider name or free level in links** (PRD §8, §9, §10). With a single token in every link and the decider and level passed as link parameters, a requester could approve their own request at any level and attribute it to anyone. Support's need to find a request from any email is met by a non-secret reference (FR-034).
- **Email actions need a confirm step and expire after 7 days** (PRD §6.4). A link that decides on being opened would be triggered by mail scanners and link previews. Deciding without signing in is kept as the PRD requires, which means a forwarded decision email lets its holder decide for that request; an admin switch to turn this off was added.
- **Auto-approved external requesters get the link by email only** (PRD §6.3, FR-15). Opening the share link in the browser straight after submitting would give access to anyone who types an address at a listed domain, without owning it. Delivery to the mailbox is the only proof of the address in a one-step form. The single step is kept; the "straight to the item" redirect is not.
- **Nobody becomes a decider through the owner's out-of-office** (PRD FR-11). Sending requests to "whoever last modified the item" would let a person without Share permission, possibly one who no longer has access, give others access. Other deciders are notified as usual; a deliberate delegation feature could be a follow-up.
- **Approvals are made as the approving decider, not as the owner** (PRD §8). Creating every share as if the owner had made it would let a resharer hand out more than they hold, bypass the sharing restrictions that apply to them, and hide who actually granted access. The share still appears in the owner's Sharing tab. It does not outlive the approving decider's own access where ordinary reshares would not.
- **Upgrades never change other people's access** (PRD FR-8). "Raise the existing share" would raise a whole group's access when the requester's access comes from a group share.
- **Lookups for federated requesters respect outbound-connection protections** (PRD §10). The PRD asks that lookups reach internal-network servers out of the box and follow redirects, independent of the instance's setting. As the form is public, that would let anyone on the internet make the instance connect to internal systems and read back the response as a "picture". Kestrel's subcontractor servers need to be allowed explicitly by the administrator; how is for planning.
- **Rules depend on their creator's current standing** (PRD FR-14–16), and email-domain rules match exactly, so a rule does not keep granting access after its creator loses the right to share.

**Open questions from the PRD, resolved for this release.**

- No default expiry specific to shares from requests; the instance's existing expiry settings apply (PRD §14.1).
- No request count badge on the Files navigation entry; requests surface in notifications, email and the sidebar (§14.2).
- Admin approval chains are out of scope (§14.3).
- A declined requester may ask again straight away, subject to the rate limits in FR-013; a cool-down is deferred (§14.4).

**Other assumptions.**

- "Item no longer exists" and "Ask the folder administrator" remain distinguishable from "can be requested". They reveal only whether a number refers to a requestable item, which was judged acceptable.
- Local requesters also receive the confirmation email at their account's address; if none is set they rely on the notification and the request card.
- Email-domain rules do not cover subdomains; each domain is listed separately.
- The instance has working outbound email; without it only local requesters and in-app decisions function.
- Existing notification, activity, audit, sharing, email-share, federation and rate-limiting capabilities of the server are reused; no new app and no "request inbox" are introduced.
- Non-file resources, changes to existing share behaviour, and requests for items in group folders or external storage are out of scope.
- Mobile and desktop clients are not changed; they show the notifications through the existing mechanism.
